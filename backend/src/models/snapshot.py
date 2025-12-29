"""VideoSnapshot model for body language analysis captures."""

from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from .session import InterviewSession


class VideoSnapshot(Base, UUIDMixin, TimestampMixin):
    """
    Periodic video captures for body language analysis.
    Captures taken every 5-10 seconds during session.
    """

    __tablename__ = "video_snapshots"

    # Foreign key to session
    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Frame number in sequence
    frame_number: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Capture timestamp within session (milliseconds from session start)
    timestamp_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Path to snapshot image file
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)

    # MediaPipe analysis output (optional, JSON)
    analysis_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Relationship
    session: Mapped["InterviewSession"] = relationship(
        "InterviewSession",
        back_populates="snapshots",
    )

    def __repr__(self) -> str:
        return f"<VideoSnapshot(id={self.id}, timestamp_ms={self.timestamp_ms})>"

    @property
    def has_analysis(self) -> bool:
        """Check if analysis has been performed."""
        return self.analysis_result is not None

    @property
    def eye_contact(self) -> Optional[bool]:
        """Check if eye contact was detected."""
        if self.analysis_result:
            return self.analysis_result.get("eye_contact")
        return None

    @property
    def gaze_deviation_degrees(self) -> Optional[float]:
        """Get gaze deviation from camera center."""
        if self.analysis_result:
            return self.analysis_result.get("gaze_deviation_degrees")
        return None

    @property
    def head_pose(self) -> Optional[dict]:
        """Get head pose (pitch, yaw, roll)."""
        if self.analysis_result:
            return self.analysis_result.get("head_pose")
        return None

    @property
    def hand_visibility(self) -> Optional[str]:
        """Get hand visibility status."""
        if self.analysis_result:
            return self.analysis_result.get("hand_visibility")
        return None

    @property
    def timestamp_formatted(self) -> str:
        """Format timestamp as MM:SS."""
        minutes = self.timestamp_ms // 60000
        seconds = (self.timestamp_ms % 60000) // 1000
        return f"{minutes:02d}:{seconds:02d}"

    def is_looking_at_camera(self, threshold_degrees: float = 10.0) -> bool:
        """Check if person is looking at camera within threshold."""
        deviation = self.gaze_deviation_degrees
        if deviation is None:
            return False
        return abs(deviation) <= threshold_degrees
