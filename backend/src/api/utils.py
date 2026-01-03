"""Shared API utilities."""

from datetime import datetime
from typing import Optional


def to_utc_isoformat(dt: Optional[datetime]) -> Optional[str]:
    """Convert datetime to ISO format with Z suffix to indicate UTC.

    Python's isoformat() doesn't add timezone info for naive datetimes,
    so JavaScript treats them as local time. Adding 'Z' indicates UTC
    and allows proper conversion to local time in the browser.
    """
    if dt is None:
        return None
    # isoformat() doesn't add Z for naive datetimes, so add it explicitly
    return dt.isoformat() + "Z" if dt.tzinfo is None else dt.isoformat()
