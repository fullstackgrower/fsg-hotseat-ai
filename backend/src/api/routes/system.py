"""System API routes."""

import base64
import time
from pathlib import Path
from typing import Optional

import numpy as np
from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel

from ...ai import model_manager, ModelType, ModelStatus as AIModelStatus, LLMModel, stt
from ...storage.filesystem import storage

router = APIRouter()

# Track server start time
_start_time = time.time()


class ModelStatusResponse(BaseModel):
    """Model status response."""

    name: str
    downloaded: bool
    size_bytes: int
    version: Optional[str] = None


class StorageStatusResponse(BaseModel):
    """Storage status response."""

    path: str
    total_bytes: int
    available_bytes: int
    database_size_bytes: int


class SystemStatusResponse(BaseModel):
    """System status response."""

    status: str
    models: list[ModelStatusResponse]
    storage: StorageStatusResponse
    uptime_seconds: int


class StorageConfigRequest(BaseModel):
    """Request to update storage configuration."""

    path: str


class DownloadProgressResponse(BaseModel):
    """Model download progress response."""

    model: str
    status: str  # pending, downloading, verifying, completed, error
    progress_percentage: float
    downloaded_bytes: int
    total_bytes: int
    speed_bps: float
    eta_seconds: float
    error: Optional[str] = None


class AllDownloadProgressResponse(BaseModel):
    """Response containing download progress for all models."""

    is_downloading: bool
    models: list[DownloadProgressResponse]


@router.get("/status", response_model=SystemStatusResponse)
async def get_system_status():
    """Get overall system status."""
    # Get model statuses
    model_statuses = model_manager.get_all_status()

    # Check if all models are available
    all_downloaded = all(m.downloaded for m in model_statuses)
    status = "healthy" if all_downloaded else "degraded"

    # Get storage stats
    storage_stats = storage.get_storage_stats()

    return SystemStatusResponse(
        status=status,
        models=[
            ModelStatusResponse(
                name=m.name,
                downloaded=m.downloaded,
                size_bytes=m.size_bytes,
                version=m.version,
            )
            for m in model_statuses
        ],
        storage=StorageStatusResponse(**storage_stats),
        uptime_seconds=int(time.time() - _start_time),
    )


@router.get("/health")
async def health_check():
    """Simple health check endpoint."""
    return {"status": "healthy"}


@router.get("/models", response_model=list[ModelStatusResponse])
async def list_models():
    """List all AI models and their status."""
    model_statuses = model_manager.get_all_status()

    return [
        ModelStatusResponse(
            name=m.name,
            downloaded=m.downloaded,
            size_bytes=m.size_bytes,
            version=m.version,
        )
        for m in model_statuses
    ]


@router.post("/models")
async def download_models(
    background_tasks: BackgroundTasks,
    models: Optional[list[str]] = None,
):
    """
    Trigger download of AI models.

    If no models specified, downloads all required models.
    """
    # Check if already downloading
    if model_manager.is_currently_downloading():
        return {
            "status": "already_downloading",
            "message": "A download is already in progress",
        }

    if models:
        # Download specific models
        model_types = []
        for name in models:
            try:
                model_types.append(ModelType(name))
            except ValueError:
                pass
    else:
        # Download all models
        model_types = list(ModelType)

    # Filter to models not already downloaded
    models_to_download = [m for m in model_types if not model_manager.is_downloaded(m)]

    if not models_to_download:
        return {
            "status": "completed",
            "message": "All models are already downloaded",
        }

    # Queue download_all in background for proper progress tracking
    background_tasks.add_task(model_manager.download_all)

    return {
        "status": "downloading",
        "models": [m.value for m in models_to_download],
        "total_size_bytes": sum(
            model_manager.get_status(m).size_bytes for m in models_to_download
        ),
    }


@router.get("/models/progress", response_model=AllDownloadProgressResponse)
async def get_download_progress():
    """Get real-time download progress for all models."""
    progress_dict = model_manager.get_download_progress()
    model_statuses = model_manager.get_all_status()

    models = []
    for model_status in model_statuses:
        progress = progress_dict.get(model_status.type.value)

        if progress:
            models.append(DownloadProgressResponse(
                model=model_status.name,
                status=progress.status,
                progress_percentage=progress.percentage,
                downloaded_bytes=progress.downloaded_bytes,
                total_bytes=progress.total_bytes,
                speed_bps=progress.speed_bps,
                eta_seconds=progress.eta_seconds,
                error=progress.error,
            ))
        else:
            # No active progress - check if already downloaded
            models.append(DownloadProgressResponse(
                model=model_status.name,
                status="completed" if model_status.downloaded else "pending",
                progress_percentage=100.0 if model_status.downloaded else 0.0,
                downloaded_bytes=model_status.size_bytes if model_status.downloaded else 0,
                total_bytes=model_status.size_bytes,
                speed_bps=0.0,
                eta_seconds=0.0,
                error=None,
            ))

    return AllDownloadProgressResponse(
        is_downloading=model_manager.is_currently_downloading(),
        models=models,
    )


@router.get("/storage", response_model=StorageStatusResponse)
async def get_storage_status():
    """Get storage status and usage."""
    stats = storage.get_storage_stats()
    return StorageStatusResponse(**stats)


@router.patch("/storage")
async def update_storage_location(request: StorageConfigRequest):
    """
    Update the storage location.

    Note: This requires application restart to take effect.
    """
    new_path = Path(request.path)

    # Validate path
    if not new_path.exists():
        try:
            new_path.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            return {
                "success": False,
                "error": f"Cannot create directory: {str(e)}",
            }

    if not new_path.is_dir():
        return {
            "success": False,
            "error": "Path is not a directory",
        }

    # Check write permissions
    test_file = new_path / ".write_test"
    try:
        test_file.touch()
        test_file.unlink()
    except Exception:
        return {
            "success": False,
            "error": "Directory is not writable",
        }

    return {
        "success": True,
        "path": str(new_path),
        "message": "Storage location updated. Restart required for changes to take effect.",
    }


# ============= LLM Model Selection Endpoints =============

class LLMModelResponse(BaseModel):
    """LLM model information."""
    id: str
    name: str
    available: bool
    selected: bool
    size_gb: float


class SetLLMModelRequest(BaseModel):
    """Request to set the current LLM model."""
    model_id: str


@router.get("/llm-models", response_model=list[LLMModelResponse])
async def get_llm_models():
    """Get available LLM models and their status."""
    models = await model_manager.get_available_llm_models()
    return [LLMModelResponse(**m) for m in models]


@router.get("/llm-models/current")
async def get_current_llm_model():
    """Get the currently selected LLM model."""
    current = model_manager.current_llm
    is_available = await model_manager.check_ollama_model(current.value)
    return {
        "model_id": current.value,
        "name": "Qwen 2.5 3B" if current == LLMModel.QWEN_3B else "Gemma 3 4B",
        "available": is_available,
    }


@router.post("/llm-models/current")
async def set_current_llm_model(request: SetLLMModelRequest):
    """Set the current LLM model."""
    try:
        new_model = LLMModel(request.model_id)
    except ValueError:
        return {
            "success": False,
            "error": f"Invalid model ID: {request.model_id}. Valid options: {[m.value for m in LLMModel]}",
        }

    # Check if model is available
    is_available = await model_manager.check_ollama_model(new_model.value)
    if not is_available:
        return {
            "success": False,
            "error": f"Model {new_model.value} is not available. Please download it first.",
            "available": False,
        }

    model_manager.set_current_llm(new_model)
    return {
        "success": True,
        "model_id": new_model.value,
        "message": f"LLM model switched to {new_model.value}",
    }


@router.post("/llm-models/{model_id}/pull")
async def pull_llm_model(model_id: str, background_tasks: BackgroundTasks):
    """Download/pull an LLM model via Ollama."""
    try:
        target_model = LLMModel(model_id)
    except ValueError:
        return {
            "success": False,
            "error": f"Invalid model ID: {model_id}",
        }

    # Check if already available
    is_available = await model_manager.check_ollama_model(target_model.value)
    if is_available:
        return {
            "success": True,
            "status": "already_available",
            "message": f"Model {model_id} is already available",
        }

    # Start pull in background
    async def pull_model():
        await model_manager.pull_ollama_model(target_model.value)

    background_tasks.add_task(pull_model)

    return {
        "success": True,
        "status": "pulling",
        "message": f"Started downloading {model_id}. This may take a few minutes.",
    }


# ============= Transcription Test Endpoint =============

class TranscriptionTestRequest(BaseModel):
    """Request for testing transcription."""
    audio_data: str  # base64-encoded PCM audio data (16-bit signed integers)
    sample_rate: int = 16000


class TranscriptionTestResponse(BaseModel):
    """Response from transcription test."""
    success: bool
    text: str = ""
    duration_ms: int = 0
    confidence: float = 0.0
    error: Optional[str] = None


@router.post("/test-transcription", response_model=TranscriptionTestResponse)
async def test_transcription(request: TranscriptionTestRequest):
    """
    Test transcription with provided audio data.

    Accepts base64-encoded PCM audio (16-bit signed integers at specified sample rate)
    and returns transcribed text.
    """
    start_time = time.time()

    try:
        # Check if STT is initialized
        if not stt._model:
            await stt.initialize()

        # Decode base64 audio
        audio_bytes = base64.b64decode(request.audio_data)

        # Convert bytes to float32 array (expected by whisper)
        # PCM is 16-bit signed integers, need to normalize to -1.0 to 1.0
        audio_int16 = np.frombuffer(audio_bytes, dtype=np.int16)
        audio_float32 = audio_int16.astype(np.float32) / 32768.0

        # Transcribe
        result = await stt.transcribe(
            audio_float32.tobytes(),
            sample_rate=request.sample_rate,
        )

        duration_ms = int((time.time() - start_time) * 1000)

        return TranscriptionTestResponse(
            success=True,
            text=result.text.strip(),
            duration_ms=duration_ms,
            confidence=result.confidence,
        )

    except Exception as e:
        return TranscriptionTestResponse(
            success=False,
            error=str(e),
            duration_ms=int((time.time() - start_time) * 1000),
        )
