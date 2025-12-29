"""Target roles API routes."""

from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel

from ...data.target_roles import (
    TARGET_ROLES,
    ROLE_CATEGORIES,
    get_role_by_id,
    get_roles_by_category,
    get_all_roles_grouped,
    search_roles,
)

router = APIRouter()


class TargetRoleResponse(BaseModel):
    """Response model for a target role."""

    id: str
    name: str
    category: str
    description: str
    keywords: list[str]
    typical_skills: list[str]
    interview_focus: list[str]
    seniority_default: str


class GroupedRolesResponse(BaseModel):
    """Response model for roles grouped by category."""

    categories: list[str]
    roles_by_category: dict[str, list[TargetRoleResponse]]


@router.get("/target-roles", response_model=list[TargetRoleResponse])
async def list_target_roles(
    category: Optional[str] = None,
    search: Optional[str] = None,
):
    """
    List all available target roles.

    Args:
        category: Filter by category (e.g., "Engineering", "Product")
        search: Search roles by name or keywords
    """
    if search:
        roles = search_roles(search)
    elif category:
        roles = get_roles_by_category(category)
    else:
        roles = TARGET_ROLES

    return [
        TargetRoleResponse(
            id=role.id,
            name=role.name,
            category=role.category,
            description=role.description,
            keywords=role.keywords,
            typical_skills=role.typical_skills,
            interview_focus=role.interview_focus,
            seniority_default=role.seniority_default,
        )
        for role in roles
    ]


@router.get("/target-roles/grouped", response_model=GroupedRolesResponse)
async def list_target_roles_grouped():
    """List all target roles grouped by category."""
    grouped = get_all_roles_grouped()

    roles_by_category = {}
    for category, roles in grouped.items():
        roles_by_category[category] = [
            TargetRoleResponse(
                id=role.id,
                name=role.name,
                category=role.category,
                description=role.description,
                keywords=role.keywords,
                typical_skills=role.typical_skills,
                interview_focus=role.interview_focus,
                seniority_default=role.seniority_default,
            )
            for role in roles
        ]

    return GroupedRolesResponse(
        categories=ROLE_CATEGORIES,
        roles_by_category=roles_by_category,
    )


@router.get("/target-roles/{role_id}", response_model=TargetRoleResponse)
async def get_target_role(role_id: str):
    """Get a specific target role by ID."""
    role = get_role_by_id(role_id)
    if not role:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Target role not found: {role_id}",
        )

    return TargetRoleResponse(
        id=role.id,
        name=role.name,
        category=role.category,
        description=role.description,
        keywords=role.keywords,
        typical_skills=role.typical_skills,
        interview_focus=role.interview_focus,
        seniority_default=role.seniority_default,
    )


@router.get("/target-roles/categories", response_model=list[str])
async def list_role_categories():
    """List all role categories."""
    return ROLE_CATEGORIES
