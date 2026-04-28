# RMMM and Maintenance Process Model Plan for FactGuard-AI

## Part 1: Risk Mitigation, Monitoring, and Management (RMMM) Plan

### 1. Introduction
This document outlines the Risk Mitigation, Monitoring, and Management (RMMM) strategy for **FactGuard-AI**, a real-time hybrid AI fact-checking and semantic verification system. The plan identifies potential risks related to performance, external API dependencies, AI model accuracy, and system architecture.

### 2. Risk Table

| Risk ID | Risk Description | Category | Probability | Impact (1=High, 5=Low) | Mitigation Strategy |
|:---:|---|:---:|:---:|:---:|---|
| R1 | Third-party API failure or rate limiting (Groq, Gemini, Serper) | Technical (TE) | 60% | 1 | Implement robust offline fallback (local Whisper, local KB) and gracefully degrade features. |
| R2 | AI model hallucination or false positives (NLI, Gemini) | Business (BU) | 50% | 2 | Use 5-stage verification, especially the SVO Mirror-Image Gate, and scale trust scores strictly. |
| R3 | WebSocket audio buffer overflow or memory leaks | Technical (TE) | 30% | 1 | Enforce strict 50 MB `MAX_BUFFER_SIZE` and process audio in small (250ms) sliding windows. |
| R4 | High latency in transcription or fact-checking | Performance (PS) | 40% | 2 | Use async/await (`asyncio.gather`), offload to worker threads, and utilise edge/fast APIs (Groq). |
| R5 | Evolving fact-checking domain (knowledge staleness) | Business (BU) | 70% | 3 | Continually update `knowledge_base.json` and weight live API search results (Serper) correctly. |

---

### 3. Risk Information Sheets (RIS)

#### RIS for Risk ID: R1 (API Failure/Rate Limiting)
* **Risk ID:** R1
* **Date:** 2026-04-22
* **Probability:** 60%
* **Impact:** 1 (Critical)
* **Description:** External AI providers (Groq, Gemini, Google Search) experience downtime, or the project exceeds API rate limits, halting ONLINE operations.
* **Refinement & Context:**
  * **Sub-condition 1:** Free tier API keys exceed quota during a viral demo.
  * **Sub-condition 2:** Network instability drops WebSocket connection to external endpoints.
* **Mitigation & Monitoring Strategies:**
  1. Default to OFFLINE mode utilizing local CPU `faster-whisper` and local KB.
  2. Implement `try/except` blocks around external API calls with automatic local failover.
  3. Monitor HTTP 429 (Too Many Requests) and 5xx (Server Error) responses in backend logs.
* **Contingency Plan:**
  1. Trigger UI notification: "Switching to Offline Mode due to API limits."
  2. Maintain a secondary set of API keys or switch to paid tiers if sustained usage demands it.
* **Trigger:** API response time > 5s or HTTP 429/5xx status codes received.
* **Status:** Mitigated via existing dual-mode architecture.
* **Assigned To:** Backend Engineering Team

#### RIS for Risk ID: R2 (AI Hallucination/False Positives)
* **Risk ID:** R2
* **Date:** 2026-04-22
* **Probability:** 50%
* **Impact:** 2 (High)
* **Description:** The NLI cross-encoder or Gemini reasons incorrectly, falsely labeling a true statement as false (or vice-versa), especially on SVO reversals (e.g., "Sun revolves around Earth").
* **Refinement & Context:**
  * **Sub-condition 1:** The claim uses complex double negatives.
  * **Sub-condition 2:** The knowledge base lacks sufficient context for the specific claim.
* **Mitigation & Monitoring Strategies:**
  1. Implement Stage 1 "Mirror-Image Gate" specifically for SVO checks.
  2. Maintain a "Universal Truths" whitelist for known edge cases.
  3. Monitor user feedback and flagged incorrect scorings during testing.
* **Contingency Plan:**
  1. Re-evaluate and lower the cosine similarity threshold (e.g., to 0.70) to catch looser semantic matches.
  2. Update `knowledge_base.json` with missing facts.
* **Trigger:** User reports or test suite failures indicating incorrect gauge readings.
* **Status:** Active monitoring. SVO check deployed in v2.0.
* **Assigned To:** AI/ML Team

#### RIS for Risk ID: R3 (WebSocket Audio Buffer Overflow)
* **Risk ID:** R3
* **Date:** 2026-04-22
* **Probability:** 30%
* **Impact:** 1 (Critical)
* **Description:** WebSocket audio buffer overflow or memory leaks due to accumulation of large raw audio streams.
* **Refinement & Context:**
  * **Sub-condition 1:** User keeps a live microphone session open for hours.
  * **Sub-condition 2:** Unprocessed audio frames build up if downstream models (STT/NLP) are bottlenecked.
* **Mitigation & Monitoring Strategies:**
  1. Enforce strict 50 MB `MAX_BUFFER_SIZE`.
  2. Process audio in small (250ms) sliding windows.
  3. Monitor memory usage and WebSocket buffer accumulation.
* **Contingency Plan:**
  1. If `MAX_BUFFER_SIZE` is exceeded, drop oldest audio frames or automatically disconnect and restart the WebSocket session.
  2. Inform the user via UI that the session has been restarted due to memory limits.
* **Trigger:** Buffer size approaches 50 MB or system RAM usage spikes.
* **Status:** Mitigated in `SlidingWindowTranscriber`.
* **Assigned To:** Backend Engineering Team

#### RIS for Risk ID: R4 (High Latency)
* **Risk ID:** R4
* **Date:** 2026-04-22
* **Probability:** 40%
* **Impact:** 2 (High)
* **Description:** High latency in transcription or fact-checking degrades the real-time user experience.
* **Refinement & Context:**
  * **Sub-condition 1:** Concurrent user sessions overload the local or remote fact-checking queue.
  * **Sub-condition 2:** Complex queries require full 5-stage verification, including slow Gemini calls.
* **Mitigation & Monitoring Strategies:**
  1. Use async/await (`asyncio.gather`) and offload to worker threads (`asyncio.to_thread`).
  2. Utilise edge/fast APIs (Groq) for initial processing.
  3. Monitor API response times and internal function execution times.
* **Contingency Plan:**
  1. Bypass deeper verification stages (e.g., skip Gemini API) if queue depth exceeds threshold, relying on faster baseline or cross-encoder stages.
  2. Scale the backend horizontally if running in a cloud environment.
* **Trigger:** End-to-end processing latency exceeds user tolerance (e.g., > 2-3 seconds per claim).
* **Status:** Active monitoring, asynchronous processing implemented.
* **Assigned To:** Backend Engineering Team

#### RIS for Risk ID: R5 (Knowledge Staleness)
* **Risk ID:** R5
* **Date:** 2026-04-22
* **Probability:** 70%
* **Impact:** 3 (Moderate)
* **Description:** Evolving fact-checking domain (knowledge staleness) leading to inaccurate assessments of recent events.
* **Refinement & Context:**
  * **Sub-condition 1:** A new, rapidly developing news event occurs that isn't in the static knowledge base.
  * **Sub-condition 2:** The local KB becomes significantly outdated over time.
* **Mitigation & Monitoring Strategies:**
  1. Continually update `knowledge_base.json` with new, verified facts.
  2. Weight live API search results (Serper) correctly to rely on real-time data when local KB confidence is low.
  3. Monitor user feedback on newly emerging topics.
* **Contingency Plan:**
  1. Trigger an automated daily/weekly routine to pull the latest facts from trusted sources into the KB.
  2. Prompt users when a claim cannot be verified due to lack of recent data, rather than guessing.
* **Trigger:** High volume of unknown or low-confidence assessments for trending topics.
* **Status:** Mitigated by incorporating live Serper search and updatable local KB.
* **Assigned To:** Content & Knowledge Team / ML Team

---

## Part 2: Maintenance Process Model Selection

### Recommended Model: Iterative Enhancement Model

**Justification for FactGuard-AI:**
The **Iterative Enhancement Model** is the most suitable maintenance process model for FactGuard-AI. This system integrates multiple complex, rapidly evolving technologies (LLMs, STT models, vector embeddings).

1. **Continuous Evolution:** AI technologies and external APIs (like Gemini or Groq) update frequently. The system must adapt iteratively to new model versions or endpoints without requiring a complete rewrite.
2. **Modularity:** FactGuard-AI's architecture is highly modular (5-stage verification pipeline, separate STT service, Dual-Mode hybrid). Iterative enhancement allows developers to upgrade a specific stage (e.g., replacing Serper search with a better provider) while keeping the rest of the pipeline stable.
3. **Feedback-Driven:** As a fact-checking tool, accuracy is paramount. Iterative enhancement incorporates user feedback (e.g., failing to catch an SVO reversal) into the next cycle (as seen in the v2.0 update lowering the threshold to 0.70).
4. **Contrast with other models:**
   * *Quick Fix Model:* Too risky for a complex AI pipeline where a quick fix in the logic gate could break the baseline scoring.
   * *Boehm Model:* Focuses heavily on reverse engineering, which isn't necessary for an actively developed, modern AI application.
   * *Osborne Model:* Typically suited for legacy systems requiring environment transitions, whereas FactGuard is already built on modern stacks (React 19, FastAPI).
   * *Reuse-Oriented Model:* While some reuse occurs (libraries like `sentence-transformers`), the core logic (like the Mirror-Image Gate) is highly custom and iterative.

**Conclusion:** FactGuard-AI is a living AI system that benefits most from iterative cycles of analysis, design modification, and implementation based on continuous testing and real-world fact-checking performance.
