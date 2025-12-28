"""Text-to-Speech wrapper using Piper TTS."""

import asyncio
import io
import logging
import os
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class TTSConfig:
    """Configuration for Piper TTS."""

    voice_model: str = "en_US-amy-medium"
    sample_rate: int = 22050
    speaker_id: Optional[int] = None
    length_scale: float = 1.0  # Speed: <1 faster, >1 slower
    noise_scale: float = 0.667
    noise_w: float = 0.8


@dataclass
class TTSResult:
    """Result from text-to-speech synthesis."""

    audio_data: bytes
    sample_rate: int
    duration_ms: int
    format: str = "wav"


class TextToSpeech:
    """
    Text-to-Speech service using Piper TTS.

    Provides natural-sounding voices for interviewer dialogue.
    """

    def __init__(self, config: Optional[TTSConfig] = None):
        self.config = config or TTSConfig()
        self._voice = None
        self._initialized = False
        self._model_dir = self._get_model_dir()

    def _get_model_dir(self) -> Path:
        """Get the path to the Piper models directory."""
        model_dir = os.getenv("HOTSEAT_MODEL_DIR")
        if model_dir:
            return Path(model_dir) / "piper-voices"
        return Path.home() / ".hotseat-ai" / "models" / "piper-voices"

    def _get_voice_path(self, voice_model: str) -> Path:
        """Get the path to a specific voice model."""
        return self._model_dir / f"{voice_model}.onnx"

    @property
    def is_available(self) -> bool:
        """Check if the configured voice model is available."""
        return self._get_voice_path(self.config.voice_model).exists()

    def list_available_voices(self) -> list[str]:
        """List available voice models."""
        if not self._model_dir.exists():
            return []
        return [
            f.stem for f in self._model_dir.glob("*.onnx")
        ]

    async def initialize(self, voice_model: Optional[str] = None) -> bool:
        """
        Initialize the TTS voice.

        Args:
            voice_model: Override voice model name

        Returns:
            True if initialization successful
        """
        if voice_model:
            self.config.voice_model = voice_model

        if self._initialized and self._voice:
            return True

        voice_path = self._get_voice_path(self.config.voice_model)
        config_path = voice_path.with_suffix(".onnx.json")

        if not voice_path.exists():
            logger.warning(f"Voice model not found: {voice_path}")
            return False

        try:
            # Import piper lazily
            from piper import PiperVoice

            # Load voice in thread pool
            loop = asyncio.get_event_loop()
            self._voice = await loop.run_in_executor(
                None,
                lambda: PiperVoice.load(str(voice_path), config_path=str(config_path) if config_path.exists() else None)
            )
            self._initialized = True
            logger.info(f"Piper voice loaded: {self.config.voice_model}")
            return True

        except ImportError:
            logger.error("piper-tts not installed. Install with: pip install piper-tts")
            return False
        except Exception as e:
            logger.error(f"Failed to load Piper voice: {e}")
            return False

    async def synthesize(
        self,
        text: str,
        voice_model: Optional[str] = None,
    ) -> TTSResult:
        """
        Synthesize speech from text.

        Args:
            text: Text to synthesize
            voice_model: Optional override for voice model

        Returns:
            TTSResult with audio data
        """
        if voice_model and voice_model != self.config.voice_model:
            await self.initialize(voice_model)
        elif not self._initialized:
            await self.initialize()

        if not self._voice:
            logger.warning(f"TTS not available, returning silence for text: {text[:50]}...")
            return self._fallback_silence(text)

        try:
            # Create WAV buffer
            wav_buffer = io.BytesIO()

            # Synthesize in thread pool
            loop = asyncio.get_event_loop()

            def synthesize_sync():
                # Import SynthesisConfig for the new Piper API
                from piper.config import SynthesisConfig

                # Create synthesis config
                syn_config = SynthesisConfig(
                    speaker_id=self.config.speaker_id,
                    length_scale=self.config.length_scale,
                    noise_scale=self.config.noise_scale,
                    noise_w_scale=self.config.noise_w,
                )

                # Synthesize returns an iterable of AudioChunk
                audio_chunks = list(self._voice.synthesize(text, syn_config))

                if not audio_chunks:
                    return None

                # Get audio properties from first chunk
                sample_rate = audio_chunks[0].sample_rate
                sample_width = audio_chunks[0].sample_width
                channels = audio_chunks[0].sample_channels

                # Combine all audio chunks
                all_audio_bytes = b"".join(chunk.audio_int16_bytes for chunk in audio_chunks)

                # Write to WAV file
                wav_file = wave.open(wav_buffer, "wb")
                wav_file.setnchannels(channels)
                wav_file.setsampwidth(sample_width)
                wav_file.setframerate(sample_rate)
                try:
                    wav_file.writeframes(all_audio_bytes)
                finally:
                    wav_file.close()

                return wav_buffer.getvalue(), sample_rate

            result = await loop.run_in_executor(None, synthesize_sync)

            if result is None:
                logger.warning("TTS produced no audio chunks")
                return self._fallback_silence(text)

            audio_data, sample_rate = result

            # Calculate duration
            # Audio data includes WAV header, so estimate duration from size
            audio_samples = (len(audio_data) - 44) // 2  # 16-bit audio
            duration_ms = int((audio_samples / sample_rate) * 1000)

            return TTSResult(
                audio_data=audio_data,
                sample_rate=sample_rate,
                duration_ms=duration_ms,
                format="wav",
            )

        except Exception as e:
            logger.error(f"TTS synthesis failed: {e}")
            return self._fallback_silence(text)

    async def synthesize_to_file(
        self,
        text: str,
        output_path: Path,
        voice_model: Optional[str] = None,
    ) -> bool:
        """
        Synthesize speech and save to file.

        Args:
            text: Text to synthesize
            output_path: Path to save audio file
            voice_model: Optional override for voice model

        Returns:
            True if successful
        """
        result = await self.synthesize(text, voice_model)

        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(result.audio_data)
            return True
        except Exception as e:
            logger.error(f"Failed to save TTS audio: {e}")
            return False

    def _fallback_silence(self, text: str) -> TTSResult:
        """Generate silence when TTS is unavailable."""
        # Estimate duration: ~150ms per word
        word_count = len(text.split())
        duration_ms = max(1000, word_count * 150)

        # Generate silent WAV
        sample_rate = 22050
        num_samples = int(sample_rate * duration_ms / 1000)

        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(b"\x00\x00" * num_samples)

        return TTSResult(
            audio_data=wav_buffer.getvalue(),
            sample_rate=sample_rate,
            duration_ms=duration_ms,
            format="wav",
        )

    async def shutdown(self) -> None:
        """Release TTS resources."""
        self._voice = None
        self._initialized = False
        logger.info("Piper TTS released")


# Global instance
tts = TextToSpeech()
