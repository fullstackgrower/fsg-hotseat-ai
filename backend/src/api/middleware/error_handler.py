"""Error handling middleware for HotSeatAI."""

import logging
import traceback
from collections.abc import Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)


class HotseatError(Exception):
    """Base exception for HotSeatAI."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        code: str = "INTERNAL_ERROR",
        details: dict | None = None,
    ):
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details or {}
        super().__init__(message)


class NotFoundError(HotseatError):
    """Resource not found error."""

    def __init__(self, resource: str, resource_id: str):
        super().__init__(
            message=f"{resource} not found: {resource_id}",
            status_code=404,
            code="NOT_FOUND",
            details={"resource": resource, "id": resource_id},
        )


class ValidationError(HotseatError):
    """Validation error."""

    def __init__(self, message: str, errors: list | None = None):
        super().__init__(
            message=message,
            status_code=422,
            code="VALIDATION_ERROR",
            details={"errors": errors or []},
        )


class ConflictError(HotseatError):
    """Conflict error (e.g., duplicate resource)."""

    def __init__(self, message: str):
        super().__init__(
            message=message,
            status_code=409,
            code="CONFLICT",
        )


class SessionError(HotseatError):
    """Interview session error."""

    def __init__(self, message: str, session_id: str | None = None):
        super().__init__(
            message=message,
            status_code=400,
            code="SESSION_ERROR",
            details={"session_id": session_id} if session_id else {},
        )


async def error_handler_middleware(
    request: Request,
    call_next: Callable,
) -> Response:
    """
    Global error handling middleware.

    Catches and formats all exceptions into consistent JSON responses.
    """
    try:
        return await call_next(request)

    except HotseatError as e:
        logger.warning(f"Application error: {e.code} - {e.message}")
        return JSONResponse(
            status_code=e.status_code,
            content={
                "error": e.message,
                "code": e.code,
                "detail": e.details,
            },
        )

    except ValidationError as e:
        logger.warning(f"Validation error: {e}")
        return JSONResponse(
            status_code=422,
            content={
                "error": "Validation failed",
                "code": "VALIDATION_ERROR",
                "detail": {"errors": e.errors() if hasattr(e, "errors") else str(e)},
            },
        )

    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "error": "Database error",
                "code": "DATABASE_ERROR",
                "detail": str(e) if logger.level <= logging.DEBUG else None,
            },
        )

    except Exception as e:
        logger.error(f"Unhandled error: {e}\n{traceback.format_exc()}")
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal server error",
                "code": "INTERNAL_ERROR",
                "detail": str(e) if logger.level <= logging.DEBUG else None,
            },
        )
