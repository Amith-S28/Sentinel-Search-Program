"""Smart text chunking for embedding."""

import re
import logging

logger = logging.getLogger("synapse.text_chunker")


def chunk_text(
    text: str,
    chunk_size: int = 512,
    chunk_overlap: int = 50,
) -> list[str]:
    """Split text into overlapping chunks at sentence boundaries.

    Args:
        text: Input text to chunk
        chunk_size: Approximate max characters per chunk
        chunk_overlap: Characters of overlap between chunks

    Returns:
        List of text chunks
    """
    if not text or not text.strip():
        return []

    # Split into sentences
    sentences = re.split(r'(?<=[.!?])\s+', text)
    sentences = [s.strip() for s in sentences if s.strip()]

    if not sentences:
        return [text[:chunk_size]] if text.strip() else []

    chunks = []
    current_chunk = []
    current_length = 0

    for sentence in sentences:
        sentence_len = len(sentence)

        if current_length + sentence_len > chunk_size and current_chunk:
            # Save current chunk
            chunk_text = " ".join(current_chunk)
            chunks.append(chunk_text)

            # Keep overlap from the end of the chunk
            overlap_text = chunk_text[-chunk_overlap:] if chunk_overlap > 0 else ""
            current_chunk = [overlap_text] if overlap_text else []
            current_length = len(overlap_text)

        current_chunk.append(sentence)
        current_length += sentence_len

    # Don't forget the last chunk
    if current_chunk:
        chunk_text = " ".join(current_chunk)
        if chunk_text.strip():
            chunks.append(chunk_text)

    logger.debug(f"Chunked text into {len(chunks)} chunks")
    return chunks
