from pydantic import BaseModel
from typing import Optional


class QueryRequest(BaseModel):
    text: Optional[str] = None
    image_path: Optional[str] = None
    audio_path: Optional[str] = None
    top_k: int = 10
    generate_answer: bool = True
