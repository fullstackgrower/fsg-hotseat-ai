"""InterviewSession model for interview practice sessions."""

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from .job_description import JobDescription
    from .persona import InterviewerPersona
    from .report import PerformanceReport
    from .snapshot import VideoSnapshot
    from .transcript import SessionTranscript
    from .user_profile import UserProfile


class SessionPhase(str, Enum):
    """Phases of an interview session."""

    GREETING = "greeting"
    INTRODUCTION = "introduction"  # Interviewer intro + candidate intro
    QA = "qa"
    CANDIDATE_QUESTIONS = "candidate_questions"  # Candidate asks questions
    CLOSING = "closing"
    COMPLETED = "completed"


class SessionStatus(str, Enum):
    """Status of an interview session."""

    CREATED = "created"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class InterviewSession(Base, UUIDMixin, TimestampMixin):
    """
    A single practice interview instance.
    Tracks the full lifecycle from start to report generation.
    """

    __tablename__ = "interview_sessions"

    # Foreign keys
    profile_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    persona_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("interviewer_personas.id", ondelete="SET NULL"),
        nullable=False,
    )
    job_description_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("job_descriptions.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Session folder (timestamp format: YYYY-MM-DD_HHMMSS)
    session_folder: Mapped[str] = mapped_column(String(500), nullable=False)

    # Duration settings
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    actual_duration_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Question tracking
    question_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Question generation config (for skill-based question generation)
    gap_question_tone: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        default="growth",  # "growth" | "situational" | "skip"
    )
    question_distribution: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        default="balanced",  # "balanced" | "match_heavy" | "resume_heavy"
    )

    # Target role for the interview (e.g., "software_engineer", "product_manager")
    # Used for generating role-appropriate questions when no JD is provided
    target_role: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )

    # Grading scale: relaxed, normal, critical
    grading_scale: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        default="normal",
    )

    # Interview mode: quick_start, targeted, or random
    interview_mode: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        default="quick_start",
    )

    # Custom question type weights (JSON string)
    question_type_weights: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )

    # Session state
    phase: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=SessionPhase.GREETING.value,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=SessionStatus.ACTIVE.value,
    )

    # Recording path
    audio_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Timestamps
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    profile: Mapped["UserProfile"] = relationship(
        "UserProfile",
        back_populates="sessions",
    )
    persona: Mapped["InterviewerPersona"] = relationship(
        "InterviewerPersona",
        back_populates="sessions",
    )
    job_description: Mapped[Optional["JobDescription"]] = relationship(
        "JobDescription",
        back_populates="sessions",
    )
    report: Mapped[Optional["PerformanceReport"]] = relationship(
        "PerformanceReport",
        back_populates="session",
        uselist=False,
        cascade="all, delete-orphan",
    )
    transcript: Mapped[Optional["SessionTranscript"]] = relationship(
        "SessionTranscript",
        back_populates="session",
        uselist=False,
        cascade="all, delete-orphan",
    )
    snapshots: Mapped[list["VideoSnapshot"]] = relationship(
        "VideoSnapshot",
        back_populates="session",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<InterviewSession(id={self.id}, status={self.status}, phase={self.phase})>"

    @property
    def is_active(self) -> bool:
        """Check if session is currently active."""
        return self.status == SessionStatus.ACTIVE.value

    @property
    def is_paused(self) -> bool:
        """Check if session is paused."""
        return self.status == SessionStatus.PAUSED.value

    @property
    def is_completed(self) -> bool:
        """Check if session has completed."""
        return self.status == SessionStatus.COMPLETED.value

    @property
    def remaining_seconds(self) -> int:
        """Calculate remaining time in seconds."""
        if self.actual_duration_seconds is None:
            return self.duration_minutes * 60
        return max(0, (self.duration_minutes * 60) - self.actual_duration_seconds)

    def can_transition_to(self, new_status: SessionStatus) -> bool:
        """Check if status transition is valid."""
        valid_transitions = {
            SessionStatus.CREATED: [SessionStatus.ACTIVE, SessionStatus.ABANDONED],
            SessionStatus.ACTIVE: [SessionStatus.PAUSED, SessionStatus.COMPLETED, SessionStatus.ABANDONED],
            SessionStatus.PAUSED: [SessionStatus.ACTIVE, SessionStatus.ABANDONED],
            SessionStatus.COMPLETED: [],
            SessionStatus.ABANDONED: [],
        }
        current = SessionStatus(self.status)
        return new_status in valid_transitions.get(current, [])
