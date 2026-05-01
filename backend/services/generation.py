"""Response generation using Ollama (local) or Gemini (optional cloud)."""

import logging
import httpx
import json
from config import settings

logger = logging.getLogger("synapse.generation")


class GenerationService:
    def __init__(self):
        self.ollama_url = settings.OLLAMA_URL
        self.ollama_model = settings.OLLAMA_MODEL
        self.gemini_key = settings.GEMINI_API_KEY

    async def check_ollama(self) -> bool:
        """Check if Ollama is running and model is available."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.ollama_url}/api/tags")
                if resp.status_code == 200:
                    models = resp.json().get("models", [])
                    model_names = [m.get("name", "") for m in models]
                    # Check if our model is available (handle tag variations)
                    for name in model_names:
                        if self.ollama_model.split(":")[0] in name:
                            return True
                    logger.warning(f"Ollama running but model '{self.ollama_model}' not found. Available: {model_names}")
                    return False
        except Exception:
            return False

    async def generate(
        self,
        query: str,
        context: list[dict],
        provider: str = "auto",
    ) -> dict:
        """Generate a response using retrieved context.

        Args:
            query: User's question
            context: List of retrieved results with chunk_text, file_name, modality, etc.
            provider: "ollama", "gemini", or "auto" (try ollama first, then gemini)

        Returns:
            dict with: answer, provider
        """
        # Build context string from retrieved results
        context_str = self._build_context(context)
        prompt = self._build_prompt(query, context_str)

        if provider == "auto":
            # Try Ollama first
            if await self.check_ollama():
                return await self._generate_ollama(prompt)
            # Fall back to Gemini
            elif self.gemini_key:
                return await self._generate_gemini(prompt)
            else:
                return {
                    "answer": None,
                    "provider": "none",
                    "error": "No LLM available. Install Ollama (https://ollama.com) or provide a Gemini API key.",
                }

        elif provider == "ollama":
            return await self._generate_ollama(prompt)

        elif provider == "gemini":
            return await self._generate_gemini(prompt)

        return {"answer": None, "provider": "none", "error": "Invalid provider"}

    def _build_context(self, results: list[dict]) -> str:
        """Build a context string from search results."""
        parts = []
        for i, r in enumerate(results, 1):
            modality = r.get("modality", "text")
            file_name = r.get("file_name", "unknown")
            chunk_text = r.get("chunk_text", "")

            if modality == "text":
                page = r.get("page_number")
                page_str = f" (Page {page})" if page else ""
                parts.append(f"[Source {i}: {file_name}{page_str}]\n{chunk_text}\n")
            elif modality == "image":
                parts.append(f"[Source {i}: Image - {file_name}]\n{chunk_text}\n")
            elif modality == "audio":
                parts.append(f"[Source {i}: Audio - {file_name}]\n{chunk_text}\n")

        return "\n".join(parts)

    def _build_prompt(self, query: str, context: str) -> str:
        return f"""You are an intelligent document assistant. Answer the user's question based on the retrieved context below.

RULES:
- Only use information from the provided context
- Cite sources using [Source N] references
- If the context doesn't contain enough information, say so
- Be concise but thorough
- For images, describe what the source context mentions
- For audio, reference the transcription content

RETRIEVED CONTEXT:
{context}

USER QUESTION: {query}

ANSWER:"""

    async def _generate_ollama(self, prompt: str) -> dict:
        """Generate using local Ollama."""
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                resp = await client.post(
                    f"{self.ollama_url}/api/generate",
                    json={
                        "model": self.ollama_model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.3,
                            "top_p": 0.9,
                            "num_ctx": 4096,
                        },
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return {
                        "answer": data.get("response", ""),
                        "provider": "ollama",
                    }
                else:
                    return {
                        "answer": None,
                        "provider": "ollama",
                        "error": f"Ollama error: {resp.status_code}",
                    }
        except Exception as e:
            logger.error(f"Ollama generation failed: {e}")
            return {"answer": None, "provider": "ollama", "error": str(e)}

    async def _generate_gemini(self, prompt: str) -> dict:
        """Generate using Gemini API (optional)."""
        if not self.gemini_key:
            return {"answer": None, "provider": "gemini", "error": "No Gemini API key configured"}

        try:
            from google import genai
            client = genai.Client(api_key=self.gemini_key)
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=[prompt],
            )
            return {
                "answer": response.text,
                "provider": "gemini",
            }
        except ImportError:
            return {"answer": None, "provider": "gemini", "error": "google-genai not installed. Run: pip install google-genai"}
        except Exception as e:
            logger.error(f"Gemini generation failed: {e}")
            return {"answer": None, "provider": "gemini", "error": str(e)}
