"""Audio embedding using Whisper (transcription) + CLAP (semantic embedding). 100% local, CPU."""

import logging
import torch
import numpy as np
from transformers import AutoProcessor, ClapModel
from config import settings

logger = logging.getLogger("synapse.audio_embedder")


class AudioEmbedder:
    def __init__(self):
        # Load Whisper for transcription
        logger.info(f"Loading Whisper model: {settings.WHISPER_MODEL}")
        import whisper
        self.whisper_model = whisper.load_model(settings.WHISPER_MODEL, device="cpu")
        logger.info("Whisper model loaded")

        # Load CLAP for audio embeddings
        logger.info(f"Loading CLAP model: {settings.CLAP_MODEL}")
        self.clap_model = ClapModel.from_pretrained(settings.CLAP_MODEL)
        self.clap_processor = AutoProcessor.from_pretrained(settings.CLAP_MODEL)
        self.clap_model.eval()
        self.dimension = settings.CLAP_EMBED_DIM
        logger.info(f"CLAP model loaded ({self.dimension}-dim)")

    def transcribe(self, audio_path: str) -> str:
        """Transcribe audio file to text using Whisper."""
        logger.info(f"Transcribing: {audio_path}")
        result = self.whisper_model.transcribe(audio_path)
        transcript = result.get("text", "").strip()
        logger.info(f"Transcribed {len(transcript)} chars")
        return transcript

    def embed_audio(self, audio_path: str) -> list[float]:
        """Generate CLAP embedding for an audio file."""
        import librosa

        # Load and resample to 48kHz for CLAP
        audio, sr = librosa.load(audio_path, sr=48000)

        inputs = self.clap_processor(
            audios=audio,
            return_tensors="pt",
            sampling_rate=48000,
        )

        with torch.no_grad():
            features = self.clap_model.get_audio_features(**inputs)

        features = features / features.norm(p=2, dim=-1, keepdim=True)
        return features.squeeze().tolist()

    def embed_text_for_audio_search(self, text: str) -> list[float]:
        """Embed text in CLAP space for cross-modal audio search."""
        inputs = self.clap_processor(
            text=[text],
            return_tensors="pt",
            padding=True,
        )

        with torch.no_grad():
            features = self.clap_model.get_text_features(**inputs)

        features = features / features.norm(p=2, dim=-1, keepdim=True)
        return features.squeeze().tolist()

    def process_audio(self, audio_path: str) -> dict:
        """Full audio processing: transcribe + embed."""
        transcript = self.transcribe(audio_path)
        embedding = self.embed_audio(audio_path)
        return {
            "transcript": transcript,
            "embedding": embedding,
        }
