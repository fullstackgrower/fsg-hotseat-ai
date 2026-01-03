"""Job Applications API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import JobApplication, ApplicationStatus, UserProfile, generate_uuid
from ...storage.database import get_db
from ..utils import to_utc_isoformat

router = APIRouter()


# ============================================================================
# Request/Response Models
# ============================================================================


class ApplicationActivityRequest(BaseModel):
    """Activity log entry."""

    id: str
    date: str
    type: str  # 'applied' | 'email' | 'call' | 'interview' | 'follow_up' | 'offer' | 'note'
    description: str


class CreateJobApplicationRequest(BaseModel):
    """Request to create a job application."""

    company: str = Field(..., min_length=1, max_length=200)
    role: str = Field(..., min_length=1, max_length=200)
    job_description_id: Optional[str] = None
    company_url: Optional[str] = None
    status: str = Field(default="saved")
    applied_date: Optional[str] = None
    source: Optional[str] = None
    location: Optional[str] = None
    salary_range: Optional[str] = None
    salary_expectations: Optional[str] = None
    job_posting_url: Optional[str] = None
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    notes: Optional[str] = None
    activities: list[dict] = Field(default_factory=list)


class UpdateJobApplicationRequest(BaseModel):
    """Request to update a job application."""

    company: Optional[str] = Field(None, min_length=1, max_length=200)
    role: Optional[str] = Field(None, min_length=1, max_length=200)
    job_description_id: Optional[str] = None
    company_url: Optional[str] = None
    status: Optional[str] = None
    applied_date: Optional[str] = None
    source: Optional[str] = None
    location: Optional[str] = None
    salary_range: Optional[str] = None
    salary_expectations: Optional[str] = None
    job_posting_url: Optional[str] = None
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    notes: Optional[str] = None
    activities: Optional[list[dict]] = None


class JobApplicationResponse(BaseModel):
    """Job application response."""

    id: str
    profile_id: str
    job_description_id: Optional[str] = None
    company: str
    company_url: Optional[str] = None
    role: str
    status: str
    applied_date: Optional[str] = None
    source: Optional[str] = None
    location: Optional[str] = None
    salary_range: Optional[str] = None
    salary_expectations: Optional[str] = None
    job_posting_url: Optional[str] = None
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    notes: Optional[str] = None
    activities: list[dict] = []
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


# ============================================================================
# API Endpoints
# ============================================================================


@router.get("/profiles/{profile_id}/applications", response_model=list[JobApplicationResponse])
async def list_applications(
    profile_id: str,
    status_filter: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """List all job applications for a profile."""
    # Verify profile exists
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    if not profile_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    # Build query
    query = select(JobApplication).where(JobApplication.profile_id == profile_id)
    if status_filter:
        query = query.where(JobApplication.status == status_filter)
    query = query.order_by(JobApplication.updated_at.desc())

    result = await db.execute(query)
    applications = result.scalars().all()

    return [
        JobApplicationResponse(
            id=app.id,
            profile_id=app.profile_id,
            job_description_id=app.job_description_id,
            company=app.company,
            company_url=app.company_url,
            role=app.role,
            status=app.status,
            applied_date=app.applied_date,
            source=app.source,
            location=app.location,
            salary_range=app.salary_range,
            salary_expectations=app.salary_expectations,
            job_posting_url=app.job_posting_url,
            contact_name=app.contact_name,
            contact_email=app.contact_email,
            notes=app.notes,
            activities=app.activities or [],
            created_at=to_utc_isoformat(app.created_at),
            updated_at=to_utc_isoformat(app.updated_at),
        )
        for app in applications
    ]


@router.post("/profiles/{profile_id}/applications", response_model=JobApplicationResponse, status_code=status.HTTP_201_CREATED)
async def create_application(
    profile_id: str,
    request: CreateJobApplicationRequest,
    db: AsyncSession = Depends(get_db),
):
    """Create a new job application."""
    # Verify profile exists
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    if not profile_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    application = JobApplication(
        id=generate_uuid(),
        profile_id=profile_id,
        job_description_id=request.job_description_id,
        company=request.company,
        company_url=request.company_url,
        role=request.role,
        status=request.status,
        applied_date=request.applied_date,
        source=request.source,
        location=request.location,
        salary_range=request.salary_range,
        salary_expectations=request.salary_expectations,
        job_posting_url=request.job_posting_url,
        contact_name=request.contact_name,
        contact_email=request.contact_email,
        notes=request.notes,
        activities=request.activities,
    )

    db.add(application)
    await db.commit()
    await db.refresh(application)

    return JobApplicationResponse(
        id=application.id,
        profile_id=application.profile_id,
        job_description_id=application.job_description_id,
        company=application.company,
        company_url=application.company_url,
        role=application.role,
        status=application.status,
        applied_date=application.applied_date,
        source=application.source,
        location=application.location,
        salary_range=application.salary_range,
        salary_expectations=application.salary_expectations,
        job_posting_url=application.job_posting_url,
        contact_name=application.contact_name,
        contact_email=application.contact_email,
        notes=application.notes,
        activities=application.activities or [],
        created_at=to_utc_isoformat(application.created_at),
        updated_at=to_utc_isoformat(application.updated_at),
    )


@router.get("/profiles/{profile_id}/applications/{application_id}", response_model=JobApplicationResponse)
async def get_application(
    profile_id: str,
    application_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific job application."""
    result = await db.execute(
        select(JobApplication).where(
            JobApplication.id == application_id,
            JobApplication.profile_id == profile_id,
        )
    )
    application = result.scalar_one_or_none()

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application not found: {application_id}",
        )

    return JobApplicationResponse(
        id=application.id,
        profile_id=application.profile_id,
        job_description_id=application.job_description_id,
        company=application.company,
        company_url=application.company_url,
        role=application.role,
        status=application.status,
        applied_date=application.applied_date,
        source=application.source,
        location=application.location,
        salary_range=application.salary_range,
        salary_expectations=application.salary_expectations,
        job_posting_url=application.job_posting_url,
        contact_name=application.contact_name,
        contact_email=application.contact_email,
        notes=application.notes,
        activities=application.activities or [],
        created_at=to_utc_isoformat(application.created_at),
        updated_at=to_utc_isoformat(application.updated_at),
    )


@router.put("/profiles/{profile_id}/applications/{application_id}", response_model=JobApplicationResponse)
async def update_application(
    profile_id: str,
    application_id: str,
    request: UpdateJobApplicationRequest,
    db: AsyncSession = Depends(get_db),
):
    """Update a job application."""
    result = await db.execute(
        select(JobApplication).where(
            JobApplication.id == application_id,
            JobApplication.profile_id == profile_id,
        )
    )
    application = result.scalar_one_or_none()

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application not found: {application_id}",
        )

    # Update fields if provided
    if request.company is not None:
        application.company = request.company
    if request.role is not None:
        application.role = request.role
    if request.job_description_id is not None:
        application.job_description_id = request.job_description_id if request.job_description_id else None
    if request.company_url is not None:
        application.company_url = request.company_url if request.company_url else None
    if request.status is not None:
        application.status = request.status
    if request.applied_date is not None:
        application.applied_date = request.applied_date if request.applied_date else None
    if request.source is not None:
        application.source = request.source if request.source else None
    if request.location is not None:
        application.location = request.location if request.location else None
    if request.salary_range is not None:
        application.salary_range = request.salary_range if request.salary_range else None
    if request.salary_expectations is not None:
        application.salary_expectations = request.salary_expectations if request.salary_expectations else None
    if request.job_posting_url is not None:
        application.job_posting_url = request.job_posting_url if request.job_posting_url else None
    if request.contact_name is not None:
        application.contact_name = request.contact_name if request.contact_name else None
    if request.contact_email is not None:
        application.contact_email = request.contact_email if request.contact_email else None
    if request.notes is not None:
        application.notes = request.notes if request.notes else None
    if request.activities is not None:
        application.activities = request.activities

    await db.commit()
    await db.refresh(application)

    return JobApplicationResponse(
        id=application.id,
        profile_id=application.profile_id,
        job_description_id=application.job_description_id,
        company=application.company,
        company_url=application.company_url,
        role=application.role,
        status=application.status,
        applied_date=application.applied_date,
        source=application.source,
        location=application.location,
        salary_range=application.salary_range,
        salary_expectations=application.salary_expectations,
        job_posting_url=application.job_posting_url,
        contact_name=application.contact_name,
        contact_email=application.contact_email,
        notes=application.notes,
        activities=application.activities or [],
        created_at=to_utc_isoformat(application.created_at),
        updated_at=to_utc_isoformat(application.updated_at),
    )


@router.delete("/profiles/{profile_id}/applications/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_application(
    profile_id: str,
    application_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete a job application."""
    result = await db.execute(
        select(JobApplication).where(
            JobApplication.id == application_id,
            JobApplication.profile_id == profile_id,
        )
    )
    application = result.scalar_one_or_none()

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application not found: {application_id}",
        )

    await db.delete(application)
    await db.commit()
