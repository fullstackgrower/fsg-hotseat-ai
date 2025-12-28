"""Profile API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import UserProfile, DEFAULT_PERSONAS, InterviewerPersona, generate_uuid
from ...storage.database import get_db
from ...storage.filesystem import storage

router = APIRouter()


class CreateProfileRequest(BaseModel):
    """Request to create a new profile."""

    name: str = Field(..., min_length=1, max_length=100)
    preferences: Optional[dict] = None


class UpdateProfileRequest(BaseModel):
    """Request to update a profile."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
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

    class Config:
        from_attributes = True


@router.post("", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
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
        persona = InterviewerPersona(
            id=generate_uuid(),
            profile_id=profile.id,
            **persona_data,
        )
        db.add(persona)

    await db.commit()
    await db.refresh(profile)

    return ProfileResponse(
        id=profile.id,
        name=profile.name,
        resume_text=profile.resume_text,
        resume_skills=profile.resume_skills,
        preferences=profile.preferences,
        storage_path=profile.storage_path,
        created_at=profile.created_at.isoformat(),
        updated_at=profile.updated_at.isoformat(),
    )


@router.get("", response_model=list[ProfileResponse])
async def list_profiles(
    db: AsyncSession = Depends(get_db),
):
    """List all user profiles."""
    result = await db.execute(select(UserProfile).order_by(UserProfile.name))
    profiles = result.scalars().all()

    return [
        ProfileResponse(
            id=p.id,
            name=p.name,
            resume_text=p.resume_text,
            resume_skills=p.resume_skills,
            preferences=p.preferences,
            storage_path=p.storage_path,
            created_at=p.created_at.isoformat(),
            updated_at=p.updated_at.isoformat(),
        )
        for p in profiles
    ]


@router.get("/{profile_id}", response_model=ProfileResponse)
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

    return ProfileResponse(
        id=profile.id,
        name=profile.name,
        resume_text=profile.resume_text,
        resume_skills=profile.resume_skills,
        preferences=profile.preferences,
        storage_path=profile.storage_path,
        created_at=profile.created_at.isoformat(),
        updated_at=profile.updated_at.isoformat(),
    )


@router.patch("/{profile_id}", response_model=ProfileResponse)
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
    if request.preferences:
        profile.preferences = {**profile.preferences, **request.preferences}

    await db.commit()
    await db.refresh(profile)

    return ProfileResponse(
        id=profile.id,
        name=profile.name,
        resume_text=profile.resume_text,
        resume_skills=profile.resume_skills,
        preferences=profile.preferences,
        storage_path=profile.storage_path,
        created_at=profile.created_at.isoformat(),
        updated_at=profile.updated_at.isoformat(),
    )


@router.delete("/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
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
