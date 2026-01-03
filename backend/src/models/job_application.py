"""JobApplication model for tracking job search applications."""

from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import JSON, ForeignKey, String, Text, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from .job_description import JobDescription
    from .user_profile import UserProfile


class ApplicationStatus(str, Enum):
    """Status of a job application."""

    SAVED = "saved"
    APPLIED = "applied"
    SCREENING = "screening"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"
    GHOSTED = "ghosted"


class JobApplication(Base, UUIDMixin, TimestampMixin):
    """
    Represents a job application being tracked by the user.

    Tracks the full lifecycle of a job application from saved to final outcome.
    Can optionally be linked to a JobDescription for skill matching and interview prep.
    """

    __tablename__ = "job_applications"

    # Foreign key to profile
    profile_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Optional link to job description (for skill matching, tailored resume, etc.)
    job_description_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("job_descriptions.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Core application info
    company: Mapped[str] = mapped_column(String(200), nullable=False)
    company_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    role: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default=ApplicationStatus.SAVED.value
    )

    # Application details
    applied_date: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # ISO date string
    source: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # LinkedIn, Company Site, Referral, etc.
    location: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    salary_range: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    salary_expectations: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    job_posting_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Contact info
    contact_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    contact_email: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    # Notes
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Activity log - array of activity objects
    # Each activity: { id, date, type, description }
    activities: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)

    # Relationships
    profile: Mapped["UserProfile"] = relationship(
        "UserProfile",
        back_populates="job_applications",
    )
    job_description: Mapped[Optional["JobDescription"]] = relationship(
        "JobDescription",
        foreign_keys=[job_description_id],
    )

    def __repr__(self) -> str:
        return f"<JobApplication(id={self.id}, company={self.company}, role={self.role}, status={self.status})>"

    def to_dict(self) -> dict:
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "profile_id": self.profile_id,
            "job_description_id": self.job_description_id,
            "company": self.company,
            "company_url": self.company_url,
            "role": self.role,
            "status": self.status,
            "applied_date": self.applied_date,
            "source": self.source,
            "location": self.location,
            "salary_range": self.salary_range,
            "salary_expectations": self.salary_expectations,
            "job_posting_url": self.job_posting_url,
            "contact_name": self.contact_name,
            "contact_email": self.contact_email,
            "notes": self.notes,
            "activities": self.activities,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
