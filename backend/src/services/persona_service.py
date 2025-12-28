"""Persona service for managing interviewer personas."""

from typing import Optional
from uuid import uuid4
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.persona import InterviewerPersona, DEFAULT_PERSONAS, Gender


class PersonaService:
    """Service for interviewer persona management."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        profile_id: str,
        name: str,
        role: str,
        voice_model: str,
        gender: str = Gender.NEUTRAL.value,
        avatar_path: Optional[str] = None,
    ) -> InterviewerPersona:
        """Create a new interviewer persona."""
        persona = InterviewerPersona(
            id=str(uuid4()),
            profile_id=profile_id,
            name=name,
            gender=gender,
            role=role,
            voice_model=voice_model,
            avatar_path=avatar_path,
        )
        self.db.add(persona)
        await self.db.commit()
        await self.db.refresh(persona)
        return persona

    async def get(self, persona_id: str) -> Optional[InterviewerPersona]:
        """Get a persona by ID."""
        result = await self.db.execute(
            select(InterviewerPersona).where(InterviewerPersona.id == persona_id)
        )
        return result.scalar_one_or_none()

    async def get_by_name(
        self, name: str, profile_id: Optional[str] = None
    ) -> Optional[InterviewerPersona]:
        """Get a persona by name, optionally filtered by profile."""
        query = select(InterviewerPersona).where(InterviewerPersona.name == name)
        if profile_id:
            query = query.where(InterviewerPersona.profile_id == profile_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def list_by_profile(
        self,
        profile_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[InterviewerPersona], int]:
        """List all personas for a specific profile."""
        query = select(InterviewerPersona).where(
            InterviewerPersona.profile_id == profile_id
        )
        count_query = select(func.count()).select_from(InterviewerPersona).where(
            InterviewerPersona.profile_id == profile_id
        )

        # Get total count
        count_result = await self.db.execute(count_query)
        total = count_result.scalar() or 0

        # Get personas
        result = await self.db.execute(
            query.order_by(InterviewerPersona.name).limit(limit).offset(offset)
        )
        personas = list(result.scalars().all())

        return personas, total

    async def update(
        self,
        persona_id: str,
        name: Optional[str] = None,
        gender: Optional[str] = None,
        role: Optional[str] = None,
        voice_model: Optional[str] = None,
        avatar_path: Optional[str] = None,
    ) -> Optional[InterviewerPersona]:
        """Update an existing persona."""
        persona = await self.get(persona_id)
        if not persona:
            return None

        if name is not None:
            persona.name = name
        if gender is not None:
            persona.gender = gender
        if role is not None:
            persona.role = role
        if voice_model is not None:
            persona.voice_model = voice_model
        if avatar_path is not None:
            persona.avatar_path = avatar_path

        await self.db.commit()
        await self.db.refresh(persona)
        return persona

    async def delete(self, persona_id: str) -> bool:
        """Delete a persona by ID."""
        persona = await self.get(persona_id)
        if not persona:
            return False

        await self.db.delete(persona)
        await self.db.commit()
        return True

    async def seed_defaults_for_profile(self, profile_id: str) -> list[InterviewerPersona]:
        """Seed default personas for a profile if they don't exist."""
        seeded = []

        for persona_data in DEFAULT_PERSONAS:
            existing = await self.get_by_name(persona_data["name"], profile_id)
            if existing:
                continue

            persona = InterviewerPersona(
                id=str(uuid4()),
                profile_id=profile_id,
                **persona_data,
            )
            self.db.add(persona)
            seeded.append(persona)

        if seeded:
            await self.db.commit()
            for persona in seeded:
                await self.db.refresh(persona)

        return seeded

    async def get_first_persona_for_profile(
        self, profile_id: str
    ) -> Optional[InterviewerPersona]:
        """Get the first persona for a profile."""
        result = await self.db.execute(
            select(InterviewerPersona)
            .where(InterviewerPersona.profile_id == profile_id)
            .order_by(InterviewerPersona.name)
            .limit(1)
        )
        return result.scalar_one_or_none()
