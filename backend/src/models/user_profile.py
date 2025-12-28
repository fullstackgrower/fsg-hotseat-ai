"""UserProfile model for candidate profiles."""

from typing import TYPE_CHECKING, Optional

from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from .job_description import JobDescription
    from .persona import InterviewerPersona
    from .session import InterviewSession


class UserProfile(Base, UUIDMixin, TimestampMixin):
    """
    Represents a candidate practicing interviews.
    Multiple profiles can exist per installation.
    """

    __tablename__ = "user_profiles"

    # Display name for profile selection (unique per installation)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)

    # Resume data (optional)
    resume_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resume_skills: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)

    # User preferences (JSON with defaults)
    preferences: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
        server_default="{}",
    )

    # Custom storage location if set
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)

    # Relationships
    personas: Mapped[list["InterviewerPersona"]] = relationship(
        "InterviewerPersona",
        back_populates="profile",
        cascade="all, delete-orphan",
    )
    sessions: Mapped[list["InterviewSession"]] = relationship(
        "InterviewSession",
        back_populates="profile",
        cascade="all, delete-orphan",
    )
    job_descriptions: Mapped[list["JobDescription"]] = relationship(
        "JobDescription",
        back_populates="profile",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<UserProfile(id={self.id}, name={self.name})>"

    @property
    def default_duration_minutes(self) -> int:
        """Get default session duration from preferences."""
        return self.preferences.get("default_duration_minutes", 30)

    @property
    def default_persona_id(self) -> Optional[str]:
        """Get default persona ID from preferences."""
        return self.preferences.get("default_persona_id")

    @property
    def video_enabled(self) -> bool:
        """Check if video is enabled by default."""
        return self.preferences.get("video_enabled", True)

    @property
    def theme(self) -> str:
        """Get UI theme preference."""
        return self.preferences.get("theme", "light")

    @property
    def auto_save_interval_seconds(self) -> int:
        """Get auto-save interval in seconds."""
        return self.preferences.get("auto_save_interval_seconds", 30)
