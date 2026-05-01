"""File system scanner — walks directories and classifies files by modality."""

import os
import hashlib
import logging
from pathlib import Path
from config import settings

logger = logging.getLogger("synapse.file_scanner")

ALL_EXTENSIONS = set(
    settings.TEXT_EXTENSIONS + settings.IMAGE_EXTENSIONS + settings.AUDIO_EXTENSIONS
)


def get_modality(file_path: str) -> str | None:
    """Determine the modality of a file based on its extension."""
    ext = Path(file_path).suffix.lower()
    if ext in settings.TEXT_EXTENSIONS:
        return "text"
    elif ext in settings.IMAGE_EXTENSIONS:
        return "image"
    elif ext in settings.AUDIO_EXTENSIONS:
        return "audio"
    return None


def compute_file_hash(file_path: str) -> str:
    """Compute SHA-256 hash of a file for change detection."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def scan_directory(
    directory: str, recursive: bool = True
) -> list[dict]:
    """Scan a directory and return info about supported files.

    Returns list of dicts with: file_path, file_name, modality, file_size
    """
    results = []
    dir_path = Path(directory)

    if not dir_path.exists():
        logger.warning(f"Directory does not exist: {directory}")
        return results

    if not dir_path.is_dir():
        logger.warning(f"Not a directory: {directory}")
        return results

    walker = dir_path.rglob("*") if recursive else dir_path.glob("*")

    for file_path in walker:
        if not file_path.is_file():
            continue

        modality = get_modality(str(file_path))
        if modality is None:
            continue

        try:
            file_size = file_path.stat().st_size
            results.append({
                "file_path": str(file_path),
                "file_name": file_path.name,
                "modality": modality,
                "file_size": file_size,
            })
        except OSError as e:
            logger.warning(f"Cannot access {file_path}: {e}")

    logger.info(f"Scanned {directory}: found {len(results)} supported files")
    return results
