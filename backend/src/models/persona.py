"""InterviewerPersona model for interviewer representations."""

from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from .session import InterviewSession
    from .user_profile import UserProfile


class Gender(str, Enum):
    """Gender options for interviewer personas."""

    MALE = "male"
    FEMALE = "female"
    NEUTRAL = "neutral"


class InterviewerPersona(Base, UUIDMixin, TimestampMixin):
    """
    Configurable representation of the interviewer.
    Each profile can have multiple personas.
    """

    __tablename__ = "interviewer_personas"

    # Interviewer display name
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    # Gender for voice selection
    gender: Mapped[str] = mapped_column(String(20), nullable=False, default=Gender.NEUTRAL.value)

    # Professional title (e.g., "Sr. VP of Engineering")
    role: Mapped[str] = mapped_column(String(200), nullable=False)

    # Path to custom avatar image (optional)
    avatar_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Piper TTS voice model name
    voice_model: Mapped[str] = mapped_column(String(100), nullable=False)

    # Foreign key to owning profile
    profile_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Relationships
    profile: Mapped["UserProfile"] = relationship(
        "UserProfile",
        back_populates="personas",
    )
    sessions: Mapped[list["InterviewSession"]] = relationship(
        "InterviewSession",
        back_populates="persona",
    )

    def __repr__(self) -> str:
        return f"<InterviewerPersona(id={self.id}, name={self.name}, role={self.role})>"

    @property
    def is_male(self) -> bool:
        """Check if persona is male."""
        return self.gender == Gender.MALE.value

    @property
    def is_female(self) -> bool:
        """Check if persona is female."""
        return self.gender == Gender.FEMALE.value


# Default personas to seed on first run
DEFAULT_PERSONAS = [
    {
        "name": "Jessica Chen",
        "gender": Gender.FEMALE.value,
        "role": "Senior Director of Engineering",
        "voice_model": "en_US-amy-medium",
    },
    {
        "name": "Michael Torres",
        "gender": Gender.MALE.value,
        "role": "VP of Product",
        "voice_model": "en_US-joe-medium",
    },
    {
        "name": "Sarah Johnson",
        "gender": Gender.FEMALE.value,
        "role": "HR Manager",
        "voice_model": "en_US-amy-medium",
    },
]
