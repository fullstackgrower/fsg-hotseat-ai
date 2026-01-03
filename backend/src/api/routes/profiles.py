"""Profile API routes."""

import os
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import UserProfile, DEFAULT_PERSONAS, InterviewerPersona, generate_uuid
from ...storage.database import get_db
from ...storage.filesystem import storage
from ...services.data_exporter import DataExporter
from ..utils import to_utc_isoformat

router = APIRouter()


class CreateProfileRequest(BaseModel):
    """Request to create a new profile."""

    name: str = Field(..., min_length=1, max_length=100)
    preferences: Optional[dict] = None


class UpdateProfileRequest(BaseModel):
    """Request to update a profile."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    target_role: Optional[str] = Field(None, max_length=100)
    experience_level: Optional[str] = Field(None, pattern="^(junior|mid|senior|lead)$")
    preferences: Optional[dict] = None


class ProfileResponse(BaseModel):
    """Profile response."""

    id: str
    name: str
    resume_text: Optional[str] = None
    resume_skills: Optional[list[str]] = None
    preferences: dict
    storage_path: str
    created_at: str
    updated_at: str
    # Convenience fields (from preferences)
    target_role: Optional[str] = None
    experience_level: Optional[str] = None

    class Config:
        from_attributes = True


def _build_profile_response(profile: UserProfile) -> ProfileResponse:
    """Build ProfileResponse with convenience fields from preferences."""
    return ProfileResponse(
        id=profile.id,
        name=profile.name,
        resume_text=profile.resume_text,
        resume_skills=profile.resume_skills,
        preferences=profile.preferences,
        storage_path=profile.storage_path,
        created_at=to_utc_isoformat(profile.created_at),
        updated_at=to_utc_isoformat(profile.updated_at),
        target_role=profile.preferences.get("target_role"),
        experience_level=profile.preferences.get("experience_level"),
    )


@router.post("/profiles", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_profile(
    request: CreateProfileRequest,
    db: AsyncSession = Depends(get_db),
):
    """Create a new user profile."""
    # Check for duplicate name
    existing = await db.execute(
        select(UserProfile).where(UserProfile.name == request.name)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Profile with name '{request.name}' already exists",
        )

    # Create profile directory
    profile_dir = storage.create_profile_directories(request.name)

    # Create profile
    profile = UserProfile(
        id=generate_uuid(),
        name=request.name,
        preferences=request.preferences or {},
        storage_path=str(profile_dir),
    )

    db.add(profile)
    await db.flush()

    # Create default personas for this profile
    for persona_data in DEFAULT_PERSONAS:
        # Exclude 'category' as it's not a model field
        data = {k: v for k, v in persona_data.items() if k != 'category'}
        persona = InterviewerPersona(
            id=generate_uuid(),
            profile_id=profile.id,
            **data,
        )
        db.add(persona)

    await db.commit()
    await db.refresh(profile)

    return _build_profile_response(profile)


@router.get("/profiles", response_model=list[ProfileResponse])
async def list_profiles(
    db: AsyncSession = Depends(get_db),
):
    """List all user profiles."""
    result = await db.execute(select(UserProfile).order_by(UserProfile.name))
    profiles = result.scalars().all()

    return [_build_profile_response(p) for p in profiles]


@router.get("/profiles/{profile_id}", response_model=ProfileResponse)
async def get_profile(
    profile_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific profile by ID."""
    result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = result.scalar_one_or_none()

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    return _build_profile_response(profile)


@router.patch("/profiles/{profile_id}", response_model=ProfileResponse)
async def update_profile(
    profile_id: str,
    request: UpdateProfileRequest,
    db: AsyncSession = Depends(get_db),
):
    """Update a profile."""
    result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = result.scalar_one_or_none()

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    if request.name:
        profile.name = request.name

    # Build updated preferences
    updated_prefs = dict(profile.preferences)

    # Handle target_role and experience_level (stored in preferences)
    if request.target_role is not None:
        updated_prefs["target_role"] = request.target_role
    if request.experience_level is not None:
        updated_prefs["experience_level"] = request.experience_level

    # Merge any additional preferences from request
    if request.preferences:
        updated_prefs.update(request.preferences)

    profile.preferences = updated_prefs

    await db.commit()
    await db.refresh(profile)

    return _build_profile_response(profile)


@router.delete("/profiles/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_profile(
    profile_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete a profile and all associated data."""
    result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = result.scalar_one_or_none()

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    # Delete filesystem data
    storage.delete_profile(profile.name)

    # Delete database record (cascades to related entities)
    await db.delete(profile)
    await db.commit()


# =============================================================================
# Export / Import Routes
# =============================================================================


class ExportResponse(BaseModel):
    """Response for export operation."""
    success: bool
    file_name: str
    file_size_bytes: int
    sessions_exported: int
    error: Optional[str] = None


class ImportResponse(BaseModel):
    """Response for import operation."""
    success: bool
    profile_id: Optional[str] = None
    profile_name: Optional[str] = None
    sessions_imported: int
    errors: list[str] = []


@router.get("/profiles/{profile_id}/export")
async def export_profile(
    profile_id: str,
    include_audio: bool = True,
    include_snapshots: bool = False,
    db: AsyncSession = Depends(get_db),
):
    """Export a profile and all its data to a downloadable ZIP file.

    Args:
        profile_id: Profile ID to export
        include_audio: Include audio recordings (default: True)
        include_snapshots: Include video snapshots (default: False)

    Returns:
        ZIP file download
    """
    # Verify profile exists
    result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    exporter = DataExporter(db, storage)
    export_result = await exporter.export_profile(
        profile_id=profile_id,
        include_audio=include_audio,
        include_snapshots=include_snapshots,
    )

    if not export_result.success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=export_result.error or "Export failed",
        )

    # Return file for download
    file_name = os.path.basename(export_result.file_path)
    return FileResponse(
        path=export_result.file_path,
        filename=file_name,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{file_name}"',
            "X-Sessions-Exported": str(export_result.sessions_exported),
        },
    )


@router.post("/profiles/import", response_model=ImportResponse)
async def import_profile(
    file: UploadFile = File(...),
    new_name: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """Import a profile from an uploaded ZIP archive.

    Args:
        file: ZIP file to import
        new_name: Optional new name for the imported profile

    Returns:
        ImportResponse with status and counts
    """
    if not file.filename or not file.filename.endswith(".zip"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a .zip archive",
        )

    # Save uploaded file temporarily
    import tempfile
    with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as temp_file:
        content = await file.read()
        temp_file.write(content)
        temp_path = temp_file.name

    try:
        exporter = DataExporter(db, storage)
        import_result = await exporter.import_profile(
            archive_path=temp_path,
            new_profile_name=new_name,
        )

        if not import_result.success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=import_result.errors[0] if import_result.errors else "Import failed",
            )

        # Get the imported profile name
        profile_name = None
        if import_result.profile_id:
            result = await db.execute(
                select(UserProfile).where(UserProfile.id == import_result.profile_id)
            )
            imported_profile = result.scalar_one_or_none()
            if imported_profile:
                profile_name = imported_profile.name

        return ImportResponse(
            success=True,
            profile_id=import_result.profile_id,
            profile_name=profile_name,
            sessions_imported=import_result.sessions_imported,
            errors=import_result.errors,
        )

    finally:
        # Clean up temp file
        if os.path.exists(temp_path):
            os.unlink(temp_path)
