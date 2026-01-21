"""Session API routes."""

import asyncio
import json
import logging
import re
from collections.abc import AsyncGenerator
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...ai.llm import LLMService
from ...ai.text_to_speech import TextToSpeech
from ...models import (
    InterviewerPersona,
    InterviewSession,
    SessionPhase,
    SessionStatus,
    UserProfile,
    generate_uuid,
)
from ...models.job_description import JobDescription
from ...models.snapshot import VideoSnapshot
from ...services.jd_analyzer import JDAnalyzer
from ...services.question_generator import QuestionGenerator
from ...services.report_generator import ReportGenerator
from ...services.resume_parser import ResumeParser
from ...services.transcript_service import TranscriptService
from ...storage.database import get_db
from ...storage.database import get_session as get_db_session
from ...storage.filesystem import storage
from ..utils import to_utc_isoformat

router = APIRouter()


def strip_quotes(text: str) -> str:
    """Strip surrounding quotes (single, double, or curly) from LLM output."""
    if not text:
        return text
    result = text.strip()
    # Define quote pairs to strip (opening, closing)
    quote_pairs = [
        ('"', '"'),  # Straight double quotes
        ("'", "'"),  # Straight single quotes
        ('"', '"'),  # Curly double quotes
        (""", """),  # Curly single quotes
        ("「", "」"),  # CJK quotes
        ("«", "»"),  # Guillemets
    ]
    # Keep stripping quotes until none remain at edges
    changed = True
    while changed and result:
        changed = False
        for open_q, close_q in quote_pairs:
            if result.startswith(open_q) and result.endswith(close_q):
                result = result[len(open_q) : -len(close_q)].strip()
                changed = True
                break
    return result


def clean_company_placeholders(text: str, company_name: str | None) -> str:
    """Replace [Company Name] and similar placeholders with actual company name."""
    if not text:
        return text

    # Use a generic fallback if no company name provided
    final_company = company_name or "our company"
    if final_company.lower() == "acme":
        final_company = "this company"

    # Common placeholder patterns LLMs might generate
    placeholders = [
        r"\[Company Name\]",
        r"\[Company\]",
        r"\[Organization\]",
        r"\{Company Name\}",
        r"\{Company\}",
        r"\(Company Name\)",
        r"\(Company\)",
        r"<Company Name>",
        r"<Company>",
    ]

    cleaned = text
    for pattern in placeholders:
        cleaned = re.sub(pattern, final_company, cleaned, flags=re.IGNORECASE)

    return cleaned


# In-memory cache for prepared session content
# In production, this should be stored in Redis or database
_prepared_sessions: dict[str, dict] = {}


class QuestionTypeWeights(BaseModel):
    """Custom question type weights."""

    behavioral: int = Field(default=25, ge=0, le=100)
    technical: int = Field(default=25, ge=0, le=100)
    situational: int = Field(default=20, ge=0, le=100)
    experience: int = Field(default=20, ge=0, le=100)
    cultural_fit: int = Field(default=10, ge=0, le=100)
    problem_solving: int = Field(default=0, ge=0, le=100)


class CreateSessionRequest(BaseModel):
    """Request to create a new session."""

    persona_id: str
    duration_minutes: int = Field(..., ge=5, le=60)
    job_description_id: Optional[str] = None
    video_enabled: bool = True
    # Interview mode: quick_start, targeted, or random
    interview_mode: Optional[str] = Field(
        default="quick_start",
        pattern="^(quick_start|targeted|random)$",
        description="Interview session mode",
    )
    # Question generation config
    gap_question_tone: Optional[str] = Field(
        default="growth",
        pattern="^(growth|situational|skip)$",
        description="How to handle skill gaps in questions",
    )
    question_distribution: Optional[str] = Field(
        default="balanced",
        pattern="^(balanced|match_heavy|resume_heavy)$",
        description="Question type distribution preference",
    )
    # Target role for generating appropriate questions (when no JD is provided)
    target_role: Optional[str] = Field(
        default=None,
        description="Target job role ID (e.g., 'software_engineer', 'product_manager')",
    )
    # Company name for interviewer introduction (overrides persona.company and JD company)
    company_name: Optional[str] = Field(
        default=None,
        description="Company name for interviewer to use (e.g., 'Acme Corp')",
    )
    grading_scale: Optional[str] = Field(
        default="normal",
        pattern="^(relaxed|normal|critical)$",
        description="Strictness of interview grading",
    )
    # Custom question type weights (overrides persona-based defaults)
    question_type_weights: Optional[QuestionTypeWeights] = Field(
        default=None,
        description="Custom weights for question type distribution",
    )


class SessionControlRequest(BaseModel):
    """Request to control a session."""

    action: str = Field(
        ..., pattern="^(pause|resume|next_question|stop|skip_greeting)$"
    )


class SessionResponse(BaseModel):
    """Session response."""

    id: str
    profile_id: str
    persona_id: str
    job_description_id: Optional[str] = None
    session_folder: str
    duration_minutes: int
    actual_duration_seconds: Optional[int] = None
    phase: str
    status: str
    audio_path: Optional[str] = None
    started_at: str
    ended_at: Optional[str] = None
    created_at: str
    # Interview mode
    interview_mode: Optional[str] = None
    # Question generation config
    gap_question_tone: Optional[str] = None
    question_distribution: Optional[str] = None
    target_role: Optional[str] = None
    grading_scale: Optional[str] = "normal"
    # Score from performance report (if available)
    score: Optional[int] = None
    # Report status: 'none' | 'generating' | 'ready'
    report_status: Optional[str] = None

    class Config:
        from_attributes = True


class PaginatedSessionsResponse(BaseModel):
    """Paginated sessions response."""

    items: list[SessionResponse]
    total: int
    page: int
    page_size: int
    has_more: bool


@router.post(
    "/profiles/{profile_id}/sessions",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_session(
    profile_id: str,
    request: CreateSessionRequest,
    db: AsyncSession = Depends(get_db),
):
    """Start a new interview session."""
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

    # Verify persona exists and belongs to profile
    persona_result = await db.execute(
        select(InterviewerPersona).where(
            InterviewerPersona.id == request.persona_id,
            InterviewerPersona.profile_id == profile_id,
        )
    )
    persona = persona_result.scalar_one_or_none()
    if not persona:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Persona not found: {request.persona_id}",
        )

    # Generate session ID first so we can use it for folder name
    session_id = generate_uuid()

    # Create session directory using session_id
    storage.create_session_directory(profile.name, session_id)

    # Create session with CREATED status - transitions to ACTIVE when WebSocket connects
    now = datetime.utcnow()

    # Serialize question type weights if provided
    question_type_weights_json = None
    if request.question_type_weights:
        question_type_weights_json = json.dumps(
            request.question_type_weights.model_dump()
        )

    session = InterviewSession(
        id=session_id,
        profile_id=profile_id,
        persona_id=request.persona_id,
        job_description_id=request.job_description_id,
        session_folder=session_id,  # Use session_id as folder name
        duration_minutes=request.duration_minutes,
        phase=SessionPhase.GREETING.value,
        status=SessionStatus.CREATED.value,
        started_at=now,
        # Interview mode
        interview_mode=request.interview_mode,
        # Question generation config
        gap_question_tone=request.gap_question_tone,
        question_distribution=request.question_distribution,
        target_role=request.target_role,
        grading_scale=request.grading_scale,
        question_type_weights=question_type_weights_json,
    )

    db.add(session)
    await db.commit()
    await db.refresh(session)

    return SessionResponse(
        id=session.id,
        profile_id=session.profile_id,
        persona_id=session.persona_id,
        job_description_id=session.job_description_id,
        session_folder=session.session_folder,
        duration_minutes=session.duration_minutes,
        actual_duration_seconds=session.actual_duration_seconds,
        phase=session.phase,
        status=session.status,
        audio_path=session.audio_path,
        started_at=to_utc_isoformat(session.started_at),
        ended_at=to_utc_isoformat(session.ended_at) if session.ended_at else None,
        created_at=to_utc_isoformat(session.created_at),
        interview_mode=session.interview_mode,
        gap_question_tone=session.gap_question_tone,
        question_distribution=session.question_distribution,
        target_role=session.target_role,
        grading_scale=session.grading_scale,
    )


@router.get("/profiles/{profile_id}/sessions", response_model=PaginatedSessionsResponse)
async def list_sessions(
    profile_id: str,
    page: int = 1,
    page_size: int = 20,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """List sessions for a profile with pagination."""
    from sqlalchemy.orm import selectinload

    # Verify profile exists
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    if not profile_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    # Build query with eager loading of report for score
    query = (
        select(InterviewSession)
        .where(InterviewSession.profile_id == profile_id)
        .options(selectinload(InterviewSession.report))
    )
    count_query = select(InterviewSession).where(
        InterviewSession.profile_id == profile_id
    )

    if status:
        query = query.where(InterviewSession.status == status)
        count_query = count_query.where(InterviewSession.status == status)

    # Get total count
    count_result = await db.execute(count_query)
    total = len(count_result.scalars().all())

    # Get paginated results
    offset = (page - 1) * page_size
    query = (
        query.order_by(InterviewSession.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(query)
    sessions = result.scalars().all()

    # Import here to avoid circular imports
    from .reports import _is_generation_in_progress

    def get_report_status(session) -> str:
        """Determine report status for a session."""
        if session.report:
            return "ready"
        if _is_generation_in_progress(session.id):
            return "generating"
        return "none"

    return PaginatedSessionsResponse(
        items=[
            SessionResponse(
                id=s.id,
                profile_id=s.profile_id,
                persona_id=s.persona_id,
                job_description_id=s.job_description_id,
                session_folder=s.session_folder,
                duration_minutes=s.duration_minutes,
                actual_duration_seconds=s.actual_duration_seconds,
                phase=s.phase,
                status=s.status,
                audio_path=s.audio_path,
                started_at=to_utc_isoformat(s.started_at),
                ended_at=to_utc_isoformat(s.ended_at) if s.ended_at else None,
                created_at=to_utc_isoformat(s.created_at),
                interview_mode=s.interview_mode,
                gap_question_tone=s.gap_question_tone,
                question_distribution=s.question_distribution,
                target_role=s.target_role,
                score=s.report.overall_score if s.report else None,
                report_status=get_report_status(s),
            )
            for s in sessions
        ],
        total=total,
        page=page,
        page_size=page_size,
        has_more=(offset + len(sessions)) < total,
    )


@router.get(
    "/profiles/{profile_id}/sessions/{session_id}", response_model=SessionResponse
)
async def get_session(
    profile_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific session."""
    result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    return SessionResponse(
        id=session.id,
        profile_id=session.profile_id,
        persona_id=session.persona_id,
        job_description_id=session.job_description_id,
        session_folder=session.session_folder,
        duration_minutes=session.duration_minutes,
        actual_duration_seconds=session.actual_duration_seconds,
        phase=session.phase,
        status=session.status,
        audio_path=session.audio_path,
        started_at=to_utc_isoformat(session.started_at),
        ended_at=to_utc_isoformat(session.ended_at) if session.ended_at else None,
        created_at=to_utc_isoformat(session.created_at),
        interview_mode=session.interview_mode,
        gap_question_tone=session.gap_question_tone,
        question_distribution=session.question_distribution,
        target_role=session.target_role,
    )


@router.post("/profiles/{profile_id}/sessions/{session_id}/control")
async def control_session(
    profile_id: str,
    session_id: str,
    request: SessionControlRequest,
    db: AsyncSession = Depends(get_db),
):
    """Control session state (pause, resume, stop, etc.)."""
    result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    action = request.action

    if action == "pause":
        if session.status != SessionStatus.ACTIVE.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only pause active sessions",
            )
        session.status = SessionStatus.PAUSED.value

    elif action == "resume":
        if session.status != SessionStatus.PAUSED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only resume paused sessions",
            )
        session.status = SessionStatus.ACTIVE.value

    elif action == "stop":
        # Handle case where session was already stopped (e.g., by WebSocket)
        if session.status == SessionStatus.COMPLETED.value:
            # Session already completed - just ensure report is generated
            async def generate_report_if_missing():
                try:
                    # Use a new session for the background task
                    async with get_db_session() as bg_db:
                        from ...models.report import PerformanceReport

                        # Check if report already exists
                        existing = await bg_db.execute(
                            select(PerformanceReport).where(
                                PerformanceReport.session_id == session_id
                            )
                        )
                        if existing.scalar_one_or_none():
                            logger.debug(
                                f"Report already exists for session {session_id}"
                            )
                            return

                        # Re-fetch session in new db context
                        session_result = await bg_db.execute(
                            select(InterviewSession).where(
                                InterviewSession.id == session_id
                            )
                        )
                        bg_session = session_result.scalar_one_or_none()
                        if bg_session:
                            generator = ReportGenerator(bg_db)
                            await generator.generate(bg_session)
                            logger.info(f"Report generated for session {session_id}")
                except Exception as e:
                    logger.error(
                        f"Error generating report for session {session_id}: {e}"
                    )
                    import traceback

                    traceback.print_exc()

            asyncio.create_task(generate_report_if_missing())
            return {"status": session.status, "phase": session.phase}

        if session.status not in [
            SessionStatus.ACTIVE.value,
            SessionStatus.PAUSED.value,
        ]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only stop active or paused sessions",
            )
        session.status = SessionStatus.COMPLETED.value
        session.phase = SessionPhase.COMPLETED.value
        session.ended_at = datetime.utcnow()

        # Commit the session status first
        await db.commit()
        await db.refresh(session)

        # Generate report in background (don't block the response)
        # Use session_id to re-fetch in new db context
        the_session_id = session.id

        async def generate_report():
            try:
                async with get_db_session() as bg_db:
                    # Re-fetch session in new db context
                    session_result = await bg_db.execute(
                        select(InterviewSession).where(
                            InterviewSession.id == the_session_id
                        )
                    )
                    bg_session = session_result.scalar_one_or_none()
                    if bg_session:
                        generator = ReportGenerator(bg_db)
                        await generator.generate(bg_session)
                        logger.info(f"Report generated for session {the_session_id}")
            except Exception as e:
                logger.error(
                    f"Error generating report for session {the_session_id}: {e}"
                )
                import traceback

                traceback.print_exc()

        asyncio.create_task(generate_report())

        return {"status": session.status, "phase": session.phase}

    elif action == "skip_greeting":
        if session.phase != SessionPhase.GREETING.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only skip greeting during greeting phase",
            )
        session.phase = SessionPhase.QA.value

    elif action == "next_question":
        # This is handled by the WebSocket handler
        pass

    await db.commit()
    await db.refresh(session)

    return {"status": session.status, "phase": session.phase}


@router.delete(
    "/profiles/{profile_id}/sessions",
    status_code=status.HTTP_200_OK,
)
async def delete_all_sessions(
    profile_id: str,
    confirm: bool = False,
    db: AsyncSession = Depends(get_db),
):
    """Delete all sessions and their files for a profile.

    Requires confirm=true query parameter to execute.
    """
    if not confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must confirm deletion with confirm=true query parameter",
        )

    # Get profile for name
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = profile_result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    # Get all sessions for this profile
    sessions_result = await db.execute(
        select(InterviewSession).where(InterviewSession.profile_id == profile_id)
    )
    sessions = sessions_result.scalars().all()

    deleted_count = 0
    for session in sessions:
        # Delete filesystem data
        try:
            storage.delete_session(profile.name, session.session_folder)
        except Exception as e:
            logger.error(f"Error deleting files for session {session.id}: {e}")

        # Delete database record (cascades to reports, transcripts via FK)
        await db.delete(session)
        deleted_count += 1

    await db.commit()

    return {"deleted": deleted_count, "profile_id": profile_id}


@router.delete(
    "/profiles/{profile_id}/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_session(
    profile_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete a session and its files."""
    # Get profile for name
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
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    # Delete filesystem data
    storage.delete_session(profile.name, session.session_folder)

    # Delete database record
    await db.delete(session)
    await db.commit()


class PreparationStatus(BaseModel):
    """Preparation status response."""

    session_id: str
    status: str  # "pending", "preparing", "ready", "error"
    progress: int  # 0-100
    current_step: str
    total_questions: int
    questions_prepared: int
    greeting_ready: bool
    closing_ready: bool
    error: Optional[str] = None


@router.post("/profiles/{profile_id}/sessions/{session_id}/prepare")
async def prepare_session(
    profile_id: str,
    session_id: str,
    time_of_day: Optional[str] = None,  # morning, afternoon, or evening
    company_name: Optional[str] = None,  # Company name for interviewer introduction
    candidate_title: Optional[
        str
    ] = None,  # Candidate's title/role for personalized greeting
    candidate_name: Optional[str] = None,  # Candidate's name for personalized greeting
    db: AsyncSession = Depends(get_db),
):
    """
    Start preparing interview content (greeting, questions, closing with TTS).
    Returns a streaming response with progress updates.
    """
    # Verify session exists
    result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    # Get persona
    persona_result = await db.execute(
        select(InterviewerPersona).where(InterviewerPersona.id == session.persona_id)
    )
    persona = persona_result.scalar_one_or_none()
    if not persona:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Persona not found: {session.persona_id}",
        )

    # Get profile for resume
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = profile_result.scalar_one_or_none()

    # Get job description if available
    job_description_text = None
    job_description = None
    if session.job_description_id:
        jd_result = await db.execute(
            select(JobDescription).where(
                JobDescription.id == session.job_description_id
            )
        )
        job_description = jd_result.scalar_one_or_none()
        if job_description:
            job_description_text = job_description.raw_text

    # Calculate expected questions based on duration (~3 min per question)
    # Ensure at least 5 questions are generated (requested for Quick Mode)
    total_questions = max(5, session.duration_minutes // 3)

    # Validate time_of_day
    valid_times = {"morning", "afternoon", "evening"}
    greeting_time = time_of_day if time_of_day in valid_times else "morning"

    async def generate_progress() -> AsyncGenerator[str, None]:
        """Generate SSE progress events during preparation."""
        llm = LLMService()
        tts = TextToSpeech()
        question_generator = QuestionGenerator(llm)
        jd_analyzer = JDAnalyzer(llm)
        resume_parser = ResumeParser(llm)

        prepared_content = {
            "greeting": None,
            "greeting_audio": None,
            "greeting_duration_ms": 0,
            # Interviewer self-introduction (name, role, what to expect)
            "interviewer_intro": None,
            "interviewer_intro_audio": None,
            "interviewer_intro_duration_ms": 0,
            "intro_question": None,  # "Tell me about yourself" question
            "intro_audio": None,
            "intro_duration_ms": 0,
            "questions": [],
            "question_audio": [],
            # Transition to candidate questions phase
            "candidate_questions_transition": None,
            "candidate_questions_transition_audio": None,
            "candidate_questions_transition_duration_ms": 0,
            "closing": None,
            "closing_audio": None,
            "closing_duration_ms": 0,
        }

        voice_model = persona.voice_model if hasattr(persona, "voice_model") else None

        try:
            # Step 0: Determine effective company name
            # Priority:
            #   1. JobDescription company (if JD is used)
            #   2. Profile's default_company preference (user setting)
            #   3. API param company_name (if provided)
            #   4. Hardcoded fallback "Acme"

            effective_company = None
            jd_analysis = None

            # Step 1: If we have a JobDescription, use its company
            if job_description and job_description.company:
                effective_company = job_description.company
                logger.debug(f"Using company from JobDescription: {effective_company}")

            # Step 1b: If JD text exists but no company yet, analyze JD for company
            if not effective_company and job_description_text:
                yield f"data: {json.dumps({'step': 'jd_analysis', 'progress': 10, 'message': 'Analyzing job description...'})}\n\n"
                jd_analysis = await jd_analyzer.analyze(job_description_text)
                if (
                    jd_analysis
                    and jd_analysis.company
                    and jd_analysis.company != "Unknown"
                ):
                    effective_company = jd_analysis.company
                    logger.debug(f"Using company from JD analysis: {effective_company}")

            # Step 2: If no JD company, use profile's default_company preference
            if not effective_company and profile:
                profile_default_company = profile.preferences.get("default_company")
                if profile_default_company:
                    effective_company = profile_default_company
                    logger.debug(
                        f"Using company from profile preferences: {effective_company}"
                    )

            # Step 3: Use API param if provided and still no company
            if not effective_company and company_name:
                effective_company = company_name
                logger.debug(f"Using company from API param: {effective_company}")

            # Step 4: Final fallback to "Acme"
            if not effective_company:
                effective_company = "Acme"
                logger.debug(f"Using fallback company: {effective_company}")

            # Determine effective job title
            # Priority: JobDescription model field > session.target_role > JD analysis > persona role
            effective_job_title = session.target_role
            if job_description and job_description.title:
                effective_job_title = job_description.title

            if (
                not effective_job_title or effective_job_title == "Unknown"
            ) and jd_analysis:
                effective_job_title = jd_analysis.job_title

            if not effective_job_title:
                effective_job_title = (
                    persona.role if hasattr(persona, "role") else "the position"
                )

            # Step 1: Generate greeting (15% of progress)
            yield f"data: {json.dumps({'step': 'greeting_text', 'progress': 15, 'message': 'Creating personalized greeting...'})}\n\n"

            greeting = await llm.generate_greeting(
                persona_name=persona.name,
                persona_role=persona.role,
                candidate_context=profile.resume_text if profile else None,
                time_of_day=greeting_time,
                company_name=effective_company,
                candidate_title=candidate_title,
                candidate_name=candidate_name,
            )
            # Clean up any [Company Name] placeholders the LLM might have generated
            greeting = clean_company_placeholders(greeting, effective_company)
            prepared_content["greeting"] = greeting

            # Step 1.2: Generate interviewer self-introduction (25% of progress)
            yield f"data: {json.dumps({'step': 'interviewer_intro_text', 'progress': 25, 'message': 'Preparing interviewer introduction...'})}\n\n"

            # Build company phrase for prompt
            # Always include company name if provided
            company_phrase = f" at {effective_company}" if effective_company else ""
            company_example = effective_company if effective_company else "the company"

            interviewer_intro_prompt = f"""You are {persona.name}, a {persona.role}{company_phrase} conducting a job interview for the {effective_job_title} position.
After the candidate responds to your greeting, you should briefly introduce yourself.
Include: your name, your role/what you do{company_phrase}, and what to expect in the interview.
Keep it brief and natural (2-3 sentences). Be warm but professional.

TTS FORMATTING (for natural speech):
- Use periods (.) for pauses instead of hyphens (-) or em-dashes (–)
- NEVER wrap your response in quotation marks
- Do NOT use hyphens to connect clauses
- Use contractions naturally (you're, I'm, we'll, let's, that's) for conversational tone

IMPORTANT: Output ONLY your self-introduction. No options, no alternatives, no meta-commentary.
Just the exact words you would say to the candidate.

Example: Great to meet you! I'm {persona.name}, and I work as a {persona.role} at {company_example}. Today we'll go through some questions about your experience and skills. You'll also have a chance to ask me any questions at the end.

Your self-introduction:"""

            interviewer_intro_response = await llm.generate(interviewer_intro_prompt)
            interviewer_intro = strip_quotes(interviewer_intro_response.text)
            # If LLM still returned options, extract first meaningful content
            if "Option" in interviewer_intro or "**" in interviewer_intro:
                interviewer_intro = f"Great to meet you! I'm {persona.name}, and I work as a {persona.role}{company_phrase}. Today we'll go through some questions about your experience and skills, and you'll also have a chance to ask me any questions at the end."
            # Clean up any [Company Name] placeholders the LLM might have generated
            interviewer_intro = clean_company_placeholders(interviewer_intro, effective_company)
            prepared_content["interviewer_intro"] = interviewer_intro

            # Step 1.5: Generate intro question "Tell me about yourself" (25% of progress)
            yield f"data: {json.dumps({'step': 'intro_text', 'progress': 25, 'message': 'Preparing intro question...'})}\n\n"

            # Generate a contextual "tell me about yourself" intro
            intro_prompt = f"""You are {persona.name}, a {persona.role} conducting a job interview.
Generate ONE warm, natural way to ask the candidate to introduce themselves.
This comes right after you've greeted them. Keep it brief (1-2 sentences).

TTS FORMATTING (for natural speech):
- Use periods (.) for pauses instead of hyphens (-) or em-dashes (–)
- NEVER wrap your response in quotation marks
- Do NOT use hyphens to connect clauses
- Use contractions naturally (you're, I'm, we'll, let's, that's) for conversational tone

IMPORTANT: Output ONLY the question itself. No options, no explanations, no alternatives.
Just one single question that you would actually say to the candidate.

Example output: So, tell me a little about yourself and what brings you here today.

Your question:"""

            intro_response = await llm.generate(intro_prompt)
            intro_question = strip_quotes(intro_response.text)
            # If LLM still returned options, extract just the first question
            if "Option" in intro_question or "**" in intro_question:
                # Try to extract first quoted question
                match = re.search(r'"([^"]+\?)"', intro_question)
                if match:
                    intro_question = match.group(1)
                else:
                    # Fallback to default
                    intro_question = "So, tell me a little about yourself and what brings you here today."
            # Clean up any [Company Name] placeholders
            intro_question = clean_company_placeholders(intro_question, effective_company)
            prepared_content["intro_question"] = intro_question

            # Step 2: Analyze JD and generate questions (35-80% of progress)
            questions = []
            jd_analysis = None
            resume_data = None
            skill_analysis = None

            if job_description_text:
                # jd_analysis already done above for the intro
                if not jd_analysis:
                    jd_analysis = await jd_analyzer.analyze(job_description_text)

                if profile and (profile.resume_data_cache or profile.resume_text):
                    yield f"data: {json.dumps({'step': 'resume_parsing', 'progress': 40, 'message': 'Analyzing your resume...'})}\n\n"

                    # Use cached resume data if available, otherwise parse fresh
                    if profile.resume_data_cache:
                        from ...services.resume_parser import ResumeData

                        resume_data = ResumeData.from_dict(profile.resume_data_cache)
                    else:
                        resume_data = await resume_parser.parse(profile.resume_text)

                    # Check if we have cached skill match analysis
                    import hashlib

                    resume_hash = hashlib.md5(
                        (profile.resume_text or "").encode()
                    ).hexdigest()[:16]

                    # Try to use cached skill match from JD
                    cached_match = None
                    if job_description and job_description.skill_match_cache:
                        cached = job_description.skill_match_cache
                        if cached.get("resume_hash") == resume_hash:
                            cached_match = cached
                            yield f"data: {json.dumps({'step': 'skill_analysis', 'progress': 45, 'message': 'Using cached skill match analysis...'})}\n\n"

                    if cached_match:
                        # Use cached SkillMatchAnalysis
                        from ...services.jd_analyzer import SkillMatchAnalysis

                        skill_analysis = SkillMatchAnalysis(
                            matched_skills=cached_match.get("matched_skills", []),
                            matched_percentage=cached_match.get(
                                "matched_percentage", 0
                            ),
                            gap_skills=cached_match.get("gap_skills", []),
                            gap_by_importance=cached_match.get("gap_by_importance", {}),
                            extra_skills=cached_match.get("extra_skills", []),
                            transferable_skills=cached_match.get(
                                "transferable_skills", []
                            ),
                            experience_matches=cached_match.get(
                                "experience_matches", []
                            ),
                            experience_gaps=cached_match.get("experience_gaps", []),
                            deep_dive_topics=cached_match.get("deep_dive_topics", []),
                            gap_assessment_topics=cached_match.get(
                                "gap_assessment_topics", []
                            ),
                            experience_stories=cached_match.get(
                                "experience_stories", []
                            ),
                            recommendation=cached_match.get("recommendation", ""),
                        )
                    else:
                        # Compute fresh skill match analysis
                        yield f"data: {json.dumps({'step': 'skill_analysis', 'progress': 45, 'message': 'Matching skills to job requirements...'})}\n\n"
                        skill_analysis = await jd_analyzer.analyze_skill_match(
                            jd_analysis, resume_data
                        )

                        # Update cache on JD if available
                        if job_description:
                            job_description.skill_match_cache = {
                                "resume_hash": resume_hash,
                                "matched_skills": skill_analysis.matched_skills,
                                "matched_percentage": round(
                                    skill_analysis.matched_percentage, 1
                                ),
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
                            await db.commit()

                    # Emit skill match summary
                    match_msg = (
                        f"Found {len(skill_analysis.matched_skills)} matching skills"
                    )
                    if skill_analysis.gap_skills:
                        match_msg += (
                            f", {len(skill_analysis.gap_skills)} areas to explore"
                        )
                    yield f"data: {json.dumps({'step': 'skill_match_complete', 'progress': 48, 'message': match_msg, 'matched_skills': skill_analysis.matched_skills[:5], 'gap_skills': skill_analysis.gap_skills[:3], 'match_percentage': skill_analysis.matched_percentage})}\n\n"

            # Get session question generation config
            gap_tone = session.gap_question_tone or "growth"
            distribution = session.question_distribution or "balanced"

            # Generate all questions with skill analysis (when available)
            # Generate questions (using QuestionGenerator for both tailored and generic scenarios)
            yield f"data: {json.dumps({'step': 'question_text', 'progress': 50, 'message': f'Generating {total_questions} interview questions...'})}\n\n"

            questions = await question_generator.generate_questions(
                jd_analysis=jd_analysis,
                resume_data=resume_data,
                skill_analysis=skill_analysis,
                persona_role=persona.role,
                company_name=effective_company,
                num_questions=total_questions,
                gap_question_tone=gap_tone,
                question_distribution=distribution,
            )

            yield f"data: {json.dumps({'step': 'questions_generated', 'progress': 75, 'message': f'Generated {len(questions)} questions', 'questions_generated': len(questions), 'total_questions': total_questions})}\n\n"

            yield f"data: {json.dumps({'step': 'questions_ordering', 'progress': 78, 'message': 'Ordering questions by difficulty and topic...', 'questions_generated': len(questions), 'total_questions': total_questions})}\n\n"

            # Order questions by type (easier first, harder later)
            if questions:
                questions = question_generator.create_question_set(
                    questions,
                    duration_minutes=session.duration_minutes,
                )

            # Update total_questions to reflect actual count after ordering/filtering
            actual_question_count = len(questions)

            # Store questions with deduplication
            seen_question_texts: set[str] = set()
            for q in questions:
                question_text = q.question if hasattr(q, "question") else str(q)
                # Normalize for comparison
                normalized = question_text.lower().strip()
                if normalized not in seen_question_texts:
                    prepared_content["questions"].append(question_text)
                    seen_question_texts.add(normalized)
                else:
                    logger.debug(
                        f"Skipping duplicate question: {question_text[:50]}..."
                    )

            # Update count to reflect deduplicated questions
            actual_question_count = len(prepared_content["questions"])

            # Emit an event with the final question count after ordering
            yield f"data: {json.dumps({'step': 'questions_finalized', 'progress': 80, 'message': f'Prepared {actual_question_count} interview questions', 'questions_generated': actual_question_count, 'total_questions': actual_question_count})}\n\n"

            # Loop for audio generation REMOVED as per optimization request (T2024-SPEED)
            # We will generate TTS on-the-fly during the interview

            # Step 3.5: Generate candidate questions transition (85% of progress)
            yield f"data: {json.dumps({'step': 'candidate_questions_transition_text', 'progress': 85, 'message': 'Preparing candidate questions transition...'})}\n\n"

            # Always include company name if provided
            company_phrase = f" at {effective_company}" if effective_company else ""
            transition_prompt = f"""You are {persona.name}, a {persona.role}{company_phrase} conducting a job interview.
All the interview questions are done. Now you need to transition to letting the candidate ask questions.
Generate a natural, warm remark to signal this transition (2-3 sentences).

TTS FORMATTING (for natural speech):
- Use periods (.) for pauses instead of hyphens (-) or em-dashes (–)
- NEVER wrap your response in quotation marks
- Do NOT use hyphens to connect clauses
- Use contractions naturally (you're, I'm, we'll, let's, that's) for conversational tone

Example: That's all the questions I have for you today. Now, I'd love to give you a chance to ask me anything. Do you have any questions about the role, the team, or anything else?
Be conversational and encouraging."""

            transition_response = await llm.generate(transition_prompt)
            transition_text = strip_quotes(transition_response.text)
            # Clean up any [Company Name] placeholders
            transition_text = clean_company_placeholders(transition_text, effective_company)
            prepared_content["candidate_questions_transition"] = transition_text

            # Step 4: Generate closing (90% of progress)
            yield f"data: {json.dumps({'step': 'closing_text', 'progress': 90, 'message': 'Creating closing remarks...'})}\n\n"

            closing = await llm.generate_closing(
                persona_name=persona.name,
                persona_role=persona.role,
                questions_asked=len(questions),
                company_name=effective_company,
            )
            # Clean up any [Company Name] placeholders
            closing = clean_company_placeholders(closing, effective_company)
            prepared_content["closing"] = closing

            # Store prepared content
            _prepared_sessions[session_id] = prepared_content

            yield f"data: {json.dumps({'step': 'complete', 'progress': 100, 'message': 'Interview ready! Click Begin Interview to start.', 'questions_prepared': actual_question_count, 'total_questions': actual_question_count})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'step': 'error', 'progress': 0, 'message': str(e), 'error': True})}\n\n"

    return StreamingResponse(
        generate_progress(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@router.get("/profiles/{profile_id}/sessions/{session_id}/preparation-status")
async def get_preparation_status(
    profile_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
) -> PreparationStatus:
    """Get the current preparation status for a session."""
    # Verify session exists
    result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    # Check if preparation is complete
    prepared = _prepared_sessions.get(session_id)
    if prepared:
        return PreparationStatus(
            session_id=session_id,
            status="ready",
            progress=100,
            current_step="complete",
            total_questions=len(prepared.get("questions", [])),
            questions_prepared=len(prepared.get("questions", [])),
            greeting_ready=prepared.get("greeting") is not None,
            closing_ready=prepared.get("closing") is not None,
        )

    return PreparationStatus(
        session_id=session_id,
        status="pending",
        progress=0,
        current_step="not_started",
        total_questions=max(5, session.duration_minutes // 3),
        questions_prepared=0,
        greeting_ready=False,
        closing_ready=False,
    )


@router.get("/profiles/{profile_id}/sessions/{session_id}/prepared-content")
async def get_prepared_content(
    profile_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get the prepared content for a session."""
    # Verify session exists
    result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    prepared = _prepared_sessions.get(session_id)
    if not prepared:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session content not prepared yet",
        )

    return prepared


@router.post("/profiles/{profile_id}/sessions/{session_id}/prepare-mock")
async def prepare_mock_session(
    profile_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Quick mock preparation for testing - uses pre-defined content.
    Creates greeting + 1 question + closing with TTS audio.
    Designed for fast testing of the interview flow.
    """

    # Verify session exists
    result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    # Get persona for voice model
    persona_result = await db.execute(
        select(InterviewerPersona).where(InterviewerPersona.id == session.persona_id)
    )
    persona = persona_result.scalar_one_or_none()
    if not persona:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Persona not found: {session.persona_id}",
        )

    voice_model = persona.voice_model if hasattr(persona, "voice_model") else None

    # Pre-defined mock content
    mock_greeting = f"Hello! I'm {persona.name}, and I'll be conducting your interview today. Thanks for joining me - let's get started!"
    mock_interviewer_intro = f"Great to meet you! So, a little about me - I'm {persona.name}, and I work as a {persona.role} here. Today we'll go through some questions about your experience and skills, and you'll also have a chance to ask me any questions at the end."
    mock_intro = "So, before we dive in, could you tell me a bit about yourself and your background?"
    mock_question = "Can you describe a challenging situation you faced in a previous role and how you handled it? I'm interested in hearing about your problem-solving approach."
    mock_transition = "That's all the questions I have for you today. Now, I'd love to give you a chance to ask me anything. Do you have any questions about the role, the team, or anything else?"
    mock_closing = "That's all the time we have for today. Thank you so much for your time - it was great speaking with you. We'll be in touch soon with next steps. Take care!"

    tts = TextToSpeech()

    # Generate audio for all content
    prepared_content = {
        "greeting": mock_greeting,
        # Audio fields removed as we generate on-the-fly
        "interviewer_intro": mock_interviewer_intro,
        "intro_question": mock_intro,
        "questions": [mock_question],
        "candidate_questions_transition": mock_transition,
        "closing": mock_closing,
    }

    # Store prepared content
    _prepared_sessions[session_id] = prepared_content

    return {
        "status": "ready",
        "message": "Mock interview prepared with greeting, 1 question, and closing",
        "total_questions": 1,
    }


@router.get("/profiles/{profile_id}/sessions/{session_id}/transcript")
async def get_session_transcript(
    profile_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get the transcript entries for a completed session."""
    # Verify session exists
    result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    transcript_service = TranscriptService(db)
    entries = await transcript_service.get_entries(session_id, final_only=True)

    return {
        "session_id": session_id,
        "entries": [
            {
                "id": entry.id,
                "timestamp": entry.timestamp,
                "speaker": entry.speaker,
                "text": entry.text,
                "confidence": entry.confidence,
            }
            for entry in entries
        ],
    }


# ============================================================================
# Skill Match Preview Endpoint
# ============================================================================


@router.post("/profiles/{profile_id}/sessions/{session_id}/skill-match")
async def get_skill_match_preview(
    profile_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Get skill match analysis between the job description and candidate resume.

    Returns matched skills, skill gaps, and match percentage.
    Use this to show the candidate how their profile matches the job before the interview.
    """
    # Verify session exists
    result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    # Get job description
    if not session.job_description_id:
        return {
            "available": False,
            "message": "No job description attached to this session",
        }

    jd_result = await db.execute(
        select(JobDescription).where(JobDescription.id == session.job_description_id)
    )
    jd = jd_result.scalar_one_or_none()
    if not jd or not jd.raw_text:
        return {
            "available": False,
            "message": "Job description not found",
        }

    # Get profile and resume
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = profile_result.scalar_one_or_none()
    if not profile or not (profile.resume_data_cache or profile.resume_text):
        return {
            "available": False,
            "message": "No resume found on profile",
        }

    # Perform skill analysis
    llm = LLMService()
    jd_analyzer = JDAnalyzer(llm)

    jd_analysis = await jd_analyzer.analyze(jd.raw_text)

    # Use cached resume data if available, otherwise parse fresh
    if profile.resume_data_cache:
        from ...services.resume_parser import ResumeData

        resume_data = ResumeData.from_dict(profile.resume_data_cache)
    else:
        resume_parser = ResumeParser(llm)
        resume_data = await resume_parser.parse(profile.resume_text)

    skill_analysis = await jd_analyzer.analyze_skill_match(jd_analysis, resume_data)

    return {
        "available": True,
        "job_title": jd_analysis.job_title,
        "company": jd_analysis.company,
        "matched_skills": skill_analysis.matched_skills,
        "match_percentage": skill_analysis.matched_percentage,
        "gap_skills": skill_analysis.gap_skills,
        "gap_by_importance": skill_analysis.gap_by_importance,
        "extra_skills": skill_analysis.extra_skills,
        "transferable_skills": skill_analysis.transferable_skills,
        "experience_matches": skill_analysis.experience_matches,
        "recommendation": skill_analysis.recommendation,
        # Question targeting preview
        "deep_dive_topics": skill_analysis.deep_dive_topics,
        "gap_assessment_topics": skill_analysis.gap_assessment_topics,
    }


# ============================================================================
# Video Snapshot Endpoints (for body language/eye contact analysis)
# ============================================================================


@router.post("/profiles/{profile_id}/sessions/{session_id}/snapshot")
async def upload_snapshot(
    profile_id: str,
    session_id: str,
    frame: UploadFile = File(...),
    frame_number: int = Form(0),
    db: AsyncSession = Depends(get_db),
):
    """Upload a video snapshot for body language analysis.

    The frontend captures video frames at regular intervals and uploads them here.
    These are analyzed after the session to provide nonverbal feedback.
    """

    # Verify session exists and belongs to profile
    result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    # Only accept snapshots for active or paused sessions
    if session.status not in [
        SessionStatus.ACTIVE.value,
        SessionStatus.CREATED.value,
        SessionStatus.PAUSED.value,
    ]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only upload snapshots for active or paused sessions",
        )

    # Get profile name for storage path
    profile_result = await db.execute(
        select(UserProfile.name).where(UserProfile.id == profile_id)
    )
    profile_name = profile_result.scalar_one_or_none()
    if not profile_name:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    try:
        # Read frame data
        frame_data = await frame.read()
        if not frame_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Empty frame data",
            )

        # Save frame using profile-based storage path
        from ...storage.filesystem import storage

        snapshot_name = f"frame_{frame_number:04d}"
        file_path = storage.save_session_snapshot(
            profile_name, session_id, snapshot_name, frame_data
        )

        # Create database record
        # Calculate timestamp_ms from frame_number (assuming 5 second intervals)
        timestamp_ms = frame_number * 5000
        snapshot = VideoSnapshot(
            id=generate_uuid(),
            session_id=session_id,
            frame_number=frame_number,
            timestamp_ms=timestamp_ms,
            file_path=str(file_path),
        )
        db.add(snapshot)
        await db.commit()
        await db.refresh(snapshot)

        return {
            "snapshot_id": snapshot.id,
            "frame_number": frame_number,
            "file_path": str(file_path),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save snapshot: {str(e)}",
        )


@router.get("/profiles/{profile_id}/sessions/{session_id}/snapshots")
async def list_snapshots(
    profile_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """List all snapshots for a session."""
    # Verify session exists
    result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    # Get snapshots
    snapshot_result = await db.execute(
        select(VideoSnapshot)
        .where(VideoSnapshot.session_id == session_id)
        .order_by(VideoSnapshot.frame_number)
    )
    snapshots = snapshot_result.scalars().all()

    return {
        "session_id": session_id,
        "count": len(snapshots),
        "snapshots": [
            {
                "id": s.id,
                "frame_number": s.frame_number,
                "timestamp_ms": s.timestamp_ms,
                "timestamp_formatted": s.timestamp_formatted,
            }
            for s in snapshots
        ],
    }
