"""Audio recorder service for managing session recordings."""

import asyncio
import logging
import wave
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import BinaryIO, Optional

logger = logging.getLogger(__name__)


@dataclass
class AudioConfig:
    """Audio recording configuration."""
    sample_rate: int = 16000
    channels: int = 1
    sample_width: int = 2  # 16-bit audio
    chunk_size: int = 4096


@dataclass
class RecordingStats:
    """Statistics for a recording session."""
    duration_seconds: float
    total_bytes: int
    chunks_received: int
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None


class AudioRecorder:
    """
    Service for recording and managing session audio.

    Handles streaming audio data to disk during interview sessions.
    """

    def __init__(
        self,
        output_dir: str,
        config: Optional[AudioConfig] = None,
    ):
        self.output_dir = Path(output_dir)
        self.config = config or AudioConfig()

        self._is_recording = False
        self._current_file: Optional[BinaryIO] = None
        self._current_path: Optional[Path] = None
        self._stats = RecordingStats(
            duration_seconds=0,
            total_bytes=0,
            chunks_received=0,
        )
        self._lock = asyncio.Lock()

    @property
    def is_recording(self) -> bool:
        """Check if recording is in progress."""
        return self._is_recording

    @property
    def stats(self) -> RecordingStats:
        """Get current recording statistics."""
        return self._stats

    async def start(self, filename: str = "recording.wav") -> Path:
        """Start a new recording session."""
        async with self._lock:
            if self._is_recording:
                raise RuntimeError("Recording already in progress")

            # Ensure output directory exists
            self.output_dir.mkdir(parents=True, exist_ok=True)

            # Create output file path
            self._current_path = self.output_dir / filename

            # Open WAV file for writing with proper error handling
            wav_file = None
            try:
                wav_file = wave.open(str(self._current_path), "wb")
                wav_file.setnchannels(self.config.channels)
                wav_file.setsampwidth(self.config.sample_width)
                wav_file.setframerate(self.config.sample_rate)
                self._current_file = wav_file
            except Exception:
                # Close file if we opened it but configuration failed
                if wav_file:
                    try:
                        wav_file.close()
                    except Exception:
                        pass
                raise

            # Reset stats
            self._stats = RecordingStats(
                duration_seconds=0,
                total_bytes=0,
                chunks_received=0,
                started_at=datetime.now(),
            )

            self._is_recording = True
            return self._current_path

    async def write_chunk(self, audio_data: bytes) -> None:
        """Write an audio chunk to the current recording."""
        async with self._lock:
            if not self._is_recording or not self._current_file:
                return

            # Write audio data
            self._current_file.writeframes(audio_data)

            # Update stats
            self._stats.total_bytes += len(audio_data)
            self._stats.chunks_received += 1
            self._stats.duration_seconds = (
                self._stats.total_bytes
                / (self.config.sample_rate * self.config.channels * self.config.sample_width)
            )

    async def stop(self) -> Optional[RecordingStats]:
        """Stop the current recording and return statistics."""
        async with self._lock:
            if not self._is_recording:
                return None

            # Close file
            if self._current_file:
                self._current_file.close()
                self._current_file = None

            self._stats.ended_at = datetime.now()
            self._is_recording = False

            stats = self._stats
            return stats

    async def pause(self) -> None:
        """Pause the current recording."""
        # Pausing is handled by simply not writing chunks
        # The caller controls when to send chunks
        pass

    async def resume(self) -> None:
        """Resume a paused recording."""
        # Resuming continues writing chunks
        pass

    async def discard(self) -> None:
        """Discard the current recording."""
        async with self._lock:
            if not self._is_recording:
                return

            # Close file
            if self._current_file:
                self._current_file.close()
                self._current_file = None

            # Delete file
            if self._current_path and self._current_path.exists():
                self._current_path.unlink()

            self._current_path = None
            self._is_recording = False

    def get_recording_path(self) -> Optional[Path]:
        """Get the path to the current recording file."""
        return self._current_path


class AudioChunkBuffer:
    """
    Buffer for accumulating audio chunks before processing.

    Useful for speech detection and batched transcription.
    """

    def __init__(
        self,
        max_size_bytes: int = 1024 * 1024,  # 1MB default
        silence_threshold: float = 0.01,
    ):
        self.max_size_bytes = max_size_bytes
        self.silence_threshold = silence_threshold
        self._buffer = bytearray()
        self._chunks: list[bytes] = []

    def add(self, chunk: bytes) -> None:
        """Add a chunk to the buffer."""
        self._buffer.extend(chunk)
        self._chunks.append(chunk)

        # Trim if over max size
        while len(self._buffer) > self.max_size_bytes:
            if self._chunks:
                removed = self._chunks.pop(0)
                self._buffer = self._buffer[len(removed):]

    def get_all(self) -> bytes:
        """Get all buffered audio data."""
        return bytes(self._buffer)

    def clear(self) -> bytes:
        """Clear the buffer and return all data."""
        data = bytes(self._buffer)
        self._buffer.clear()
        self._chunks.clear()
        return data

    def size(self) -> int:
        """Get current buffer size in bytes."""
        return len(self._buffer)

    def duration_seconds(self, sample_rate: int = 16000, sample_width: int = 2) -> float:
        """Estimate duration of buffered audio."""
        return len(self._buffer) / (sample_rate * sample_width)

    def is_empty(self) -> bool:
        """Check if buffer is empty."""
        return len(self._buffer) == 0


class SilenceDetector:
    """
    Detects silence in audio stream for speech segmentation.

    Uses simple energy-based detection.
    """

    def __init__(
        self,
        threshold: float = 0.02,  # Increased from 0.01 for real-world audio
        min_silence_duration_ms: int = 1500,  # Increased from 500ms - wait longer before considering speech ended
        min_speech_duration_ms: int = 500,  # Minimum speech before we start looking for silence
        sample_rate: int = 16000,
        sample_width: int = 2,
    ):
        self.threshold = threshold
        self.min_silence_duration_ms = min_silence_duration_ms
        self.min_speech_duration_ms = min_speech_duration_ms
        self.sample_rate = sample_rate
        self.sample_width = sample_width

        self._silence_samples = 0
        self._speech_samples = 0  # Track how much speech we've heard
        self._min_silence_samples = int(
            sample_rate * min_silence_duration_ms / 1000
        )
        self._min_speech_samples = int(
            sample_rate * min_speech_duration_ms / 1000
        )

    def process(self, audio_data: bytes) -> bool:
        """
        Process audio chunk and return True if sustained silence detected.
        Only triggers after minimum speech duration has been detected.
        """
        # Calculate RMS energy
        energy = self._calculate_energy(audio_data)
        num_samples = len(audio_data) // self.sample_width

        if energy < self.threshold:
            # Silence detected
            self._silence_samples += num_samples

            # Only trigger end of speech if we've heard enough speech first
            if self._speech_samples >= self._min_speech_samples and self._silence_samples >= self._min_silence_samples:
                return True
        else:
            # Speech detected, accumulate speech samples and reset silence counter
            self._speech_samples += num_samples
            self._silence_samples = 0

        return False

    def reset(self) -> None:
        """Reset both silence and speech counters."""
        self._silence_samples = 0
        self._speech_samples = 0

    def _calculate_energy(self, audio_data: bytes) -> float:
        """Calculate RMS energy of audio data."""
        if not audio_data:
            return 0.0

        # Convert bytes to samples
        samples = []
        for i in range(0, len(audio_data), self.sample_width):
            if i + self.sample_width <= len(audio_data):
                sample = int.from_bytes(
                    audio_data[i : i + self.sample_width],
                    byteorder="little",
                    signed=True,
                )
                samples.append(sample)

        if not samples:
            return 0.0

        # Calculate RMS
        max_value = 32768  # For 16-bit audio
        squared_sum = sum(s * s for s in samples)
        rms = (squared_sum / len(samples)) ** 0.5
        normalized_rms = rms / max_value

        return normalized_rms
