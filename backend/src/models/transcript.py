"""SessionTranscript model for interview Q&A records."""

from dataclasses import dataclass, asdict
from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from .session import InterviewSession


@dataclass
class TranscriptEntry:
    """A single entry in a transcript."""

    id: str
    timestamp: str
    speaker: str
    text: str
    audio_offset_ms: Optional[int] = None
    duration_ms: Optional[int] = None
    confidence: Optional[float] = None
    phase: Optional[str] = None
    is_final: bool = True

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON storage."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "TranscriptEntry":
        """Create from dictionary."""
        return cls(
            id=data.get("id", ""),
            timestamp=data.get("timestamp", ""),
            speaker=data.get("speaker", ""),
            text=data.get("text", ""),
            audio_offset_ms=data.get("audio_offset_ms"),
            duration_ms=data.get("duration_ms"),
            confidence=data.get("confidence"),
            phase=data.get("phase"),
            is_final=data.get("is_final", True),
        )


class SessionTranscript(Base, UUIDMixin, TimestampMixin):
    """
    Timestamped transcript of interview Q&A.
    Stores all dialogue entries with metadata.
    """

    __tablename__ = "session_transcripts"

    # Foreign key to session (unique ensures 1:1)
    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    # Transcript entries (JSON array)
    entries: Mapped[list[dict]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    # Relationship
    session: Mapped["InterviewSession"] = relationship(
        "InterviewSession",
        back_populates="transcript",
    )

    def __repr__(self) -> str:
        return f"<SessionTranscript(id={self.id}, entries={len(self.entries)})>"

    @property
    def entry_count(self) -> int:
        """Get number of transcript entries."""
        return len(self.entries)

    @property
    def interviewer_entries(self) -> list[dict]:
        """Get entries from the interviewer."""
        return [e for e in self.entries if e.get("speaker") == "interviewer"]

    @property
    def candidate_entries(self) -> list[dict]:
        """Get entries from the candidate."""
        return [e for e in self.entries if e.get("speaker") == "candidate"]

    @property
    def question_count(self) -> int:
        """Count interviewer questions."""
        return len(self.interviewer_entries)

    @property
    def total_word_count(self) -> int:
        """Count total words in candidate responses."""
        return sum(
            len(e.get("text", "").split())
            for e in self.candidate_entries
        )

    @property
    def average_filler_words(self) -> float:
        """Calculate average filler words per response."""
        filler_counts = [
            e.get("confidence_indicators", {}).get("filler_words", 0)
            for e in self.candidate_entries
        ]
        if not filler_counts:
            return 0.0
        return sum(filler_counts) / len(filler_counts)

    @property
    def average_pace_wpm(self) -> float:
        """Calculate average speaking pace in words per minute."""
        paces = [
            e.get("confidence_indicators", {}).get("pace_wpm")
            for e in self.candidate_entries
            if e.get("confidence_indicators", {}).get("pace_wpm")
        ]
        if not paces:
            return 0.0
        return sum(paces) / len(paces)

    def add_entry(
        self,
        timestamp_ms: int,
        speaker: str,
        text: str,
        phase: str,
        confidence_indicators: dict | None = None,
    ) -> dict:
        """Add a new entry to the transcript."""
        entry = TranscriptEntry(
            id=str(uuid4()),
            timestamp=datetime.now(timezone.utc).isoformat(),
            speaker=speaker,
            text=text,
            phase=phase,
            audio_offset_ms=timestamp_ms,
        )
        
        entry_dict = entry.to_dict()
        if confidence_indicators:
            entry_dict["confidence_indicators"] = confidence_indicators

        self.entries.append(entry_dict)
        return entry_dict

    def get_entries_by_phase(self, phase: str) -> list[dict]:
        """Get entries for a specific phase."""
        return [e for e in self.entries if e.get("phase") == phase]

    def to_plain_text(self) -> str:
        """Convert transcript to plain text format."""
        lines = []
        for entry in self.entries:
            speaker = entry.get("speaker", "unknown").capitalize()
            text = entry.get("text", "")
            timestamp_ms = entry.get("timestamp_ms", 0)
            minutes = timestamp_ms // 60000
            seconds = (timestamp_ms % 60000) // 1000
            lines.append(f"[{minutes:02d}:{seconds:02d}] {speaker}: {text}")
        return "\n".join(lines)
