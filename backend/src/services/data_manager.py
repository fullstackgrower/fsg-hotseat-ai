"""Data management service for bulk operations and cleanup."""

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Optional

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.report import PerformanceReport
from src.models.session import InterviewSession, SessionStatus
from src.models.snapshot import VideoSnapshot
from src.models.transcript import SessionTranscript
from src.models.user_profile import UserProfile
from src.storage.filesystem import FilesystemStorage

logger = logging.getLogger(__name__)


@dataclass
class DeletionResult:
    """Result of a bulk deletion operation."""

    sessions_deleted: int
    transcripts_deleted: int
    snapshots_deleted: int
    reports_deleted: int
    storage_freed_bytes: int
    errors: list[str]


@dataclass
class StorageUsage:
    """Storage usage statistics for a profile."""

    profile_id: str
    profile_name: str
    session_count: int
    total_size_bytes: int
    audio_size_bytes: int
    snapshot_size_bytes: int
    oldest_session: Optional[datetime]
    newest_session: Optional[datetime]


class DataManager:
    """Service for data management and cleanup operations."""

    def __init__(self, db: AsyncSession, storage: Optional[FilesystemStorage] = None):
        self.db = db
        self.storage = storage or FilesystemStorage()

    async def delete_sessions_bulk(
        self,
        session_ids: list[str],
    ) -> DeletionResult:
        """Delete multiple sessions and their associated data.

        Args:
            session_ids: List of session IDs to delete

        Returns:
            DeletionResult with counts and any errors
        """
        result = DeletionResult(
            sessions_deleted=0,
            transcripts_deleted=0,
            snapshots_deleted=0,
            reports_deleted=0,
            storage_freed_bytes=0,
            errors=[],
        )

        for session_id in session_ids:
            try:
                # Delete snapshots
                snapshot_result = await self.db.execute(
                    select(VideoSnapshot).where(VideoSnapshot.session_id == session_id)
                )
                snapshots = snapshot_result.scalars().all()

                for snapshot in snapshots:
                    try:
                        self.storage.delete_file(snapshot.file_path)
                    except Exception as e:
                        result.errors.append(f"Failed to delete snapshot file: {e}")
                    await self.db.delete(snapshot)
                    result.snapshots_deleted += 1

                # Delete transcripts
                transcript_result = await self.db.execute(
                    delete(SessionTranscript).where(
                        SessionTranscript.session_id == session_id
                    )
                )
                result.transcripts_deleted += transcript_result.rowcount or 0

                # Delete reports
                report_result = await self.db.execute(
                    delete(PerformanceReport).where(
                        PerformanceReport.session_id == session_id
                    )
                )
                result.reports_deleted += report_result.rowcount or 0

                # Delete session folder from filesystem
                try:
                    # Get profile name for the session
                    profile_result = await self.db.execute(
                        select(UserProfile.name)
                        .join(
                            InterviewSession,
                            InterviewSession.profile_id == UserProfile.id,
                        )
                        .where(InterviewSession.id == session_id)
                    )
                    profile_name = profile_result.scalar_one_or_none()
                    if profile_name and self.storage.delete_session(
                        profile_name, session_id
                    ):
                        # Estimate freed storage (rough estimate)
                        result.storage_freed_bytes += (
                            50 * 1024 * 1024
                        )  # Assume ~50MB per session
                except Exception as e:
                    result.errors.append(
                        f"Failed to delete session folder {session_id}: {e}"
                    )

                # Delete session record
                session = await self.db.execute(
                    select(InterviewSession).where(InterviewSession.id == session_id)
                )
                session_obj = session.scalar_one_or_none()
                if session_obj:
                    await self.db.delete(session_obj)
                    result.sessions_deleted += 1

            except Exception as e:
                result.errors.append(f"Error deleting session {session_id}: {e}")

        await self.db.commit()
        return result

    async def delete_old_sessions(
        self,
        profile_id: Optional[str],
        older_than_days: int,
        keep_completed: bool = True,
    ) -> DeletionResult:
        """Delete sessions older than a specified number of days.

        Args:
            profile_id: Optional profile to scope deletion
            older_than_days: Delete sessions older than this
            keep_completed: If True, only delete abandoned sessions

        Returns:
            DeletionResult with counts
        """
        cutoff_date = datetime.now(UTC) - timedelta(days=older_than_days)

        # Find matching sessions
        query = select(InterviewSession).where(
            InterviewSession.started_at < cutoff_date
        )

        if profile_id:
            query = query.where(InterviewSession.profile_id == profile_id)

        if keep_completed:
            query = query.where(
                InterviewSession.status.in_(
                    [
                        SessionStatus.ABANDONED,
                        SessionStatus.ACTIVE,  # Stuck sessions
                        SessionStatus.PAUSED,  # Stuck sessions
                    ]
                )
            )

        result = await self.db.execute(query)
        sessions = result.scalars().all()
        session_ids = [s.id for s in sessions]

        return await self.delete_sessions_bulk(session_ids)

    async def delete_profile_data(
        self,
        profile_id: str,
        delete_profile: bool = True,
    ) -> DeletionResult:
        """Delete all data for a profile.

        Args:
            profile_id: Profile ID
            delete_profile: Also delete the profile record

        Returns:
            DeletionResult with counts
        """
        # Find all sessions for profile
        session_result = await self.db.execute(
            select(InterviewSession).where(InterviewSession.profile_id == profile_id)
        )
        sessions = session_result.scalars().all()
        session_ids = [s.id for s in sessions]

        # Delete all session data
        result = await self.delete_sessions_bulk(session_ids)

        # Delete profile if requested
        if delete_profile:
            profile_result = await self.db.execute(
                select(UserProfile).where(UserProfile.id == profile_id)
            )
            profile = profile_result.scalar_one_or_none()
            if profile:
                await self.db.delete(profile)
                await self.db.commit()

        return result

    async def get_storage_usage(self, profile_id: str) -> StorageUsage:
        """Get storage usage statistics for a profile.

        Args:
            profile_id: Profile ID

        Returns:
            StorageUsage statistics
        """
        # Get profile
        profile_result = await self.db.execute(
            select(UserProfile).where(UserProfile.id == profile_id)
        )
        profile = profile_result.scalar_one_or_none()
        profile_name = profile.name if profile else "Unknown"

        # Get session count
        count_result = await self.db.execute(
            select(func.count())
            .select_from(InterviewSession)
            .where(InterviewSession.profile_id == profile_id)
        )
        session_count = count_result.scalar() or 0

        # Get date range
        oldest_result = await self.db.execute(
            select(func.min(InterviewSession.started_at)).where(
                InterviewSession.profile_id == profile_id
            )
        )
        oldest_session = oldest_result.scalar()

        newest_result = await self.db.execute(
            select(func.max(InterviewSession.started_at)).where(
                InterviewSession.profile_id == profile_id
            )
        )
        newest_session = newest_result.scalar()

        # Estimate storage (in a real implementation, sum actual file sizes)
        estimated_size = session_count * 50 * 1024 * 1024  # ~50MB per session estimate

        return StorageUsage(
            profile_id=profile_id,
            profile_name=profile_name,
            session_count=session_count,
            total_size_bytes=estimated_size,
            audio_size_bytes=int(estimated_size * 0.7),  # ~70% audio
            snapshot_size_bytes=int(estimated_size * 0.3),  # ~30% snapshots
            oldest_session=oldest_session,
            newest_session=newest_session,
        )

    async def cleanup_orphaned_files(self) -> int:
        """Clean up files without corresponding database records.

        Returns:
            Number of files cleaned up
        """
        cleaned = 0
        # This would scan the filesystem and delete orphaned files
        # Implementation depends on storage structure
        logger.info(f"Cleaned up {cleaned} orphaned files")
        return cleaned

    async def cleanup_abandoned_sessions(
        self,
        older_than_hours: int = 24,
    ) -> DeletionResult:
        """Clean up sessions that were abandoned (left in active/paused state).

        Args:
            older_than_hours: Only clean sessions older than this

        Returns:
            DeletionResult with counts
        """
        cutoff_time = datetime.now(UTC) - timedelta(hours=older_than_hours)

        # Find stuck sessions
        query = select(InterviewSession).where(
            InterviewSession.status.in_([SessionStatus.ACTIVE, SessionStatus.PAUSED]),
            InterviewSession.started_at < cutoff_time,
        )

        result = await self.db.execute(query)
        sessions = result.scalars().all()

        # Mark as abandoned first
        for session in sessions:
            session.status = SessionStatus.ABANDONED
            session.ended_at = datetime.now(UTC)

        await self.db.commit()

        logger.info(f"Marked {len(sessions)} abandoned sessions")

        return DeletionResult(
            sessions_deleted=0,  # Just marked, not deleted
            transcripts_deleted=0,
            snapshots_deleted=0,
            reports_deleted=0,
            storage_freed_bytes=0,
            errors=[],
        )
