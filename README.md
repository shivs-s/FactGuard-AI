<div align="center">
  <h1>🛡️ FactGuard-AI</h1>
  <p><strong>Real-time AI-powered Fact-Checking & Semantic Verification System</strong></p>
</div>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.8+-blue.svg" />
  <img alt="Node.js" src="https://img.shields.io/badge/Node.js-18+-green.svg" />
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.100+-009688.svg" />
  <img alt="React" src="https://img.shields.io/badge/React-19-61DAFB.svg" />
  <img alt="Vite" src="https://img.shields.io/badge/Vite-8-646CFF.svg" />
</p>

## 📖 Overview

**FactGuard-AI** is a cutting-edge, real-time AI fact-checking system designed to analyze spoken and written claims instantly. By leveraging local, highly optimized Machine Learning models (such as Faster Whisper and BGE-M3), FactGuard-AI provides deep semantic matching against verified sources to ensure accuracy, combat misinformation, and deliver transparent trust scores.

The core Semantic Verification Engine is capable of fully offline operation, maximizing privacy and lowering latency, with optional fallbacks to the Google Fact Check Claim Search API and consensus-based web searches.

---

## ✨ Key Features

- **🎙️ Real-Time Speech-to-Text (STT):** Features a synchronized real-time WebSocket pipeline capturing 16kHz raw PCM audio. It processes streams in 3-second sliding windows using **Faster Whisper** with Voice Activity Detection (VAD) filtering to eliminate hallucinations during silence.
- **🧠 Semantic Verification Engine:** Employs **BAAI/bge-m3** embeddings pre-computed at startup for high-speed, vectorized NLP operations using PyTorch cosine similarity. Converts complex claims into multi-dimensional vectors to assess the semantic closeness against a Local Knowledge Base.
- **⚡ Multi-Stage Trust Pipeline:**
  1. **Local Supremacy:** Instantaneous matching with offline verified sources (Cosine Sim > 0.92 = 100% Trust).
  2. **Contradiction Detection:** Checks Natural Language Inference (NLI) rules and Subject-Verb-Object (SVO) reversals to veto conflicting data.
  3. **Fallback Consensus:** Fallback to trusted online APIs (e.g., Google Fact Check API) and a lightweight web search engine with asynchronous task execution.
- **💻 Hardware Optimized:** Designed with sub-100ms latency constraints in mind. Optimized for efficient CPU inference (tested on Ryzen 5) through threading and vectorized NLP operations, completely bypassing the Python Global Interpreter Lock (GIL) where possible.
- **🎨 Glassmorphic React UI:** Built with **Vite, React 19, Tailwind CSS**, and **Framer Motion**, maintaining strict state management to prevent unnecessary re-renders.

---

## 🏗️ System Architecture

### 1. Backend (`FastAPI`)
The backend is responsible for real-time STT streaming, ML inference, and orchestrating the multi-stage verification engine.
- **`stt_service.py`**: Manages the `SlidingWindowTranscriber` (50MB buffer limit to prevent DoS) and asynchronous chunk transcription.
- **`nlp_service.py`**: Integrates `spaCy`, `sentence-transformers`, `fastcoref`, and NLTK for coreference resolution, named entity recognition, and semantic similarity scoring.
- **`verify_engine.py`**: Calculates final trust scores, handling the complex logic mapping between cosine similarities, source trustworthiness, and numerical cross-checks.

### 2. Frontend (`React` + `Vite`)
The frontend is a fast, responsive Single Page Application interacting with the FastAPI backend over WebSockets and REST.
- **Real-Time Data Streams:** Streams `Int16Array` microphone data directly to the server.
- **Responsive Gauge UI:** Dynamic authenticity gauges reflecting the computed trust scores and reasoning logs instantaneously.

---

## 🚀 Installation & Quick Start

### Prerequisites
- Python 3.8+
- Node.js & npm
- Minimum 8GB RAM (Optimized for CPU inference)

### 1. Clone the Repository
```bash
git clone https://github.com/your-username/FactGuard-AI.git
cd FactGuard-AI
```

### 2. Initialization (Backend & ML Models)
Run the automated initialization script to install dependencies, spaCy models (`en_core_web_md`), and NLTK data (`punkt_tab`, `wordnet`):
```powershell
python init_project.py
```
> **Note:** The first backend run will also download heavy ML models (Faster Whisper, F-Coref, BGE-M3). Please ensure a stable internet connection.

### 3. Start the Backend Server
Start the high-performance FastAPI server:
```powershell
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
*(Alternative if the above fails):*
```powershell
python -c "import uvicorn; from backend.main import app; uvicorn.run(app, host='0.0.0.0', port=8000)"
```

### 4. Start the Frontend Server
In a new terminal, start the Vite development server:
```powershell
cd frontend
npm install
npm run dev
```
Navigate to `http://localhost:5173` to experience the real-time FactGuard-AI interface.

---

## 🛠️ Configuration & Environment

Ensure you configure the `.env` file inside the `backend/` directory based on the provided `.env.example`:

```env
# backend/.env
GOOGLE_FACTCHECK_API_KEY=your_api_key_here
ALLOWED_ORIGINS=http://localhost:5173
```

- **Security Note:** `.env` is explicitly ignored by git. Never commit real API keys.
- **CORS:** The backend utilizes strict CORS policies. Ensure `ALLOWED_ORIGINS` accurately reflects your frontend port.

---

## 📚 User Manual & Documentation

For detailed troubleshooting, advanced usage, and further operational details, please refer to the [User Manual](./USER_MANUAL.md).

---

<div align="center">
  <p><i>Building a more verifiable digital ecosystem, one claim at a time.</i></p>
</div>
