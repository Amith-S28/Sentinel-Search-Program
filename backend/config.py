import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings — all local, no cloud keys required by default."""

    # ─── Paths ────────────────────────────────────────────────────
    APP_NAME: str = "Sentinel Search Program"
    DATA_DIR: Path = Path(os.path.dirname(os.path.abspath(__file__))) / "data"
    QDRANT_PATH: str = ""  # Set dynamically from DATA_DIR

    # ─── Server ───────────────────────────────────────────────────
    HOST: str = "127.0.0.1"
    PORT: int = 8420

    # ─── Ollama (Local LLM) ──────────────────────────────────────
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"

    # ─── Gemini (Optional Cloud LLM) ─────────────────────────────
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # ─── Embedding Models (All Local) ────────────────────────────
    TEXT_EMBED_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    TEXT_EMBED_DIM: int = 384

    CLIP_MODEL: str = "openai/clip-vit-large-patch14"
    CLIP_EMBED_DIM: int = 768

    WHISPER_MODEL: str = "base"

    CLAP_MODEL: str = "laion/clap-htsat-unfused"
    CLAP_EMBED_DIM: int = 512

    # ─── Chunking ────────────────────────────────────────────────
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50

    # ─── Supported File Types ────────────────────────────────────
    TEXT_EXTENSIONS: list[str] = [".pdf", ".txt", ".md"]
    IMAGE_EXTENSIONS: list[str] = [".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tiff"]
    AUDIO_EXTENSIONS: list[str] = [".mp3", ".wav", ".flac", ".ogg", ".m4a"]

    # ─── Qdrant ──────────────────────────────────────────────────
    QDRANT_COLLECTION: str = "multimodal_docs"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.QDRANT_PATH = str(self.DATA_DIR / "qdrant")
        # Ensure data directories exist
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        Path(self.QDRANT_PATH).mkdir(parents=True, exist_ok=True)


settings = Settings()
