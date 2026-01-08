"""Session service for managing interview sessions."""

import asyncio
import json
import logging
import os
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.session import InterviewSession, SessionPhase, SessionStatus
from src.models.snapshot import VideoSnapshot
from src.models.transcript import SessionTranscript
from src.models.user_profile import UserProfile
from src.storage.filesystem import FilesystemStorage

logger = logging.getLogger(__name__)

# Minimum required disk space in bytes (2 GB) - T145
MIN_DISK_SPACE_BYTES = 2 * 1024 * 1024 * 1024

# Auto-save interval in seconds - T146
AUTO_SAVE_INTERVAL_SECONDS = 30


@dataclass
class DiskSpaceInfo:
    """Information about available disk space."""

    total_bytes: int
    available_bytes: int
    used_bytes: int
    is_sufficient: bool
    warning_message: Optional[str] = None


@dataclass
class SessionRecoveryInfo:
    """Information about a recoverable session."""

    session_id: str
    profile_id: str
    started_at: datetime
    last_saved_at: datetime
    question_count: int
    phase: SessionPhase
    has_audio: bool
    has_transcript: bool


class SessionService:
    """Service for interview session lifecycle management."""

    def __init__(self, db: AsyncSession, storage: Optional[FilesystemStorage] = None):
        self.db = db
        self.storage = storage or FilesystemStorage()
        self._snapshot_capture = None
        self._auto_save_tasks: dict[str, asyncio.Task] = {}

    async def _get_profile_name(self, profile_id: str) -> str:
        """Get profile name from profile_id."""
        result = await self.db.execute(
            select(UserProfile.name).where(UserProfile.id == profile_id)
        )
        name = result.scalar_one_or_none()
        return name or "unknown"

    async def _get_session_profile_name(self, session_id: str) -> str:
        """Get profile name for a session."""
        result = await self.db.execute(
            select(UserProfile.name)
            .join(InterviewSession, InterviewSession.profile_id == UserProfile.id)
            .where(InterviewSession.id == session_id)
        )
        name = result.scalar_one_or_none()
        return name or "unknown"

    async def check_disk_space(self) -> DiskSpaceInfo:
        """Check available disk space before starting a session (T145).

        Returns:
            DiskSpaceInfo with space details and sufficiency status
        """
        try:
            storage_path = self.storage.get_base_path()

            # Ensure the path exists
            os.makedirs(storage_path, exist_ok=True)

            # Get disk usage statistics
            usage = shutil.disk_usage(storage_path)

            is_sufficient = usage.free >= MIN_DISK_SPACE_BYTES
            warning_message = None

            if not is_sufficient:
                warning_message = (
                    f"Insufficient disk space. Available: {usage.free / 1e9:.1f} GB, "
                    f"Required: {MIN_DISK_SPACE_BYTES / 1e9:.1f} GB"
                )
            elif usage.free < MIN_DISK_SPACE_BYTES * 2:
                warning_message = (
                    f"Low disk space warning. Available: {usage.free / 1e9:.1f} GB"
                )

            return DiskSpaceInfo(
                total_bytes=usage.total,
                available_bytes=usage.free,
                used_bytes=usage.used,
                is_sufficient=is_sufficient,
                warning_message=warning_message,
            )

        except Exception as e:
            logger.error(f"Failed to check disk space: {e}")
            # Return a permissive response if check fails
            return DiskSpaceInfo(
                total_bytes=0,
                available_bytes=MIN_DISK_SPACE_BYTES,
                used_bytes=0,
                is_sufficient=True,
                warning_message="Could not verify disk space",
            )

    async def create(
        self,
        profile_id: str,
        persona_id: str,
        duration_minutes: int = 30,
        job_description_id: Optional[str] = None,
        video_enabled: bool = False,
        grading_scale: str = "normal",
    ) -> InterviewSession:
        """Create a new interview session."""
        session_id = str(uuid4())

        # Get profile name for filesystem storage
        profile_name = await self._get_profile_name(profile_id)

        # Create filesystem storage for session under profile directory
        self.storage.create_session_directory(profile_name, session_id)

        session = InterviewSession(
            id=session_id,
            profile_id=profile_id,
            persona_id=persona_id,
            job_description_id=job_description_id,
            duration_minutes=duration_minutes,
            video_enabled=video_enabled,
            grading_scale=grading_scale,
            phase=SessionPhase.GREETING,
            status=SessionStatus.CREATED,
            started_at=datetime.now(UTC),
        )
        self.db.add(session)

        # Create empty transcript
        transcript = SessionTranscript(
            id=str(uuid4()),
            session_id=session_id,
            entries=[],
        )
        self.db.add(transcript)

        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def get(self, session_id: str) -> Optional[InterviewSession]:
        """Get a session by ID."""
        result = await self.db.execute(
            select(InterviewSession).where(InterviewSession.id == session_id)
        )
        return result.scalar_one_or_none()

    async def list_by_profile(
        self,
        profile_id: str,
        limit: int = 50,
        offset: int = 0,
        status: Optional[SessionStatus] = None,
    ) -> tuple[list[InterviewSession], int]:
        """List sessions for a profile with pagination."""
        query = select(InterviewSession).where(
            InterviewSession.profile_id == profile_id
        )
        count_query = (
            select(func.count())
            .select_from(InterviewSession)
            .where(InterviewSession.profile_id == profile_id)
        )

        if status:
            query = query.where(InterviewSession.status == status)
            count_query = count_query.where(InterviewSession.status == status)

        # Get total count
        count_result = await self.db.execute(count_query)
        total = count_result.scalar() or 0

        # Get sessions
        result = await self.db.execute(
            query.order_by(InterviewSession.started_at.desc())
            .limit(limit)
            .offset(offset)
        )
        sessions = list(result.scalars().all())

        return sessions, total

    async def start(self, session_id: str) -> Optional[InterviewSession]:
        """Start a session (transition to active)."""
        session = await self.get(session_id)
        if not session:
            return None

        if session.status != SessionStatus.CREATED:
            return None

        session.status = SessionStatus.ACTIVE
        session.phase = SessionPhase.GREETING
        session.started_at = datetime.now(UTC)

        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def pause(self, session_id: str) -> Optional[InterviewSession]:
        """Pause an active session."""
        session = await self.get(session_id)
        if not session:
            return None

        if session.status != SessionStatus.ACTIVE:
            return None

        session.status = SessionStatus.PAUSED

        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def resume(self, session_id: str) -> Optional[InterviewSession]:
        """Resume a paused session."""
        session = await self.get(session_id)
        if not session:
            return None

        if session.status != SessionStatus.PAUSED:
            return None

        session.status = SessionStatus.ACTIVE

        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def complete(self, session_id: str) -> Optional[InterviewSession]:
        """Complete a session (transition to completed)."""
        session = await self.get(session_id)
        if not session:
            return None

        if session.status not in (SessionStatus.ACTIVE, SessionStatus.PAUSED):
            return None

        session.status = SessionStatus.COMPLETED
        session.phase = SessionPhase.CLOSING
        session.ended_at = datetime.now(UTC)

        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def abandon(self, session_id: str) -> Optional[InterviewSession]:
        """Abandon a session (transition to abandoned)."""
        session = await self.get(session_id)
        if not session:
            return None

        if session.status == SessionStatus.COMPLETED:
            return None

        session.status = SessionStatus.ABANDONED
        session.ended_at = datetime.now(UTC)

        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def update_phase(
        self,
        session_id: str,
        phase: SessionPhase,
    ) -> Optional[InterviewSession]:
        """Update the current phase of a session."""
        session = await self.get(session_id)
        if not session:
            return None

        if session.status != SessionStatus.ACTIVE:
            return None

        session.phase = phase

        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def increment_question_count(
        self,
        session_id: str,
    ) -> Optional[InterviewSession]:
        """Increment the question count for a session."""
        session = await self.get(session_id)
        if not session:
            return None

        session.question_count += 1

        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def delete(self, session_id: str) -> bool:
        """Delete a session and its associated files."""
        session = await self.get(session_id)
        if not session:
            return False

        # Get profile name and delete filesystem storage
        profile_name = await self._get_session_profile_name(session_id)
        self.storage.delete_session(profile_name, session_id)

        await self.db.delete(session)
        await self.db.commit()
        return True

    async def get_active_sessions(self) -> list[InterviewSession]:
        """Get all active sessions (for recovery on startup)."""
        result = await self.db.execute(
            select(InterviewSession).where(
                InterviewSession.status.in_(
                    [SessionStatus.ACTIVE, SessionStatus.PAUSED]
                )
            )
        )
        return list(result.scalars().all())

    async def get_session_folder(self, session_id: str) -> str:
        """Get the filesystem path for a session's data."""
        profile_name = await self._get_session_profile_name(session_id)
        return str(self.storage.get_session_path(profile_name, session_id))

    async def get_audio_path(self, session_id: str) -> str:
        """Get the path for session audio recording."""
        profile_name = await self._get_session_profile_name(session_id)
        return str(self.storage.get_session_audio_path(profile_name, session_id))

    async def capture_video_frame(
        self, session_id: str, frame_data: bytes, frame_number: int = 0
    ) -> Optional[str]:
        """Capture a video frame for nonverbal analysis.

        Args:
            session_id: Session ID
            frame_data: Raw image bytes (JPEG/PNG)
            frame_number: Frame sequence number

        Returns:
            Snapshot ID if successful
        """
        session = await self.get(session_id)
        if not session or not session.video_enabled:
            return None

        if session.status != SessionStatus.ACTIVE:
            return None

        try:
            # Create snapshot record
            snapshot_id = str(uuid4())
            timestamp = datetime.now(UTC)

            # Get profile name and save frame to filesystem
            profile_name = await self._get_session_profile_name(session_id)
            snapshot_path = self.storage.save_session_snapshot(
                profile_name, session_id, snapshot_id, frame_data
            )

            # Create database record
            snapshot = VideoSnapshot(
                id=snapshot_id,
                session_id=session_id,
                timestamp=timestamp,
                file_path=str(snapshot_path),
                frame_number=frame_number,
            )
            self.db.add(snapshot)
            await self.db.commit()

            return snapshot_id

        except Exception as e:
            logger.error(f"Failed to capture video frame: {e}")
            return None

    async def get_session_snapshots(self, session_id: str) -> list[VideoSnapshot]:
        """Get all video snapshots for a session.

        Args:
            session_id: Session ID

        Returns:
            List of VideoSnapshot records
        """
        result = await self.db.execute(
            select(VideoSnapshot)
            .where(VideoSnapshot.session_id == session_id)
            .order_by(VideoSnapshot.frame_number)
        )
        return list(result.scalars().all())

    async def get_snapshot_paths(self, session_id: str) -> list[str]:
        """Get file paths for all session snapshots.

        Args:
            session_id: Session ID

        Returns:
            List of file paths
        """
        snapshots = await self.get_session_snapshots(session_id)
        return [s.file_path for s in snapshots]

    async def delete_session_snapshots(self, session_id: str) -> int:
        """Delete all snapshots for a session.

        Args:
            session_id: Session ID

        Returns:
            Number of snapshots deleted
        """
        snapshots = await self.get_session_snapshots(session_id)

        for snapshot in snapshots:
            # Delete file
            try:
                self.storage.delete_file(snapshot.file_path)
            except Exception as e:
                logger.warning(f"Failed to delete snapshot file: {e}")

            # Delete record
            await self.db.delete(snapshot)

        await self.db.commit()
        return len(snapshots)

    # Auto-save functionality (T146)

    async def _auto_save_loop(self, session_id: str) -> None:
        """Background task for auto-saving session state every 30 seconds."""
        try:
            while True:
                await asyncio.sleep(AUTO_SAVE_INTERVAL_SECONDS)

                session = await self.get(session_id)
                if not session or session.status not in (
                    SessionStatus.ACTIVE,
                    SessionStatus.PAUSED,
                ):
                    break

                await self._save_session_state(session_id)
                logger.debug(f"Auto-saved session {session_id}")

        except asyncio.CancelledError:
            # Final save on cancellation
            await self._save_session_state(session_id)
            logger.debug(f"Final save for session {session_id}")
        except Exception as e:
            logger.error(f"Auto-save error for session {session_id}: {e}")

    async def _save_session_state(self, session_id: str) -> None:
        """Save current session state to filesystem for recovery.

        Args:
            session_id: Session ID
        """
        try:
            session = await self.get(session_id)
            if not session:
                return

            # Get transcript
            result = await self.db.execute(
                select(SessionTranscript).where(
                    SessionTranscript.session_id == session_id
                )
            )
            transcript = result.scalar_one_or_none()

            # Build recovery state
            state = {
                "session_id": session_id,
                "profile_id": session.profile_id,
                "persona_id": session.persona_id,
                "job_description_id": session.job_description_id,
                "phase": session.phase.value if session.phase else None,
                "status": session.status.value if session.status else None,
                "question_count": session.question_count,
                "started_at": (
                    session.started_at.isoformat() if session.started_at else None
                ),
                "video_enabled": session.video_enabled,
                "duration_minutes": session.duration_minutes,
                "last_saved_at": datetime.now(UTC).isoformat(),
                "transcript_entries": transcript.entries if transcript else [],
            }

            # Save to filesystem under profile directory
            profile_name = await self._get_session_profile_name(session_id)
            recovery_path = self.storage.get_session_recovery_path(
                profile_name, session_id
            )
            recovery_path.parent.mkdir(parents=True, exist_ok=True)

            with open(recovery_path, "w") as f:
                json.dump(state, f, indent=2)

        except Exception as e:
            logger.error(f"Failed to save session state: {e}")

    def start_auto_save(self, session_id: str) -> None:
        """Start auto-save background task for a session.

        Args:
            session_id: Session ID
        """
        if session_id in self._auto_save_tasks:
            return

        task = asyncio.create_task(self._auto_save_loop(session_id))
        self._auto_save_tasks[session_id] = task
        logger.info(f"Started auto-save for session {session_id}")

    def stop_auto_save(self, session_id: str) -> None:
        """Stop auto-save background task for a session.

        Args:
            session_id: Session ID
        """
        task = self._auto_save_tasks.pop(session_id, None)
        if task:
            task.cancel()
            logger.info(f"Stopped auto-save for session {session_id}")

    # Session recovery (T147)

    async def get_recoverable_sessions(
        self, profile_id: Optional[str] = None
    ) -> list[SessionRecoveryInfo]:
        """Find sessions that can be recovered after crash/disconnect.

        Args:
            profile_id: Optional filter by profile

        Returns:
            List of recoverable session info
        """
        recoverable = []

        # Find sessions in active/paused state with profile names
        query = (
            select(InterviewSession, UserProfile.name)
            .join(UserProfile, InterviewSession.profile_id == UserProfile.id)
            .where(
                InterviewSession.status.in_(
                    [SessionStatus.ACTIVE, SessionStatus.PAUSED]
                )
            )
        )

        if profile_id:
            query = query.where(InterviewSession.profile_id == profile_id)

        result = await self.db.execute(query)
        rows = result.all()

        for session, profile_name in rows:
            # Check for recovery file
            recovery_path = self.storage.get_session_recovery_path(
                profile_name, session.id
            )
            last_saved_at = session.started_at

            if recovery_path.exists():
                try:
                    with open(recovery_path) as f:
                        state = json.load(f)
                    last_saved_at = datetime.fromisoformat(
                        state.get("last_saved_at", "")
                    )
                except Exception:
                    pass

            # Check for audio file
            audio_path = self.storage.get_session_audio_path(profile_name, session.id)
            has_audio = audio_path.exists()

            # Check for transcript
            transcript_result = await self.db.execute(
                select(SessionTranscript).where(
                    SessionTranscript.session_id == session.id
                )
            )
            transcript = transcript_result.scalar_one_or_none()
            has_transcript = (
                transcript is not None and len(transcript.entries or []) > 0
            )

            recoverable.append(
                SessionRecoveryInfo(
                    session_id=session.id,
                    profile_id=session.profile_id,
                    started_at=session.started_at,
                    last_saved_at=last_saved_at,
                    question_count=session.question_count,
                    phase=session.phase,
                    has_audio=has_audio,
                    has_transcript=has_transcript,
                )
            )

        return recoverable

    async def recover_session(self, session_id: str) -> Optional[InterviewSession]:
        """Attempt to recover a session from saved state.

        Args:
            session_id: Session ID to recover

        Returns:
            Recovered session or None
        """
        session = await self.get(session_id)
        if not session:
            return None

        # Get profile name and check for recovery file
        profile_name = await self._get_session_profile_name(session_id)
        recovery_path = self.storage.get_session_recovery_path(profile_name, session_id)

        if recovery_path.exists():
            try:
                with open(recovery_path) as f:
                    state = json.load(f)

                # Restore transcript if available
                if state.get("transcript_entries"):
                    result = await self.db.execute(
                        select(SessionTranscript).where(
                            SessionTranscript.session_id == session_id
                        )
                    )
                    transcript = result.scalar_one_or_none()

                    if transcript:
                        transcript.entries = state["transcript_entries"]
                        await self.db.commit()

                logger.info(f"Recovered session {session_id} from saved state")

            except Exception as e:
                logger.error(f"Failed to recover session state: {e}")

        # Resume the session
        session.status = SessionStatus.PAUSED
        await self.db.commit()
        await self.db.refresh(session)

        return session

    async def cleanup_recovery_file(self, session_id: str) -> None:
        """Remove recovery file after session ends normally.

        Args:
            session_id: Session ID
        """
        try:
            profile_name = await self._get_session_profile_name(session_id)
            recovery_path = self.storage.get_session_recovery_path(
                profile_name, session_id
            )
            if recovery_path.exists():
                recovery_path.unlink()
        except Exception as e:
            logger.warning(f"Failed to cleanup recovery file: {e}")
