"""Speech-to-Text wrapper using whisper.cpp."""

import asyncio
import logging
import os
from collections.abc import AsyncGenerator
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class TranscriptionResult:
    """Result from speech transcription."""

    text: str
    is_final: bool
    confidence: float
    start_ms: int
    end_ms: int
    language: str = "en"


@dataclass
class WhisperConfig:
    """Configuration for Whisper STT."""

    model_path: Optional[Path] = None
    language: str = "en"
    translate: bool = False
    no_timestamps: bool = False
    beam_size: int = 5
    best_of: int = 5
    word_timestamps: bool = False


class SpeechToText:
    """
    Speech-to-Text service using whisper.cpp.

    Provides both batch transcription and streaming transcription.
    """

    def __init__(self, config: Optional[WhisperConfig] = None):
        self.config = config or WhisperConfig()
        self._model = None
        self._initialized = False
        self._model_path = self._get_model_path()

    def _get_model_path(self) -> Path:
        """Get the path to the whisper model."""
        if self.config.model_path:
            return self.config.model_path

        # Check environment variable
        model_dir = os.getenv("HOTSEAT_MODEL_DIR")
        if model_dir:
            return Path(model_dir) / "whisper-small.bin"

        # Default location (visible folder in home directory)
        return Path.home() / "HotSeatAI" / "models" / "whisper-small.bin"

    @property
    def is_available(self) -> bool:
        """Check if the whisper model is available."""
        return self._model_path.exists()

    async def initialize(self) -> bool:
        """
        Initialize the whisper model.

        Returns:
            True if initialization successful, False otherwise.
        """
        if self._initialized:
            return True

        if not self.is_available:
            logger.warning(f"Whisper model not found at {self._model_path}")
            return False

        try:
            # Import pywhispercpp lazily to avoid import errors if not installed
            from pywhispercpp.model import Model

            # Load model in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            self._model = await loop.run_in_executor(
                None, lambda: Model(str(self._model_path))
            )
            self._initialized = True
            logger.info(f"Whisper model loaded from {self._model_path}")
            return True

        except ImportError:
            logger.error(
                "pywhispercpp not installed. Install with: pip install pywhispercpp"
            )
            return False
        except Exception as e:
            logger.error(f"Failed to load whisper model: {e}")
            return False

    async def transcribe(
        self,
        audio_data: bytes,
        sample_rate: int = 16000,
    ) -> TranscriptionResult:
        """
        Transcribe audio data to text.

        Args:
            audio_data: Raw audio bytes (PCM format expected)
            sample_rate: Audio sample rate in Hz

        Returns:
            TranscriptionResult with transcribed text
        """
        if not self._initialized:
            await self.initialize()

        if not self._model:
            return TranscriptionResult(
                text="[Transcription unavailable - model not loaded]",
                is_final=True,
                confidence=0.0,
                start_ms=0,
                end_ms=0,
            )

        try:
            import numpy as np

            # Convert bytes to numpy array
            # Audio comes as int16 PCM, convert to float32 for Whisper
            audio_int16 = np.frombuffer(audio_data, dtype=np.int16)
            audio_array = audio_int16.astype(np.float32) / 32768.0

            # Run transcription in thread pool
            loop = asyncio.get_event_loop()
            segments = await loop.run_in_executor(
                None,
                lambda: self._model.transcribe(
                    audio_array,
                    language=self.config.language,
                    n_threads=4,
                ),
            )

            # Combine segments
            text = " ".join(seg.text.strip() for seg in segments if seg.text.strip())

            # Calculate timing and confidence
            start_ms = int(segments[0].t0 * 1000) if segments else 0
            end_ms = int(segments[-1].t1 * 1000) if segments else 0

            return TranscriptionResult(
                text=text,
                is_final=True,
                confidence=0.9,  # whisper.cpp doesn't provide confidence
                start_ms=start_ms,
                end_ms=end_ms,
                language=self.config.language,
            )

        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            return TranscriptionResult(
                text=f"[Transcription error: {str(e)}]",
                is_final=True,
                confidence=0.0,
                start_ms=0,
                end_ms=0,
            )

    async def transcribe_stream(
        self,
        audio_chunks: AsyncGenerator[bytes, None],
        chunk_duration_ms: int = 500,
    ) -> AsyncGenerator[TranscriptionResult, None]:
        """
        Stream transcription for real-time audio.

        Args:
            audio_chunks: Async generator of audio chunk bytes
            chunk_duration_ms: Duration of each audio chunk

        Yields:
            TranscriptionResult for each processed chunk
        """
        if not self._initialized:
            await self.initialize()

        buffer = b""
        current_ms = 0
        min_buffer_ms = 2000  # Process at least 2 seconds at a time

        async for chunk in audio_chunks:
            buffer += chunk
            current_ms += chunk_duration_ms

            # Process when we have enough audio
            if current_ms >= min_buffer_ms:
                result = await self.transcribe(buffer)
                result.start_ms = current_ms - len(buffer) // 32  # Approximate
                result.end_ms = current_ms
                result.is_final = False

                yield result

                # Keep last 500ms for context overlap
                overlap_bytes = int(len(buffer) * 0.25)
                buffer = buffer[-overlap_bytes:]

        # Process remaining audio
        if buffer:
            result = await self.transcribe(buffer)
            result.is_final = True
            yield result

    async def shutdown(self) -> None:
        """Release model resources."""
        self._model = None
        self._initialized = False
        logger.info("Whisper model released")


# Global instance
stt = SpeechToText()
