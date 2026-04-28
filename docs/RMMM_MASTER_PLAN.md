# FactGuard-AI: Master RMMM and Maintenance Plan

## 1. Introduction
This Master Plan synthesises the Risk Mitigation, Monitoring, and Management (RMMM) strategy and the Maintenance Process Model for **FactGuard-AI**, a real-time hybrid AI fact-checking and semantic verification system. The plan identifies potential risks related to performance, external API dependencies, AI model accuracy, and system architecture, and sets a clear model for ongoing maintenance and enhancement.

---

## 2. Risk Table

| Risk ID | Risk Description | Risk Category | Probability (%) | Impact (1-4) | RMMM (Summary) |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **R1** | External API Rate Limiting / Endpoint Failure (Groq, Gemini, Serper) | TE | 75% | 2 | Graceful fallback to `OFFLINE` mode using local Faster-Whisper (`backend/stt_service.py`) and local `knowledge_base.json`. |
| **R2** | Semantic Hallucinations & Subject-Object (SVO) Reversal False Positives | BU | 60% | 1 | Enforce Stage 1 Mirror-Image Gate and NLI cross-encoder in `backend/verify_engine.py` with a strict hard-veto threshold of 0.70. |
| **R3** | Asynchronous Event Loop Blocking & Pipeline Latency | TE | 55% | 3 | Offload CPU-bound ML computations in `backend/nlp_service.py` using `asyncio.to_thread` and `asyncio.gather`. |
| **R4** | WebSocket Buffer Overflow / Memory Leaks during long audio sessions | PS | 40% | 2 | Enforce a strict 50 MB `MAX_BUFFER_SIZE` inside `SlidingWindowTranscriber` to purge old Opus/WebM chunks. |
| **R5** | Dev Environment Misconfigurations & Missing Dependencies | DE | 30% | 3 | Mandate execution of `preflight_check.py` to validate `requirements.txt` and `.env` presence before Uvicorn startup. |

*(Note: Impact Scale: 1 = Catastrophic, 2 = Critical, 3 = Marginal, 4 = Negligible)*

---

## 3. Risk Information Sheets (RIS)

### RIS: R1 - External API Rate Limiting / Endpoint Failure
* **Risk ID:** R1
* **Probability:** 75% | **Impact Level:** 2 (Critical)
* **Description:** The system relies on Groq (Whisper STT), Gemini 1.5 Flash (Reasoning), and Serper (Web Search) for its ONLINE mode. Free-tier limits or network instability can stall the pipeline.
* **Mitigation & Monitoring:**
  * Implement "Dual-Mode" logic: Default to `OFFLINE` mode utilizing local CPU `faster-whisper` and local `knowledge_base.json` when APIs fail.
  * Wrap all external calls in robust `try/except` blocks with automatic local failover.
  * Monitor external latency metrics; if latency exceeds **3 seconds** consistently, flag the API as unstable.
> **TRIGGER:** API response time > 3s or HTTP 429/5xx status codes received.

### RIS: R2 - Semantic Hallucinations & Subject-Object (SVO) Reversal False Positives
* **Risk ID:** R2
* **Probability:** 60% | **Impact Level:** 1 (Catastrophic)
* **Description:** AI reasoning (NLI or Gemini) fails to differentiate semantically similar but directionally opposite claims (e.g., "Sun revolves around Earth").
* **Mitigation & Monitoring:**
  * Implement the Stage 1 **"Mirror-Image Gate"** specifically for SVO checks.
  * Use the **NLI cross-encoder** to identify structural contradictions with a strict **hard-veto threshold of 0.70**.
> **TRIGGER:** Routine unit test failures on adversarial dataset claims, or user-reported false positives.

### RIS: R3 - Asynchronous Event Loop Blocking & Pipeline Latency
* **Risk ID:** R3
* **Probability:** 55% | **Impact Level:** 3 (Marginal)
* **Description:** Heavy synchronous NLP tasks (like computing embeddings) block the FastAPI event loop, causing WebSocket to drop packets and delaying UI updates.
* **Mitigation & Monitoring:**
  * Ensure all heavy CPU-bound tasks are wrapped in `asyncio.to_thread`.
  * Use `asyncio.gather()` to process the WebSocket receiver, STT loop, and Fact-Check worker concurrently.
> **TRIGGER:** UI Live Transcript delays exceed 1000ms.

### RIS: R4 - WebSocket Buffer Overflow / Memory Leaks
* **Risk ID:** R4
* **Probability:** 40% | **Impact Level:** 2 (Critical)
* **Description:** The internal audio byte buffer grows unbounded during long open microphone sessions.
* **Mitigation & Monitoring:**
  * Process audio in small (250ms) sliding windows using `SlidingWindowTranscriber`.
  * Enforce a strict **50 MB `MAX_BUFFER_SIZE`**.
> **TRIGGER:** The internal `_raw_webm` byte array approaches or exceeds the 50 MB threshold.

### RIS: R5 - Dev Environment Misconfigurations & Missing Dependencies
* **Risk ID:** R5
* **Probability:** 30% | **Impact Level:** 3 (Marginal)
* **Description:** Missing packages or `.env` configuration files cause immediate crashes on deployment or during onboarding.
* **Mitigation & Monitoring:**
  * Mandate the execution of **`preflight_check.py`** to validate `requirements.txt` and `.env` presence before Uvicorn startup.
> **TRIGGER:** A module `ImportError` or `KeyError` during initial script execution.

---

## 4. Verification Logic

The core of FactGuard-AI's verification relies on computing a Trust Score based on semantic similarity, entailment weighting, and contradiction probability. The formula is:

$$TrustScore = \min(SimilarityScore, EntailmentWeight) \times (1 - ContradictionProbability)$$

---

## 5. Maintenance Process Model: Iterative Enhancement Model

**Recommended Framework: Iterative Enhancement Model**

The **Iterative Enhancement Model** is the most suitable framework for the FactGuard-AI system, due to its complex and rapidly evolving nature (integrating LLMs, STT models, and vector embeddings).

**Justification:**
1. **Continuous Evolution:** AI technologies and external APIs (like Gemini or Groq) update frequently. The system must adapt iteratively to new model versions or endpoints without requiring a complete rewrite.
2. **Modularity:** FactGuard-AI's architecture is highly modular (5-stage verification pipeline, separate STT service, Dual-Mode hybrid). Iterative enhancement allows developers to upgrade a specific stage (e.g., replacing Serper search with a better provider) while keeping the rest of the pipeline stable.
3. **Feedback-Driven:** As a fact-checking tool, accuracy is paramount. Iterative enhancement naturally incorporates user feedback (e.g., failing to catch an SVO reversal) into the next cycle (e.g., refining the threshold to 0.70).

This model ensures the project continuously cycles through analysis, design modification, and implementation based on real-world fact-checking performance and evolving requirements.
