"""Utility helper functions"""
import re
from pathlib import Path


def sanitize_filename(title: str) -> str:
    """Convert a title to a safe filename."""
    # Remove or replace invalid characters
    safe = re.sub(r'[<>:"/\\|?*]', '', title)
    # Replace spaces with hyphens
    safe = re.sub(r'\s+', '-', safe)
    # Remove consecutive hyphens
    safe = re.sub(r'-+', '-', safe)
    # Lowercase and trim
    return safe.lower().strip('-')[:50]


def timestamp_to_seconds(timestamp: str) -> float:
    """Convert MM:SS or HH:MM:SS to seconds."""
    parts = timestamp.split(':')
    if len(parts) == 2:
        minutes, seconds = parts
        return int(minutes) * 60 + float(seconds)
    elif len(parts) == 3:
        hours, minutes, seconds = parts
        return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    return 0.0


def seconds_to_timestamp(seconds: float) -> str:
    """Convert seconds to MM:SS format."""
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes}:{secs:02d}"


def get_episode_dir(base_path: Path, episode_id: str, title: str) -> Path:
    """Get the episode directory path."""
    safe_title = sanitize_filename(title)
    episode_dir = base_path / "episodes" / f"{episode_id}-{safe_title}"
    episode_dir.mkdir(parents=True, exist_ok=True)
    return episode_dir
