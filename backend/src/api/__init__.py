"""API routes and middleware for HotSeatAI."""

from fastapi import APIRouter

from .routes import (
    applications,
    job_applications,
    jobs,
    media,
    personas,
    profiles,
    reports,
    resume_versions,
    sessions,
    system,
    target_roles,
    ws_session,
)

# Main API router
router = APIRouter()

# Include route modules
router.include_router(profiles.router, tags=["Profiles"])
router.include_router(personas.router, tags=["Personas"])
router.include_router(sessions.router, tags=["Sessions"])
router.include_router(jobs.router, tags=["Job Descriptions"])
router.include_router(applications.router, tags=["Applications"])
router.include_router(job_applications.router, tags=["Job Applications"])
router.include_router(reports.router, tags=["Reports"])
router.include_router(media.router, prefix="/media", tags=["Media"])
router.include_router(system.router, prefix="/system", tags=["System"])
router.include_router(target_roles.router, tags=["Target Roles"])
router.include_router(resume_versions.router, tags=["Resume Versions"])

# WebSocket router (no prefix - already includes /ws)
ws_router = ws_session.router

__all__ = ["router", "ws_router"]
