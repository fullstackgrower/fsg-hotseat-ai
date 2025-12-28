"""Job Description API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import JobDescription, UserProfile, generate_uuid
from ...storage.database import get_db
from ...services import JDAnalyzer, ResumeParser

router = APIRouter()


class CreateJobDescriptionRequest(BaseModel):
    """Request to create/analyze a job description."""

    raw_text: str = Field(..., min_length=10)
    title: Optional[str] = None
    company: Optional[str] = None


class JobDescriptionResponse(BaseModel):
    """Job description response."""

    id: str
    profile_id: str
    raw_text: str
    title: Optional[str] = None
    company: Optional[str] = None
    seniority_level: Optional[str] = None
    extracted_requirements: dict
    key_skills: list[str]
    question_themes: list[str]
    created_at: str

    class Config:
        from_attributes = True


class ResumeAnalysisResponse(BaseModel):
    """Resume analysis response."""

    name: Optional[str] = None
    email: Optional[str] = None
    summary: Optional[str] = None
    technical_skills: list[str]
    soft_skills: list[str]
    work_experience_count: int
    education_count: int
    years_of_experience: Optional[int] = None


class SkillMatchResponse(BaseModel):
    """Skill match analysis response."""

    match_percentage: float
    matched_skills: list[str]
    missing_skills: list[str]
    additional_skills: list[str]
    recommendation: str


@router.post(
    "/profiles/{profile_id}/jobs",
    response_model=JobDescriptionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_job_description(
    profile_id: str,
    request: CreateJobDescriptionRequest,
    db: AsyncSession = Depends(get_db),
):
    """Create and analyze a job description using AI."""
    # Verify profile exists
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    if not profile_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    # Use JDAnalyzer for intelligent extraction
    analyzer = JDAnalyzer()
    analysis = await analyzer.analyze(request.raw_text)

    # Convert analysis to requirements format
    extracted_requirements = {
        "required": [
            {"text": req.text, "keywords": req.keywords}
            for req in analysis.all_requirements()
            if req.importance == "required"
        ],
        "preferred": [
            {"text": req.text, "keywords": req.keywords}
            for req in analysis.all_requirements()
            if req.importance == "preferred"
        ],
        "nice_to_have": [
            {"text": req.text, "keywords": req.keywords}
            for req in analysis.all_requirements()
            if req.importance == "nice_to_have"
        ],
    }

    # Determine seniority from experience years
    seniority = None
    if analysis.experience_years:
        years_str = analysis.experience_years.lower()
        if "1" in years_str or "2" in years_str:
            seniority = "entry"
        elif "3" in years_str or "4" in years_str or "5" in years_str:
            seniority = "mid"
        elif "6" in years_str or "7" in years_str or "8" in years_str:
            seniority = "senior"
        else:
            seniority = "lead"

    job = JobDescription(
        id=generate_uuid(),
        profile_id=profile_id,
        raw_text=request.raw_text,
        title=request.title or analysis.job_title,
        company=request.company or analysis.company,
        seniority_level=seniority,
        extracted_requirements=extracted_requirements,
        key_skills=analysis.key_technologies[:15],
        question_themes=analysis.interview_focus_areas[:5],
    )

    db.add(job)
    await db.commit()
    await db.refresh(job)

    return JobDescriptionResponse(
        id=job.id,
        profile_id=job.profile_id,
        raw_text=job.raw_text,
        title=job.title,
        company=job.company,
        seniority_level=job.seniority_level,
        extracted_requirements=job.extracted_requirements,
        key_skills=job.key_skills,
        question_themes=job.question_themes,
        created_at=job.created_at.isoformat(),
    )


@router.get("/profiles/{profile_id}/jobs", response_model=list[JobDescriptionResponse])
async def list_job_descriptions(
    profile_id: str,
    db: AsyncSession = Depends(get_db),
):
    """List all job descriptions for a profile."""
    # Verify profile exists
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    if not profile_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    result = await db.execute(
        select(JobDescription)
        .where(JobDescription.profile_id == profile_id)
        .order_by(JobDescription.created_at.desc())
    )
    jobs = result.scalars().all()

    return [
        JobDescriptionResponse(
            id=j.id,
            profile_id=j.profile_id,
            raw_text=j.raw_text,
            title=j.title,
            company=j.company,
            seniority_level=j.seniority_level,
            extracted_requirements=j.extracted_requirements,
            key_skills=j.key_skills,
            question_themes=j.question_themes,
            created_at=j.created_at.isoformat(),
        )
        for j in jobs
    ]


@router.get("/profiles/{profile_id}/jobs/{job_id}", response_model=JobDescriptionResponse)
async def get_job_description(
    profile_id: str,
    job_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific job description."""
    result = await db.execute(
        select(JobDescription).where(
            JobDescription.id == job_id,
            JobDescription.profile_id == profile_id,
        )
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job description not found: {job_id}",
        )

    return JobDescriptionResponse(
        id=job.id,
        profile_id=job.profile_id,
        raw_text=job.raw_text,
        title=job.title,
        company=job.company,
        seniority_level=job.seniority_level,
        extracted_requirements=job.extracted_requirements,
        key_skills=job.key_skills,
        question_themes=job.question_themes,
        created_at=job.created_at.isoformat(),
    )


@router.delete(
    "/profiles/{profile_id}/jobs/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_job_description(
    profile_id: str,
    job_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete a job description."""
    result = await db.execute(
        select(JobDescription).where(
            JobDescription.id == job_id,
            JobDescription.profile_id == profile_id,
        )
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job description not found: {job_id}",
        )

    await db.delete(job)
    await db.commit()


@router.post(
    "/profiles/{profile_id}/jobs/{job_id}/analyze-resume",
    response_model=ResumeAnalysisResponse,
)
async def analyze_resume(
    profile_id: str,
    job_id: str,
    resume_text: str,
    db: AsyncSession = Depends(get_db),
):
    """Analyze a resume text."""
    # Verify job exists
    result = await db.execute(
        select(JobDescription).where(
            JobDescription.id == job_id,
            JobDescription.profile_id == profile_id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job description not found: {job_id}",
        )

    parser = ResumeParser()
    resume_data = await parser.parse(resume_text)

    return ResumeAnalysisResponse(
        name=resume_data.name,
        email=resume_data.email,
        summary=resume_data.summary,
        technical_skills=resume_data.technical_skills,
        soft_skills=resume_data.soft_skills,
        work_experience_count=len(resume_data.work_experience),
        education_count=len(resume_data.education),
        years_of_experience=resume_data.years_of_experience(),
    )


@router.post(
    "/profiles/{profile_id}/jobs/{job_id}/match-skills",
    response_model=SkillMatchResponse,
)
async def match_skills(
    profile_id: str,
    job_id: str,
    resume_text: str,
    db: AsyncSession = Depends(get_db),
):
    """Compare resume skills against job requirements."""
    # Get job description
    result = await db.execute(
        select(JobDescription).where(
            JobDescription.id == job_id,
            JobDescription.profile_id == profile_id,
        )
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job description not found: {job_id}",
        )

    # Parse resume
    parser = ResumeParser()
    resume_data = await parser.parse(resume_text)

    # Analyze JD again to get structured requirements
    analyzer = JDAnalyzer()
    jd_analysis = await analyzer.analyze(job.raw_text)

    # Compare skills
    comparison = analyzer.compare_with_resume(
        jd_analysis,
        resume_data.all_skills(),
    )

    return SkillMatchResponse(
        match_percentage=comparison["match_percentage"],
        matched_skills=comparison["matched_skills"],
        missing_skills=comparison["missing_skills"],
        additional_skills=comparison["additional_skills"],
        recommendation=comparison["recommendation"],
    )


class ResumeTextRequest(BaseModel):
    """Request to parse resume text."""

    text: str = Field(..., min_length=50)


@router.post("/profiles/{profile_id}/resume/upload")
async def upload_resume(
    profile_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Upload and parse a resume file."""
    # Verify profile exists
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = profile_result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    # Read file content
    content = await file.read()

    # Handle different file types
    text = None
    content_type = file.content_type or ""

    if "text" in content_type or file.filename.endswith(".txt"):
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not decode text file. Please use UTF-8 encoding.",
            )
    elif "pdf" in content_type or (file.filename and file.filename.endswith(".pdf")):
        # Parse PDF using pypdf
        try:
            import io
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(content))
            text_parts = []
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
            text = "\n".join(text_parts)
            if not text.strip():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Could not extract text from PDF. The PDF may be image-based.",
                )
        except ImportError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="PDF parsing is not available. Please upload a text file.",
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to parse PDF: {str(e)}",
            )
    else:
        # Try to decode as text anyway
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file format. Please upload a text file or PDF.",
            )

    # Parse resume
    parser = ResumeParser()
    resume_data = await parser.parse(text)

    # Update profile with resume data
    if resume_data.technical_skills:
        profile.resume_skills = resume_data.technical_skills

    await db.commit()
    await db.refresh(profile)

    return {
        "message": "Resume uploaded and parsed successfully",
        "extracted_skills": resume_data.technical_skills,
        "name": resume_data.name,
        "email": resume_data.email,
    }


@router.post("/profiles/{profile_id}/resume/parse")
async def parse_resume_text(
    profile_id: str,
    request: ResumeTextRequest,
    db: AsyncSession = Depends(get_db),
):
    """Parse resume from plain text."""
    # Verify profile exists
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = profile_result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    # Parse resume
    parser = ResumeParser()
    resume_data = await parser.parse(request.text)

    # Update profile with resume data
    if resume_data.technical_skills:
        profile.resume_skills = resume_data.technical_skills

    await db.commit()
    await db.refresh(profile)

    return {
        "message": "Resume parsed successfully",
        "extracted_skills": resume_data.technical_skills,
        "name": resume_data.name,
        "email": resume_data.email,
    }
