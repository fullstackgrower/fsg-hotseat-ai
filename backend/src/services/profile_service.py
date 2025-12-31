"""Profile service for managing user profiles."""

from typing import Optional
from uuid import uuid4
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.user_profile import UserProfile


class ProfileService:
    """Service for user profile CRUD operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        name: str,
        target_role: Optional[str] = None,
        experience_level: Optional[str] = None,
        preferences: Optional[dict] = None,
    ) -> UserProfile:
        """Create a new user profile."""
        profile = UserProfile(
            id=str(uuid4()),
            name=name,
            target_role=target_role,
            experience_level=experience_level or "mid",
            preferences=preferences or {},
        )
        self.db.add(profile)
        await self.db.commit()
        await self.db.refresh(profile)
        return profile

    async def get(self, profile_id: str) -> Optional[UserProfile]:
        """Get a profile by ID."""
        result = await self.db.execute(
            select(UserProfile).where(UserProfile.id == profile_id)
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[UserProfile], int]:
        """List all profiles with pagination."""
        # Get total count
        count_result = await self.db.execute(
            select(func.count()).select_from(UserProfile)
        )
        total = count_result.scalar() or 0

        # Get profiles
        result = await self.db.execute(
            select(UserProfile)
            .order_by(UserProfile.updated_at.desc())
            .limit(limit)
            .offset(offset)
        )
        profiles = list(result.scalars().all())

        return profiles, total

    async def update(
        self,
        profile_id: str,
        name: Optional[str] = None,
        target_role: Optional[str] = None,
        experience_level: Optional[str] = None,
        preferences: Optional[dict] = None,
    ) -> Optional[UserProfile]:
        """Update an existing profile."""
        profile = await self.get(profile_id)
        if not profile:
            return None

        if name is not None:
            profile.name = name

        # Build updated preferences
        updated_prefs = dict(profile.preferences)
        if target_role is not None:
            updated_prefs["target_role"] = target_role
        if experience_level is not None:
            updated_prefs["experience_level"] = experience_level
        if preferences is not None:
            updated_prefs.update(preferences)
        profile.preferences = updated_prefs

        await self.db.commit()
        await self.db.refresh(profile)
        return profile

    async def delete(self, profile_id: str) -> bool:
        """Delete a profile by ID."""
        profile = await self.get(profile_id)
        if not profile:
            return False

        await self.db.delete(profile)
        await self.db.commit()
        return True

    async def get_or_create_default(self) -> UserProfile:
        """Get the default profile or create one if none exist."""
        profiles, total = await self.list(limit=1)
        if profiles:
            return profiles[0]

        return await self.create(
            name="Default User",
            target_role="Software Engineer",
            experience_level="mid",
        )
