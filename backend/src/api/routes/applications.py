"""
Applications API Routes

Endpoints for managing job applications, including URL import functionality.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import JobApplication, UserProfile, generate_uuid
from ...storage.database import get_db
from ...services.url_extractor import URLExtractor
from ..utils import to_utc_isoformat


router = APIRouter(prefix="/profiles/{profile_id}/applications", tags=["applications"])


class URLImportRequest(BaseModel):
    """Request model for URL import."""
    url: HttpUrl
    fallback_text: Optional[str] = None


class ExtractedJobData(BaseModel):
    """Extracted job data from URL or text."""
    company: Optional[str] = None
    company_url: Optional[str] = None
    role: Optional[str] = None
    location: Optional[str] = None
    salary_range: Optional[str] = None
    description: Optional[str] = None
    requirements: Optional[list[str]] = None


class URLImportResponse(BaseModel):
    """Response model for URL import."""
    success: bool
    extracted_data: Optional[ExtractedJobData] = None
    pdf_path: Optional[str] = None
    error: Optional[str] = None


class TextExtractRequest(BaseModel):
    """Request model for text extraction."""
    text: str


@router.post("/import-url", response_model=URLImportResponse)
async def import_from_url(
    profile_id: str,
    request: URLImportRequest
) -> URLImportResponse:
    """
    Import job application details from a URL.

    Attempts to:
    1. Fetch the job posting page
    2. Extract job details (title, company, location, salary, etc.)
    3. Generate a PDF copy of the posting
    4. Fall back to text extraction if URL fails and fallback_text is provided

    Args:
        profile_id: The user's profile ID
        request: URLImportRequest with url and optional fallback_text

    Returns:
        URLImportResponse with extracted data, PDF path, and status
    """
    try:
        extractor = URLExtractor()
        result = await extractor.import_from_url(
            url=str(request.url),
            fallback_text=request.fallback_text
        )

        return URLImportResponse(
            success=result["success"],
            extracted_data=ExtractedJobData(**result["extracted_data"]) if result["extracted_data"] else None,
            pdf_path=result["pdf_path"],
            error=result["error"]
        )

    except Exception as e:
        return URLImportResponse(
            success=False,
            extracted_data=None,
            pdf_path=None,
            error=str(e)
        )


@router.post("/extract-text", response_model=URLImportResponse)
async def extract_from_text(
    profile_id: str,
    request: TextExtractRequest
) -> URLImportResponse:
    """
    Extract job details from plain text.

    Used as a fallback when URL import fails.

    Args:
        profile_id: The user's profile ID
        request: TextExtractRequest with job posting text

    Returns:
        URLImportResponse with extracted data
    """
    if not request.text or len(request.text.strip()) < 50:
        raise HTTPException(
            status_code=400,
            detail="Text must be at least 50 characters"
        )

    try:
        extractor = URLExtractor()
        extracted_data = extractor.extract_from_text(request.text)

        if not extracted_data:
            return URLImportResponse(
                success=False,
                extracted_data=None,
                pdf_path=None,
                error="Could not extract any job details from the provided text"
            )

        return URLImportResponse(
            success=True,
            extracted_data=ExtractedJobData(**extracted_data),
            pdf_path=None,
            error=None
        )

    except Exception as e:
        return URLImportResponse(
            success=False,
            extracted_data=None,
            pdf_path=None,
            error=str(e)
        )
