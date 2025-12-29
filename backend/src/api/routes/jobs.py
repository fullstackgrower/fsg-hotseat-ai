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


class SkillMatchSummary(BaseModel):
    """Summary of skill match for display in job list."""
    matched_percentage: float = 0.0
    matched_count: int = 0
    gap_count: int = 0
    has_resume: bool = False
    # Full skill arrays for detailed display
    matched_skills: list[str] = []
    missing_skills: list[str] = []
    additional_skills: list[str] = []
    recommendation: str = ""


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
    # Cached skill match summary (if resume available)
    skill_match: Optional[SkillMatchSummary] = None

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
    # Verify profile exists and get it for resume matching
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = profile_result.scalar_one_or_none()
    if not profile:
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

    # If profile has resume, compute and cache skill match analysis
    if profile.resume_data_cache or profile.resume_text:
        try:
            # Get resume data
            if profile.resume_data_cache:
                from ...services.resume_parser import ResumeData
                resume_data = ResumeData.from_dict(profile.resume_data_cache)
            else:
                from ...services.resume_parser import ResumeParser
                resume_parser = ResumeParser()
                resume_data = await resume_parser.parse(profile.resume_text)

            # Compute skill match analysis
            skill_analysis = await analyzer.analyze_skill_match(analysis, resume_data)

            # Create a hash of resume to detect changes
            import hashlib
            resume_hash = hashlib.md5(
                (profile.resume_text or "").encode()
            ).hexdigest()[:16]

            # Cache the skill match result
            job.skill_match_cache = {
                "resume_hash": resume_hash,
                "matched_skills": skill_analysis.matched_skills,
                "matched_percentage": round(skill_analysis.matched_percentage, 1),
                "gap_skills": skill_analysis.gap_skills,
                "gap_by_importance": skill_analysis.gap_by_importance,
                "extra_skills": skill_analysis.extra_skills,
                "transferable_skills": skill_analysis.transferable_skills,
                "experience_matches": skill_analysis.experience_matches,
                "deep_dive_topics": skill_analysis.deep_dive_topics,
                "gap_assessment_topics": skill_analysis.gap_assessment_topics,
                "experience_stories": skill_analysis.experience_stories,
                "recommendation": skill_analysis.recommendation,
            }
        except Exception as e:
            print(f"Error computing skill match for JD: {e}")
            # Continue without caching - will compute at session time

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
        skill_match=_get_skill_match_summary(job),
    )


def _get_skill_match_summary(job: JobDescription) -> Optional[SkillMatchSummary]:
    """Extract skill match summary from cached data."""
    cache = job.skill_match_cache
    if not cache:
        return None

    matched_skills = cache.get("matched_skills", [])
    gap_skills = cache.get("gap_skills", [])
    extra_skills = cache.get("extra_skills", [])

    return SkillMatchSummary(
        matched_percentage=cache.get("matched_percentage", 0.0),
        matched_count=len(matched_skills),
        gap_count=len(gap_skills),
        has_resume=True,
        matched_skills=matched_skills[:10],  # Limit for response size
        missing_skills=gap_skills[:10],
        additional_skills=extra_skills[:10],
        recommendation=cache.get("recommendation", ""),
    )


@router.get("/profiles/{profile_id}/jobs", response_model=list[JobDescriptionResponse])
async def list_job_descriptions(
    profile_id: str,
    db: AsyncSession = Depends(get_db),
):
    """List all job descriptions for a profile."""
    # Get profile (also needed for skill match computation)
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = profile_result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    result = await db.execute(
        select(JobDescription)
        .where(JobDescription.profile_id == profile_id)
        .order_by(JobDescription.created_at.desc())
    )
    jobs = list(result.scalars().all())

    # Check if we need to compute skill matches for any jobs
    needs_update = False
    has_resume = profile.resume_data_cache or profile.resume_text

    for job in jobs:
        # Re-compute if: resume exists AND (no cache OR cache shows 0 matched with existing skills)
        if has_resume and not job.skill_match_cache:
            needs_update = True
            await _compute_and_cache_skill_match(job, profile, db)

    if needs_update:
        await db.commit()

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
            skill_match=_get_skill_match_summary(j),
        )
        for j in jobs
    ]


async def _compute_and_cache_skill_match(
    job: JobDescription, profile: UserProfile, db: AsyncSession
) -> None:
    """Compute and cache skill match for a job description."""
    try:
        # Get resume data
        if profile.resume_data_cache:
            from ...services.resume_parser import ResumeData
            resume_data = ResumeData.from_dict(profile.resume_data_cache)
        elif profile.resume_text:
            from ...services.resume_parser import ResumeParser
            resume_parser = ResumeParser()
            resume_data = await resume_parser.parse(profile.resume_text)
        else:
            return

        # Re-analyze JD to get fresh analysis
        analyzer = JDAnalyzer()
        analysis = await analyzer.analyze(job.raw_text)

        # Compute skill match
        skill_analysis = await analyzer.analyze_skill_match(analysis, resume_data)

        # Create resume hash
        import hashlib
        resume_hash = hashlib.md5(
            (profile.resume_text or "").encode()
        ).hexdigest()[:16]

        # Cache the result
        job.skill_match_cache = {
            "resume_hash": resume_hash,
            "matched_skills": skill_analysis.matched_skills,
            "matched_percentage": round(skill_analysis.matched_percentage, 1),
            "gap_skills": skill_analysis.gap_skills,
            "gap_by_importance": skill_analysis.gap_by_importance,
            "extra_skills": skill_analysis.extra_skills,
            "transferable_skills": skill_analysis.transferable_skills,
            "experience_matches": skill_analysis.experience_matches,
            "deep_dive_topics": skill_analysis.deep_dive_topics,
            "gap_assessment_topics": skill_analysis.gap_assessment_topics,
            "experience_stories": skill_analysis.experience_stories,
            "recommendation": skill_analysis.recommendation,
        }

        # Also update key_skills if empty (old JDs with limited extraction)
        if not job.key_skills:
            job.key_skills = analysis.key_technologies[:15]

        print(f"[Jobs] Computed skill match for JD {job.id}: {skill_analysis.matched_percentage}% match")
    except Exception as e:
        print(f"[Jobs] Error computing skill match for JD {job.id}: {e}")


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
        skill_match=_get_skill_match_summary(job),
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


class EnhancedResumeResponse(BaseModel):
    """Enhanced resume analysis response with categories and proficiency."""

    message: str
    extracted_skills: list[str]
    enhanced_skills: list[dict]  # Skills with category and proficiency
    key_achievements: list[dict]  # Achievements with action verbs and metrics
    name: Optional[str] = None
    email: Optional[str] = None
    detected_industry: Optional[str] = None
    experience_level: Optional[str] = None


@router.post("/profiles/{profile_id}/resume/upload", response_model=EnhancedResumeResponse)
async def upload_resume(
    profile_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Upload and parse a resume file with enhanced skill extraction."""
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

    # Parse resume with enhanced extraction
    parser = ResumeParser()
    resume_data = await parser.parse(text)

    # Update profile with resume data
    profile.resume_text = text
    if resume_data.technical_skills:
        profile.resume_skills = resume_data.technical_skills

    # Cache the full parsed resume data for efficient reuse
    profile.resume_data_cache = resume_data.to_dict()

    await db.commit()
    await db.refresh(profile)

    return EnhancedResumeResponse(
        message="Resume uploaded and parsed successfully",
        extracted_skills=resume_data.technical_skills,
        enhanced_skills=[s.to_dict() for s in resume_data.enhanced_skills],
        key_achievements=[a.to_dict() for a in resume_data.key_achievements],
        name=resume_data.name,
        email=resume_data.email,
        detected_industry=resume_data.detected_industry,
        experience_level=resume_data.experience_level,
    )


@router.post("/profiles/{profile_id}/resume/parse", response_model=EnhancedResumeResponse)
async def parse_resume_text(
    profile_id: str,
    request: ResumeTextRequest,
    db: AsyncSession = Depends(get_db),
):
    """Parse resume from plain text with enhanced skill extraction."""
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

    # Parse resume with enhanced extraction
    parser = ResumeParser()
    resume_data = await parser.parse(request.text)

    # Update profile with resume data
    profile.resume_text = request.text
    if resume_data.technical_skills:
        profile.resume_skills = resume_data.technical_skills

    # Cache the full parsed resume data for efficient reuse
    profile.resume_data_cache = resume_data.to_dict()

    await db.commit()
    await db.refresh(profile)

    return EnhancedResumeResponse(
        message="Resume parsed successfully",
        extracted_skills=resume_data.technical_skills,
        enhanced_skills=[s.to_dict() for s in resume_data.enhanced_skills],
        key_achievements=[a.to_dict() for a in resume_data.key_achievements],
        name=resume_data.name,
        email=resume_data.email,
        detected_industry=resume_data.detected_industry,
        experience_level=resume_data.experience_level,
    )
