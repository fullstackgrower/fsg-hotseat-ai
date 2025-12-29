"""JobDescription model for analyzed job postings."""

from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from .session import InterviewSession
    from .user_profile import UserProfile


class SeniorityLevel(str, Enum):
    """Seniority levels for job descriptions."""

    ENTRY = "entry"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    EXECUTIVE = "executive"


class JobDescription(Base, UUIDMixin, TimestampMixin):
    """
    Analyzed job posting text.
    Used to generate role-specific interview questions.
    """

    __tablename__ = "job_descriptions"

    # Foreign key to owning profile
    profile_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Original pasted JD text
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)

    # Extracted metadata
    title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    company: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    seniority_level: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # Parsed requirements (JSON structure)
    extracted_requirements: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    # Identified skill keywords (JSON array)
    key_skills: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    # Generated question categories (JSON array)
    question_themes: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    # Cached skill match analysis (per resume version)
    # JSON structure: { "resume_hash": str, "matched_skills": [], "match_percentage": float, ... }
    skill_match_cache: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        default=None,
    )

    # Relationships
    profile: Mapped["UserProfile"] = relationship(
        "UserProfile",
        back_populates="job_descriptions",
    )
    sessions: Mapped[list["InterviewSession"]] = relationship(
        "InterviewSession",
        back_populates="job_description",
    )

    def __repr__(self) -> str:
        return f"<JobDescription(id={self.id}, title={self.title})>"

    @property
    def required_skills(self) -> list[str]:
        """Get required skills from extracted requirements."""
        return self.extracted_requirements.get("required", [])

    @property
    def preferred_skills(self) -> list[str]:
        """Get preferred skills from extracted requirements."""
        return self.extracted_requirements.get("preferred", [])

    @property
    def responsibilities(self) -> list[str]:
        """Get responsibilities from extracted requirements."""
        return self.extracted_requirements.get("responsibilities", [])

    @property
    def display_title(self) -> str:
        """Get display title with company if available."""
        if self.company and self.title:
            return f"{self.title} at {self.company}"
        return self.title or "Untitled Position"

    def matches_resume_skills(self, resume_skills: list[str]) -> dict:
        """Calculate skill match between JD and resume."""
        if not resume_skills:
            return {"matched": [], "missing": self.key_skills, "match_percentage": 0}

        resume_skills_lower = [s.lower() for s in resume_skills]
        matched = []
        missing = []

        for skill in self.key_skills:
            if skill.lower() in resume_skills_lower:
                matched.append(skill)
            else:
                missing.append(skill)

        match_pct = (len(matched) / len(self.key_skills) * 100) if self.key_skills else 0

        return {
            "matched": matched,
            "missing": missing,
            "match_percentage": round(match_pct, 1),
        }
