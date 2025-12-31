"""InterviewerPersona model for interviewer representations."""

from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, ForeignKey, String, Text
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


class InterviewMode(str, Enum):
    """Interview session modes."""

    QUICK_START = "quick_start"  # Use template persona
    TARGETED = "targeted"  # Custom persona with real interviewer details
    RANDOM = "random"  # Random persona and question style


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

    # Company name (for targeted mode)
    company: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    # Whether this is a template persona (vs custom/targeted)
    is_template: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Additional notes about interviewing style (for question generation context)
    style_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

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


# Quick-start template personas organized by category
# These are used for the "Quick Start" interview mode
# Names are matched to voice models: joe=male voice, amy=female voice
TEMPLATE_PERSONAS = {
    "engineering": [
        {
            "name": "Michael",  # Male name for joe voice
            "gender": Gender.MALE.value,
            "role": "Engineering Manager",
            "voice_model": "en_US-joe-medium",
            "is_template": True,
            "style_notes": "Focus on technical depth, system design, and team collaboration",
        },
        {
            "name": "Sarah",  # Female name for amy voice
            "gender": Gender.FEMALE.value,
            "role": "Senior Staff Engineer",
            "voice_model": "en_US-amy-medium",
            "is_template": True,
            "style_notes": "Deep technical questions, code review discussions, architecture decisions",
        },
    ],
    "product": [
        {
            "name": "Emily",  # Female name for amy voice
            "gender": Gender.FEMALE.value,
            "role": "Senior Product Manager",
            "voice_model": "en_US-amy-medium",
            "is_template": True,
            "style_notes": "Product sense, prioritization, stakeholder management, metrics",
        },
    ],
    "hr": [
        {
            "name": "Jessica",  # Female name for amy voice
            "gender": Gender.FEMALE.value,
            "role": "Technical Recruiter",
            "voice_model": "en_US-amy-medium",
            "is_template": True,
            "style_notes": "Cultural fit, behavioral questions, career goals, salary expectations",
        },
        {
            "name": "David",  # Male name for joe voice
            "gender": Gender.MALE.value,
            "role": "HR Business Partner",
            "voice_model": "en_US-joe-medium",
            "is_template": True,
            "style_notes": "Values alignment, conflict resolution, leadership potential",
        },
    ],
    "executive": [
        {
            "name": "James",  # Male name for joe voice
            "gender": Gender.MALE.value,
            "role": "VP of Engineering",
            "voice_model": "en_US-joe-medium",
            "is_template": True,
            "style_notes": "Strategic thinking, leadership vision, organizational impact",
        },
        {
            "name": "Robert",  # Male name for joe voice
            "gender": Gender.MALE.value,
            "role": "Chief Technology Officer",
            "voice_model": "en_US-joe-medium",
            "is_template": True,
            "style_notes": "Technology vision, business alignment, executive presence",
        },
    ],
    "design": [
        {
            "name": "Rachel",  # Female name for amy voice
            "gender": Gender.FEMALE.value,
            "role": "Head of Design",
            "voice_model": "en_US-amy-medium",
            "is_template": True,
            "style_notes": "Design process, user empathy, cross-functional collaboration",
        },
    ],
    "data": [
        {
            "name": "Amanda",  # Female name for amy voice
            "gender": Gender.FEMALE.value,
            "role": "Director of Data Science",
            "voice_model": "en_US-amy-medium",
            "is_template": True,
            "style_notes": "Statistical thinking, ML systems, business impact of data",
        },
    ],
    "healthcare": [
        {
            "name": "Dr. Patricia",  # Female name for amy voice
            "gender": Gender.FEMALE.value,
            "role": "Chief Medical Officer",
            "voice_model": "en_US-amy-medium",
            "is_template": True,
            "style_notes": "Clinical competency, patient care, medical ethics, team collaboration",
        },
        {
            "name": "Thomas",  # Male name for joe voice
            "gender": Gender.MALE.value,
            "role": "Hospital Administrator",
            "voice_model": "en_US-joe-medium",
            "is_template": True,
            "style_notes": "Healthcare operations, regulatory compliance, budget management",
        },
    ],
    "finance": [
        {
            "name": "William",  # Male name for joe voice
            "gender": Gender.MALE.value,
            "role": "Managing Director",
            "voice_model": "en_US-joe-medium",
            "is_template": True,
            "style_notes": "Financial analysis, deal experience, market knowledge, attention to detail",
        },
        {
            "name": "Catherine",  # Female name for amy voice
            "gender": Gender.FEMALE.value,
            "role": "VP of Finance",
            "voice_model": "en_US-amy-medium",
            "is_template": True,
            "style_notes": "Financial planning, risk management, strategic thinking",
        },
    ],
    "retail": [
        {
            "name": "Jennifer",  # Female name for amy voice
            "gender": Gender.FEMALE.value,
            "role": "Regional Manager",
            "voice_model": "en_US-amy-medium",
            "is_template": True,
            "style_notes": "Sales performance, customer service, team leadership, P&L management",
        },
        {
            "name": "Marcus",  # Male name for joe voice
            "gender": Gender.MALE.value,
            "role": "Director of Operations",
            "voice_model": "en_US-joe-medium",
            "is_template": True,
            "style_notes": "Store operations, inventory management, process improvement",
        },
    ],
    "hospitality": [
        {
            "name": "Elizabeth",  # Female name for amy voice
            "gender": Gender.FEMALE.value,
            "role": "Hotel General Manager",
            "voice_model": "en_US-amy-medium",
            "is_template": True,
            "style_notes": "Guest experience, service excellence, staff management, revenue optimization",
        },
        {
            "name": "Anthony",  # Male name for joe voice
            "gender": Gender.MALE.value,
            "role": "Food & Beverage Director",
            "voice_model": "en_US-joe-medium",
            "is_template": True,
            "style_notes": "Restaurant operations, quality standards, cost control, guest satisfaction",
        },
    ],
    "legal": [
        {
            "name": "Margaret",  # Female name for amy voice
            "gender": Gender.FEMALE.value,
            "role": "General Counsel",
            "voice_model": "en_US-amy-medium",
            "is_template": True,
            "style_notes": "Legal reasoning, risk assessment, contract negotiation, regulatory compliance",
        },
        {
            "name": "Richard",  # Male name for joe voice
            "gender": Gender.MALE.value,
            "role": "Senior Partner",
            "voice_model": "en_US-joe-medium",
            "is_template": True,
            "style_notes": "Case analysis, client management, legal strategy, attention to detail",
        },
    ],
}

# Flatten for easy iteration
DEFAULT_PERSONAS = []
for category, personas in TEMPLATE_PERSONAS.items():
    for persona in personas:
        DEFAULT_PERSONAS.append({**persona, "category": category})
