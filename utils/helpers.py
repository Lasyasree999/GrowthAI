"""
GrowthPilot AI — Utility Helpers
=================================
"""

import json
import uuid
from datetime import datetime, date


def generate_session_id() -> str:
    """Generate a unique session identifier."""
    return str(uuid.uuid4())


def safe_json_loads(text: str, default=None):
    """Safely parse a JSON string; return default on failure."""
    if not text:
        return default if default is not None else {}
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return default if default is not None else {}


def truncate(text: str, length: int = 100) -> str:
    """Truncate text with ellipsis."""
    if not text:
        return ""
    return text[:length] + "…" if len(text) > length else text


def format_file_size(size_bytes: int) -> str:
    """Human-readable file size."""
    if size_bytes is None:
        return "0 B"
    for unit in ["B", "KB", "MB", "GB"]:
        if abs(size_bytes) < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def format_date(dt: datetime | date | None, fmt: str = "%b %d, %Y") -> str:
    """Format a datetime for display."""
    if dt is None:
        return ""
    return dt.strftime(fmt)


def format_datetime(dt: datetime | None, fmt: str = "%b %d, %Y %I:%M %p") -> str:
    """Format a datetime with time for display."""
    if dt is None:
        return ""
    return dt.strftime(fmt)


def slugify(text: str) -> str:
    """Create a URL-friendly slug."""
    import re
    slug = text.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    return slug.strip("-")


def format_currency(value: float | None) -> str:
    """Format a number as currency."""
    if value is None:
        return "$0.00"
    return f"${value:,.2f}"


def format_percentage(value: float | None) -> str:
    """Format a number as a percentage."""
    if value is None:
        return "0%"
    return f"{value:.1f}%"


def time_ago(dt: datetime | None) -> str:
    """Human-readable time-ago string."""
    if dt is None:
        return ""
    now = datetime.utcnow()
    diff = now - dt
    seconds = diff.total_seconds()
    if seconds < 60:
        return "just now"
    elif seconds < 3600:
        m = int(seconds // 60)
        return f"{m}m ago"
    elif seconds < 86400:
        h = int(seconds // 3600)
        return f"{h}h ago"
    elif seconds < 604800:
        d = int(seconds // 86400)
        return f"{d}d ago"
    else:
        return format_date(dt)
