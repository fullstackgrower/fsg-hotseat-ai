"""Request validation middleware for HotSeatAI."""

import re
from typing import Optional

from pydantic import BaseModel, Field, field_validator

# Common validation patterns
UUID_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I
)
NAME_PATTERN = re.compile(
    r"^[a-zA-Z0-9][a-zA-Z0-9\s\-_]{0,98}[a-zA-Z0-9]$|^[a-zA-Z0-9]$"
)


def validate_uuid(value: str) -> str:
    """Validate UUID format."""
    if not UUID_PATTERN.match(value):
        raise ValueError("Invalid UUID format")
    return value


def validate_name(value: str) -> str:
    """Validate profile/persona name."""
    if not NAME_PATTERN.match(value):
        raise ValueError(
            "Name must be 1-100 characters, alphanumeric with spaces, hyphens, or underscores"
        )
    return value


class PaginationParams(BaseModel):
    """Pagination query parameters."""

    page: int = Field(default=1, ge=1, le=1000)
    page_size: int = Field(default=20, ge=1, le=100)
    sort_by: Optional[str] = None
    sort_order: str = Field(default="desc", pattern="^(asc|desc)$")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class ProfileNameValidator(BaseModel):
    """Validator for profile names."""

    name: str = Field(..., min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        return validate_name(v.strip())


class SessionDurationValidator(BaseModel):
    """Validator for session duration."""

    duration_minutes: int = Field(..., ge=5, le=60)


class ScoreValidator(BaseModel):
    """Validator for scores."""

    score: int = Field(..., ge=0, le=100)

    @classmethod
    def validate_score(cls, value: int) -> int:
        if not 0 <= value <= 100:
            raise ValueError("Score must be between 0 and 100")
        return value


class PathParamValidator:
    """Dependency for validating path parameters."""

    @staticmethod
    def uuid(param_name: str = "id"):
        """Create a UUID validator dependency."""

        def validator(value: str) -> str:
            return validate_uuid(value)

        return validator


# Validation helper functions
def validate_session_folder(folder: str) -> bool:
    """Validate session folder name format (YYYY-MM-DD_HHMMSS)."""
    pattern = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{6}$")
    return bool(pattern.match(folder))


def validate_file_path(path: str) -> bool:
    """Validate file path for security (no path traversal)."""
    return ".." not in path and not path.startswith("/")


def sanitize_filename(filename: str) -> str:
    """Sanitize a filename for safe storage."""
    # Remove path components
    filename = filename.replace("/", "_").replace("\\", "_")
    # Remove leading dots
    filename = filename.lstrip(".")
    # Limit length
    if len(filename) > 255:
        name, ext = filename.rsplit(".", 1) if "." in filename else (filename, "")
        filename = f"{name[:250]}.{ext}" if ext else name[:255]
    return filename or "unnamed"
