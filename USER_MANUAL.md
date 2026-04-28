# FactGuard-AI — User Manual

> **Version:** 2.0 (Hybrid Architecture)  
> **Last Updated:** 2026-04-01

---

## Table of Contents

1. [Overview](#1-overview)
2. [System Architecture](#2-system-architecture)
3. [Prerequisites](#3-prerequisites)
4. [Installation](#4-installation)
5. [Environment Configuration](#5-environment-configuration)
6. [Running the System](#6-running-the-system)
7. [Using the Dashboard](#7-using-the-dashboard)
8. [Intelligence Modes Explained](#8-intelligence-modes-explained)
9. [The Verification Pipeline](#9-the-verification-pipeline)
10. [Audit Checklist & Known Behaviour](#10-audit-checklist--known-behaviour)
11. [Troubleshooting](#11-troubleshooting)

---

## 1. Overview

**FactGuard-AI** is a real-time hybrid fact-checking system. It listens to spoken claims via your microphone, transcribes them in under 300 ms, and runs them through a multi-stage verification engine that scores them on an **Authenticity Gauge** from 0–100%.

The system operates in two modes:

| Mode | STT Engine | Reasoning Engine | Search |
|------|-----------|-----------------|--------|
| **OFFLINE** | Faster-Whisper `tiny.en` (CPU/int8) | Cross-Encoder NLI + SVO Logic | Local Knowledge Base |
| **ONLINE** | Groq API (`whisper-large-v3-turbo`) | Gemini 1.5 Flash | Serper.dev (Google Search) |

---

## 2. System Architecture

```
Browser Microphone
       │  WebM/Opus chunks (250ms)
       ▼
 WebSocket /api/transcribe/chunk
       │
       ├─ [Task 1] _receiver()        ← reads audio chunks
       ├─ [Task 2] _transcription_loop()  ← every 250ms, transcribes sliding window
       └─ [Task 3] _fact_check_worker()   ← async, non-blocking fact-check
              │
              ├─ OFFLINE: NLI + SVO → KB match → Trust Score
              └─ ONLINE:  Groq STT → Serper Search → Gemini 1.5 Flash → Score
```

**Key Backend Files:**

| File | Responsibility |
|------|---------------|
| `backend/main.py` | FastAPI app, WebSocket pipeline, REST endpoints |
| `backend/stt_service.py` | `SlidingWindowTranscriber` (50 MB buffer cap, int8/CPU) |
| `backend/nlp_service.py` | SpaCy, BAAI/bge-m3 embeddings, F-Coref, NLI cross-encoder |
| `backend/verify_engine.py` | 5-Stage trust scoring, Serper search, Gemini verification |
| `backend/fact_check_api.py` | Google Fact Check Tools API integration |
| `backend/knowledge_base.json` | ~500 pre-verified scientific/news facts |
| `run_backend.py` | Pre-flight dependency check + Uvicorn launcher |

---

## 3. Prerequisites

| Requirement | Minimum | Recommended |
|------------|---------|-------------|
| Python | 3.10+ | 3.13 |
| Node.js | 18+ | 22+ |
| RAM | 8 GB | 16 GB |
| CPU | Any x86-64 | Ryzen 5 / Intel i5+ |
| Internet | Optional (OFFLINE mode) | Required (ONLINE mode) |
| ffmpeg | Required | Required |

> **ffmpeg** must be installed and available on your system `PATH` for audio decoding in OFFLINE mode.  
> Windows: `winget install ffmpeg` or download from https://ffmpeg.org/download.html

---

## 4. Installation

### Step 1 — Clone the repository
```powershell
git clone https://github.com/your-username/FactGuard-AI.git
cd FactGuard-AI
```

### Step 2 — Create and activate the virtual environment
```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

### Step 3 — Install Python dependencies
```powershell
pip install -r requirements.txt
```

> **First run:** The system will auto-download ML models on first start:
> - `BAAI/bge-m3` — embedding model (~1.2 GB)
> - `cross-encoder/nli-deberta-v3-small` — NLI model (~180 MB)
> - `en_core_web_md` — spaCy pipeline (~45 MB)
> - `Faster-Whisper tiny.en` — STT model (~150 MB)

### Step 4 — Install SpaCy language model
```powershell
.\.venv\Scripts\python.exe -m spacy download en_core_web_md
```

### Step 5 — Install frontend dependencies
```powershell
cd frontend
npm install
cd ..
```

### Alternative — One-click start (Windows)
```powershell
.\one-click_run.bat
```
This script activates the venv, starts the backend (port 8000) and the Vite frontend (port 5173) in separate windows.

---

## 5. Environment Configuration

Create `backend/.env` with your API keys:

```env
# backend/.env

# Google Fact Check Tools API (free tier available)
GOOGLE_FACTCHECK_API_KEY=your_key_here

# Groq Cloud — ultra-fast Whisper STT (for ONLINE mode)
GROQ_API_KEY=your_key_here

# Google Gemini — reasoning engine (for ONLINE mode)
GEMINI_API_KEY=your_key_here

# Serper.dev — Google Search API (for ONLINE mode)
SERPER_API_KEY=your_key_here
```

**API Key Sources:**
- Groq: https://console.groq.com (free tier: 6000 req/day)
- Gemini: https://aistudio.google.com/app/apikey (free tier available)
- Serper: https://serper.dev (free 2500 queries)
- Google Fact Check: https://developers.google.com/fact-check/tools/api

> The system degrades gracefully — missing keys disable the corresponding feature without crashing.

---

## 6. Running the System

### Preferred — Using the pre-flight runner
```powershell
.\.venv\Scripts\python.exe run_backend.py
```
This runs a **Pre-Flight Dependency Check** before starting Uvicorn. It will print `[PASS]` or list exactly which packages are missing with the exact `pip install` command to fix them.

### Frontend (in a separate terminal)
```powershell
cd frontend
npm run dev
```

Navigate to **http://localhost:5173**

### Verify backend is healthy
```powershell
curl http://127.0.0.1:8000/api/health
# Expected: {"status":"ok","service":"FactGuard-AI Backend"}
```

### Pre-flight check only (no server start)
```powershell
.\.venv\Scripts\python.exe preflight_check.py
```

---

## 7. Using the Dashboard

### Voice Input
1. Click the **microphone button** (cyan gradient circle).
2. Grant browser microphone permission when prompted.
3. Speak naturally — the **Live Transcript** panel shows your words in real time.
4. When you pause after a sentence (ending with `.`, `!`, or `?`), the system finalises that segment and begins fact-checking.
5. The **Authenticity Gauge** needle moves and the transcript text changes colour once results arrive.
6. Click the **Stop** button (red square) to end recording.

### Text Input
1. Type or paste any claim into the **Typed Claim** text box.
2. Click the **ANALYZE** button.
3. Results appear in the gauge and Evidence Sources panel.

### Reading the Results

| Gauge Range | Colour | Verdict |
|-------------|--------|---------|
| 80 – 100% | Green | LIKELY REAL |
| 50 – 79% | Yellow | UNCERTAIN |
| 5 – 49% | Red | LIKELY FAKE |
| 0 – 4% | Bright Red | CONTRADICTION DETECTED |
| — | Grey | AWAITING INPUT |

### Evidence Sources Panel
- Each card shows the source agency, a snippet of matching evidence, and a **Match Score** (0–10).
- Cards with a URL show a clickable **domain badge** below the title. Click to open the source in a new tab.
- In ONLINE mode, a pulsing indigo badge confirms **Verified via Google Cloud**.

### Mode Toggles (Dashboard header)
| Toggle | Effect |
|--------|--------|
| **System Mode ON/OFF** | Switches between ONLINE (API) and OFFLINE (local) instantly — also available in Settings |
| **Demo Mode** | Returns a fixed high-confidence mock result, useful for UI testing |

### Source Filters
- **All Sources** — uses all available fact-checkers and knowledge bases
- **Academic Only** — restricts to `.edu` domains and academic journals
- **Media Only** — restricts to whitelisted media publishers (Reuters, AP, BBC, etc.)

---

## 8. Intelligence Modes Explained

### OFFLINE Mode (default)
- STT: `faster-whisper tiny.en` on CPU with `int8` quantisation
- Reasoning: `cross-encoder/nli-deberta-v3-small` NLI model
- **Mirror-Image Logic Gate (SVO check):** detects Subject–Object reversals for any claim with cosine similarity > 0.70 against the knowledge base, e.g. "Sun revolves around Earth" → **CONTRADICTION DETECTED**
- Knowledge base: `backend/knowledge_base.json` (~500 facts)
- No internet required

### ONLINE Mode
- STT: Groq API `whisper-large-v3-turbo` — sub-300 ms transcription
- Search: Serper.dev fetches top Google results as evidence snippets
- Reasoning: Gemini 1.5 Flash analyses claim + evidence and returns a structured JSON score
- Fallback: If Groq STT fails, automatically retries with local `faster-whisper`

### Switching Modes
The **System Mode** toggle on the Dashboard header or the **Intelligence Mode** toggle in **Settings** both control the same shared state. Switching while recording sends an instant `mode_change` message over the active WebSocket — the backend logs `[WS-RT] Mode changed to online/offline`.

---

## 9. The Verification Pipeline

```
Claim Input
     │
     ▼
[STAGE 0] Self-Check Baseline
     │  KB cosine sim > 0.85 OR universal truth pattern → baseline 90%
     │  else → baseline 50% (Uncertain)
     ▼
[STAGE 1] Mirror-Image Logic Gate  ← KEY FIX (v2.0)
     │  For any match with sim > 0.70:
     │    • NLI cross-encoder contradiction check
     │    • SVO Subject-Object reversal check (runs on ALL categories)
     │  → Hard Veto: score forced to 0–5%, verdict = LIKELY FAKE
     ▼
[STAGE 2] Fact-Check API Veto
     │  Google Fact Check: explicit FALSE from trusted source → < 10%
     │  No results → no penalty (50% baseline preserved)
     ▼
[STAGE 3] Consensus Web Search (DDG / Serper)
     │  5 snippets: supportive vs contradictory classification
     │  Weighted by source authority (.gov/.edu = 1.5x, blogs = 0.2x)
     ▼
[STAGE 4] Direction Check (numeric claims)
     │  "price fell" vs snippets saying "price rose" → contradiction veto
     ▼
[STAGE 5] Final Score Assembly
     │  ONLINE: Gemini 1.5 Flash replaces stages 3-5
     ▼
Trust Score (0–100%) + Verdict + Sources
```

---

## 10. Audit Checklist & Known Behaviour

| Check | Status | Notes |
|-------|--------|-------|
| No 2-word transcription limit | ✅ | VAD `min_silence_duration_ms=250`, `speech_pad_ms=200` — long sentences preserved |
| Sliding Window memory leak | ✅ | 50 MB hard cap; buffer cleared after each finalized sentence |
| Offline compute type | ✅ | `int8` on CPU explicitly set in `Transcriber.__init__` |
| Groq API fallback | ✅ | `asyncio.run()` (not orphaned `new_event_loop`); if Groq fails, falls through to local Whisper |
| The Sun Test | ✅ | "Sun revolves around Earth" → CONTRADICTION DETECTED (score 5%) |
| The Gold Test | ✅ | ONLINE: Serper + Gemini returns UNCERTAIN or LIKELY FAKE |
| Baseline 50% | ✅ | `self_check_baseline()` returns 50.0 when no match found. Gauge never starts at 0% |
| Source URLs clickable | ✅ | Cards render as `<a href>` tags; domain pill shown below title |
| Non-blocking UI | ✅ | `asyncio.gather()` with 3 concurrent tasks; UI stays at 60fps |
| Red highlight | ✅ | `trust_score < 40` → `text-red-500` + red background in Live Transcript |
| Gauge smooth animation | ✅ | `framer-motion` on arc and needle with 1.5s `easeOut` transition |
| Toggle Sync | ✅ | `systemMode` lifted to `App.jsx`; Settings toggle + Dashboard toggle share same state |
| isChecking segment race condition | ✅ | Matches by text key; FIFO fallback — no more blanket-clear of all pending segments |

---

## 11. Troubleshooting

### Backend crashes with `ModuleNotFoundError`

Run the pre-flight check to identify the exact missing package:
```powershell
.\.venv\Scripts\python.exe preflight_check.py
```
It will print the exact `pip install` command needed.

### `groq` not found
```powershell
.\.venv\Scripts\pip.exe install groq
```

### `google-generativeai` not found
```powershell
.\.venv\Scripts\pip.exe install google-generativeai
```

### Backend starts but STT isn't working

1. Check that **ffmpeg** is on your PATH: `ffmpeg -version`
2. In OFFLINE mode: the sliding window buffer requires at least 100 ms of audio before transcribing. Speak for at least 2 seconds before pausing.
3. In ONLINE mode: verify `GROQ_API_KEY` is set in `backend/.env`

### "Sun revolves around Earth" not flagged as fake (OFFLINE mode)

Ensure your knowledge base contains the fact `"Earth revolves around the Sun"`. The NLI + SVO dual check requires a cosine similarity > 0.70 to the correct fact. If the KB is empty or the entry is missing, the veto cannot fire.

### Gauge starts at 0% instead of 50%

The initial state is `score: 50, status: "AWAITING INPUT"`. If you see 0%, a previous session's score may be cached in state. Refresh the page.

### Settings mode toggle has no effect on recording

Ensure the frontend is on version **2.0** (after state-lifting fix). The `systemMode` must be in `App.jsx`, not `Dashboard.jsx`. If you have a cached version, run `npm run build` or hard-refresh with `Ctrl+Shift+R`.

### Backend takes 3–5 minutes to start (first run)

This is normal. The system downloads and initialises:
- BAAI/bge-m3 (~1.2 GB)
- cross-encoder/nli-deberta-v3-small (~180 MB)
- Faster-Whisper tiny.en (~150 MB)
- SpaCy en_core_web_md (~45 MB)

Subsequent starts load from cache and take ~30–60 seconds.

### WebSocket disconnects immediately

Check that nothing is blocking port 8000 (`netstat -ano | findstr 8000`). Also ensure the backend CORS policy allows `http://localhost:5173`.
