"""Database models for HotSeatAI."""

from .base import Base, TimestampMixin, UUIDMixin, generate_uuid, model_to_dict
from .job_application import ApplicationStatus, JobApplication
from .job_description import JobDescription, SeniorityLevel
from .persona import (
    DEFAULT_PERSONAS,
    TEMPLATE_PERSONAS,
    Gender,
    InterviewerPersona,
    InterviewMode,
)
from .report import PerformanceReport
from .resume_version import ResumeSource, ResumeVersion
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
    "JobApplication",
    "SessionTranscript",
    "VideoSnapshot",
    "ResumeVersion",
    # Enums
    "Gender",
    "InterviewMode",
    "SessionPhase",
    "SessionStatus",
    "SeniorityLevel",
    "ResumeSource",
    "ApplicationStatus",
    # Data
    "DEFAULT_PERSONAS",
    "TEMPLATE_PERSONAS",
]
