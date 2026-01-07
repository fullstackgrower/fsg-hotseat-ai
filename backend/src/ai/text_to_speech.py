"""Text-to-Speech wrapper using Piper TTS."""

import asyncio
import io
import logging
import os
import re
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def normalize_text_for_speech(text: str) -> str:
    """Normalize text for more natural TTS output.

    Handles common patterns that TTS engines read literally:
    - Number ranges (3-5 → 3 to 5)
    - Quotation marks (removed or converted to pauses)
    - Abbreviations (e.g. → for example)
    - Percentages, currencies, and special characters
    - URLs and email addresses (simplified)
    """
    if not text:
        return text

    # Store original for logging
    original = text

    # 1. Handle number ranges with dash (3-5 → 3 to 5)
    # Match patterns like "3-5", "10-15", "2-3" but not dates or negative numbers
    text = re.sub(r"(\d+)\s*-\s*(\d+)", r"\1 to \2", text)

    # 2. Handle quotation marks - remove them for natural speech
    # "something" → something (with slight pause implied by comma)
    text = re.sub(r'["""]([^"""]+)["""]', r"\1", text)
    text = re.sub(r"[''']([^''']+)[''']", r"\1", text)

    # 3. Handle common abbreviations
    abbreviations = {
        r"\be\.g\.\s*": "for example, ",
        r"\bi\.e\.\s*": "that is, ",
        r"\betc\.": "etcetera",
        r"\bvs\.?\b": "versus",
        r"\bw/\b": "with",
        r"\bw/o\b": "without",
        r"\b&\b": " and ",
        r"\baka\b": "also known as",
        r"\bASAP\b": "as soon as possible",
        r"\bFYI\b": "for your information",
        r"\bIMO\b": "in my opinion",
        r"\bTBD\b": "to be determined",
        r"\bN/A\b": "not applicable",
        r"\bRE:\s*": "regarding ",
        r"\bRE\b": "regarding",
    }
    for pattern, replacement in abbreviations.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

    # 4. Handle percentages (50% → 50 percent)
    text = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"\1 percent", text)

    # 5. Handle currency symbols
    text = re.sub(
        r"\$(\d+(?:,\d{3})*(?:\.\d{2})?)\s*(k|K|m|M|b|B)?",
        lambda m: _expand_currency(m),
        text,
    )

    # 6. Handle plus/minus signs in context
    text = re.sub(r"(\d+)\s*\+", r"\1 plus", text)
    text = re.sub(r"\+(\d+)", r"plus \1", text)

    # 7. Handle slashes in phrases (and/or → and or)
    text = re.sub(r"\band/or\b", "and or", text, flags=re.IGNORECASE)
    text = re.sub(r"(\w+)/(\w+)", r"\1 or \2", text)

    # 8. Handle common symbols
    text = text.replace("→", " leads to ")
    text = text.replace("->", " leads to ")
    text = text.replace("=>", " results in ")
    text = text.replace("<=", " less than or equal to ")
    text = text.replace(">=", " greater than or equal to ")
    text = text.replace("!=", " not equal to ")
    text = text.replace("==", " equals ")
    text = text.replace("@", " at ")

    # 9. Handle bullet points and list markers
    text = re.sub(r"^[\s]*[-•*]\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*\d+\.\s*", "", text, flags=re.MULTILINE)

    # 10. Handle markdown formatting (bold/italic) - remove asterisks but keep text
    # **bold** or __bold__ → bold
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"__([^_]+)__", r"\1", text)
    # *italic* or _italic_ → italic (but not underscores in words like my_variable)
    text = re.sub(r"\*([^*]+)\*", r"\1", text)
    text = re.sub(r"(?<!\w)_([^_]+)_(?!\w)", r"\1", text)

    # 10. Handle ellipsis
    text = text.replace("...", ", ")
    text = text.replace("…", ", ")

    # 11. Handle multiple spaces and clean up
    text = re.sub(r"\s+", " ", text)
    text = text.strip()

    # 12. Handle dashes used as pauses (en-dash, em-dash, spaced hyphen)
    # When used with spaces around them, they indicate a pause, not a range
    text = re.sub(r"\s+–\s+", ". ", text)  # en-dash with spaces = pause
    text = re.sub(r"\s+—\s+", ". ", text)  # em-dash with spaces = pause
    text = re.sub(r"\s+-\s+", ". ", text)  # hyphen with spaces = pause
    # Standalone dashes (no spaces) in numeric context = range
    text = text.replace("—", ". ")  # em-dash = pause
    text = text.replace("–", ". ")  # en-dash = pause (number ranges handled earlier)

    # 13. Handle common interview-specific terms
    interview_terms = {
        r"\bKPIs?\b": "KPIs",  # Keep as spoken acronym
        r"\bROI\b": "R O I",
        r"\bAPI\b": "A P I",
        r"\bUI\b": "U I",
        r"\bUX\b": "U X",
        r"\bB2B\b": "B to B",
        r"\bB2C\b": "B to C",
        r"\bSaaS\b": "sass",
        r"\bSQL\b": "sequel",
        r"\bNoSQL\b": "no sequel",
    }
    for pattern, replacement in interview_terms.items():
        text = re.sub(pattern, replacement, text)

    # 14. Handle contractions that Piper TTS pronounces poorly
    # Expand these to full forms for more natural speech
    tts_contractions = {
        r"\bI'm\b": "I am",
        r"\bI've\b": "I have",
        r"\bI'll\b": "I will",
        r"\bI'd\b": "I would",
        r"\bwe're\b": "we are",
        r"\bwe've\b": "we have",
        r"\bwe'll\b": "we will",
        r"\bthey're\b": "they are",
        r"\bthey've\b": "they have",
        r"\bthey'll\b": "they will",
    }
    for pattern, replacement in tts_contractions.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

    if text != original:
        logger.debug(
            f"Text normalized for TTS: '{original[:50]}...' → '{text[:50]}...'"
        )

    return text


def _expand_currency(match: re.Match) -> str:
    """Expand currency amounts to spoken form."""
    amount = match.group(1).replace(",", "")
    suffix = match.group(2) or ""

    try:
        num = float(amount)
    except ValueError:
        return match.group(0)

    suffix_map = {
        "k": " thousand",
        "K": " thousand",
        "m": " million",
        "M": " million",
        "b": " billion",
        "B": " billion",
    }

    suffix_text = suffix_map.get(suffix, "")

    # Format nicely
    if num == int(num):
        return f"{int(num)}{suffix_text} dollars"
    return f"{num}{suffix_text} dollars"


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
        return Path.home() / "HotSeatAI" / "models" / "piper-voices"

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
        return [f.stem for f in self._model_dir.glob("*.onnx")]

    def _setup_espeak_data_path(self) -> None:
        """Set up ESPEAK_DATA_PATH for piper's espeakbridge.

        Piper has hardcoded paths to espeak-ng data that don't exist in bundled apps.
        We need to set the environment variable to point to the bundled data.
        """
        import sys

        # Already set
        if os.environ.get("ESPEAK_DATA_PATH"):
            return

        # Possible locations for espeak-ng-data
        search_paths = [
            # PyInstaller bundled location
            Path(getattr(sys, "_MEIPASS", "")) / "piper" / "espeak-ng-data",
            # Relative to this file (dev mode)
            Path(__file__).parent.parent.parent
            / "venv"
            / "lib"
            / "python3.11"
            / "site-packages"
            / "piper"
            / "espeak-ng-data",
            # System piper installation
            Path("/opt/homebrew/lib/python3.11/site-packages/piper/espeak-ng-data"),
        ]

        # Also check site-packages
        try:
            import site

            for site_pkg in site.getsitepackages():
                search_paths.append(Path(site_pkg) / "piper" / "espeak-ng-data")
        except Exception:
            pass

        for path in search_paths:
            if path.exists() and (path / "phontab").exists():
                os.environ["ESPEAK_DATA_PATH"] = str(path)
                logger.info(f"Set ESPEAK_DATA_PATH to: {path}")
                return

        logger.warning("Could not find espeak-ng-data directory")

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
            # Set up espeak data path before importing piper
            self._setup_espeak_data_path()

            # Import piper lazily
            from piper import PiperVoice

            # Load voice in thread pool
            loop = asyncio.get_event_loop()
            self._voice = await loop.run_in_executor(
                None,
                lambda: PiperVoice.load(
                    str(voice_path),
                    config_path=str(config_path) if config_path.exists() else None,
                ),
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
            logger.warning(
                f"TTS not available, returning silence for text: {text[:50]}..."
            )
            return self._fallback_silence(text)

        # Normalize text for more natural speech
        normalized_text = normalize_text_for_speech(text)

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
                audio_chunks = list(self._voice.synthesize(normalized_text, syn_config))

                if not audio_chunks:
                    return None

                # Get audio properties from first chunk
                sample_rate = audio_chunks[0].sample_rate
                sample_width = audio_chunks[0].sample_width
                channels = audio_chunks[0].sample_channels

                # Combine all audio chunks
                all_audio_bytes = b"".join(
                    chunk.audio_int16_bytes for chunk in audio_chunks
                )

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
