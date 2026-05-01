"""Document listing and management endpoints."""

import os
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from models.document import DocumentResponse, DocumentStats
from database import execute_query

router = APIRouter()


@router.get("/documents")
async def list_documents(
    modality: str | None = None,
    folder_id: int | None = None,
    status: str | None = None,
    limit: int = 100,
    offset: int = 0,
):
    """List indexed documents with optional filtering."""
    query = "SELECT * FROM documents WHERE 1=1"
    params = []

    if modality:
        query += " AND modality = ?"
        params.append(modality)
    if folder_id:
        query += " AND folder_id = ?"
        params.append(folder_id)
    if status:
        query += " AND index_status = ?"
        params.append(status)

    query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    rows = await execute_query(query, tuple(params))
    return [DocumentResponse(**row) for row in rows]


@router.get("/documents/stats")
async def document_stats():
    """Get document index statistics."""
    total = await execute_query("SELECT COUNT(*) as count FROM documents")
    text_count = await execute_query("SELECT COUNT(*) as count FROM documents WHERE modality = 'text'")
    image_count = await execute_query("SELECT COUNT(*) as count FROM documents WHERE modality = 'image'")
    audio_count = await execute_query("SELECT COUNT(*) as count FROM documents WHERE modality = 'audio'")
    indexed = await execute_query("SELECT COUNT(*) as count FROM documents WHERE index_status = 'indexed'")
    pending = await execute_query("SELECT COUNT(*) as count FROM documents WHERE index_status = 'pending'")
    errors = await execute_query("SELECT COUNT(*) as count FROM documents WHERE index_status = 'error'")

    return DocumentStats(
        total=total[0]["count"],
        text=text_count[0]["count"],
        image=image_count[0]["count"],
        audio=audio_count[0]["count"],
        indexed=indexed[0]["count"],
        pending=pending[0]["count"],
        error=errors[0]["count"],
    )


@router.get("/documents/{doc_id}")
async def get_document(doc_id: int):
    """Get document details."""
    rows = await execute_query("SELECT * FROM documents WHERE id = ?", (doc_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="Document not found")
    return DocumentResponse(**rows[0])


@router.get("/documents/{doc_id}/content")
async def get_document_content(doc_id: int):
    """Serve document file for preview."""
    rows = await execute_query("SELECT file_path FROM documents WHERE id = ?", (doc_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="Document not found")

    file_path = rows[0]["file_path"]
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found on disk")

    return FileResponse(file_path)
