# FactGuard-AI: Risk Mitigation, Monitoring, and Management (RMMM) Plan

## Contextual Analysis & Scope
This RMMM plan is tailored for the **FactGuard-AI** project—a real-time hybrid AI fact-checking system. The system leverages a dual-mode architecture (ONLINE/OFFLINE), relying on external services (Groq, Gemini, Serper) alongside local offline fallbacks (Faster-Whisper, local JSON Knowledge Base). The system employs React 19 / Vite for the frontend and a FastAPI WebSocket backend.

---

## Step 1: Risk Table Construction

| Risk ID | Risk Description | Risk Category | Probability (%) | Impact (1-4) | RMMM (Summary) |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **R1** | External API Rate Limiting / Endpoint Failure (Groq, Gemini, Serper) | TE | 75% | 2 | Graceful fallback to `OFFLINE` mode using local Faster-Whisper (`backend/stt_service.py`) and local `knowledge_base.json`. |
| **R2** | Semantic Hallucinations & Subject-Object (SVO) Reversal False Positives | BU | 60% | 1 | Enforce Stage 1 Mirror-Image Gate and NLI cross-encoder in `backend/verify_engine.py` with a strict hard-veto threshold of 0.70. |
| **R3** | Asynchronous Event Loop Blocking & Pipeline Latency | TE | 55% | 3 | Offload CPU-bound ML computations in `backend/nlp_service.py` using `asyncio.to_thread` and `asyncio.gather`. |
| **R4** | WebSocket Buffer Overflow / Memory Leaks during long audio sessions | PS | 40% | 2 | Enforce a strict 50 MB `MAX_BUFFER_SIZE` inside `SlidingWindowTranscriber` to purge old Opus/WebM chunks. |
| **R5** | Dev Environment Misconfigurations & Missing Dependencies | DE | 30% | 3 | Mandate execution of `preflight_check.py` to validate `requirements.txt` and `.env` presence before Uvicorn startup. |

*(Note: Impact Scale: 1 = Catastrophic, 2 = Critical, 3 = Marginal, 4 = Negligible)*

---

## Step 2: Sorted Risk Table (Descending by Probability)

| Risk ID | Risk Description | Risk Category | Probability (%) | Impact (1-4) | RMMM (Summary) |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **R1** | External API Rate Limiting / Endpoint Failure (Groq, Gemini, Serper) | TE | 75% | 2 | Graceful fallback to `OFFLINE` mode using local Faster-Whisper (`backend/stt_service.py`) and local `knowledge_base.json`. |
| **R2** | Semantic Hallucinations & Subject-Object (SVO) Reversal False Positives | BU | 60% | 1 | Enforce Stage 1 Mirror-Image Gate and NLI cross-encoder in `backend/verify_engine.py` with a strict hard-veto threshold of 0.70. |
| **R3** | Asynchronous Event Loop Blocking & Pipeline Latency | TE | 55% | 3 | Offload CPU-bound ML computations in `backend/nlp_service.py` using `asyncio.to_thread` and `asyncio.gather`. |
| **R4** | WebSocket Buffer Overflow / Memory Leaks during long audio sessions | PS | 40% | 2 | Enforce a strict 50 MB `MAX_BUFFER_SIZE` inside `SlidingWindowTranscriber` to purge old Opus/WebM chunks. |
| **R5** | Dev Environment Misconfigurations & Missing Dependencies | DE | 30% | 3 | Mandate execution of `preflight_check.py` to validate `requirements.txt` and `.env` presence before Uvicorn startup. |

---

## Step 3: Risk Information Sheets (RIS)

### RIS: R1 - External API Rate Limiting / Endpoint Failure
* **Risk ID:** R1
* **Date:** 2026-04-26
* **Probability:** 75%
* **Impact Level:** 2 (Critical)
* **Description:** The system relies heavily on Groq (Whisper STT), Gemini 1.5 Flash (Reasoning), and Serper (Web Search) for its ONLINE mode. Free-tier limits, network instability, or external server downtime can cause the fact-checking pipeline to stall, degrading the user experience.
* **Refinement & Context:**
  1. Spikes in user traffic cause Groq API `429 Too Many Requests` responses.
  2. Network instability drops the external API connection during WebSocket handling in `backend/stt_groq.py`.
  3. Serper search quota is exhausted, causing Stage 3 Consensus Web Search to fail.
* **Mitigation & Monitoring:**
  * Wrap all external calls in robust `try/except` blocks with automatic logging.
  * Monitor external latency metrics; if latency exceeds 3 seconds consistently, flag the API as unstable.
* **Contingency Plan:**
  * Automatically toggle the shared system state (`systemMode`) to `OFFLINE`.
  * Reroute audio chunks to the local Faster-Whisper CPU model in `backend/stt_service.py`.
  * Fall back to `backend/knowledge_base.json` for fact verification instead of live search.
* **Trigger:** An external API returns an HTTP 5xx or 429 status code, or a request times out after 5 seconds.
* **Status & Assignment:** Active – Assigned to Backend Engineering Team.

---

### RIS: R2 - Semantic Hallucinations & Subject-Object (SVO) Reversal False Positives
* **Risk ID:** R2
* **Date:** 2026-04-26
* **Probability:** 60%
* **Impact Level:** 1 (Catastrophic)
* **Description:** The AI verification engine (Gemini or the NLI cross-encoder) fails to differentiate between semantically similar but directionally opposite claims (e.g., "Sun revolves around Earth" vs. "Earth revolves around the Sun"), resulting in a false positive trust score (Gauge turning Green instead of Red).
* **Refinement & Context:**
  1. The user inputs a highly nuanced or adversarial claim specifically structured to bypass keyword matching.
  2. The vector embedding model (`BAAI/bge-m3`) yields a >0.85 cosine similarity despite a Subject-Object reversal.
  3. Stage 1 logic is skipped or misconfigured.
* **Mitigation & Monitoring:**
  * Implement the Stage 1 "Mirror-Image Gate" within `backend/verify_engine.py`.
  * Utilize spaCy dependency parsing in `backend/nlp_service.py` to identify structural contradictions alongside cross-encoder NLI scores.
* **Contingency Plan:**
  * Hard-veto the claim if an SVO reversal is detected, forcing the score to 5% and turning the Authenticity Gauge Bright Red.
  * Adjust the cosine similarity threshold downward (e.g., to 0.70) if false positives are reported in production.
* **Trigger:** Routine unit test failures on adversarial dataset claims, or a reported false positive from end-user telemetry.
* **Status & Assignment:** Mitigated (v2.0) – Assigned to ML/NLP Team.

---

### RIS: R3 - Asynchronous Event Loop Blocking & Pipeline Latency
* **Risk ID:** R3
* **Date:** 2026-04-26
* **Probability:** 55%
* **Impact Level:** 3 (Marginal)
* **Description:** FactGuard-AI operates on a high-speed "Pulse" pipeline (< 300 ms transcription). Heavy, synchronous NLP tasks (like computing embeddings or running SpaCy models) can block the FastAPI event loop, causing the WebSocket to drop packets and delaying the UI updates.
* **Refinement & Context:**
  1. Multiple users connect concurrently, flooding the backend with 250ms audio chunks.
  2. Stage 0 or Stage 1 vector math in `backend/verify_engine.py` executes synchronously on the main thread.
  3. Slow disk I/O when reading `knowledge_base.json` stalls the fact-checking worker.
* **Mitigation & Monitoring:**
  * Ensure all heavy CPU-bound tasks are wrapped in `asyncio.to_thread`.
  * Use `asyncio.gather()` in `backend/main.py` to process the WebSocket receiver, STT loop, and Fact-Check worker concurrently without blocking.
* **Contingency Plan:**
  * If event loop lag is detected, temporarily disable secondary NLP pipeline features (like F-Coref resolution).
  * Scale the service horizontally using multiple Uvicorn workers.
* **Trigger:** The UI Live Transcript delays exceed 1000ms, or `asyncio` logs "Task was destroyed but it is pending" warnings.
* **Status & Assignment:** Active Monitoring – Assigned to Backend Engineering Team.

---

### RIS: R4 - WebSocket Buffer Overflow / Memory Leaks
* **Risk ID:** R4
* **Date:** 2026-04-26
* **Probability:** 40%
* **Impact Level:** 2 (Critical)
* **Description:** The system ingests continuous raw WebM/Opus audio via WebSockets from the browser. If a user keeps the microphone open indefinitely, the internal audio byte buffer will grow unbounded, eventually causing an Out-Of-Memory (OOM) crash on the server.
* **Refinement & Context:**
  1. A user leaves the browser tab open with the mic enabled overnight.
  2. Downstream STT models fail to process chunks fast enough, leading to buffer accumulation.
  3. Garbage collection fails to clear old, processed chunks.
* **Mitigation & Monitoring:**
  * Implement the `SlidingWindowTranscriber` in `backend/stt_service.py` to only maintain the last ~3 seconds of PCM audio.
  * Define and enforce a hard limit: `MAX_BUFFER_SIZE = 50 * 1024 * 1024` (50 MB).
* **Contingency Plan:**
  * If the buffer approaches 50MB, aggressively purge the oldest 50% of the buffer.
  * If the issue persists, forcefully close the WebSocket session from the backend (`stop_event.set()`) and send a disconnect signal to the UI.
* **Trigger:** The internal `_raw_webm` byte array exceeds the 50 MB threshold.
* **Status & Assignment:** Mitigated – Assigned to Backend Engineering Team.

---

### RIS: R5 - Dev Environment Misconfigurations & Missing Dependencies
* **Risk ID:** R5
* **Date:** 2026-04-26
* **Probability:** 30%
* **Impact Level:** 3 (Marginal)
* **Description:** New developers or production deployments may fail to start because critical Python packages (e.g., `faster-whisper`, `sentence-transformers`) or `.env` configuration files are missing, resulting in immediate crashes or broken module imports.
* **Refinement & Context:**
  1. A developer forgets to run `pip install -r requirements.txt` before starting the backend.
  2. A new environment variable (e.g., `SERPER_API_KEY`) is added but not documented in `.env.example`.
  3. Windows users fail to install `ffmpeg`, breaking the audio decoding pipeline.
* **Mitigation & Monitoring:**
  * Implement and mandate the use of `run_backend.py` and `preflight_check.py` to programmatically verify that all modules are importable.
  * Centralize `.env` variable loading in `backend/main.py`.
* **Contingency Plan:**
  * If `preflight_check.py` fails, gracefully exit with exact terminal instructions on which `pip install` or `winget` command to run.
  * Prevent Uvicorn from starting if the environment is deemed unstable.
* **Trigger:** A module `ImportError` or `KeyError` during initial script execution.
* **Status & Assignment:** Mitigated – Assigned to DevOps / Platform Team.
