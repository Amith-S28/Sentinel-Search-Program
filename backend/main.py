from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from config import settings
from database import init_db

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("synapse")


# ─── Model Registry (lazy-loaded singletons) ─────────────────────
model_registry = {
    "text_embedder": None,
    "image_embedder": None,
    "audio_embedder": None,
    "sparse_embedder": None,
    "vector_db": None,
    "status": "initializing",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    logger.info(f"Starting {settings.APP_NAME} backend...")

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    # Initialize vector DB (lightweight, always load)
    from services.vector_db import VectorDBService
    model_registry["vector_db"] = VectorDBService()
    logger.info("Qdrant vector DB initialized")

    # Initialize sparse embedder (lightweight)
    from services.embeddings.sparse_embedder import SparseEmbedder
    model_registry["sparse_embedder"] = SparseEmbedder()
    logger.info("Sparse embedder initialized")

    # Heavy models are loaded on-demand to speed up startup
    model_registry["status"] = "ready"
    logger.info(f"{settings.APP_NAME} backend is ready on {settings.HOST}:{settings.PORT}")

    yield

    # Shutdown
    logger.info("Shutting down...")
    model_registry["status"] = "shutdown"


# ─── FastAPI App ──────────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    description="Intelligent Document Assistant — Local Multimodal RAG",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS for Electron renderer
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:8420", "app://."],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Register Routers ────────────────────────────────────────────
from routers import health, folders, documents, query, indexing

app.include_router(health.router, prefix="/api", tags=["Health"])
app.include_router(folders.router, prefix="/api", tags=["Folders"])
app.include_router(documents.router, prefix="/api", tags=["Documents"])
app.include_router(query.router, prefix="/api", tags=["Query"])
app.include_router(indexing.router, prefix="/api", tags=["Indexing"])


# ─── Model Loading Helpers ───────────────────────────────────────
def get_text_embedder():
    """Lazy-load text embedder on first use."""
    if model_registry["text_embedder"] is None:
        logger.info("Loading text embedding model...")
        from services.embeddings.text_embedder import TextEmbedder
        model_registry["text_embedder"] = TextEmbedder()
        logger.info("Text embedding model loaded")
    return model_registry["text_embedder"]


def get_image_embedder():
    """Lazy-load image embedder on first use."""
    if model_registry["image_embedder"] is None:
        logger.info("Loading CLIP image model...")
        from services.embeddings.image_embedder import ImageEmbedder
        model_registry["image_embedder"] = ImageEmbedder()
        logger.info("CLIP image model loaded")
    return model_registry["image_embedder"]


def get_audio_embedder():
    """Lazy-load audio embedder on first use."""
    if model_registry["audio_embedder"] is None:
        logger.info("Loading Whisper + CLAP audio models...")
        from services.embeddings.audio_embedder import AudioEmbedder
        model_registry["audio_embedder"] = AudioEmbedder()
        logger.info("Audio models loaded")
    return model_registry["audio_embedder"]
