"""MIME type detection for files."""

from pathlib import Path
from config import settings


MODALITY_MAP = {}
for ext in settings.TEXT_EXTENSIONS:
    MODALITY_MAP[ext] = "text"
for ext in settings.IMAGE_EXTENSIONS:
    MODALITY_MAP[ext] = "image"
for ext in settings.AUDIO_EXTENSIONS:
    MODALITY_MAP[ext] = "audio"


def get_file_modality(file_path: str) -> str | None:
    """Get the modality of a file based on extension."""
    ext = Path(file_path).suffix.lower()
    return MODALITY_MAP.get(ext)


def is_supported_file(file_path: str) -> bool:
    """Check if a file type is supported."""
    return get_file_modality(file_path) is not None
