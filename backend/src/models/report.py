"""PerformanceReport model for session analysis results."""

from dataclasses import dataclass, asdict, field
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, UUIDMixin

if TYPE_CHECKING:
    from .session import InterviewSession


@dataclass
class FeedbackItem:
    """A single feedback item in a report."""

    category: str
    score: int
    feedback: str
    suggestion: str = ""
    timestamp: Optional[str] = None
    phase: Optional[str] = None
    related_entry_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON storage."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "FeedbackItem":
        """Create from dictionary."""
        return cls(
            category=data.get("category", "general"),
            score=data.get("score", 0),
            feedback=data.get("feedback", ""),
            suggestion=data.get("suggestion", ""),
            timestamp=data.get("timestamp"),
            phase=data.get("phase"),
            related_entry_ids=data.get("related_entry_ids", []),
        )


class PerformanceReport(Base, UUIDMixin):
    """
    Analysis results for a completed session.
    One report per session (1:1 relationship).
    """

    __tablename__ = "performance_reports"

    # Foreign key to session (unique constraint ensures 1:1)
    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    # Overall score (0-100 percentage scale)
    overall_score: Mapped[int] = mapped_column(Integer, nullable=False)

    # Subscores (0-100 percentage scale)
    clarity_score: Mapped[int] = mapped_column(Integer, nullable=False)
    technical_accuracy_score: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence_score: Mapped[int] = mapped_column(Integer, nullable=False)
    relevance_score: Mapped[int] = mapped_column(Integer, nullable=False)

    # Detailed feedback items (JSON array)
    feedback_items: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)

    # Body language analysis (optional, JSON)
    nonverbal_feedback: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Improvement suggestions (JSON array)
    recommendations: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    # Strengths identified (JSON array)
    strengths: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    # Areas for improvement (JSON array)
    areas_for_improvement: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    # Per-question Q&A details with individual scores (JSON array)
    qa_details: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)

    # Transcript summary
    transcript_summary: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)

    # ===== Enhanced Metrics (v2 - all nullable for backward compatibility) =====

    # Communication & Delivery scores (0-100)
    communication_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    problem_solving_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    leadership_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # STAR Method Analysis (JSON)
    # Structure: {
    #   "overall_star_score": int,
    #   "questions": [{"question_number": int, "situation": {...}, "task": {...}, ...}],
    #   "behavioral_questions_count": int,
    #   "recommendations": [str]
    # }
    star_analysis: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Answer Structure Analysis (JSON)
    # Structure: {
    #   "average_length_score": int,
    #   "specificity_score": int,
    #   "examples_usage_score": int,
    #   "questions": [{"question_number": int, "word_count": int, ...}]
    # }
    answer_structure_analysis: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Phase-Based Scoring (JSON)
    # Structure: {
    #   "introduction": {"score": int, "feedback": [str], "qa_count": int},
    #   "qa": {"score": int, "feedback": [str], "qa_count": int},
    #   "candidate_questions": {"score": int, "feedback": [str], "qa_count": int},
    #   "closing": {"score": int, "feedback": [str], "qa_count": int}
    # }
    phase_scores: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Industry Benchmarks (JSON)
    # Structure: {
    #   "role_type": str,
    #   "seniority": str,
    #   "benchmarks": {
    #     "overall": {"candidate": int, "average": int, "top_quartile": int},
    #     ...
    #   }
    # }
    industry_benchmarks: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Executive Summary - Quick overview (max 1000 chars)
    executive_summary: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    # Report generation timestamp
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # Relationship
    session: Mapped["InterviewSession"] = relationship(
        "InterviewSession",
        back_populates="report",
    )

    def __repr__(self) -> str:
        return f"<PerformanceReport(id={self.id}, overall_score={self.overall_score})>"

    @property
    def grade(self) -> str:
        """Convert overall score to letter grade."""
        if self.overall_score >= 90:
            return "A"
        elif self.overall_score >= 80:
            return "B"
        elif self.overall_score >= 70:
            return "C"
        elif self.overall_score >= 60:
            return "D"
        else:
            return "F"

    @property
    def has_nonverbal_feedback(self) -> bool:
        """Check if nonverbal feedback is available."""
        return self.nonverbal_feedback is not None and len(self.nonverbal_feedback) > 0

    @property
    def eye_contact_percentage(self) -> Optional[float]:
        """Get eye contact percentage from nonverbal feedback."""
        if self.nonverbal_feedback:
            return self.nonverbal_feedback.get("eye_contact_percentage")
        return None

    def to_summary(self) -> dict:
        """Generate a summary for display."""
        return {
            "overall_score": self.overall_score,
            "grade": self.grade,
            "subscores": {
                "clarity": self.clarity_score,
                "technical_accuracy": self.technical_accuracy_score,
                "confidence": self.confidence_score,
                "relevance": self.relevance_score,
            },
            "enhanced_scores": {
                "communication": self.communication_score,
                "problem_solving": self.problem_solving_score,
                "leadership": self.leadership_score,
            },
            "feedback_count": len(self.feedback_items),
            "recommendation_count": len(self.recommendations),
            "has_nonverbal": self.has_nonverbal_feedback,
            "has_star_analysis": self.star_analysis is not None,
            "has_benchmarks": self.industry_benchmarks is not None,
        }
