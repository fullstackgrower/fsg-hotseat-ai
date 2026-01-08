"""Snapshot capture service for periodic video frame capture."""

import asyncio
import base64
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import InterviewSession, UserProfile, VideoSnapshot
from ..storage.filesystem import storage as fs_storage

logger = logging.getLogger(__name__)


@dataclass
class CapturedSnapshot:
    """Captured snapshot data."""

    id: str
    session_id: str
    timestamp_ms: int
    file_path: str
    frame_number: int


class SnapshotCapture:
    """Service for capturing and storing video snapshots during interviews."""

    def __init__(
        self,
        db: AsyncSession,
        capture_interval_seconds: float = 5.0,
        max_snapshots_per_session: int = 100,
    ):
        """Initialize snapshot capture service.

        Args:
            db: Database session
            capture_interval_seconds: Seconds between captures
            max_snapshots_per_session: Maximum snapshots to store per session
        """
        self.db = db
        self.capture_interval = capture_interval_seconds
        self.max_snapshots = max_snapshots_per_session
        self._capture_task: Optional[asyncio.Task] = None
        self._is_capturing = False
        self._frame_number = 0
        self._current_session_id: Optional[str] = None
        self._current_profile_name: Optional[str] = None
        self._session_start_time: Optional[datetime] = None

    async def start_capture(self, session_id: str) -> bool:
        """Start periodic snapshot capture for a session.

        Args:
            session_id: Interview session ID

        Returns:
            True if capture started successfully
        """
        if self._is_capturing:
            logger.warning("Snapshot capture already in progress")
            return False

        # Verify session exists and get profile name
        result = await self.db.execute(
            select(InterviewSession).where(InterviewSession.id == session_id)
        )
        session = result.scalar_one_or_none()
        if not session:
            logger.error(f"Session not found: {session_id}")
            return False

        # Get profile name for storage path
        profile_result = await self.db.execute(
            select(UserProfile.name).where(UserProfile.id == session.profile_id)
        )
        profile_name = profile_result.scalar_one_or_none()
        if not profile_name:
            logger.error(f"Profile not found for session: {session_id}")
            return False

        self._current_session_id = session_id
        self._current_profile_name = profile_name
        self._frame_number = 0
        self._is_capturing = True
        self._session_start_time = datetime.utcnow()

        logger.info(f"Started snapshot capture for session {session_id}")
        return True

    async def stop_capture(self) -> int:
        """Stop snapshot capture.

        Returns:
            Number of snapshots captured
        """
        self._is_capturing = False
        if self._capture_task and not self._capture_task.done():
            self._capture_task.cancel()
            try:
                await self._capture_task
            except asyncio.CancelledError:
                pass

        captured = self._frame_number
        self._current_session_id = None
        self._current_profile_name = None
        self._frame_number = 0
        self._session_start_time = None

        logger.info(f"Stopped snapshot capture, captured {captured} frames")
        return captured

    async def capture_frame(self, frame_data: bytes) -> Optional[CapturedSnapshot]:
        """Capture a single video frame.

        Args:
            frame_data: Raw frame data (JPEG or PNG bytes)

        Returns:
            CapturedSnapshot if successful, None otherwise
        """
        if (
            not self._is_capturing
            or not self._current_session_id
            or not self._current_profile_name
        ):
            return None

        if self._frame_number >= self.max_snapshots:
            logger.warning(f"Max snapshots ({self.max_snapshots}) reached")
            return None

        try:
            # Generate snapshot ID and path
            snapshot_id = str(uuid4())
            now = datetime.utcnow()

            # Calculate timestamp in milliseconds from session start
            if self._session_start_time:
                delta = now - self._session_start_time
                timestamp_ms = int(delta.total_seconds() * 1000)
            else:
                # Fallback: estimate from frame number (5 second intervals)
                timestamp_ms = self._frame_number * 5000

            # Save frame using profile-based storage
            snapshot_name = f"frame_{self._frame_number:04d}"
            file_path = fs_storage.save_session_snapshot(
                self._current_profile_name,
                self._current_session_id,
                snapshot_name,
                frame_data,
            )

            # Create database record
            snapshot = VideoSnapshot(
                id=snapshot_id,
                session_id=self._current_session_id,
                timestamp_ms=timestamp_ms,
                file_path=str(file_path),
                frame_number=self._frame_number,
            )
            self.db.add(snapshot)
            await self.db.commit()

            self._frame_number += 1

            return CapturedSnapshot(
                id=snapshot_id,
                session_id=self._current_session_id,
                timestamp_ms=timestamp_ms,
                file_path=str(file_path),
                frame_number=self._frame_number - 1,
            )

        except Exception as e:
            logger.error(f"Failed to capture frame: {e}")
            return None

    async def capture_base64_frame(
        self, base64_data: str
    ) -> Optional[CapturedSnapshot]:
        """Capture a frame from base64-encoded data.

        Args:
            base64_data: Base64-encoded image data (with or without data URL prefix)

        Returns:
            CapturedSnapshot if successful
        """
        try:
            # Remove data URL prefix if present
            if "," in base64_data:
                base64_data = base64_data.split(",", 1)[1]

            frame_bytes = base64.b64decode(base64_data)
            return await self.capture_frame(frame_bytes)

        except Exception as e:
            logger.error(f"Failed to decode base64 frame: {e}")
            return None

    async def get_session_snapshots(self, session_id: str) -> list[VideoSnapshot]:
        """Get all snapshots for a session.

        Args:
            session_id: Interview session ID

        Returns:
            List of VideoSnapshot records
        """
        result = await self.db.execute(
            select(VideoSnapshot)
            .where(VideoSnapshot.session_id == session_id)
            .order_by(VideoSnapshot.frame_number)
        )
        return list(result.scalars().all())

    async def delete_session_snapshots(self, session_id: str) -> int:
        """Delete all snapshots for a session.

        Args:
            session_id: Interview session ID

        Returns:
            Number of snapshots deleted
        """
        snapshots = await self.get_session_snapshots(session_id)

        for snapshot in snapshots:
            # Delete file
            try:
                file_path = Path(snapshot.file_path)
                if file_path.exists():
                    file_path.unlink()
            except Exception as e:
                logger.warning(f"Failed to delete snapshot file: {e}")

            # Delete record
            await self.db.delete(snapshot)

        await self.db.commit()

        # Note: Session directory cleanup is handled by session deletion
        # No need to manually clean up snapshot dir here since it's under
        # the session folder which gets deleted when session is deleted

        return len(snapshots)

    @property
    def is_capturing(self) -> bool:
        """Check if capture is active."""
        return self._is_capturing

    @property
    def frame_count(self) -> int:
        """Get current frame count."""
        return self._frame_number
