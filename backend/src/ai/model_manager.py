"""AI Model Manager for download and status tracking."""

import asyncio
import hashlib
import logging
import os
import shutil
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

# Constants for download optimization
CHUNK_SIZE = 1024 * 1024  # 1MB chunks
MAX_CONCURRENT_DOWNLOADS = 3  # Parallel download limit
PROGRESS_UPDATE_INTERVAL = 0.5  # Seconds between progress updates


class ModelType(str, Enum):
    """Types of AI models."""

    WHISPER = "whisper"
    LLM = "llm"  # Default LLM (Qwen)
    LLM_GEMMA = "llm_gemma"  # Alternative LLM (Gemma 3)
    TTS_AMY = "tts_amy"
    TTS_JOE = "tts_joe"


# Available LLM models for user selection
# Order matters: first available model is used as default
class LLMModel(str, Enum):
    """Available LLM models."""

    # Higher quality models (recommended for 16GB+ RAM)
    GEMMA2_9B = "gemma2:9b"
    QWEN_7B = "qwen2.5:7b"
    # Lightweight models (for 8GB RAM)
    GEMMA3_4B = "gemma3:4b"
    QWEN_3B = "qwen2.5:3b"


# Model metadata for display
LLM_MODEL_INFO = {
    LLMModel.GEMMA2_9B: {"name": "Gemma 2 9B", "size_gb": 5.0, "tier": "recommended"},
    LLMModel.QWEN_7B: {"name": "Qwen 2.5 7B", "size_gb": 4.0, "tier": "recommended"},
    LLMModel.GEMMA3_4B: {"name": "Gemma 3 4B", "size_gb": 3.0, "tier": "lightweight"},
    LLMModel.QWEN_3B: {"name": "Qwen 2.5 3B", "size_gb": 2.0, "tier": "lightweight"},
}


@dataclass
class ModelInfo:
    """Information about an AI model."""

    name: str
    type: ModelType
    url: str
    filename: str
    size_bytes: int
    sha256: Optional[str] = None
    config_url: Optional[str] = None
    config_filename: Optional[str] = None


# Model definitions
MODELS = {
    ModelType.WHISPER: ModelInfo(
        name="Whisper Small",
        type=ModelType.WHISPER,
        url="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin",
        filename="whisper-small.bin",
        size_bytes=466_000_000,
        sha256="1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b",
    ),
    ModelType.LLM: ModelInfo(
        name="Qwen2.5-3B Instruct",
        type=ModelType.LLM,
        url="https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/main/qwen2.5-3b-instruct-q4_k_m.gguf",
        filename="qwen2.5-3b-instruct-q4_k_m.gguf",
        size_bytes=2_000_000_000,
    ),
    ModelType.LLM_GEMMA: ModelInfo(
        name="Gemma 3 4B",
        type=ModelType.LLM_GEMMA,
        url="",  # Downloaded via Ollama, not direct file
        filename="",  # Managed by Ollama
        size_bytes=3_000_000_000,  # Approximate
    ),
    ModelType.TTS_AMY: ModelInfo(
        name="Piper Amy (Female)",
        type=ModelType.TTS_AMY,
        url="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/amy/medium/en_US-amy-medium.onnx",
        filename="piper-voices/en_US-amy-medium.onnx",
        size_bytes=40_000_000,
        config_url="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/amy/medium/en_US-amy-medium.onnx.json",
        config_filename="piper-voices/en_US-amy-medium.onnx.json",
    ),
    ModelType.TTS_JOE: ModelInfo(
        name="Piper Joe (Male)",
        type=ModelType.TTS_JOE,
        url="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/joe/medium/en_US-joe-medium.onnx",
        filename="piper-voices/en_US-joe-medium.onnx",
        size_bytes=40_000_000,
        config_url="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/joe/medium/en_US-joe-medium.onnx.json",
        config_filename="piper-voices/en_US-joe-medium.onnx.json",
    ),
}


@dataclass
class DownloadProgress:
    """Progress information for a download."""

    model_type: ModelType
    total_bytes: int
    downloaded_bytes: int
    speed_bps: float = 0.0
    eta_seconds: float = 0.0
    status: str = (
        "pending"  # pending, downloading, completed, error, verifying, resuming, cancelled
    )
    error: Optional[str] = None
    resumed_from_bytes: int = 0  # Track if this was a resumed download
    can_resume: bool = False  # True if .tmp file exists for this model
    start_time: float = field(default_factory=time.time)
    last_update_time: float = field(default_factory=time.time)
    speed_samples: list = field(default_factory=list)  # Rolling average for speed

    @property
    def percentage(self) -> float:
        if self.total_bytes == 0:
            return 0.0
        return (self.downloaded_bytes / self.total_bytes) * 100

    @property
    def is_resumed(self) -> bool:
        return self.resumed_from_bytes > 0

    def update_speed(self, new_downloaded: int) -> None:
        """Update speed calculation with rolling average."""
        now = time.time()
        elapsed = now - self.last_update_time
        if elapsed > 0:
            instant_speed = (new_downloaded - self.downloaded_bytes) / elapsed
            self.speed_samples.append(instant_speed)
            # Keep last 10 samples for rolling average
            if len(self.speed_samples) > 10:
                self.speed_samples.pop(0)
            self.speed_bps = sum(self.speed_samples) / len(self.speed_samples)
            remaining = self.total_bytes - new_downloaded
            self.eta_seconds = remaining / self.speed_bps if self.speed_bps > 0 else 0
        self.downloaded_bytes = new_downloaded
        self.last_update_time = now


@dataclass
class ModelStatus:
    """Status of an AI model."""

    type: ModelType
    name: str
    downloaded: bool
    size_bytes: int
    path: Optional[Path] = None
    version: Optional[str] = None


class ModelManager:
    """
    Manages AI model downloads and status.

    Handles:
    - Checking model availability
    - Downloading models with progress reporting
    - Verifying model integrity
    - Tracking model versions
    - Switching between LLM models
    - Cancelling downloads in progress
    """

    def __init__(self, model_dir: Optional[Path] = None):
        self._model_dir = model_dir or self._get_default_model_dir()
        self._download_tasks: dict[ModelType, asyncio.Task] = {}
        self._download_progress: dict[ModelType, DownloadProgress] = {}
        self._is_downloading: bool = False
        self._cancel_events: dict[ModelType, asyncio.Event] = {}
        # Current LLM model selection - prefer higher quality models, fallback to lightweight
        env_model = os.getenv("LLM_MODEL")
        if env_model:
            try:
                self._current_llm = LLMModel(env_model)
            except ValueError:
                # Invalid model in env var, use default
                self._current_llm = LLMModel.GEMMA2_9B
        else:
            # Default to Gemma 2 9B (will be verified on first availability check)
            self._current_llm = LLMModel.GEMMA2_9B
        self._llm_auto_selected = (
            False  # Track if we've auto-selected based on availability
        )

    @property
    def current_llm(self) -> LLMModel:
        """Get the currently selected LLM model."""
        return self._current_llm

    def set_current_llm(self, model: LLMModel) -> None:
        """Set the current LLM model."""
        self._current_llm = model
        logger.info(f"LLM model switched to: {model.value}")

    async def auto_select_best_llm(self) -> LLMModel:
        """
        Auto-select the best available LLM model.

        Preference order: Gemma 2 9B > Qwen 2.5 7B > Gemma 3 4B > Qwen 2.5 3B.
        Only runs once unless forced.
        """
        if self._llm_auto_selected:
            return self._current_llm

        # Check models in preference order (Gemma first, then Qwen)
        for model in LLMModel:
            is_available = await self.check_ollama_model(model.value)
            if is_available:
                if model != self._current_llm:
                    logger.info(f"Auto-selecting LLM model: {model.value}")
                    self._current_llm = model
                self._llm_auto_selected = True
                return model

        # If no model is available, keep current selection
        logger.warning("No LLM models available in Ollama")
        self._llm_auto_selected = True
        return self._current_llm

    async def check_ollama_model(self, model_name: str) -> bool:
        """Check if an Ollama model is available locally."""
        try:
            import ollama

            client = ollama.AsyncClient()
            response = await client.list()

            # Handle both dict and object response formats
            if hasattr(response, "models"):
                # New Ollama library format - response is an object
                models_list = response.models or []
                model_names = []
                for m in models_list:
                    # Model object has 'model' or 'name' attribute
                    name = getattr(m, "model", None) or getattr(m, "name", "")
                    if name:
                        model_names.append(name)
            else:
                # Old dict format
                models_list = (
                    response.get("models", []) if isinstance(response, dict) else []
                )
                model_names = [m.get("name", "") for m in models_list]

            logger.debug(f"Ollama models found: {model_names}")

            # Check both exact match and base name match (without tag)
            target_base = model_name.split(":")[0]
            for name in model_names:
                if name == model_name or name.split(":")[0] == target_base:
                    return True
            return False
        except Exception as e:
            logger.error(f"Error checking Ollama model: {e}")
            return False

    async def pull_ollama_model(
        self,
        model_name: str,
        progress_callback: Optional[Callable[[dict], None]] = None,
    ) -> bool:
        """Pull an Ollama model with progress tracking."""
        try:
            import ollama

            client = ollama.AsyncClient()
            logger.info(f"Pulling Ollama model: {model_name}")

            async for progress in await client.pull(model_name, stream=True):
                if progress_callback:
                    # Convert to dict if it's an object
                    if hasattr(progress, "__dict__"):
                        progress_callback(vars(progress))
                    else:
                        progress_callback(progress)

                # Get status - handle both dict and object formats
                status = getattr(progress, "status", None) or (
                    progress.get("status", "") if isinstance(progress, dict) else ""
                )
                if status and "error" in status.lower():
                    logger.error(f"Error pulling model: {status}")
                    return False

            logger.info(f"Successfully pulled model: {model_name}")
            return True
        except Exception as e:
            logger.error(f"Error pulling Ollama model: {e}")
            return False

    async def get_available_llm_models(self) -> list[dict]:
        """Get list of available LLM models with their status."""
        # Auto-select best model on first call
        await self.auto_select_best_llm()

        models = []
        for llm_model in LLMModel:
            is_available = await self.check_ollama_model(llm_model.value)
            logger.info(f"LLM model {llm_model.value}: available={is_available}")
            info = LLM_MODEL_INFO.get(llm_model, {})
            models.append(
                {
                    "id": llm_model.value,
                    "name": info.get("name", llm_model.value),
                    "available": is_available,
                    "selected": llm_model == self._current_llm,
                    "size_gb": info.get("size_gb", 0),
                    "tier": info.get("tier", "unknown"),
                }
            )
        return models

    def get_download_progress(self) -> dict[str, DownloadProgress]:
        """
        Get current download progress for all models.

        For models not currently downloading, checks for .tmp files to indicate
        resumable downloads.
        """
        result = {}
        for mt in ModelType:
            progress = self._download_progress.get(mt)
            if progress:
                # Active or recently active download - check for .tmp file
                model = MODELS.get(mt)
                if model and model.filename:
                    temp_path = self.get_model_path(mt).with_suffix(".tmp")
                    progress.can_resume = temp_path.exists()
                result[mt.value] = progress
            else:
                # No active progress - check if model has resumable partial download
                model = MODELS.get(mt)
                if model and model.filename:
                    temp_path = self.get_model_path(mt).with_suffix(".tmp")
                    if temp_path.exists():
                        # Create progress entry showing resumable state
                        partial_size = temp_path.stat().st_size
                        result[mt.value] = DownloadProgress(
                            model_type=mt,
                            total_bytes=model.size_bytes,
                            downloaded_bytes=partial_size,
                            status="cancelled",  # Shows as resumable
                            can_resume=True,
                            resumed_from_bytes=partial_size,
                        )
                    else:
                        result[mt.value] = None
                else:
                    result[mt.value] = None
        return result

    def is_currently_downloading(self) -> bool:
        """Check if any downloads are in progress."""
        return self._is_downloading

    def request_cancel(self, model_type: ModelType) -> bool:
        """
        Request cancellation of a download.

        Args:
            model_type: Type of model to cancel

        Returns:
            True if download was active and cancellation was requested
        """
        if model_type in self._cancel_events:
            self._cancel_events[model_type].set()
            logger.info(f"Cancellation requested for {model_type.value}")
            return True
        return False

    def cancel_all(self) -> int:
        """
        Cancel all active downloads.

        Returns:
            Number of downloads that were cancelled
        """
        cancelled = 0
        for model_type, event in self._cancel_events.items():
            if not event.is_set():
                event.set()
                logger.info(f"Cancellation requested for {model_type.value}")
                cancelled += 1
        return cancelled

    def get_active_downloads(self) -> list[ModelType]:
        """
        Get list of currently active downloads.

        Returns:
            List of ModelType enums for active downloads
        """
        return [mt for mt, event in self._cancel_events.items() if not event.is_set()]

    def _update_progress(
        self,
        model_type: ModelType,
        status: str,
        downloaded_bytes: int = 0,
        total_bytes: int = 0,
        speed_bps: float = 0.0,
        eta_seconds: float = 0.0,
        error: Optional[str] = None,
    ) -> None:
        """Update download progress for a model."""
        # Check if .tmp file exists for can_resume flag
        model = MODELS.get(model_type)
        can_resume = False
        if model and model.filename:
            temp_path = self.get_model_path(model_type).with_suffix(".tmp")
            can_resume = temp_path.exists()

        self._download_progress[model_type] = DownloadProgress(
            model_type=model_type,
            total_bytes=total_bytes or MODELS[model_type].size_bytes,
            downloaded_bytes=downloaded_bytes,
            speed_bps=speed_bps,
            eta_seconds=eta_seconds,
            status=status,
            error=error,
            can_resume=can_resume,
        )

    def _get_default_model_dir(self) -> Path:
        """Get default model directory."""
        model_dir = os.getenv("HOTSEAT_MODEL_DIR")
        if model_dir:
            return Path(model_dir)
        return Path.home() / "HotSeatAI" / "models"

    @property
    def model_dir(self) -> Path:
        """Get the model directory."""
        return self._model_dir

    def get_model_path(self, model_type: ModelType) -> Path:
        """Get the path for a specific model."""
        model = MODELS[model_type]
        return self._model_dir / model.filename

    def is_downloaded(self, model_type: ModelType) -> bool:
        """Check if a model is downloaded."""
        path = self.get_model_path(model_type)
        return path.exists()

    def get_status(self, model_type: ModelType) -> ModelStatus:
        """Get status of a specific model."""
        model = MODELS[model_type]
        path = self.get_model_path(model_type)

        return ModelStatus(
            type=model_type,
            name=model.name,
            downloaded=path.exists(),
            size_bytes=model.size_bytes,
            path=path if path.exists() else None,
        )

    def get_all_status(self) -> list[ModelStatus]:
        """Get status of all models."""
        return [self.get_status(mt) for mt in ModelType]

    def get_total_size(self) -> int:
        """Get total size of all models in bytes."""
        return sum(m.size_bytes for m in MODELS.values())

    def get_downloaded_size(self) -> int:
        """Get size of downloaded models in bytes."""
        total = 0
        for model_type in ModelType:
            if self.is_downloaded(model_type):
                path = self.get_model_path(model_type)
                total += path.stat().st_size
        return total

    def all_downloaded(self) -> bool:
        """Check if all models are downloaded."""
        return all(self.is_downloaded(mt) for mt in ModelType)

    async def check_all_required_models(self) -> dict:
        """
        Check status of all required models for the application.

        Returns a dictionary with model availability and overall readiness.
        """
        # Check file-based models
        whisper_ready = self.is_downloaded(ModelType.WHISPER)
        tts_amy_ready = self.is_downloaded(ModelType.TTS_AMY)
        tts_joe_ready = self.is_downloaded(ModelType.TTS_JOE)

        # Check Ollama LLM (either Gemma or Qwen)
        llm_ready = False
        for llm_model in LLMModel:
            if await self.check_ollama_model(llm_model.value):
                llm_ready = True
                break

        results = {
            "whisper": whisper_ready,
            "tts_amy": tts_amy_ready,
            "tts_joe": tts_joe_ready,
            "llm": llm_ready,
            "all_ready": whisper_ready and llm_ready,  # TTS is optional
        }

        logger.info(f"Model status check: {results}")
        return results

    async def download(
        self,
        model_type: ModelType,
        progress_callback: Optional[Callable[[DownloadProgress], None]] = None,
        force: bool = False,
    ) -> bool:
        """
        Download a model with resumable download support.

        Args:
            model_type: Type of model to download
            progress_callback: Optional callback for progress updates
            force: Force re-download even if exists

        Returns:
            True if download successful
        """
        model = MODELS[model_type]
        dest_path = self.get_model_path(model_type)

        if dest_path.exists() and not force:
            logger.info(f"Model already exists: {dest_path}")
            self._update_progress(
                model_type, "completed", model.size_bytes, model.size_bytes
            )
            return True

        # Create parent directories
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        # Check for partial download (resumable)
        temp_path = dest_path.with_suffix(".tmp")
        resume_from = 0
        if temp_path.exists() and not force:
            resume_from = temp_path.stat().st_size
            logger.info(f"Resuming download for {model.name} from {resume_from} bytes")
            self._update_progress(model_type, "resuming", resume_from, model.size_bytes)
        else:
            self._update_progress(model_type, "downloading", 0, model.size_bytes)

        # Create cancel event for this download
        self._cancel_events[model_type] = asyncio.Event()

        try:
            headers = {}
            if resume_from > 0:
                headers["Range"] = f"bytes={resume_from}-"

            async with httpx.AsyncClient(
                timeout=httpx.Timeout(30.0, read=None), follow_redirects=True
            ) as client:
                async with client.stream("GET", model.url, headers=headers) as response:
                    # Check if server supports range requests
                    if resume_from > 0 and response.status_code == 206:
                        # Partial content - resume supported
                        logger.info(f"Server supports resume for {model.name}")
                        downloaded = resume_from
                        mode = "ab"  # Append mode
                    elif response.status_code == 200:
                        # Full download (server doesn't support range or fresh start)
                        if resume_from > 0:
                            logger.info(
                                f"Server doesn't support resume for {model.name}, starting fresh"
                            )
                        downloaded = 0
                        resume_from = 0
                        mode = "wb"  # Write mode (overwrite)
                    else:
                        response.raise_for_status()
                        return False

                    # Get total size from content-range or content-length
                    content_range = response.headers.get("content-range", "")
                    if content_range and "/" in content_range:
                        total = int(content_range.split("/")[-1])
                    else:
                        content_length = int(
                            response.headers.get("content-length", model.size_bytes)
                        )
                        total = content_length + resume_from

                    # Initialize progress tracking
                    progress = DownloadProgress(
                        model_type=model_type,
                        total_bytes=total,
                        downloaded_bytes=downloaded,
                        status="downloading",
                        resumed_from_bytes=resume_from,
                    )
                    self._download_progress[model_type] = progress

                    last_callback_time = time.time()

                    with open(temp_path, mode) as f:
                        async for chunk in response.aiter_bytes(chunk_size=CHUNK_SIZE):
                            # Check for cancellation
                            if self._cancel_events[model_type].is_set():
                                logger.info(
                                    f"Download cancelled for {model.name} at {downloaded} bytes"
                                )
                                progress.status = "cancelled"
                                self._download_progress[model_type] = progress
                                # Keep .tmp file for resume capability
                                return False

                            f.write(chunk)
                            downloaded += len(chunk)

                            # Update progress with rolling average speed
                            progress.update_speed(downloaded)
                            progress.status = "downloading"

                            # Throttle callback updates for performance
                            now = time.time()
                            if (
                                progress_callback
                                and (now - last_callback_time)
                                >= PROGRESS_UPDATE_INTERVAL
                            ):
                                progress_callback(progress)
                                last_callback_time = now

                    # Final progress update
                    progress.downloaded_bytes = downloaded
                    progress.status = "verifying" if model.sha256 else "completed"

            # Verify checksum if available
            if model.sha256:
                self._download_progress[model_type].status = "verifying"
                if progress_callback:
                    progress_callback(self._download_progress[model_type])

                if not await self._verify_checksum(temp_path, model.sha256):
                    temp_path.unlink()
                    logger.error(f"Checksum verification failed for {model.name}")
                    self._update_progress(
                        model_type,
                        "error",
                        0,
                        total,
                        error="Checksum verification failed",
                    )
                    return False

            # Move to final location
            shutil.move(str(temp_path), str(dest_path))

            # Download config file if needed
            if model.config_url and model.config_filename:
                config_path = self._model_dir / model.config_filename
                await self._download_file(model.config_url, config_path)

            # Mark as completed
            self._update_progress(model_type, "completed", total, total)
            logger.info(
                f"Successfully downloaded {model.name} ({total / 1024 / 1024:.1f} MB)"
            )
            return True

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error downloading {model.name}: {e}")
            # Don't delete temp file on HTTP errors - allow resume
            self._update_progress(
                model_type,
                "error",
                resume_from,
                model.size_bytes,
                error=f"HTTP {e.response.status_code}",
            )
            return False
        except Exception as e:
            logger.error(f"Failed to download {model.name}: {e}")
            # Keep temp file for potential resume on connection errors
            if "connection" not in str(e).lower():
                if temp_path.exists():
                    temp_path.unlink()
            self._update_progress(
                model_type, "error", resume_from, model.size_bytes, error=str(e)
            )
            return False
        finally:
            # Clean up cancel event
            self._cancel_events.pop(model_type, None)

    async def _download_file(self, url: str, dest: Path) -> bool:
        """Download a file without progress tracking."""
        try:
            async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
                response = await client.get(url)
                response.raise_for_status()
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(response.content)
                return True
        except Exception as e:
            logger.error(f"Failed to download {url}: {e}")
            return False

    async def _verify_checksum(self, path: Path, expected: str) -> bool:
        """Verify file checksum."""
        loop = asyncio.get_event_loop()

        def compute_hash():
            sha256 = hashlib.sha256()
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    sha256.update(chunk)
            return sha256.hexdigest()

        actual = await loop.run_in_executor(None, compute_hash)
        return actual == expected

    async def download_all(
        self,
        progress_callback: Optional[Callable[[DownloadProgress], None]] = None,
        force: bool = False,
    ) -> dict[ModelType, bool]:
        """
        Download all models with parallel download support.

        Downloads whisper and TTS models in parallel for faster completion.

        Args:
            progress_callback: Optional callback for progress updates
            force: Force re-download even if exists

        Returns:
            Dict mapping model type to success status
        """
        self._is_downloading = True
        results = {}

        # Initialize all models as pending
        for model_type in ModelType:
            if not self.is_downloaded(model_type):
                self._update_progress(
                    model_type, "pending", 0, MODELS[model_type].size_bytes
                )

        try:
            # Download file-based models in parallel (whisper, TTS)
            # These don't depend on Ollama
            file_models = [
                ModelType.WHISPER,
                ModelType.TTS_AMY,
                ModelType.TTS_JOE,
            ]

            # Create tasks for parallel download
            tasks = []
            for model_type in file_models:
                if not self.is_downloaded(model_type) or force:
                    tasks.append(
                        self._download_with_result(model_type, progress_callback, force)
                    )

            # Run downloads in parallel
            if tasks:
                logger.info(f"Starting parallel download of {len(tasks)} models")
                parallel_results = await asyncio.gather(*tasks, return_exceptions=True)

                for i, model_type in enumerate(
                    [m for m in file_models if not self.is_downloaded(m) or force]
                ):
                    result = parallel_results[i]
                    if isinstance(result, Exception):
                        logger.error(f"Download failed for {model_type}: {result}")
                        results[model_type] = False
                    else:
                        results[model_type] = result

            # Mark already downloaded models
            for model_type in file_models:
                if model_type not in results:
                    results[model_type] = self.is_downloaded(model_type)

            # LLM models are handled separately via Ollama (not in this method)
            results[ModelType.LLM] = self.is_downloaded(ModelType.LLM)
            results[ModelType.LLM_GEMMA] = True  # Managed by Ollama

        finally:
            self._is_downloading = False

        return results

    async def _download_with_result(
        self,
        model_type: ModelType,
        progress_callback: Optional[Callable[[DownloadProgress], None]],
        force: bool,
    ) -> bool:
        """Wrapper for download that returns result for asyncio.gather."""
        return await self.download(model_type, progress_callback, force)

    async def download_all_parallel(
        self,
        progress_callback: Optional[Callable[[DownloadProgress], None]] = None,
        force: bool = False,
        max_concurrent: int = MAX_CONCURRENT_DOWNLOADS,
    ) -> dict[ModelType, bool]:
        """
        Download all models with controlled parallelism.

        Uses a semaphore to limit concurrent downloads.

        Args:
            progress_callback: Optional callback for progress updates
            force: Force re-download even if exists
            max_concurrent: Maximum number of concurrent downloads

        Returns:
            Dict mapping model type to success status
        """
        self._is_downloading = True
        results = {}
        semaphore = asyncio.Semaphore(max_concurrent)

        async def download_with_semaphore(
            model_type: ModelType,
        ) -> tuple[ModelType, bool]:
            async with semaphore:
                success = await self.download(model_type, progress_callback, force)
                return model_type, success

        # Initialize all models as pending
        models_to_download = []
        for model_type in ModelType:
            if model_type in [ModelType.LLM, ModelType.LLM_GEMMA]:
                continue  # Skip Ollama-managed models
            if not self.is_downloaded(model_type) or force:
                self._update_progress(
                    model_type, "pending", 0, MODELS[model_type].size_bytes
                )
                models_to_download.append(model_type)

        try:
            if models_to_download:
                tasks = [download_with_semaphore(mt) for mt in models_to_download]
                completed = await asyncio.gather(*tasks, return_exceptions=True)

                for result in completed:
                    if isinstance(result, Exception):
                        logger.error(f"Download error: {result}")
                    else:
                        model_type, success = result
                        results[model_type] = success

            # Fill in already-downloaded models
            for model_type in ModelType:
                if model_type not in results:
                    results[model_type] = (
                        self.is_downloaded(model_type)
                        or model_type == ModelType.LLM_GEMMA
                    )

        finally:
            self._is_downloading = False

        return results

    def delete(self, model_type: ModelType) -> bool:
        """Delete a downloaded model."""
        path = self.get_model_path(model_type)
        if path.exists():
            path.unlink()
            logger.info(f"Deleted model: {path}")
            return True
        return False


# Global instance
model_manager = ModelManager()
