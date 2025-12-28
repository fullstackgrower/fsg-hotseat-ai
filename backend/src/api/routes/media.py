"""Media device API routes."""

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class MediaDevice(BaseModel):
    """Media device info."""

    device_id: str
    label: str
    kind: str


class MediaDevicesResponse(BaseModel):
    """Response with available media devices."""

    audio_devices: list[MediaDevice]
    video_devices: list[MediaDevice]


class MediaTestRequest(BaseModel):
    """Request to test a media device."""

    device_id: str
    kind: str  # "audio" or "video"


class MediaTestResponse(BaseModel):
    """Response from media device test."""

    success: bool
    message: str
    latency_ms: int | None = None


@router.get("/devices", response_model=MediaDevicesResponse)
async def list_media_devices():
    """
    List available media devices.

    Note: This endpoint returns placeholder data. Actual device
    enumeration happens on the frontend via browser APIs.
    """
    # Device enumeration is done client-side via navigator.mediaDevices
    # This endpoint exists for API completeness and potential future use
    return MediaDevicesResponse(
        audio_devices=[
            MediaDevice(
                device_id="default",
                label="System Default Microphone",
                kind="audioinput",
            )
        ],
        video_devices=[
            MediaDevice(
                device_id="default",
                label="System Default Camera",
                kind="videoinput",
            )
        ],
    )


@router.post("/test", response_model=MediaTestResponse)
async def test_media_device(request: MediaTestRequest):
    """
    Test a media device.

    Note: This endpoint provides a placeholder response. Actual device
    testing happens on the frontend via browser APIs.
    """
    # Device testing is done client-side
    # This endpoint exists for API completeness
    return MediaTestResponse(
        success=True,
        message=f"Device test for {request.kind} device",
        latency_ms=None,
    )
