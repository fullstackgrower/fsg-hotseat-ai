"""Resume Parser service for extracting candidate information."""

import re
from dataclasses import dataclass, field
from typing import Optional
from uuid import uuid4

from src.ai.llm import LLMService


@dataclass
class WorkExperience:
    """A single work experience entry."""
    company: str
    title: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    description: str = ""
    technologies: list[str] = field(default_factory=list)
    achievements: list[str] = field(default_factory=list)


@dataclass
class Education:
    """An education entry."""
    institution: str
    degree: str
    field_of_study: Optional[str] = None
    graduation_date: Optional[str] = None
    gpa: Optional[str] = None


@dataclass
class ResumeData:
    """Parsed resume data."""
    id: str
    raw_text: str

    # Contact info
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None

    # Professional summary
    summary: Optional[str] = None

    # Skills
    technical_skills: list[str] = field(default_factory=list)
    soft_skills: list[str] = field(default_factory=list)
    certifications: list[str] = field(default_factory=list)
    languages: list[str] = field(default_factory=list)

    # Experience and education
    work_experience: list[WorkExperience] = field(default_factory=list)
    education: list[Education] = field(default_factory=list)

    # Projects
    projects: list[dict] = field(default_factory=list)

    def all_skills(self) -> list[str]:
        """Get all skills as a flat list."""
        return self.technical_skills + self.soft_skills

    def years_of_experience(self) -> Optional[int]:
        """Calculate approximate years of experience."""
        if not self.work_experience:
            return None

        # Simple calculation based on work entries
        return len(self.work_experience) * 2  # Rough estimate


class ResumeParser:
    """
    Service for parsing resumes.

    Extracts structured information from resume text.
    """

    # Common technical skills to look for
    TECH_SKILLS = {
        "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust", "ruby", "php",
        "react", "angular", "vue", "svelte", "next.js", "node.js", "express", "django", "flask", "fastapi",
        "spring", "rails", ".net", "laravel",
        "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ansible", "jenkins",
        "sql", "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "cassandra",
        "git", "linux", "bash", "rest api", "graphql", "grpc",
        "machine learning", "deep learning", "tensorflow", "pytorch", "nlp", "computer vision",
        "html", "css", "sass", "tailwind", "bootstrap",
        "agile", "scrum", "jira", "confluence", "figma", "sketch",
    }

    def __init__(self, llm: Optional[LLMService] = None):
        self.llm = llm or LLMService()

    async def parse(self, resume_text: str) -> ResumeData:
        """Parse a resume and extract structured data."""
        result = ResumeData(
            id=str(uuid4()),
            raw_text=resume_text,
        )

        # Extract contact information
        result.name = self._extract_name(resume_text)
        result.email = self._extract_email(resume_text)
        result.phone = self._extract_phone(resume_text)
        result.linkedin = self._extract_linkedin(resume_text)
        result.github = self._extract_github(resume_text)

        # Extract skills
        result.technical_skills = self._extract_technical_skills(resume_text)
        result.certifications = self._extract_certifications(resume_text)

        # Extract sections
        result.summary = self._extract_summary(resume_text)
        result.work_experience = self._extract_work_experience(resume_text)
        result.education = self._extract_education(resume_text)
        result.projects = self._extract_projects(resume_text)

        # Use LLM for enhanced extraction
        llm_data = await self._llm_parse(resume_text)
        if llm_data:
            # Merge LLM-extracted data
            if llm_data.get("soft_skills"):
                result.soft_skills = llm_data["soft_skills"]
            if llm_data.get("additional_skills"):
                result.technical_skills.extend(llm_data["additional_skills"])
                result.technical_skills = list(set(result.technical_skills))

        return result

    def _extract_name(self, text: str) -> Optional[str]:
        """Extract candidate name from resume."""
        # Usually the first line or prominently placed
        lines = text.strip().split('\n')

        for line in lines[:5]:
            line = line.strip()
            # Skip lines that look like headers or contact info
            if '@' in line or 'http' in line.lower():
                continue
            if re.match(r'^[\d\-\(\)\+\s]+$', line):  # Phone number
                continue
            if len(line) < 50 and re.match(r'^[A-Z][a-z]+(\s+[A-Z][a-z]+)+$', line):
                return line

        return None

    def _extract_email(self, text: str) -> Optional[str]:
        """Extract email address."""
        match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
        return match.group(0) if match else None

    def _extract_phone(self, text: str) -> Optional[str]:
        """Extract phone number."""
        patterns = [
            r'\+?1?\s*\(?[0-9]{3}\)?[\s\-\.]*[0-9]{3}[\s\-\.]*[0-9]{4}',
            r'\+?[0-9]{1,3}[\s\-\.]*[0-9]{2,4}[\s\-\.]*[0-9]{3,4}[\s\-\.]*[0-9]{3,4}',
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0).strip()

        return None

    def _extract_linkedin(self, text: str) -> Optional[str]:
        """Extract LinkedIn URL."""
        match = re.search(r'linkedin\.com/in/[\w\-]+', text, re.IGNORECASE)
        return f"https://www.{match.group(0)}" if match else None

    def _extract_github(self, text: str) -> Optional[str]:
        """Extract GitHub URL."""
        match = re.search(r'github\.com/[\w\-]+', text, re.IGNORECASE)
        return f"https://{match.group(0)}" if match else None

    def _extract_technical_skills(self, text: str) -> list[str]:
        """Extract technical skills mentioned in resume."""
        text_lower = text.lower()
        found_skills = []

        for skill in self.TECH_SKILLS:
            # Handle skills with special characters
            pattern = r'\b' + re.escape(skill) + r'\b'
            if re.search(pattern, text_lower):
                found_skills.append(skill)

        return found_skills

    def _extract_certifications(self, text: str) -> list[str]:
        """Extract certifications."""
        certifications = []

        # Common certification patterns
        cert_patterns = [
            r'(?:certified|certification)[:\s]+([^\n]+)',
            r'(AWS\s+\w+\s+(?:associate|professional|specialty))',
            r'(Azure\s+\w+)',
            r'(Google\s+Cloud\s+\w+)',
            r'(PMP|CISSP|CCNA|CCNP|CKA|CKAD)',
            r'(Scrum\s+Master|Product\s+Owner)',
        ]

        for pattern in cert_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            certifications.extend([m.strip() for m in matches if m])

        return list(set(certifications))[:10]

    def _extract_summary(self, text: str) -> Optional[str]:
        """Extract professional summary section."""
        patterns = [
            r'(?:summary|profile|objective|about)[:\s]*\n+(.+?)(?=\n\s*\n|\n[A-Z])',
            r'^(.+?(?:years?|experience|professional).+?)(?=\n\s*\n)',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
            if match:
                summary = match.group(1).strip()
                if 50 < len(summary) < 1000:
                    return summary

        return None

    def _extract_work_experience(self, text: str) -> list[WorkExperience]:
        """Extract work experience entries."""
        experiences = []

        # Look for experience section
        exp_section = self._find_section(text, ["experience", "work history", "employment"])
        if not exp_section:
            return experiences

        # Split into individual entries
        # Look for patterns like "Company Name | Title | Date" or similar
        entry_pattern = r'([A-Z][^|•\n]{3,50})\s*[|•]\s*([^|•\n]{3,50})\s*[|•]?\s*(\w+\s+\d{4}\s*[-–]\s*(?:\w+\s+\d{4}|present|current))?'

        matches = re.findall(entry_pattern, exp_section, re.IGNORECASE)

        for match in matches[:5]:  # Limit to 5 entries
            company, title, dates = match
            experiences.append(WorkExperience(
                company=company.strip(),
                title=title.strip(),
                start_date=dates.split('-')[0].strip() if dates and '-' in dates else None,
                end_date=dates.split('-')[-1].strip() if dates and '-' in dates else None,
            ))

        return experiences

    def _extract_education(self, text: str) -> list[Education]:
        """Extract education entries."""
        education = []

        # Look for education section
        edu_section = self._find_section(text, ["education", "academic", "degrees"])
        if not edu_section:
            return education

        # Look for degree patterns
        degree_patterns = [
            r"(bachelor'?s?|master'?s?|ph\.?d\.?|b\.?s\.?|m\.?s\.?|m\.?b\.?a\.?)\s+(?:of\s+)?(?:science\s+)?(?:in\s+)?([^,\n]+)",
        ]

        for pattern in degree_patterns:
            matches = re.findall(pattern, edu_section, re.IGNORECASE)
            for degree, field in matches[:3]:
                education.append(Education(
                    institution="",  # Hard to extract reliably
                    degree=degree.strip(),
                    field_of_study=field.strip(),
                ))

        return education

    def _extract_projects(self, text: str) -> list[dict]:
        """Extract project entries."""
        projects = []

        # Look for projects section
        proj_section = self._find_section(text, ["projects", "portfolio", "personal projects"])
        if not proj_section:
            return projects

        # Simple extraction - look for project names (capitalized phrases)
        lines = proj_section.split('\n')
        current_project = None

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Check if this looks like a project title
            if re.match(r'^[A-Z][A-Za-z\s\-]+$', line) and len(line) < 50:
                if current_project:
                    projects.append(current_project)
                current_project = {"name": line, "description": ""}
            elif current_project:
                current_project["description"] += " " + line

        if current_project:
            projects.append(current_project)

        return projects[:5]

    def _find_section(self, text: str, section_names: list[str]) -> Optional[str]:
        """Find a section in the resume by header name."""
        for name in section_names:
            pattern = rf'(?:^|\n)\s*{name}\s*\n(.+?)(?=\n\s*(?:education|experience|skills|projects|certifications|references)\s*\n|\Z)'
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                return match.group(1)
        return None

    async def _llm_parse(self, text: str) -> Optional[dict]:
        """Use LLM for enhanced parsing."""
        prompt = f"""Extract additional information from this resume:

Resume text (first 1500 chars):
{text[:1500]}

Return JSON with:
{{
    "soft_skills": ["skill1", "skill2", ...],
    "additional_skills": ["technical skill not in common list", ...],
    "key_achievements": ["achievement1", ...]
}}"""

        try:
            response = await self.llm.generate(prompt)
            if response and response.text:
                import json
                import re
                text = response.text
                start = text.find('{')
                end = text.rfind('}') + 1
                if start >= 0 and end > start:
                    json_text = text[start:end]
                    # Clean up common JSON issues from LLM output
                    json_text = re.sub(r',\s*([}\]])', r'\1', json_text)
                    try:
                        return json.loads(json_text)
                    except json.JSONDecodeError:
                        # Try removing control characters
                        json_text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', json_text)
                        return json.loads(json_text)
        except Exception as e:
            print(f"LLM parsing error: {e}")

        return None

    def generate_summary(self, resume_data: ResumeData) -> str:
        """Generate a brief summary of the candidate."""
        parts = []

        if resume_data.name:
            parts.append(f"Candidate: {resume_data.name}")

        exp_years = resume_data.years_of_experience()
        if exp_years:
            parts.append(f"Experience: ~{exp_years} years")

        if resume_data.technical_skills:
            top_skills = resume_data.technical_skills[:5]
            parts.append(f"Key skills: {', '.join(top_skills)}")

        if resume_data.education:
            edu = resume_data.education[0]
            parts.append(f"Education: {edu.degree} in {edu.field_of_study or 'N/A'}")

        return " | ".join(parts) if parts else "No summary available"
