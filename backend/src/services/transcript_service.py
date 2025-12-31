"""Transcript service for managing real-time transcription."""

from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.transcript import SessionTranscript, TranscriptEntry


class TranscriptService:
    """Service for managing session transcripts."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_session(self, session_id: str) -> Optional[SessionTranscript]:
        """Get transcript for a session."""
        result = await self.db.execute(
            select(SessionTranscript).where(SessionTranscript.session_id == session_id)
        )
        return result.scalar_one_or_none()

    async def create_for_session(self, session_id: str) -> SessionTranscript:
        """Create a new transcript for a session."""
        transcript = SessionTranscript(
            id=str(uuid4()),
            session_id=session_id,
            entries=[],
        )
        self.db.add(transcript)
        await self.db.commit()
        await self.db.refresh(transcript)
        return transcript

    async def add_entry(
        self,
        session_id: str,
        speaker: str,
        text: str,
        audio_offset_ms: Optional[int] = None,
        duration_ms: Optional[int] = None,
        confidence: Optional[float] = None,
        phase: Optional[str] = None,
        is_final: bool = True,
    ) -> Optional[TranscriptEntry]:
        """Add a new entry to the session transcript."""
        transcript = await self.get_by_session(session_id)
        if not transcript:
            transcript = await self.create_for_session(session_id)

        entry = TranscriptEntry(
            id=str(uuid4()),
            timestamp=datetime.now(timezone.utc).isoformat(),
            speaker=speaker,
            text=text,
            audio_offset_ms=audio_offset_ms,
            duration_ms=duration_ms,
            confidence=confidence,
            phase=phase,
            is_final=is_final,
        )

        # Append to entries list
        entries = list(transcript.entries) if transcript.entries else []
        entries.append(entry.to_dict())
        transcript.entries = entries

        await self.db.commit()
        await self.db.refresh(transcript)
        return entry

    async def update_entry(
        self,
        session_id: str,
        entry_id: str,
        text: Optional[str] = None,
        is_final: Optional[bool] = None,
        confidence: Optional[float] = None,
    ) -> bool:
        """Update an existing transcript entry."""
        transcript = await self.get_by_session(session_id)
        if not transcript or not transcript.entries:
            return False

        entries = list(transcript.entries)
        updated = False

        for i, entry_dict in enumerate(entries):
            if entry_dict.get("id") == entry_id:
                if text is not None:
                    entry_dict["text"] = text
                if is_final is not None:
                    entry_dict["is_final"] = is_final
                if confidence is not None:
                    entry_dict["confidence"] = confidence
                entries[i] = entry_dict
                updated = True
                break

        if updated:
            transcript.entries = entries
            await self.db.commit()

        return updated

    async def get_entries(
        self,
        session_id: str,
        speaker: Optional[str] = None,
        final_only: bool = False,
    ) -> list[TranscriptEntry]:
        """Get all entries for a session with optional filtering."""
        transcript = await self.get_by_session(session_id)
        if not transcript or not transcript.entries:
            return []

        entries = []
        for entry_dict in transcript.entries:
            if speaker and entry_dict.get("speaker") != speaker:
                continue
            if final_only and not entry_dict.get("is_final", True):
                continue
            entries.append(TranscriptEntry.from_dict(entry_dict))

        return entries

    async def get_full_transcript_text(
        self,
        session_id: str,
        include_timestamps: bool = False,
    ) -> str:
        """Get the full transcript as formatted text."""
        entries = await self.get_entries(session_id, final_only=True)

        lines = []
        for entry in entries:
            if include_timestamps:
                lines.append(f"[{entry.timestamp}] {entry.speaker}: {entry.text}")
            else:
                lines.append(f"{entry.speaker}: {entry.text}")

        return "\n\n".join(lines)

    async def get_qa_pairs(
        self,
        session_id: str,
    ) -> list[dict]:
        """Get question-answer pairs from the transcript with metadata."""
        entries = await self.get_entries(session_id, final_only=True)

        pairs = []
        current_q_entry = None

        for entry in entries:
            speaker = entry.speaker.lower() if entry.speaker else ""
            # Match interviewer
            if speaker in ("interviewer", "assistant", "ai"):
                if current_q_entry:
                    pairs.append({
                        "question": current_q_entry.text,
                        "question_id": current_q_entry.id,
                        "answer": "",
                        "answer_id": None,
                        "phase": current_q_entry.phase or "qa",
                    })
                current_q_entry = entry
            # Match candidate
            elif speaker in ("candidate", "user", "human") and current_q_entry:
                pairs.append({
                    "question": current_q_entry.text,
                    "question_id": current_q_entry.id,
                    "answer": entry.text,
                    "answer_id": entry.id,
                    "phase": entry.phase or current_q_entry.phase or "qa",
                })
                current_q_entry = None

        if current_q_entry:
            pairs.append({
                "question": current_q_entry.text,
                "question_id": current_q_entry.id,
                "answer": "",
                "answer_id": None,
                "phase": current_q_entry.phase or "qa",
            })

        return pairs

    async def calculate_word_count(self, session_id: str) -> dict[str, int]:
        """Calculate word counts per speaker."""
        entries = await self.get_entries(session_id, final_only=True)

        counts: dict[str, int] = {}
        for entry in entries:
            word_count = len(entry.text.split())
            counts[entry.speaker] = counts.get(entry.speaker, 0) + word_count

        return counts

    async def calculate_speaking_time(self, session_id: str) -> dict[str, int]:
        """Calculate total speaking time per speaker in milliseconds."""
        entries = await self.get_entries(session_id, final_only=True)

        times: dict[str, int] = {}
        for entry in entries:
            if entry.duration_ms:
                times[entry.speaker] = times.get(entry.speaker, 0) + entry.duration_ms

        return times

    async def delete_for_session(self, session_id: str) -> bool:
        """Delete transcript for a session."""
        transcript = await self.get_by_session(session_id)
        if not transcript:
            return False

        await self.db.delete(transcript)
        await self.db.commit()
        return True
