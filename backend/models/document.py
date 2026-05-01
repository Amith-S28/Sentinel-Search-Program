from pydantic import BaseModel
from typing import Optional


class DocumentResponse(BaseModel):
    id: int
    file_path: str
    file_name: str
    folder_id: Optional[int] = None
    modality: str
    file_size: Optional[int] = None
    index_status: str
    chunk_count: int = 0
    transcript: Optional[str] = None
    error_message: Optional[str] = None
    indexed_at: Optional[str] = None
    created_at: str


class DocumentStats(BaseModel):
    total: int = 0
    text: int = 0
    image: int = 0
    audio: int = 0
    indexed: int = 0
    pending: int = 0
    error: int = 0
