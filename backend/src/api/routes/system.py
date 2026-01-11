"""System API routes."""

import asyncio
import base64
import json
import time
from pathlib import Path
from typing import Optional

import numpy as np
from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import StreamingResponse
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
    status: str  # pending, downloading, verifying, completed, error, cancelled, resuming
    progress_percentage: float
    downloaded_bytes: int
    total_bytes: int
    speed_bps: float
    eta_seconds: float
    error: Optional[str] = None
    can_resume: bool = False  # True if partial .tmp file exists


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
            name=m.type.value,  # Use type value (e.g., "whisper", "tts_amy") for API consistency
            downloaded=m.downloaded,
            size_bytes=m.size_bytes,
            version=m.version,
        )
        for m in model_statuses
    ]


class DownloadModelsRequest(BaseModel):
    """Request body for downloading models."""

    models: Optional[list[str]] = None


@router.post("/models")
async def download_models(
    background_tasks: BackgroundTasks,
    request: Optional[DownloadModelsRequest] = None,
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

    models = request.models if request else None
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
        # Use type value (e.g., "whisper", "tts_amy") for API consistency
        model_id = model_status.type.value

        if progress:
            models.append(DownloadProgressResponse(
                model=model_id,
                status=progress.status,
                progress_percentage=progress.percentage,
                downloaded_bytes=progress.downloaded_bytes,
                total_bytes=progress.total_bytes,
                speed_bps=progress.speed_bps,
                eta_seconds=progress.eta_seconds,
                error=progress.error,
                can_resume=progress.can_resume,
            ))
        else:
            # No active progress - check if already downloaded
            models.append(DownloadProgressResponse(
                model=model_id,
                status="completed" if model_status.downloaded else "pending",
                progress_percentage=100.0 if model_status.downloaded else 0.0,
                downloaded_bytes=model_status.size_bytes if model_status.downloaded else 0,
                total_bytes=model_status.size_bytes,
                speed_bps=0.0,
                eta_seconds=0.0,
                error=None,
                can_resume=False,
            ))

    return AllDownloadProgressResponse(
        is_downloading=model_manager.is_currently_downloading(),
        models=models,
    )


class CancelDownloadRequest(BaseModel):
    """Request to cancel model download(s)."""

    model_type: Optional[str] = None


class CancelDownloadResponse(BaseModel):
    """Response from cancel download request."""

    cancelled: bool
    model_type: str
    message: str


@router.post("/models/cancel", response_model=CancelDownloadResponse)
async def cancel_download(request: CancelDownloadRequest = None):
    """
    Cancel active model download(s).

    If model_type is specified, cancels that specific download.
    If not specified, cancels all active downloads.
    """
    if request and request.model_type:
        # Cancel specific model
        try:
            mt = ModelType(request.model_type)
            success = model_manager.request_cancel(mt)
            return CancelDownloadResponse(
                cancelled=success,
                model_type=request.model_type,
                message=(
                    f"Cancelled download for {request.model_type}"
                    if success
                    else f"No active download for {request.model_type}"
                ),
            )
        except ValueError:
            return CancelDownloadResponse(
                cancelled=False,
                model_type=request.model_type,
                message=f"Invalid model type: {request.model_type}",
            )
    else:
        # Cancel all
        count = model_manager.cancel_all()
        return CancelDownloadResponse(
            cancelled=count > 0,
            model_type="all",
            message=(
                f"Cancelled {count} download(s)"
                if count > 0
                else "No active downloads to cancel"
            ),
        )


class ActiveDownloadsResponse(BaseModel):
    """Response listing active downloads."""

    active: list[str]
    count: int


@router.get("/models/active", response_model=ActiveDownloadsResponse)
async def get_active_downloads():
    """Get list of currently active downloads."""
    active = model_manager.get_active_downloads()
    return ActiveDownloadsResponse(
        active=[m.value for m in active],
        count=len(active),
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


# ============= Ollama Status Endpoints =============

@router.get("/ollama/status")
async def get_ollama_status():
    """Check if Ollama is running and responsive."""
    try:
        import ollama
        client = ollama.AsyncClient(host="http://localhost:11434")
        await client.list()
        return {"status": "running", "connected": True}
    except Exception as e:
        return {"status": "not_running", "connected": False, "error": str(e)}


@router.get("/ollama/models")
async def list_ollama_models():
    """List all downloaded Ollama models."""
    try:
        import ollama
        client = ollama.AsyncClient(host="http://localhost:11434")
        response = await client.list()
        models = response.get('models', []) if isinstance(response, dict) else []
        return {
            "models": [
                {
                    "name": m.get('name', ''),
                    "size": m.get('size', 0),
                    "modified": str(m.get('modified_at', '')),
                }
                for m in models
            ]
        }
    except Exception as e:
        return {"models": [], "error": str(e)}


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


@router.get("/llm-models/{model_id}/pull-stream")
async def pull_llm_model_stream(model_id: str):
    """
    Download/pull an LLM model via Ollama with streaming progress.

    Returns Server-Sent Events (SSE) with real-time download progress.
    """
    try:
        target_model = LLMModel(model_id)
    except ValueError:
        async def error_stream():
            yield f"data: {json.dumps({'error': f'Invalid model ID: {model_id}'})}\n\n"
        return StreamingResponse(error_stream(), media_type="text/event-stream")

    # Check if already available
    is_available = await model_manager.check_ollama_model(target_model.value)
    if is_available:
        async def already_done():
            yield f"data: {json.dumps({'status': 'already_available', 'completed': True, 'percentage': 100})}\n\n"
        return StreamingResponse(already_done(), media_type="text/event-stream")

    async def progress_stream():
        """Generator that streams Ollama pull progress as SSE."""
        import ollama

        try:
            client = ollama.AsyncClient()
            total_size = 0
            downloaded_size = 0
            last_percentage = -1
            start_time = time.time()

            async for progress in await client.pull(target_model.value, stream=True):
                # Extract progress info - handle both dict and object formats
                if hasattr(progress, '__dict__'):
                    status = getattr(progress, 'status', '')
                    completed = getattr(progress, 'completed', 0) or 0
                    total = getattr(progress, 'total', 0) or 0
                    digest = getattr(progress, 'digest', '')
                else:
                    status = progress.get('status', '')
                    completed = progress.get('completed', 0) or 0
                    total = progress.get('total', 0) or 0
                    digest = progress.get('digest', '')

                # Track download progress
                if total > 0:
                    if total > total_size:
                        total_size = total
                    downloaded_size = completed

                    percentage = (completed / total) * 100
                    elapsed = time.time() - start_time
                    speed_bps = completed / elapsed if elapsed > 0 else 0
                    eta_seconds = (total - completed) / speed_bps if speed_bps > 0 else 0

                    # Only send updates every 1% to reduce traffic
                    current_pct = int(percentage)
                    if current_pct != last_percentage or status in ['success', 'error']:
                        last_percentage = current_pct

                        progress_data = {
                            'status': status,
                            'completed': completed,
                            'total': total,
                            'percentage': round(percentage, 1),
                            'speed_mbps': round(speed_bps / 1024 / 1024, 2),
                            'eta_seconds': round(eta_seconds),
                            'digest': digest,
                        }
                        yield f"data: {json.dumps(progress_data)}\n\n"
                else:
                    # Status update without size info
                    yield f"data: {json.dumps({'status': status, 'digest': digest})}\n\n"

                # Check for completion or error
                if status == 'success':
                    yield f"data: {json.dumps({'status': 'completed', 'completed': True, 'percentage': 100})}\n\n"
                    break
                elif 'error' in status.lower():
                    yield f"data: {json.dumps({'status': 'error', 'error': status})}\n\n"
                    break

        except Exception as e:
            yield f"data: {json.dumps({'status': 'error', 'error': str(e)})}\n\n"

    return StreamingResponse(
        progress_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        }
    )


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
