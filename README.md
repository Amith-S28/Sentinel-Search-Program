# Sentinel Search Program — Local Multimodal Knowledge Search

Sentinel Search Program is a next-generation local knowledge retrieval system that allows you to search across your documents, images, and audio files using natural language. It combines the power of vector search, multimodal embeddings, and local RAG (Retrieval-Augmented Generation) to give you a private, intelligent interface to your data.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Status](https://img.shields.io/badge/status-development-orange.svg)

## 🎯 Goal
Traditional search relies on keywords and metadata. **Sentinel Search Program** aims to understand the *content* and *context* of your data. Whether it's a specific paragraph in a PDF, an object in a photo, or a spoken phrase in an audio recording, Sentinel Search Program finds it instantly — without ever sending your data to the cloud.

## ✨ Key Features
- **Multimodal Retrieval**: Search through text, images, and audio using a single unified query interface.
- **Privacy First**: Everything runs locally. No data leaves your machine.
- **Intelligent RAG**: Ask questions about your documents and get AI-generated answers grounded in your local data.
- **Cross-Platform**: Built with Electron, React, and FastAPI for a seamless desktop experience.
- **Lazy-Loading Models**: Heavy AI models are loaded on-demand to ensure fast application startup.

## 🛠 Tech Stack
- **Frontend**: [React](https://react.dev/) + [Vite](https://vitejs.dev/) (Vanilla CSS for custom aesthetics)
- **App Shell**: [Electron](https://www.electronjs.org/)
- **Backend**: [FastAPI](https://fastapi.tiangolo.com/) (Python)
- **Vector Database**: [Qdrant](https://qdrant.tech/)
- **AI Models**:
  - **Text/Image**: CLIP (Contrastive Language-Image Pre-training)
  - **Audio**: Whisper (Transcription) + CLAP (Contrastive Language-Audio Pre-training)
  - **Embeddings**: Sparse & Dense embeddings for hybrid search.

## 🚀 Getting Started

### Prerequisites
- [Node.js](https://nodejs.org/) (v18+)
- [Python 3.10+](https://www.python.org/)
- [Git](https://git-scm.com/)

### Installation
1. **Clone the repository**:
   ```bash
   git clone https://github.com/Amith-S28/Sentinel-Search-Program.git
   cd Sentinel-Search-Program
   ```

2. **Install Frontend Dependencies**:
   ```bash
   npm install
   ```

3. **Setup Backend Environment**:
   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

### Running the App
From the root directory, run:
```bash
npm run dev
```
This will concurrently start the Vite dev server, the FastAPI backend, and the Electron application.

## 🏗 Architecture
- `electron/`: Handles window management and native OS interactions.
- `frontend/`: React application containing the UI, search interface, and knowledge graph.
- `backend/`: Python server managing indexing, model inference, and vector database operations.

## 📄 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---
*Created with ❤️ by [Amith](https://github.com/Amith-S28)*
