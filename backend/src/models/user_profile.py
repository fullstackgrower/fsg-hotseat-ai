"""UserProfile model for candidate profiles."""

from typing import TYPE_CHECKING, Optional

from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from .job_application import JobApplication
    from .job_description import JobDescription
    from .persona import InterviewerPersona
    from .resume_version import ResumeVersion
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

    # Enhanced resume data (cached full parsed resume)
    # This stores the complete ResumeData.to_dict() for efficient reuse
    resume_data_cache: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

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
    resume_versions: Mapped[list["ResumeVersion"]] = relationship(
        "ResumeVersion",
        back_populates="profile",
        cascade="all, delete-orphan",
        order_by="ResumeVersion.created_at.desc()",
    )
    job_applications: Mapped[list["JobApplication"]] = relationship(
        "JobApplication",
        back_populates="profile",
        cascade="all, delete-orphan",
        order_by="JobApplication.updated_at.desc()",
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
    def default_grading_scale(self) -> str:
        """Get default grading scale from preferences."""
        return self.preferences.get("default_grading_scale", "normal")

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

    @property
    def resume_title_tag(self) -> Optional[str]:
        """Get professional title tag for resume (e.g., 'Cloud Security Leader')."""
        return self.preferences.get("resume_title_tag")

    @property
    def resume_max_pages(self) -> int:
        """Get maximum PDF pages for resume (default 2)."""
        return self.preferences.get("resume_max_pages", 2)

    @property
    def eye_contact_threshold(self) -> float:
        """Get eye contact detection threshold (default 0.35)."""
        return self.preferences.get("eye_contact_threshold", 0.35)

    @property
    def face_detection_confidence(self) -> float:
        """Get face detection confidence threshold (default 0.4)."""
        return self.preferences.get("face_detection_confidence", 0.4)

    @property
    def has_cached_resume(self) -> bool:
        """Check if we have cached resume data."""
        return self.resume_data_cache is not None and len(self.resume_data_cache) > 0

    def get_enhanced_skills(self) -> list[dict]:
        """Get enhanced skills from cached resume data."""
        if not self.resume_data_cache:
            return []
        return self.resume_data_cache.get("enhanced_skills", [])

    def get_key_achievements(self) -> list[dict]:
        """Get key achievements from cached resume data."""
        if not self.resume_data_cache:
            return []
        return self.resume_data_cache.get("key_achievements", [])

    def get_detected_industry(self) -> Optional[str]:
        """Get detected industry from cached resume data."""
        if not self.resume_data_cache:
            return None
        return self.resume_data_cache.get("detected_industry")

    def get_experience_level(self) -> Optional[str]:
        """Get experience level from cached resume data."""
        if not self.resume_data_cache:
            return None
        return self.resume_data_cache.get("experience_level")

    @property
    def default_resume_version(self) -> Optional["ResumeVersion"]:
        """Get the default resume version."""
        for version in self.resume_versions:
            if version.is_default:
                return version
        return None
