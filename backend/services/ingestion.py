"""Document ingestion pipeline — scans folders, embeds files, indexes in Qdrant."""

import logging
import asyncio
import uuid
from datetime import datetime

NAMESPACE_IDA = uuid.UUID("a3f1b2c4-d5e6-7890-abcd-ef1234567890")

def _make_point_id(doc_id: int, modality: str, chunk_index: int) -> str:
    """Generate a deterministic UUID for a Qdrant point."""
    raw = f"{doc_id}_{modality}_{chunk_index}"
    return str(uuid.uuid5(NAMESPACE_IDA, raw))
from pathlib import Path

from services.file_scanner import scan_directory, compute_file_hash
from database import execute_query, execute_insert, execute_update
from config import settings

logger = logging.getLogger("synapse.ingestion")

# Global state for progress tracking
ingestion_state = {
    "is_running": False,
    "current_folder": None,
    "current_file": None,
    "processed": 0,
    "total": 0,
    "errors": 0,
}


def get_ingestion_status() -> dict:
    return dict(ingestion_state)


async def index_folder(folder_id: int, folder_path: str, recursive: bool = True):
    """Index all supported files in a folder."""
    from main import get_text_embedder, get_image_embedder, get_audio_embedder, model_registry

    ingestion_state["is_running"] = True
    ingestion_state["current_folder"] = folder_path
    ingestion_state["processed"] = 0
    ingestion_state["errors"] = 0

    try:
        # Scan directory for supported files
        files = scan_directory(folder_path, recursive)
        ingestion_state["total"] = len(files)
        logger.info(f"Found {len(files)} files to index in {folder_path}")

        vector_db = model_registry["vector_db"]
        sparse_embedder = model_registry["sparse_embedder"]

        for file_info in files:
            file_path = file_info["file_path"]
            modality = file_info["modality"]
            ingestion_state["current_file"] = file_info["file_name"]

            try:
                # Check if file is already indexed with same hash
                file_hash = compute_file_hash(file_path)
                existing = await execute_query(
                    "SELECT id, file_hash FROM documents WHERE file_path = ?",
                    (file_path,)
                )

                if existing and existing[0]["file_hash"] == file_hash:
                    logger.debug(f"Skipping unchanged file: {file_path}")
                    ingestion_state["processed"] += 1
                    continue

                # Delete existing embeddings if file changed
                if existing:
                    vector_db.delete_by_file_path(file_path)
                    await execute_update(
                        "DELETE FROM documents WHERE file_path = ?",
                        (file_path,)
                    )

                # Insert document record
                doc_id = await execute_insert(
                    """INSERT INTO documents (file_path, file_name, folder_id, modality, file_hash, file_size, index_status)
                       VALUES (?, ?, ?, ?, ?, ?, 'processing')""",
                    (file_path, file_info["file_name"], folder_id, modality, file_hash, file_info["file_size"])
                )

                # Process based on modality
                chunk_count = 0
                transcript = None

                if modality == "text":
                    chunk_count = await _index_text_file(
                        file_path, doc_id, folder_id, vector_db,
                        get_text_embedder(), sparse_embedder
                    )

                elif modality == "image":
                    chunk_count = await _index_image_file(
                        file_path, doc_id, folder_id, vector_db,
                        get_image_embedder()
                    )

                elif modality == "audio":
                    chunk_count, transcript = await _index_audio_file(
                        file_path, doc_id, folder_id, vector_db,
                        get_text_embedder(), get_audio_embedder(), sparse_embedder
                    )

                # Update document status
                await execute_update(
                    """UPDATE documents SET index_status = 'indexed', chunk_count = ?,
                       transcript = ?, indexed_at = ? WHERE id = ?""",
                    (chunk_count, transcript, datetime.now().isoformat(), doc_id)
                )

                logger.info(f"Indexed {modality}: {file_info['file_name']} ({chunk_count} chunks)")

            except Exception as e:
                logger.error(f"Error indexing {file_path}: {e}")
                ingestion_state["errors"] += 1
                await execute_update(
                    "UPDATE documents SET index_status = 'error', error_message = ? WHERE file_path = ?",
                    (str(e), file_path)
                )

            ingestion_state["processed"] += 1

        # Update folder scan time
        await execute_update(
            "UPDATE folders SET last_scan_time = ?, file_count = ? WHERE id = ?",
            (datetime.now().isoformat(), len(files), folder_id)
        )

    except Exception as e:
        logger.error(f"Ingestion failed for {folder_path}: {e}")

    finally:
        ingestion_state["is_running"] = False
        ingestion_state["current_file"] = None


async def _index_text_file(file_path, doc_id, folder_id, vector_db, text_embedder, sparse_embedder):
    """Index a text/PDF file."""
    from utils.pdf_reader import extract_text_from_pdf, extract_text_from_txt
    from utils.text_chunker import chunk_text

    ext = Path(file_path).suffix.lower()

    if ext == ".pdf":
        pages = extract_text_from_pdf(file_path)
        chunks = []
        for page in pages:
            page_chunks = chunk_text(page["text"], settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
            for chunk in page_chunks:
                chunks.append({"text": chunk, "page_number": page["page_number"]})
    else:
        raw_text = extract_text_from_txt(file_path)
        text_chunks = chunk_text(raw_text, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
        chunks = [{"text": c, "page_number": None} for c in text_chunks]

    if not chunks:
        return 0

    # Fit sparse embedder on all chunk texts
    all_texts = [c["text"] for c in chunks]
    sparse_embedder.fit(all_texts)

    # Embed and index each chunk
    for i, chunk in enumerate(chunks):
        point_id = _make_point_id(doc_id, "text", i)

        # Text dense embedding
        text_vector = text_embedder.embed_text(chunk["text"])

        # Sparse embedding
        sparse_indices, sparse_values = sparse_embedder.embed_sparse(chunk["text"])

        vector_db.upsert_point(
            point_id=point_id,
            payload={
                "document_id": doc_id,
                "file_path": file_path,
                "file_name": Path(file_path).name,
                "modality": "text",
                "chunk_text": chunk["text"][:1000],  # Store first 1000 chars
                "chunk_index": i,
                "page_number": chunk["page_number"],
                "folder_id": folder_id,
            },
            text_dense=text_vector,
            text_sparse_indices=sparse_indices,
            text_sparse_values=sparse_values,
        )

    return len(chunks)


async def _index_image_file(file_path, doc_id, folder_id, vector_db, image_embedder):
    """Index an image file."""
    image_vector = image_embedder.embed_image(file_path)

    point_id = _make_point_id(doc_id, "image", 0)
    vector_db.upsert_point(
        point_id=point_id,
        payload={
            "document_id": doc_id,
            "file_path": file_path,
            "file_name": Path(file_path).name,
            "modality": "image",
            "chunk_text": f"[Image: {Path(file_path).name}]",
            "chunk_index": 0,
            "page_number": None,
            "folder_id": folder_id,
        },
        image_dense=image_vector,
    )

    return 1


async def _index_audio_file(file_path, doc_id, folder_id, vector_db, text_embedder, audio_embedder, sparse_embedder):
    """Index an audio file (transcribe + embed)."""
    # Get transcript and audio embedding
    result = audio_embedder.process_audio(file_path)
    transcript = result["transcript"]
    audio_vector = result["embedding"]

    # Index audio embedding
    point_id = _make_point_id(doc_id, "audio", 0)
    payload = {
        "document_id": doc_id,
        "file_path": file_path,
        "file_name": Path(file_path).name,
        "modality": "audio",
        "chunk_text": transcript[:1000] if transcript else f"[Audio: {Path(file_path).name}]",
        "chunk_index": 0,
        "page_number": None,
        "folder_id": folder_id,
    }

    # If we have a transcript, also create text embedding
    text_vector = None
    sparse_indices = None
    sparse_values = None
    if transcript:
        text_vector = text_embedder.embed_text(transcript)
        sparse_indices, sparse_values = sparse_embedder.embed_sparse(transcript)

    vector_db.upsert_point(
        point_id=point_id,
        payload=payload,
        audio_dense=audio_vector,
        text_dense=text_vector,
        text_sparse_indices=sparse_indices,
        text_sparse_values=sparse_values,
    )

    return 1, transcript
