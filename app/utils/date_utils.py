"""
Date and datetime utilities for consistent formatting across the API.
"""
from datetime import datetime, date
from typing import Optional


def date_to_str(d: Optional[date]) -> Optional[str]:
    """Convert date to ISO format string (YYYY-MM-DD)."""
    if d is None:
        return None
    return d.isoformat()


def datetime_to_str(dt: Optional[datetime]) -> Optional[str]:
    """Convert datetime to ISO format string (YYYY-MM-DDTHH:MM:SS)."""
    if dt is None:
        return None
    return dt.isoformat()


def str_to_date(s: Optional[str]) -> Optional[date]:
    """Parse ISO format string to date object."""
    if not s:
        return None
    if isinstance(s, date):
        return s
    return datetime.fromisoformat(s).date()


def str_to_datetime(s: Optional[str]) -> Optional[datetime]:
    """Parse ISO format string to datetime object."""
    if not s:
        return None
    if isinstance(s, datetime):
        return s
    return datetime.fromisoformat(s)
