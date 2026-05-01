"""Image embedding using CLIP ViT-L/14 (100% local, CPU)."""

import logging
import torch
from PIL import Image
from transformers import CLIPProcessor, CLIPModel
from config import settings

logger = logging.getLogger("synapse.image_embedder")

MAX_IMAGE_SIZE = 1024


class ImageEmbedder:
    def __init__(self):
        logger.info(f"Loading CLIP model: {settings.CLIP_MODEL}")
        self.model = CLIPModel.from_pretrained(settings.CLIP_MODEL)
        self.processor = CLIPProcessor.from_pretrained(settings.CLIP_MODEL)
        self.model.eval()
        self.dimension = settings.CLIP_EMBED_DIM
        logger.info(f"CLIP model loaded ({self.dimension}-dim)")

    def embed_image(self, image_path: str) -> list[float]:
        """Generate embedding for an image file."""
        image = Image.open(image_path).convert("RGB")

        # Resize large images to save memory
        if max(image.size) > MAX_IMAGE_SIZE:
            ratio = MAX_IMAGE_SIZE / max(image.size)
            new_size = (int(image.width * ratio), int(image.height * ratio))
            image = image.resize(new_size, Image.LANCZOS)

        inputs = self.processor(images=image, return_tensors="pt")

        with torch.no_grad():
            features = self.model.get_image_features(**inputs)

        # Normalize
        features = features / features.norm(p=2, dim=-1, keepdim=True)
        return features.squeeze().tolist()

    def embed_text_for_image_search(self, text: str) -> list[float]:
        """Embed text in CLIP space for cross-modal image search."""
        inputs = self.processor(text=[text], return_tensors="pt", padding=True)

        with torch.no_grad():
            features = self.model.get_text_features(**inputs)

        features = features / features.norm(p=2, dim=-1, keepdim=True)
        return features.squeeze().tolist()

    def embed_image_batch(self, image_paths: list[str]) -> list[list[float]]:
        """Embed a batch of images."""
        results = []
        for path in image_paths:
            try:
                embedding = self.embed_image(path)
                results.append(embedding)
            except Exception as e:
                logger.error(f"Failed to embed image {path}: {e}")
                results.append(None)
        return results
