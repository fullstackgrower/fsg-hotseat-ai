"""AI Model Manager for download and status tracking."""

import asyncio
import hashlib
import logging
import os
import shutil
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Callable, Optional

import httpx

logger = logging.getLogger(__name__)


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
    GEMMA_4B = "gemma3:4b"  # Preferred default
    QWEN_3B = "qwen2.5:3b"  # Fallback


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
    status: str = "pending"  # pending, downloading, completed, error, verifying
    error: Optional[str] = None

    @property
    def percentage(self) -> float:
        if self.total_bytes == 0:
            return 0.0
        return (self.downloaded_bytes / self.total_bytes) * 100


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
    """

    def __init__(self, model_dir: Optional[Path] = None):
        self._model_dir = model_dir or self._get_default_model_dir()
        self._download_tasks: dict[ModelType, asyncio.Task] = {}
        self._download_progress: dict[ModelType, DownloadProgress] = {}
        self._is_downloading: bool = False
        # Current LLM model selection - prefer Gemma 3 4B, fallback to env var or Qwen
        env_model = os.getenv("LLM_MODEL")
        if env_model:
            self._current_llm = LLMModel(env_model)
        else:
            # Default to Gemma 3 4B (will be verified on first availability check)
            self._current_llm = LLMModel.GEMMA_4B
        self._llm_auto_selected = False  # Track if we've auto-selected based on availability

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

        Prefers Gemma 3 4B if available, otherwise falls back to Qwen 3B.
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
            if hasattr(response, 'models'):
                # New Ollama library format - response is an object
                models_list = response.models or []
                model_names = []
                for m in models_list:
                    # Model object has 'model' or 'name' attribute
                    name = getattr(m, 'model', None) or getattr(m, 'name', '')
                    if name:
                        model_names.append(name)
            else:
                # Old dict format
                models_list = response.get("models", []) if isinstance(response, dict) else []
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
                    if hasattr(progress, '__dict__'):
                        progress_callback(vars(progress))
                    else:
                        progress_callback(progress)

                # Get status - handle both dict and object formats
                status = getattr(progress, 'status', None) or (progress.get("status", "") if isinstance(progress, dict) else "")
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
            models.append({
                "id": llm_model.value,
                "name": "Gemma 3 4B" if llm_model == LLMModel.GEMMA_4B else "Qwen 2.5 3B",
                "available": is_available,
                "selected": llm_model == self._current_llm,
                "size_gb": 3.0 if llm_model == LLMModel.GEMMA_4B else 2.0,
            })
        return models

    def get_download_progress(self) -> dict[str, DownloadProgress]:
        """Get current download progress for all models."""
        return {mt.value: self._download_progress.get(mt) for mt in ModelType}

    def is_currently_downloading(self) -> bool:
        """Check if any downloads are in progress."""
        return self._is_downloading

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
        self._download_progress[model_type] = DownloadProgress(
            model_type=model_type,
            total_bytes=total_bytes or MODELS[model_type].size_bytes,
            downloaded_bytes=downloaded_bytes,
            speed_bps=speed_bps,
            eta_seconds=eta_seconds,
            status=status,
            error=error,
        )

    def _get_default_model_dir(self) -> Path:
        """Get default model directory."""
        model_dir = os.getenv("HOTSEAT_MODEL_DIR")
        if model_dir:
            return Path(model_dir)
        return Path.home() / ".hotseat-ai" / "models"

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

    async def download(
        self,
        model_type: ModelType,
        progress_callback: Optional[Callable[[DownloadProgress], None]] = None,
        force: bool = False,
    ) -> bool:
        """
        Download a model.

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
            self._update_progress(model_type, "completed", model.size_bytes, model.size_bytes)
            return True

        # Mark as downloading
        self._update_progress(model_type, "downloading", 0, model.size_bytes)

        # Create parent directories
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        # Download to temp file first
        temp_path = dest_path.with_suffix(".tmp")

        try:
            async with httpx.AsyncClient(timeout=None, follow_redirects=True) as client:
                async with client.stream("GET", model.url) as response:
                    response.raise_for_status()

                    total = int(response.headers.get("content-length", model.size_bytes))
                    downloaded = 0
                    start_time = asyncio.get_event_loop().time()

                    with open(temp_path, "wb") as f:
                        async for chunk in response.aiter_bytes(chunk_size=1024 * 1024):
                            f.write(chunk)
                            downloaded += len(chunk)

                            elapsed = asyncio.get_event_loop().time() - start_time
                            speed = downloaded / elapsed if elapsed > 0 else 0
                            eta = (total - downloaded) / speed if speed > 0 else 0

                            # Update global progress
                            self._update_progress(
                                model_type, "downloading", downloaded, total, speed, eta
                            )

                            if progress_callback:
                                progress_callback(self._download_progress[model_type])

            # Verify checksum if available
            if model.sha256:
                self._update_progress(model_type, "verifying", total, total)
                if not await self._verify_checksum(temp_path, model.sha256):
                    temp_path.unlink()
                    logger.error(f"Checksum verification failed for {model.name}")
                    self._update_progress(
                        model_type, "error", 0, total, error="Checksum verification failed"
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
            logger.info(f"Successfully downloaded {model.name}")
            return True

        except Exception as e:
            logger.error(f"Failed to download {model.name}: {e}")
            if temp_path.exists():
                temp_path.unlink()
            self._update_progress(model_type, "error", 0, model.size_bytes, error=str(e))
            return False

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
        Download all models.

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
                self._update_progress(model_type, "pending", 0, MODELS[model_type].size_bytes)

        try:
            for model_type in ModelType:
                success = await self.download(model_type, progress_callback, force)
                results[model_type] = success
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
