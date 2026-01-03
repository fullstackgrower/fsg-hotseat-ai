"""Persona API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import InterviewerPersona, UserProfile, Gender, InterviewMode, generate_uuid
from ...models.persona import DEFAULT_PERSONAS, TEMPLATE_PERSONAS
from ...storage.database import get_db
from ..utils import to_utc_isoformat

router = APIRouter()


class CreatePersonaRequest(BaseModel):
    """Request to create a new persona."""

    name: str = Field(..., min_length=1, max_length=100)
    gender: str = Field(default="neutral")
    role: str = Field(..., min_length=1, max_length=200)
    voice_model: str = Field(default="en_US-amy-medium")
    # New fields for targeted mode
    company: Optional[str] = Field(default=None, max_length=200)
    style_notes: Optional[str] = Field(default=None)
    is_template: bool = Field(default=False)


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
    # New fields
    company: Optional[str] = None
    is_template: bool = False
    style_notes: Optional[str] = None

    class Config:
        from_attributes = True


class TemplatePersonaResponse(BaseModel):
    """Template persona for quick-start mode (not persisted per profile)."""

    name: str
    gender: str
    role: str
    voice_model: str
    is_template: bool = True
    style_notes: Optional[str] = None
    category: str


class TemplatePersonasByCategoryResponse(BaseModel):
    """Template personas organized by category."""

    categories: dict[str, list[TemplatePersonaResponse]]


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

    # Check and seed any missing default personas
    result = await db.execute(
        select(InterviewerPersona.name)
        .where(InterviewerPersona.profile_id == profile_id)
    )
    existing_names = {row[0] for row in result.fetchall()}

    # Add missing default personas
    seeded = False
    for persona_data in DEFAULT_PERSONAS:
        if persona_data["name"] not in existing_names:
            # Exclude 'category' as it's not a model field
            data = {k: v for k, v in persona_data.items() if k != 'category'}
            persona = InterviewerPersona(
                id=generate_uuid(),
                profile_id=profile_id,
                **data,
            )
            db.add(persona)
            seeded = True

    if seeded:
        await db.commit()

    # Fetch all personas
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
            created_at=to_utc_isoformat(p.created_at),
            profile_id=p.profile_id,
            company=p.company,
            is_template=p.is_template,
            style_notes=p.style_notes,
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
        company=request.company,
        style_notes=request.style_notes,
        is_template=request.is_template,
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
        created_at=to_utc_isoformat(persona.created_at),
        profile_id=persona.profile_id,
        company=persona.company,
        is_template=persona.is_template,
        style_notes=persona.style_notes,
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
        created_at=to_utc_isoformat(persona.created_at),
        profile_id=persona.profile_id,
        company=persona.company,
        is_template=persona.is_template,
        style_notes=persona.style_notes,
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


# ============================================================================
# Template Personas (Quick-Start Mode)
# ============================================================================

@router.get("/template-personas", response_model=TemplatePersonasByCategoryResponse)
async def get_template_personas():
    """Get all template personas organized by category.

    These are predefined interviewer personas for quick-start mode.
    They are not persisted per-profile but can be used to create sessions.
    """
    categories = {}
    for category, personas in TEMPLATE_PERSONAS.items():
        categories[category] = [
            TemplatePersonaResponse(
                name=p["name"],
                gender=p["gender"],
                role=p["role"],
                voice_model=p["voice_model"],
                is_template=True,
                style_notes=p.get("style_notes"),
                category=category,
            )
            for p in personas
        ]

    return TemplatePersonasByCategoryResponse(categories=categories)


@router.post(
    "/profiles/{profile_id}/personas/from-template",
    response_model=PersonaResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_persona_from_template(
    profile_id: str,
    template_name: str,
    category: str,
    db: AsyncSession = Depends(get_db),
):
    """Create a persona from a template for quick-start mode.

    This finds the template by name and category, creates a persisted
    persona for the profile, and returns it for session creation.
    """
    # Verify profile exists
    result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    # Find template
    if category not in TEMPLATE_PERSONAS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category not found: {category}",
        )

    template = None
    for p in TEMPLATE_PERSONAS[category]:
        if p["name"] == template_name:
            template = p
            break

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Template not found: {template_name} in {category}",
        )

    # Check if this template persona already exists for profile
    existing_result = await db.execute(
        select(InterviewerPersona).where(
            InterviewerPersona.profile_id == profile_id,
            InterviewerPersona.name == template_name,
            InterviewerPersona.is_template == True,
        )
    )
    existing = existing_result.scalar_one_or_none()
    if existing:
        return PersonaResponse(
            id=existing.id,
            name=existing.name,
            gender=existing.gender,
            role=existing.role,
            avatar_path=existing.avatar_path,
            voice_model=existing.voice_model,
            created_at=to_utc_isoformat(existing.created_at),
            profile_id=existing.profile_id,
            company=existing.company,
            is_template=existing.is_template,
            style_notes=existing.style_notes,
        )

    # Create new persona from template
    persona = InterviewerPersona(
        id=generate_uuid(),
        profile_id=profile_id,
        name=template["name"],
        gender=template["gender"],
        role=template["role"],
        voice_model=template["voice_model"],
        is_template=True,
        style_notes=template.get("style_notes"),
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
        created_at=to_utc_isoformat(persona.created_at),
        profile_id=persona.profile_id,
        company=persona.company,
        is_template=persona.is_template,
        style_notes=persona.style_notes,
    )
