# FactGuard-AI Full System Refactor Summary

This document serves as a permanent audit trail for the stabilization build requested by the Project Lead.

## Task 1: Critical Bug Fixes (High Priority)
* **`frontend/src/hooks/useRecorder.js`**:
  * Removed corrupted, duplicated block of hooks and import logic.
  * Resolved variable collision and repaired the malformed return object.
* **`backend/main.py`**:
  * Fixed syntax errors (e.g. logic that previously lived outside `try/except` blocks).
  * Removed dead `transcribe_chunk` duplicate WebSocket functions and finalized a single, operational `/api/transcribe/chunk` WebSocket endpoint.
* **`Dashboard.jsx`**:
  * Resolved the `useRecorder` variable collisions.
  * Standardized all API REST requests to rely on relative paths (e.g., `/api/analyze`) rather than hardcoded `localhost:8000`.

## Task 2: Performance & Logic Optimization
* **STT In-Memory Buffering**:
  * Modified `backend/stt_service.py` to stop writing audio chunks continuously to disk.
  * Implemented an in-memory `io.BytesIO` buffer natively wrapped with the `wave` library to ensure audio fidelity before feeding directly to `faster-whisper`.
  * Offloaded real-time STT processes to a thread executor via `loop.run_in_executor` to drastically lower the STT stream latency under the `<2s` goal and eliminate disk thrashing.
* **Semantic Verification via Embeddings**:
  * Replaced the rudimentary substring-matching logic inside `calculate_trust_score` (`backend/main.py`).
  * Claims are now cross-referenced against verified sources utilizing `BAAI/bge-m3` semantic embeddings, resolving cosine similarity.
  * Established the threshold to `0.82` cosine similarity matching the "Likely Real" criteria.
  * Added caching/pre-computation on application startup for the `verified_sources` embeddings, massively boosting endpoint performance.

## Task 3: Reliability & UX
* **Proxy Standardization**:
  * Validated Vite proxy handling. The React frontend now targets `/api/*` endpoints which proxy directly to `http://localhost:8000` under development, or operate cleanly in deployed environments leveraging `window.location.host` for WebSockets (`wsUrl = ${protocol}//${window.location.host}/api/transcribe/chunk`).
* **Setup Script**:
  * Deployed `init_project.py` in the root directory. This bootstraps and prepares the NLP layer by successfully downloading `en_core_web_md` for SpaCy and `punkt_tab`, `averaged_perceptron_tagger_eng`, and `wordnet` for NLTK, allowing tests and server deployments to proceed reliably.

## Constraints Respected
* Retained structural Tailwind implementations and glassmorphic designs defined in the existing component structures.
* Maintained hard restraints targeting Ryzen 5 (CPU) compute limitations; ML models explicitly enforce `device='cpu'` usage and utilize `compute_type='int8'` optimization in STT transcription pipelines.
