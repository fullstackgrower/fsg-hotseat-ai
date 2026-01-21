"""Report API routes."""

import asyncio
import json
import logging
import time
from typing import Optional, AsyncGenerator

logger = logging.getLogger(__name__)

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse, Response, StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import PerformanceReport, InterviewSession, UserProfile, InterviewerPersona, JobDescription
from ...models.session import SessionStatus
from ...storage.database import get_db, get_session
from ...services import ProgressAnalyzer, PDFExporter, ReportGenerator
from ..utils import to_utc_isoformat

router = APIRouter()

# Track sessions with report generation in progress (with timestamp for auto-expiry)
# Format: {session_id: start_timestamp}
_report_generation_in_progress: dict[str, float] = {}
_GENERATION_LOCK_TIMEOUT_SECONDS = 120  # Auto-expire locks after 2 minutes


def _is_generation_in_progress(session_id: str) -> bool:
    """Check if generation is in progress, cleaning up stale locks."""
    if session_id not in _report_generation_in_progress:
        return False

    start_time = _report_generation_in_progress[session_id]
    elapsed = time.time() - start_time

    if elapsed > _GENERATION_LOCK_TIMEOUT_SECONDS:
        # Lock expired, clean it up
        logger.warning(f"Report generation lock expired for session {session_id} (elapsed: {elapsed:.1f}s)")
        _report_generation_in_progress.pop(session_id, None)
        return False

    return True


def _start_generation(session_id: str) -> bool:
    """Try to acquire generation lock. Returns True if acquired."""
    if _is_generation_in_progress(session_id):
        return False
    _report_generation_in_progress[session_id] = time.time()
    return True


def _end_generation(session_id: str) -> None:
    """Release generation lock."""
    _report_generation_in_progress.pop(session_id, None)


class FeedbackItemResponse(BaseModel):
    """Feedback item response."""

    category: str
    score: int
    feedback: str
    suggestion: Optional[str] = None


class NonverbalFeedbackResponse(BaseModel):
    """Nonverbal feedback response."""

    eye_contact_percentage: float
    observations: list[dict]
    posture_notes: Optional[str] = None


class QADetailResponse(BaseModel):
    """Q&A detail response for per-question analysis."""

    question_number: int
    question: str
    answer: str
    skipped: bool
    scores: Optional[dict] = None
    feedback: Optional[str] = None
    suggestion: Optional[str] = None


class ReportResponse(BaseModel):
    """Performance report response."""

    id: str
    session_id: str
    overall_score: int
    clarity_score: int
    technical_accuracy_score: int
    confidence_score: int
    relevance_score: int
    feedback_items: list[FeedbackItemResponse]
    qa_details: list[QADetailResponse] = []
    nonverbal_feedback: Optional[NonverbalFeedbackResponse] = None
    recommendations: list[str]
    strengths: list[str]
    areas_for_improvement: list[str]
    transcript_summary: Optional[str] = None
    generated_at: str

    class Config:
        from_attributes = True


class CategoryProgressResponse(BaseModel):
    """Category progress response."""

    category: str
    current_score: float
    previous_score: float
    change: float
    trend: str


class ProgressResponse(BaseModel):
    """Progress tracking response."""

    total_sessions: int
    completed_sessions: int
    average_score: Optional[float] = None
    score_trend: list[dict]
    category_averages: dict
    category_progress: list[CategoryProgressResponse]
    improvement_areas: list[str]
    strengths: list[str]
    streak_days: int
    best_score: Optional[float] = None
    worst_score: Optional[float] = None


class ReportStatusResponse(BaseModel):
    """Lightweight report status response."""

    session_id: str
    status: str  # 'none' | 'generating' | 'ready'
    report_id: Optional[str] = None
    overall_score: Optional[int] = None


@router.get("/profiles/{profile_id}/sessions/{session_id}/report/status")
async def get_report_status(
    profile_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
) -> ReportStatusResponse:
    """
    Get lightweight report status without triggering generation.

    Returns:
    - status: 'none' if no report and not generating
    - status: 'generating' if report generation is in progress
    - status: 'ready' if report exists
    """
    # Verify session exists
    session_result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = session_result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    # Check if report exists
    report_result = await db.execute(
        select(PerformanceReport).where(PerformanceReport.session_id == session_id)
    )
    report = report_result.scalar_one_or_none()

    if report:
        return ReportStatusResponse(
            session_id=session_id,
            status="ready",
            report_id=report.id,
            overall_score=report.overall_score,
        )

    # Check if generation is in progress
    if _is_generation_in_progress(session_id):
        return ReportStatusResponse(
            session_id=session_id,
            status="generating",
        )

    return ReportStatusResponse(
        session_id=session_id,
        status="none",
    )


@router.get("/profiles/{profile_id}/sessions/{session_id}/report", response_model=ReportResponse)
async def get_session_report(
    profile_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get the performance report for a session."""
    # Verify session exists
    session_result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = session_result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    # Get report
    result = await db.execute(
        select(PerformanceReport).where(PerformanceReport.session_id == session_id)
    )
    report = result.scalar_one_or_none()

    if not report:
        # If session is completed, trigger report generation in background
        if session.status in [SessionStatus.COMPLETED.value, "completed", "abandoned"]:
            # Try to acquire generation lock
            if not _start_generation(session_id):
                logger.debug(f"Report generation already in progress for session {session_id}")
                # Return 202 Accepted to indicate processing is ongoing
                return JSONResponse(
                    status_code=status.HTTP_202_ACCEPTED,
                    content={
                        "status": "generating",
                        "message": "Report generation in progress. Please retry in a few seconds.",
                        "session_id": session_id,
                    }
                )

            logger.info(f"Starting report generation for session {session_id}")

            # Trigger generation in background
            async def generate_report_background():
                try:
                    async with get_session() as bg_db:
                        # Check if report already exists (race condition prevention)
                        existing_result = await bg_db.execute(
                            select(PerformanceReport).where(PerformanceReport.session_id == session_id)
                        )
                        if existing_result.scalar_one_or_none():
                            logger.debug(f"Report already exists for session {session_id}, skipping")
                            return

                        # Re-fetch session
                        session_result = await bg_db.execute(
                            select(InterviewSession).where(InterviewSession.id == session_id)
                        )
                        bg_session = session_result.scalar_one_or_none()
                        if bg_session:
                            generator = ReportGenerator(bg_db)
                            await generator.generate(bg_session)
                            logger.info(f"Report generated for session {session_id}")
                except Exception as e:
                    logger.error(f"Error generating report for session {session_id}: {e}")
                    import traceback
                    traceback.print_exc()
                finally:
                    # Always release lock when done (success or failure)
                    _end_generation(session_id)
                    logger.debug(f"Released generation lock for session {session_id}")

            asyncio.create_task(generate_report_background())
            # Return 202 Accepted to indicate processing has started
            return JSONResponse(
                status_code=status.HTTP_202_ACCEPTED,
                content={
                    "status": "generating",
                    "message": "Report generation started. Please retry in a few seconds.",
                    "session_id": session_id,
                }
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report not yet generated for session: {session_id}",
            )

    # Build feedback items
    feedback_items = []
    for f in report.feedback_items or []:
        feedback_items.append(FeedbackItemResponse(
            category=f.get("category", "general"),
            score=f.get("score", 0),
            feedback=f.get("feedback", ""),
            suggestion=f.get("suggestion"),
        ))

    return ReportResponse(
        id=report.id,
        session_id=report.session_id,
        overall_score=report.overall_score,
        clarity_score=report.clarity_score,
        technical_accuracy_score=report.technical_accuracy_score,
        confidence_score=report.confidence_score,
        relevance_score=report.relevance_score,
        feedback_items=feedback_items,
        nonverbal_feedback=NonverbalFeedbackResponse(**report.nonverbal_feedback)
        if report.nonverbal_feedback
        else None,
        recommendations=report.recommendations or [],
        strengths=report.strengths or [],
        areas_for_improvement=report.areas_for_improvement or [],
        transcript_summary=report.transcript_summary,
        generated_at=to_utc_isoformat(report.generated_at),
    )


@router.post("/profiles/{profile_id}/sessions/{session_id}/report")
async def generate_session_report(
    profile_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Trigger report generation for a completed session."""
    # Verify session exists and is completed
    session_result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = session_result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    if session.status not in ["completed", "abandoned"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only generate reports for completed sessions",
        )

    # Check if report already exists
    existing = await db.execute(
        select(PerformanceReport).where(PerformanceReport.session_id == session_id)
    )
    if existing.scalar_one_or_none():
        return {"status": "already_generated", "session_id": session_id}

    # Generate report
    generator = ReportGenerator(db)
    report = await generator.generate(session)

    return {
        "status": "generated",
        "session_id": session_id,
        "report_id": report.id,
        "overall_score": report.overall_score,
    }


@router.delete("/profiles/{profile_id}/sessions/{session_id}/report")
async def delete_session_report(
    profile_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete the existing report for a session to allow regeneration."""
    # Verify session exists
    session_result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = session_result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    # Find and delete existing report
    result = await db.execute(
        select(PerformanceReport).where(PerformanceReport.session_id == session_id)
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No report exists for this session",
        )

    await db.delete(report)
    await db.commit()

    return {"status": "deleted", "session_id": session_id}


@router.get("/profiles/{profile_id}/sessions/{session_id}/report/pdf")
async def download_report_pdf(
    profile_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Download the report as PDF."""
    # Verify session exists
    session_result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = session_result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    # Get report
    report_result = await db.execute(
        select(PerformanceReport).where(PerformanceReport.session_id == session_id)
    )
    report = report_result.scalar_one_or_none()
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not yet generated for this session",
        )

    # Get persona name
    persona_name = None
    if session.persona_id:
        persona_result = await db.execute(
            select(InterviewerPersona).where(InterviewerPersona.id == session.persona_id)
        )
        persona = persona_result.scalar_one_or_none()
        if persona:
            persona_name = persona.name

    # Get job title
    job_title = None
    if session.job_description_id:
        job_result = await db.execute(
            select(JobDescription).where(JobDescription.id == session.job_description_id)
        )
        job = job_result.scalar_one_or_none()
        if job:
            job_title = job.title

    # Generate PDF
    exporter = PDFExporter()
    pdf_content = await exporter.export_report(
        report=report,
        session=session,
        persona_name=persona_name,
        job_title=job_title,
    )

    return Response(
        content=pdf_content,
        media_type=exporter.get_content_type(),
        headers={
            "Content-Disposition": f'attachment; filename="{exporter.get_filename(session)}"'
        },
    )


@router.get("/profiles/{profile_id}/progress", response_model=ProgressResponse)
async def get_profile_progress(
    profile_id: str,
    days: int = 30,
    db: AsyncSession = Depends(get_db),
):
    """Get comprehensive progress tracking data for a profile."""
    # Verify profile exists
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    if not profile_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    # Use ProgressAnalyzer for comprehensive analysis
    analyzer = ProgressAnalyzer(db)
    summary = await analyzer.get_progress_summary(profile_id, days=days)

    return ProgressResponse(
        total_sessions=summary.total_sessions,
        completed_sessions=summary.completed_sessions,
        average_score=summary.average_score,
        score_trend=[
            {"date": t.date, "score": t.score, "sessions_count": t.sessions_count}
            for t in summary.score_trend
        ],
        category_averages=summary.category_averages,
        category_progress=[
            CategoryProgressResponse(
                category=p.category,
                current_score=p.current_score,
                previous_score=p.previous_score,
                change=p.change,
                trend=p.trend,
            )
            for p in summary.category_progress
        ],
        improvement_areas=summary.improvement_areas,
        strengths=summary.strengths,
        streak_days=summary.streak_days,
        best_score=summary.best_score,
        worst_score=summary.worst_score,
    )


@router.get("/profiles/{profile_id}/progress/comparison")
async def get_progress_comparison(
    profile_id: str,
    days: int = 30,
    db: AsyncSession = Depends(get_db),
):
    """Compare current period progress with previous period."""
    # Verify profile exists
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    if not profile_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    analyzer = ProgressAnalyzer(db)
    comparison = await analyzer.get_comparison_with_previous_period(profile_id, days=days)

    return comparison


# ============================================================================
# Streaming Report Generation with Progress Updates
# ============================================================================

@router.post("/profiles/{profile_id}/sessions/{session_id}/report/generate")
async def generate_report_with_progress(
    profile_id: str,
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate a report with real-time progress updates via SSE.

    Returns a streaming response with progress events like:
    - {"step": "loading_transcript", "progress": 5, "message": "Loading interview transcript..."}
    - {"step": "analyzing_responses", "progress": 20, "message": "Analyzing response 1 of 5..."}
    - etc.
    """
    # Verify session exists and is completed
    session_result = await db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.profile_id == profile_id,
        )
    )
    session = session_result.scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session not found: {session_id}",
        )

    if session.status not in [SessionStatus.COMPLETED.value, "completed", "abandoned"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only generate reports for completed sessions",
        )

    # Check if report already exists
    existing_result = await db.execute(
        select(PerformanceReport).where(PerformanceReport.session_id == session_id)
    )
    existing_report = existing_result.scalar_one_or_none()
    if existing_report:
        # Return immediate completion if report exists
        async def already_exists():
            yield f"data: {json.dumps({'step': 'complete', 'progress': 100, 'message': 'Report already generated', 'report_id': existing_report.id, 'overall_score': existing_report.overall_score})}\n\n"

        return StreamingResponse(
            already_exists(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
        )

    async def generate_with_progress() -> AsyncGenerator[str, None]:
        """Generate report with progress events."""
        try:
            async with get_session() as bg_db:
                # Re-fetch session in background context
                session_result = await bg_db.execute(
                    select(InterviewSession).where(InterviewSession.id == session_id)
                )
                bg_session = session_result.scalar_one_or_none()
                if not bg_session:
                    yield f"data: {json.dumps({'step': 'error', 'progress': 0, 'message': 'Session not found', 'error': True})}\n\n"
                    return

                # Create generator and iterate through progress events
                generator = ReportGenerator(bg_db)
                report = None

                async for event in generator.generate_with_progress(bg_session):
                    step = event.get("step", "unknown")
                    progress = event.get("progress", 0)
                    message = event.get("message", "")

                    # Check if this is the final event with the report
                    if "report" in event:
                        report = event["report"]
                        # Emit completion event with report details
                        yield f"data: {json.dumps({'step': 'complete', 'progress': 100, 'message': 'Analysis complete!', 'report_id': report.id, 'overall_score': report.overall_score})}\n\n"
                    else:
                        # Emit progress event
                        data = {"step": step, "progress": progress, "message": message}
                        # Include any extra data (like current_question, total_questions)
                        for key in ["current_question", "total_questions", "qa_count"]:
                            if key in event:
                                data[key] = event[key]
                        yield f"data: {json.dumps(data)}\n\n"

                if not report:
                    yield f"data: {json.dumps({'step': 'error', 'progress': 0, 'message': 'Failed to generate report', 'error': True})}\n\n"

        except Exception as e:
            import traceback
            traceback.print_exc()
            yield f"data: {json.dumps({'step': 'error', 'progress': 0, 'message': str(e), 'error': True})}\n\n"

    return StreamingResponse(
        generate_with_progress(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )
