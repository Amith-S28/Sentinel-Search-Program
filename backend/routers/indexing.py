"""Indexing control endpoints."""

import asyncio
from fastapi import APIRouter, HTTPException, BackgroundTasks
from services.ingestion import index_folder, get_ingestion_status
from database import execute_query

router = APIRouter()


@router.post("/indexing/start")
async def start_indexing(background_tasks: BackgroundTasks, folder_id: int | None = None):
    """Start indexing documents."""
    status = get_ingestion_status()
    if status["is_running"]:
        raise HTTPException(status_code=409, detail="Indexing is already in progress")

    if folder_id:
        folders = await execute_query("SELECT * FROM folders WHERE id = ?", (folder_id,))
    else:
        folders = await execute_query("SELECT * FROM folders")

    if not folders:
        raise HTTPException(status_code=404, detail="No folders configured")

    # Start indexing in background
    async def run_indexing():
        for folder in folders:
            await index_folder(
                folder_id=folder["id"],
                folder_path=folder["path"],
                recursive=bool(folder["recursive"]),
            )

    background_tasks.add_task(run_indexing)

    return {
        "message": "Indexing started",
        "folders": len(folders),
    }


@router.get("/indexing/status")
async def indexing_status():
    """Get current indexing progress."""
    return get_ingestion_status()


@router.post("/indexing/stop")
async def stop_indexing():
    """Stop ongoing indexing (best-effort)."""
    from services.ingestion import ingestion_state
    ingestion_state["is_running"] = False
    return {"message": "Stop signal sent"}
