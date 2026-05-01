"""Query and search endpoints."""

from fastapi import APIRouter, HTTPException
from models.query import QueryRequest
from models.response import QueryResponse, SearchResult
from services.retrieval import RetrievalService
from services.generation import GenerationService
from database import execute_insert

router = APIRouter()


@router.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """Multimodal search + AI generation."""
    from main import get_text_embedder, get_image_embedder, get_audio_embedder, model_registry

    if not request.text and not request.image_path and not request.audio_path:
        raise HTTPException(status_code=400, detail="At least one query input (text, image, or audio) is required")

    # Initialize retrieval service with available embedders
    text_embedder = get_text_embedder() if request.text or request.audio_path else None
    image_embedder = get_image_embedder() if request.text or request.image_path else None
    audio_embedder = get_audio_embedder() if request.audio_path or request.text else None

    retrieval = RetrievalService(
        vector_db=model_registry["vector_db"],
        text_embedder=text_embedder,
        image_embedder=image_embedder,
        audio_embedder=audio_embedder,
        sparse_embedder=model_registry["sparse_embedder"],
    )

    # Search
    results = retrieval.search(
        text_query=request.text,
        image_path=request.image_path,
        audio_path=request.audio_path,
        top_k=request.top_k,
    )

    # Format search results
    sources = [SearchResult(**r) for r in results]

    # Generate answer if requested and results exist
    answer = None
    provider = None

    if request.generate_answer and results:
        gen_service = GenerationService()
        query_text = request.text or "[Image/Audio query]"
        gen_result = await gen_service.generate(
            query=query_text,
            context=results,
        )
        answer = gen_result.get("answer")
        provider = gen_result.get("provider")

    # Save query history
    await execute_insert(
        """INSERT INTO queries (query_text, query_image_path, query_audio_path, result_count, answer)
           VALUES (?, ?, ?, ?, ?)""",
        (request.text, request.image_path, request.audio_path, len(results), answer)
    )

    return QueryResponse(
        answer=answer,
        sources=sources,
        query_text=request.text,
        llm_provider=provider,
        search_only=not request.generate_answer,
    )


@router.post("/query/search")
async def search_only(request: QueryRequest):
    """Search without generation."""
    request.generate_answer = False
    return await query_documents(request)
