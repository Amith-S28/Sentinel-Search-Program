"""PDF text extraction with page-aware chunking."""

import logging
from pathlib import Path

logger = logging.getLogger("synapse.pdf_reader")


def extract_text_from_pdf(file_path: str) -> list[dict]:
    """Extract text from a PDF file, page by page.

    Returns list of dicts with: page_number, text
    """
    from PyPDF2 import PdfReader

    pages = []
    try:
        reader = PdfReader(file_path)
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text and text.strip():
                pages.append({
                    "page_number": i + 1,
                    "text": text.strip(),
                })
    except Exception as e:
        logger.error(f"Failed to read PDF {file_path}: {e}")

    return pages


def extract_text_from_txt(file_path: str) -> str:
    """Extract text from a plain text or markdown file."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception as e:
        logger.error(f"Failed to read text file {file_path}: {e}")
        return ""
