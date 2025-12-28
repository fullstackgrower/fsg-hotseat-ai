"""History service for session history queries."""

from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.session import InterviewSession, SessionStatus
from src.models.report import PerformanceReport


class HistoryService:
    """Service for querying session history and statistics."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_sessions(
        self,
        profile_id: str,
        page: int = 1,
        page_size: int = 20,
        status_filter: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
    ) -> tuple[list[InterviewSession], int]:
        """Get paginated session history for a profile."""
        query = select(InterviewSession).where(
            InterviewSession.profile_id == profile_id
        )

        # Apply filters
        if status_filter:
            query = query.where(InterviewSession.status == status_filter)

        if date_from:
            query = query.where(InterviewSession.created_at >= date_from)

        if date_to:
            query = query.where(InterviewSession.created_at <= date_to)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        # Get paginated results
        offset = (page - 1) * page_size
        query = query.order_by(desc(InterviewSession.created_at)).offset(offset).limit(page_size)
        result = await self.db.execute(query)
        sessions = list(result.scalars().all())

        return sessions, total

    async def get_session_with_report(
        self,
        session_id: str,
        profile_id: str,
    ) -> tuple[Optional[InterviewSession], Optional[PerformanceReport]]:
        """Get a session with its associated report."""
        session_result = await self.db.execute(
            select(InterviewSession).where(
                InterviewSession.id == session_id,
                InterviewSession.profile_id == profile_id,
            )
        )
        session = session_result.scalar_one_or_none()

        if not session:
            return None, None

        report_result = await self.db.execute(
            select(PerformanceReport).where(PerformanceReport.session_id == session_id)
        )
        report = report_result.scalar_one_or_none()

        return session, report

    async def get_completed_sessions_count(self, profile_id: str) -> int:
        """Get count of completed sessions."""
        result = await self.db.execute(
            select(func.count()).select_from(InterviewSession).where(
                InterviewSession.profile_id == profile_id,
                InterviewSession.status == SessionStatus.COMPLETED.value,
            )
        )
        return result.scalar() or 0

    async def get_total_practice_time(self, profile_id: str) -> int:
        """Get total practice time in minutes."""
        result = await self.db.execute(
            select(func.sum(InterviewSession.actual_duration_seconds)).where(
                InterviewSession.profile_id == profile_id,
                InterviewSession.status == SessionStatus.COMPLETED.value,
            )
        )
        seconds = result.scalar() or 0
        return seconds // 60

    async def get_recent_sessions(
        self,
        profile_id: str,
        limit: int = 5,
    ) -> list[InterviewSession]:
        """Get most recent sessions."""
        result = await self.db.execute(
            select(InterviewSession)
            .where(InterviewSession.profile_id == profile_id)
            .order_by(desc(InterviewSession.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_sessions_by_date_range(
        self,
        profile_id: str,
        days: int = 30,
    ) -> list[InterviewSession]:
        """Get all sessions within a date range."""
        start_date = datetime.utcnow() - timedelta(days=days)

        result = await self.db.execute(
            select(InterviewSession)
            .where(
                InterviewSession.profile_id == profile_id,
                InterviewSession.created_at >= start_date,
            )
            .order_by(InterviewSession.created_at)
        )
        return list(result.scalars().all())

    async def get_session_stats(self, profile_id: str) -> dict:
        """Get overall session statistics for a profile."""
        # Get counts by status
        status_counts = {}
        for status in SessionStatus:
            result = await self.db.execute(
                select(func.count()).select_from(InterviewSession).where(
                    InterviewSession.profile_id == profile_id,
                    InterviewSession.status == status.value,
                )
            )
            status_counts[status.value] = result.scalar() or 0

        # Get average duration
        avg_result = await self.db.execute(
            select(func.avg(InterviewSession.actual_duration_seconds)).where(
                InterviewSession.profile_id == profile_id,
                InterviewSession.status == SessionStatus.COMPLETED.value,
            )
        )
        avg_duration = avg_result.scalar() or 0

        # Get total count
        total = sum(status_counts.values())

        return {
            "total_sessions": total,
            "status_breakdown": status_counts,
            "completed_sessions": status_counts.get(SessionStatus.COMPLETED.value, 0),
            "average_duration_seconds": int(avg_duration),
            "total_practice_minutes": await self.get_total_practice_time(profile_id),
        }
