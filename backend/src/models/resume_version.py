"""ResumeVersion model for storing multiple resume versions per profile."""

from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import JSON, Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from .job_description import JobDescription
    from .user_profile import UserProfile


class ResumeSource(str, Enum):
    """Source of the resume version."""

    UPLOADED = "uploaded"  # User uploaded a file
    PASTED = "pasted"  # User pasted text
    ATS_OPTIMIZED = "ats_optimized"  # Generated from ATS optimization
    TAILORED = "tailored"  # Generated from "Tailor for Job"


class ResumeVersion(Base, UUIDMixin, TimestampMixin):
    """
    Represents a single version of a resume for a profile.

    Enables version history and tracking of optimized resumes.
    A profile can have multiple versions, but only one is marked as default.
    """

    __tablename__ = "resume_versions"

    # Foreign key to profile
    profile_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Version metadata
    name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )  # e.g., "Original", "ATS Optimized v1"
    source: Mapped[str] = mapped_column(
        String(50), nullable=False, default=ResumeSource.UPLOADED.value
    )
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Optional reference to job description (for tailored resumes)
    job_description_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("job_descriptions.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Resume content
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)

    # File storage path (relative to profile's resumes directory)
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Original filename (if uploaded)
    original_filename: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Parsed/cached resume data (same structure as current resume_data_cache)
    parsed_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Extracted skills (for quick access without parsing full data)
    extracted_skills: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)

    # Relationships
    profile: Mapped["UserProfile"] = relationship(
        "UserProfile",
        back_populates="resume_versions",
    )
    job_description: Mapped[Optional["JobDescription"]] = relationship(
        "JobDescription",
        foreign_keys=[job_description_id],
    )

    def __repr__(self) -> str:
        return f"<ResumeVersion(id={self.id}, name={self.name}, source={self.source}, is_default={self.is_default})>"

    def to_dict(self) -> dict:
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "profile_id": self.profile_id,
            "name": self.name,
            "source": self.source,
            "is_default": self.is_default,
            "job_description_id": self.job_description_id,
            "raw_text": self.raw_text,
            "file_path": self.file_path,
            "original_filename": self.original_filename,
            "parsed_data": self.parsed_data,
            "extracted_skills": self.extracted_skills,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
