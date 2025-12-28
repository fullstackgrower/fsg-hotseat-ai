"""Persona API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import InterviewerPersona, UserProfile, Gender, generate_uuid
from ...storage.database import get_db

router = APIRouter()


class CreatePersonaRequest(BaseModel):
    """Request to create a new persona."""

    name: str = Field(..., min_length=1, max_length=100)
    gender: str = Field(default="neutral")
    role: str = Field(..., min_length=1, max_length=200)
    voice_model: str = Field(default="en_US-amy-medium")


class PersonaResponse(BaseModel):
    """Persona response."""

    id: str
    name: str
    gender: str
    role: str
    avatar_path: Optional[str] = None
    voice_model: str
    created_at: str
    profile_id: str

    class Config:
        from_attributes = True


@router.get("/profiles/{profile_id}/personas", response_model=list[PersonaResponse])
async def list_personas(
    profile_id: str,
    db: AsyncSession = Depends(get_db),
):
    """List all personas for a profile."""
    # Verify profile exists
    result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    result = await db.execute(
        select(InterviewerPersona)
        .where(InterviewerPersona.profile_id == profile_id)
        .order_by(InterviewerPersona.name)
    )
    personas = result.scalars().all()

    return [
        PersonaResponse(
            id=p.id,
            name=p.name,
            gender=p.gender,
            role=p.role,
            avatar_path=p.avatar_path,
            voice_model=p.voice_model,
            created_at=p.created_at.isoformat(),
            profile_id=p.profile_id,
        )
        for p in personas
    ]


@router.post(
    "/profiles/{profile_id}/personas",
    response_model=PersonaResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_persona(
    profile_id: str,
    request: CreatePersonaRequest,
    db: AsyncSession = Depends(get_db),
):
    """Create a new persona for a profile."""
    # Verify profile exists
    result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    persona = InterviewerPersona(
        id=generate_uuid(),
        profile_id=profile_id,
        name=request.name,
        gender=request.gender,
        role=request.role,
        voice_model=request.voice_model,
    )

    db.add(persona)
    await db.commit()
    await db.refresh(persona)

    return PersonaResponse(
        id=persona.id,
        name=persona.name,
        gender=persona.gender,
        role=persona.role,
        avatar_path=persona.avatar_path,
        voice_model=persona.voice_model,
        created_at=persona.created_at.isoformat(),
        profile_id=persona.profile_id,
    )


@router.get("/profiles/{profile_id}/personas/{persona_id}", response_model=PersonaResponse)
async def get_persona(
    profile_id: str,
    persona_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific persona."""
    result = await db.execute(
        select(InterviewerPersona).where(
            InterviewerPersona.id == persona_id,
            InterviewerPersona.profile_id == profile_id,
        )
    )
    persona = result.scalar_one_or_none()

    if not persona:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Persona not found: {persona_id}",
        )

    return PersonaResponse(
        id=persona.id,
        name=persona.name,
        gender=persona.gender,
        role=persona.role,
        avatar_path=persona.avatar_path,
        voice_model=persona.voice_model,
        created_at=persona.created_at.isoformat(),
        profile_id=persona.profile_id,
    )


@router.delete(
    "/profiles/{profile_id}/personas/{persona_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_persona(
    profile_id: str,
    persona_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete a persona."""
    result = await db.execute(
        select(InterviewerPersona).where(
            InterviewerPersona.id == persona_id,
            InterviewerPersona.profile_id == profile_id,
        )
    )
    persona = result.scalar_one_or_none()

    if not persona:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Persona not found: {persona_id}",
        )

    await db.delete(persona)
    await db.commit()
