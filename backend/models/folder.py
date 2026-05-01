from pydantic import BaseModel
from typing import Optional


class FolderAdd(BaseModel):
    path: str
    recursive: bool = True


class FolderResponse(BaseModel):
    id: int
    path: str
    recursive: bool
    last_scan_time: Optional[str] = None
    file_count: int = 0
    created_at: str
