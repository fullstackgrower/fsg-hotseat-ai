"""Database models for Hotseat AI."""

from .base import Base, TimestampMixin, UUIDMixin, generate_uuid, model_to_dict
from .job_description import JobDescription, SeniorityLevel
from .persona import Gender, InterviewerPersona, InterviewMode, DEFAULT_PERSONAS, TEMPLATE_PERSONAS
from .report import PerformanceReport
from .session import InterviewSession, SessionPhase, SessionStatus
from .snapshot import VideoSnapshot
from .transcript import SessionTranscript
from .user_profile import UserProfile

__all__ = [
    # Base
    "Base",
    "TimestampMixin",
    "UUIDMixin",
    "generate_uuid",
    "model_to_dict",
    # Models
    "UserProfile",
    "InterviewerPersona",
    "InterviewSession",
    "PerformanceReport",
    "JobDescription",
    "SessionTranscript",
    "VideoSnapshot",
    # Enums
    "Gender",
    "InterviewMode",
    "SessionPhase",
    "SessionStatus",
    "SeniorityLevel",
    # Data
    "DEFAULT_PERSONAS",
    "TEMPLATE_PERSONAS",
]
