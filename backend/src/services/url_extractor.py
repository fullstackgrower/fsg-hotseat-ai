"""
URL Extractor Service for Job Postings

Extracts job details from URLs and generates PDF copies of job postings.
"""

import hashlib
import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

import httpx
from bs4 import BeautifulSoup

from ..services.jd_analyzer import JDAnalyzer


class URLExtractor:
    """Service for extracting job details from URLs and generating PDFs."""

    # Common user agents to avoid being blocked
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    ]

    def __init__(self, storage_path: Optional[Path] = None):
        """
        Initialize the URL extractor.

        Args:
            storage_path: Path to store generated PDFs. Defaults to ~/.hotseat/applications/pdfs/
        """
        if storage_path is None:
            storage_path = Path.home() / ".hotseat" / "applications" / "pdfs"
        self.storage_path = storage_path
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.jd_analyzer = JDAnalyzer()

    async def fetch_page(self, url: str) -> tuple[str, str]:
        """
        Fetch HTML content from a URL.

        Args:
            url: The URL to fetch

        Returns:
            Tuple of (html_content, final_url after redirects)

        Raises:
            Exception: If fetching fails
        """
        headers = {
            "User-Agent": self.USER_AGENTS[0],
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }

        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return response.text, str(response.url)

    def extract_job_details(self, html: str, url: str) -> dict:
        """
        Extract job details from HTML content.

        Args:
            html: HTML content of the job posting page
            url: Original URL (used for context)

        Returns:
            Dictionary with extracted job details
        """
        soup = BeautifulSoup(html, "lxml")

        # Remove script and style elements
        for element in soup(["script", "style", "nav", "footer", "header"]):
            element.decompose()

        # Try to extract JSON-LD structured data first (common on LinkedIn, etc.)
        job_data = self._extract_json_ld(soup)
        if job_data:
            return job_data

        # Fall back to HTML parsing
        return self._extract_from_html(soup, url)

    def _extract_json_ld(self, soup: BeautifulSoup) -> Optional[dict]:
        """Extract job data from JSON-LD structured data."""
        for script in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(script.string)

                # Handle array of schemas
                if isinstance(data, list):
                    for item in data:
                        if item.get("@type") == "JobPosting":
                            return self._parse_job_posting_schema(item)
                elif data.get("@type") == "JobPosting":
                    return self._parse_job_posting_schema(data)
            except (json.JSONDecodeError, TypeError):
                continue
        return None

    def _parse_job_posting_schema(self, data: dict) -> dict:
        """Parse JobPosting schema.org data."""
        result = {
            "role": data.get("title"),
            "description": data.get("description"),
        }

        # Extract company
        hiring_org = data.get("hiringOrganization", {})
        if isinstance(hiring_org, dict):
            result["company"] = hiring_org.get("name")
            result["company_url"] = hiring_org.get("sameAs") or hiring_org.get("url")

        # Extract location
        location = data.get("jobLocation", {})
        if isinstance(location, dict):
            address = location.get("address", {})
            if isinstance(address, dict):
                parts = []
                if address.get("addressLocality"):
                    parts.append(address["addressLocality"])
                if address.get("addressRegion"):
                    parts.append(address["addressRegion"])
                if address.get("addressCountry"):
                    country = address["addressCountry"]
                    if isinstance(country, dict):
                        country = country.get("name", "")
                    parts.append(country)
                result["location"] = ", ".join(filter(None, parts))

        # Extract salary
        salary = data.get("baseSalary", {})
        if isinstance(salary, dict):
            value = salary.get("value", {})
            if isinstance(value, dict):
                min_val = value.get("minValue")
                max_val = value.get("maxValue")
                currency = salary.get("currency", "USD")
                if min_val and max_val:
                    result["salary_range"] = f"${min_val:,} - ${max_val:,} {currency}"
                elif min_val:
                    result["salary_range"] = f"${min_val:,}+ {currency}"

        # Extract requirements
        qualifications = data.get("qualifications") or data.get("skills")
        if qualifications:
            if isinstance(qualifications, str):
                result["requirements"] = [qualifications]
            elif isinstance(qualifications, list):
                result["requirements"] = qualifications

        return {k: v for k, v in result.items() if v}

    def _extract_from_html(self, soup: BeautifulSoup, url: str) -> dict:
        """Extract job details from raw HTML."""
        result = {}

        # Get page text for analysis
        text = soup.get_text(separator="\n", strip=True)

        # Try to get the title
        title_tag = soup.find("h1")
        if title_tag:
            result["role"] = title_tag.get_text(strip=True)

        # Look for company name in common patterns
        company_patterns = [
            soup.find("a", {"data-tracking-control-name": "public_jobs_topcard-org-name"}),
            soup.find(class_=re.compile(r"company|employer|organization", re.I)),
            soup.find("meta", property="og:site_name"),
        ]
        for pattern in company_patterns:
            if pattern:
                if hasattr(pattern, "get_text"):
                    result["company"] = pattern.get_text(strip=True)
                elif hasattr(pattern, "get") and pattern.get("content"):
                    result["company"] = pattern["content"]
                break

        # Extract location from common patterns
        location_patterns = [
            soup.find(class_=re.compile(r"location|address", re.I)),
            soup.find("span", string=re.compile(r"(remote|hybrid|on-?site)", re.I)),
        ]
        for pattern in location_patterns:
            if pattern:
                result["location"] = pattern.get_text(strip=True)
                break

        # Try to extract salary from text
        salary_match = re.search(
            r"\$[\d,]+(?:\s*[-–]\s*\$[\d,]+)?(?:\s*(?:per\s+)?(?:year|annually|yr))?",
            text,
            re.I
        )
        if salary_match:
            result["salary_range"] = salary_match.group()

        # Use JD analyzer for deeper extraction if we have enough text
        if len(text) > 100:
            try:
                analysis = self.jd_analyzer.analyze(text)
                if not result.get("role") and analysis.get("title"):
                    result["role"] = analysis["title"]
                if not result.get("company") and analysis.get("company"):
                    result["company"] = analysis["company"]
                if analysis.get("key_skills"):
                    result["requirements"] = analysis["key_skills"][:10]
            except Exception:
                pass  # JD analyzer is optional

        result["description"] = text[:5000]  # First 5000 chars of description

        return {k: v for k, v in result.items() if v}

    async def save_as_pdf(self, html: str, url: str, company: str = "", role: str = "") -> Optional[str]:
        """
        Generate and save a PDF from HTML content.

        Args:
            html: HTML content to convert
            url: Source URL
            company: Company name (for filename)
            role: Role name (for filename)

        Returns:
            Path to saved PDF, or None if PDF generation failed
        """
        try:
            # Try weasyprint first
            from weasyprint import HTML, CSS

            # Generate filename
            filename = self._generate_filename(company, role, url)
            pdf_path = self.storage_path / filename

            # Add some basic styling for better PDF output
            css = CSS(string="""
                body { font-family: Arial, sans-serif; font-size: 12pt; line-height: 1.5; margin: 40px; }
                h1 { font-size: 18pt; }
                h2 { font-size: 14pt; }
                a { color: #0066cc; }
                img { max-width: 100%; }
            """)

            html_doc = HTML(string=html, base_url=url)
            html_doc.write_pdf(pdf_path, stylesheets=[css])

            return str(pdf_path)

        except ImportError:
            # weasyprint not available
            return None
        except Exception as e:
            logger.warning(f"PDF generation failed: {e}")
            return None

    def _generate_filename(self, company: str, role: str, url: str) -> str:
        """Generate a sanitized filename for the PDF."""
        # Sanitize company and role
        company_clean = self._sanitize_for_filename(company) if company else "unknown"
        role_clean = self._sanitize_for_filename(role) if role else "job"

        # Add timestamp and hash for uniqueness
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        url_hash = hashlib.md5(url.encode()).hexdigest()[:6]

        return f"{company_clean}_{role_clean}_{timestamp}_{url_hash}.pdf"

    def _sanitize_for_filename(self, text: str) -> str:
        """Sanitize text for use in filename."""
        # Remove special characters, replace spaces with underscores
        sanitized = re.sub(r"[^\w\s-]", "", text)
        sanitized = re.sub(r"[-\s]+", "_", sanitized)
        return sanitized[:50].strip("_").lower()

    def extract_from_text(self, text: str) -> dict:
        """
        Extract job details from plain text (fallback when URL extraction fails).

        Args:
            text: Plain text job posting

        Returns:
            Dictionary with extracted job details
        """
        result = {}

        # Try to find role/title
        title_patterns = [
            r"(?:job\s+)?title[:\s]+([^\n]+)",
            r"position[:\s]+([^\n]+)",
            r"role[:\s]+([^\n]+)",
        ]
        for pattern in title_patterns:
            match = re.search(pattern, text, re.I)
            if match:
                result["role"] = match.group(1).strip()
                break

        # Try to find company
        company_patterns = [
            r"company[:\s]+([^\n]+)",
            r"employer[:\s]+([^\n]+)",
            r"organization[:\s]+([^\n]+)",
            r"(?:at|@)\s+([A-Z][^\n,]+?)(?:\s+is|\s+are|\s*,|\s*\.|$)",
        ]
        for pattern in company_patterns:
            match = re.search(pattern, text, re.I)
            if match:
                result["company"] = match.group(1).strip()
                break

        # Try to find location
        location_patterns = [
            r"location[:\s]+([^\n]+)",
            r"based\s+in[:\s]+([^\n]+)",
            r"(?:remote|hybrid|on-?site)(?:\s*[-–]\s*)?([^\n]*)",
        ]
        for pattern in location_patterns:
            match = re.search(pattern, text, re.I)
            if match:
                location = match.group(1).strip() if match.group(1) else match.group(0).strip()
                result["location"] = location
                break

        # Try to find salary
        salary_match = re.search(
            r"\$[\d,]+(?:\s*[-–]\s*\$[\d,]+)?(?:\s*(?:per\s+)?(?:year|annually|yr|/yr))?",
            text,
            re.I
        )
        if salary_match:
            result["salary_range"] = salary_match.group()

        # Use JD analyzer for deeper extraction
        try:
            analysis = self.jd_analyzer.analyze(text)
            if not result.get("role") and analysis.get("title"):
                result["role"] = analysis["title"]
            if not result.get("company") and analysis.get("company"):
                result["company"] = analysis["company"]
            if analysis.get("key_skills"):
                result["requirements"] = analysis["key_skills"][:10]
        except Exception:
            pass

        return {k: v for k, v in result.items() if v}

    async def import_from_url(self, url: str, fallback_text: Optional[str] = None) -> dict:
        """
        Main entry point: Import job details from URL with optional text fallback.

        Args:
            url: Job posting URL
            fallback_text: Text to use if URL extraction fails

        Returns:
            Dictionary with:
                - success: bool
                - extracted_data: dict of job details
                - pdf_path: str path to saved PDF (if generated)
                - error: str error message (if failed)
        """
        extracted_data = {}
        pdf_path = None

        # Try URL extraction first
        try:
            html, final_url = await self.fetch_page(url)
            extracted_data = self.extract_job_details(html, final_url)

            # Try to generate PDF
            company = extracted_data.get("company", "")
            role = extracted_data.get("role", "")
            pdf_path = await self.save_as_pdf(html, final_url, company, role)

            if extracted_data:
                return {
                    "success": True,
                    "extracted_data": extracted_data,
                    "pdf_path": pdf_path,
                    "error": None
                }
        except Exception as e:
            # URL extraction failed, try fallback
            if fallback_text:
                extracted_data = self.extract_from_text(fallback_text)
                if extracted_data:
                    return {
                        "success": True,
                        "extracted_data": extracted_data,
                        "pdf_path": None,
                        "error": None
                    }

            return {
                "success": False,
                "extracted_data": {},
                "pdf_path": None,
                "error": str(e)
            }

        # URL fetch succeeded but extraction failed
        if fallback_text:
            extracted_data = self.extract_from_text(fallback_text)
            if extracted_data:
                return {
                    "success": True,
                    "extracted_data": extracted_data,
                    "pdf_path": pdf_path,
                    "error": None
                }

        return {
            "success": False,
            "extracted_data": {},
            "pdf_path": pdf_path,
            "error": "Could not extract job details from the page"
        }
