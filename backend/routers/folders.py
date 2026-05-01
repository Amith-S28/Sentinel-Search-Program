"""Folder management endpoints."""

import os
from fastapi import APIRouter, HTTPException
from models.folder import FolderAdd, FolderResponse
from database import execute_query, execute_insert, execute_update

router = APIRouter()


@router.post("/folders", response_model=FolderResponse)
async def add_folder(folder: FolderAdd):
    """Add a folder to the watch list."""
    # Validate path exists
    if not os.path.isdir(folder.path):
        raise HTTPException(status_code=400, detail=f"Directory not found: {folder.path}")

    # Check if already added
    existing = await execute_query(
        "SELECT id FROM folders WHERE path = ?", (folder.path,)
    )
    if existing:
        raise HTTPException(status_code=409, detail="Folder already added")

    folder_id = await execute_insert(
        "INSERT INTO folders (path, recursive) VALUES (?, ?)",
        (folder.path, 1 if folder.recursive else 0)
    )

    rows = await execute_query("SELECT * FROM folders WHERE id = ?", (folder_id,))
    return FolderResponse(**rows[0])


@router.get("/folders")
async def list_folders():
    """List all watched folders."""
    rows = await execute_query("SELECT * FROM folders ORDER BY created_at DESC")
    return [FolderResponse(**row) for row in rows]


@router.delete("/folders/{folder_id}")
async def remove_folder(folder_id: int, remove_index: bool = True):
    """Remove a folder from the watch list."""
    from main import model_registry

    rows = await execute_query("SELECT * FROM folders WHERE id = ?", (folder_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="Folder not found")

    if remove_index and model_registry["vector_db"]:
        model_registry["vector_db"].delete_by_folder_id(folder_id)

    await execute_update("DELETE FROM documents WHERE folder_id = ?", (folder_id,))
    await execute_update("DELETE FROM folders WHERE id = ?", (folder_id,))

    return {"message": "Folder removed", "id": folder_id}
