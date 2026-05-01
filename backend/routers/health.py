"""Health check endpoints."""

from fastapi import APIRouter
from main import model_registry
from services.generation import GenerationService

router = APIRouter()


@router.get("/health")
async def health_check():
    """Check backend health status."""
    gen_service = GenerationService()
    ollama_ok = await gen_service.check_ollama()

    vector_info = {}
    if model_registry["vector_db"]:
        vector_info = model_registry["vector_db"].get_collection_info()

    return {
        "status": model_registry["status"],
        "models": {
            "text_embedder": "loaded" if model_registry["text_embedder"] else "not_loaded",
            "image_embedder": "loaded" if model_registry["image_embedder"] else "not_loaded",
            "audio_embedder": "loaded" if model_registry["audio_embedder"] else "not_loaded",
            "sparse_embedder": "loaded" if model_registry["sparse_embedder"] else "not_loaded",
            "vector_db": "loaded" if model_registry["vector_db"] else "not_loaded",
        },
        "ollama": {
            "available": ollama_ok,
            "url": gen_service.ollama_url,
            "model": gen_service.ollama_model,
        },
        "gemini": {
            "configured": bool(gen_service.gemini_key),
        },
        "vector_db": vector_info,
    }
