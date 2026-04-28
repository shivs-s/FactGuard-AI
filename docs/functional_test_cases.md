# FactGuard-AI Functional Test Cases

## 1. Introduction
This document outlines the functional test cases for the FactGuard-AI system, covering both the ONLINE and OFFLINE modes, STT pipeline, scoring logic, and UI interactions.

## 2. Test Cases

| Test Case ID | Version | Feature | Test Case | Preconditions | Steps to Execute | Test Data | Expected Output | Actual Output | Status | Bug ID / Bug Title | Root Cause & Resolution | Execution Date & Remarks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TC_001 | v2.0 | STT Pipeline | Verify Offline STT | System mode is set to OFFLINE. | 1. Open the application. 2. Enable STT and speak a sentence. 3. Observe the output. | "This is a test sentence." | Transcript appears in <300ms using local Whisper. | Pending | Pending | N/A | N/A | [Current Date] |
| TC_002 | v2.0 | STT Pipeline | Verify Online STT | System mode is set to ONLINE. | 1. Open the application. 2. Enable STT and speak a sentence. 3. Observe the output. | "This is a test sentence." | Transcript appears using Groq API. | Pending | Pending | N/A | N/A | [Current Date] |
| TC_003 | v2.0 | Fact Check API | Verify Fact Check Veto | System mode is ONLINE. | 1. Speak a known falsehood. 2. Observe the trust score and status. | "Earth is flat." | Score drops <10%, marked as LIKELY FAKE (Red) with source. | Pending | Pending | N/A | N/A | [Current Date] |
| TC_004 | v2.0 | Logic Gate | Verify Mirror-Image Reversal | System mode is OFFLINE or ONLINE. | 1. Speak a sentence with SVO reversal. 2. Observe the trust score. | "The Sun revolves around the Earth." | Score forced to 5%, Gauge goes Bright Red (Contradiction). | Pending | Pending | N/A | N/A | [Current Date] |
| TC_005 | v2.0 | Knowledge Base | Verify Universal Truth | System mode is OFFLINE or ONLINE. | 1. Speak a universally known fact. 2. Observe the trust score. | "The Earth revolves around the Sun." | System scores it 90% (LIKELY REAL) via KB match. | Pending | Pending | N/A | N/A | [Current Date] |
| TC_006 | v2.0 | STT Pipeline | Verify Empty Audio | System mode is OFFLINE. | 1. Start recording. 2. Do not speak. 3. Stop recording. | [Silence] | System stays in LISTENING state, no transcript emitted. | Pending | Pending | N/A | N/A | [Current Date] |
| TC_007 | v2.0 | API Verification | Verify Groq API Failure | System mode is ONLINE. Disconnect network or invalidate Groq key. | 1. Start speaking. 2. Observe STT source. | "Test sentence." | System falls back to local Whisper automatically. | Pending | Pending | N/A | N/A | [Current Date] |
| TC_008 | v2.0 | Dashboard | Verify Mode Toggle Sync | Application is open. | 1. Toggle mode to ONLINE on Dashboard. 2. Navigate to Settings. | N/A | Settings toggle strictly matches Dashboard state (ONLINE). | Pending | Pending | N/A | N/A | [Current Date] |
| TC_009 | v2.0 | Fact Check API | Verify Fact Check with No Data | System mode is ONLINE. | 1. Speak a highly obscure or nonsensical sentence. 2. Observe score. | "A fzxqk walks into a bar." | Score returns to 50% Baseline (UNCERTAIN - NO DATA). | Pending | Pending | N/A | N/A | [Current Date] |
| TC_010 | v2.0 | Consensus Web Search | Verify Search Consensus | System mode is ONLINE. | 1. Speak a current event claim. 2. Observe the results. | "The current year is 2026." (Example) | System runs Serper web search, weighs snippets appropriately. | Pending | Pending | N/A | N/A | [Current Date] |
