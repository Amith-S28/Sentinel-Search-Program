from pydantic import BaseModel
from typing import Optional


class SearchResult(BaseModel):
    document_id: int
    file_path: str
    file_name: str
    modality: str
    chunk_text: Optional[str] = None
    page_number: Optional[int] = None
    score: float = 0.0


class QueryResponse(BaseModel):
    answer: Optional[str] = None
    sources: list[SearchResult] = []
    query_text: Optional[str] = None
    llm_provider: Optional[str] = None
    search_only: bool = False
