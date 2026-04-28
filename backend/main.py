from fastapi import FastAPI, UploadFile, File, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import os
from dotenv import load_dotenv

# Load environment variables from .env file FIRST
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

from .stt_service import get_transcriber_service
from .nlp_service import get_nlp_service
from .fact_check_api import search_claims
import tempfile
import aiofiles
import asyncio
from pydantic import BaseModel
from typing import Optional, Dict, Any, List

import json

app = FastAPI(title="FactGuard-AI Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For demo purposes, allow all. In production, restrict to http://localhost:5173
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load verified sources
VERIFIED_SOURCES_PATH = os.path.join(os.path.dirname(__file__), "verified_sources.json")
try:
    with open(VERIFIED_SOURCES_PATH, "r") as f:
        verified_sources = json.load(f)
except FileNotFoundError:
    verified_sources = {}

# Pre-compute embeddings for verified sources lazily
_verified_sources_embeddings = None

def get_verified_sources_embeddings():
    global _verified_sources_embeddings
    if _verified_sources_embeddings is None:
        print("Pre-computing embeddings for verified sources...")
        _verified_sources_embeddings = {}
        nlp = get_nlp_service()
        for source_text in verified_sources.keys():
            _verified_sources_embeddings[source_text] = nlp.get_embedding(source_text)
        print("Verified sources embeddings pre-computed.")
    return _verified_sources_embeddings

class TextAnalysisRequest(BaseModel):
    text: str
    source_filter: str = "all"
    system_mode: str = "offline"

class FallbackAnalysisRequest(BaseModel):
    text: str
    source_filter: str = "all"
    best_kb_score: float
    best_kb_match: Optional[Dict[str, Any]] = None
    category: str
    fc_result: Dict[str, Any]
    system_mode: str = "offline"

@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "FactGuard-AI Backend"}

@app.post("/api/transcribe")
async def transcribe(file: UploadFile = File(...)):
    """
    Endpoint to receive an audio file and return its transcription.
    """
    if not file.content_type or not file.content_type.startswith("audio/"):
        raise HTTPException(status_code=400, detail="Invalid file type. Only audio files are supported.")

    tmp_path = ""
    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        tmp_path = tmp.name

    try:
        async with aiofiles.open(tmp_path, 'wb') as out_file:
            while content := await file.read(1024 * 1024):  # async read chunk
                await out_file.write(content)

        loop = asyncio.get_running_loop()
        transcriber = get_transcriber_service()
        text = await loop.run_in_executor(None, transcriber.transcribe_audio_file, tmp_path)
        return {"transcript": text}
    finally:
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, os.unlink, tmp_path)

@app.websocket("/api/transcribe/chunk")
async def transcribe_chunk(websocket: WebSocket, system_mode: str = "offline"):
    """
    Synchronized Real-time Pipeline WebSocket.

    Two concurrent async tasks:
      1. Receiver — reads WebM blobs from the browser, feeds them into
         a 3-second sliding window buffer.
      2. Transcription loop — every 500ms, transcribes the buffer, detects
         sentence endings, runs fact-check on finalized segments, and pushes
         JSON updates to the frontend.
    """
    from .stt_service import SlidingWindowTranscriber
    from .verify_engine import (
        self_check_baseline, veto_check, make_insufficient_data,
    )
    from .fact_check_api import search_claims
    from .nlp_service import get_nlp_service

    await websocket.accept()
    print("[WS-RT] Client connected — real-time pipeline active")

    transcriber = get_transcriber_service()
    slider = SlidingWindowTranscriber(transcriber.model)

    # Shared state between receiver and transcription loop
    stop_event = asyncio.Event()
    finalized_segments: list[dict] = []   # {text, trust_score, status}
    current_partial = ""
    prev_window_text = ""
    fact_check_queue = asyncio.Queue()
    audio_queue = asyncio.Queue()

    async def _receiver():
        """Read incoming WebM chunks and push to audio_queue."""
        nonlocal stop_event, system_mode
        chunk_count = 0
        try:
            while not stop_event.is_set():
                message = await websocket.receive()
                if "text" in message:
                    try:
                        data = json.loads(message["text"])
                        if data.get("type") == "mode_change":
                            system_mode = data.get("mode", system_mode)
                            print(f"[WS-RT] Mode changed to {system_mode}")
                    except Exception:
                        pass
                elif "bytes" in message:
                    chunk_data = message["bytes"]
                    if chunk_data and len(chunk_data) > 50:
                        chunk_count += 1
                        await audio_queue.put(chunk_data)
        except WebSocketDisconnect:
            print(f"[WS-RT] Client disconnected after {chunk_count} chunks")
            stop_event.set()
        except Exception as e:
            print(f"[WS-RT] Receiver error: {e}")
            stop_event.set()

    async def _fact_check_fast(text: str) -> dict:
        """
        Lightweight fact-check for real-time: self-check + veto only.
        Skips the slow web search for <1.5s latency.
        """
        try:
            nlp = get_nlp_service()
            category = nlp.classify_claim(text)
            scored_matches = nlp.calculate_semantic_score(text, top_k=3)
            
            best_score = 0.0
            best_match = None
            
            if system_mode == "offline":
                for s, match in scored_matches:
                    kb_fact = match.get("text", "")
                    
                    # ── MIRROR-IMAGE LOGIC GATE ───────────────────────────────
                    # Run NLI contradiction check on any semantically similar match.
                    # Run SVO reversal check on ANY claim (not just CATEGORY_DATA).
                    # This catches "Sun revolves around Earth" as a HARD VETO.
                    # Threshold lowered to 0.70 so near-misses are also caught.
                    is_contradiction = False
                    is_svo_reversal = False
                    if s > 0.70:
                        is_contradiction = nlp.check_contradiction_nli(text, kb_fact)
                        is_svo_reversal = nlp.check_svo_reversal(text, kb_fact)
                        
                    if s > 0.70 and (is_contradiction or is_svo_reversal):
                        print(f"[WS-RT] HARD VETO: Mirror-Image contradiction detected. s={s:.3f}")
                        return {"trust_score": 0, "status": "CONTRADICTION DETECTED"}
                    
                    if s > best_score:
                        best_score = s
                        best_match = match

                # Local Supremacy shortcut
                if best_score > 0.92:
                    return {"trust_score": 100, "status": "VERIFIED LOCAL"}

            # Fact-check API (fast, cached)
            try:
                fc = await search_claims(text, source_filter="all")
            except Exception:
                fc = {"found": False, "score": 0.0, "claims": []}

            # Veto check
            vetoed, veto_score, _ = veto_check(fc)
            if vetoed and veto_score <= 10.0:
                return {"trust_score": int(veto_score), "status": "LIKELY FAKE"}

            # Self-check baseline
            baseline, is_universal = self_check_baseline(text, best_score)

            # Combine with FC score if available
            if fc.get("found") and fc.get("score", 0) > 0:
                fc_score = fc["score"] * 100
                if best_score > 0.85:
                    trust = (best_score * 0.7 + fc["score"] * 0.3) * 100
                else:
                    trust = fc_score
            else:
                trust = baseline

            trust = max(0, min(100, round(trust)))
            if trust >= 80:
                status = "LIKELY REAL"
            elif trust >= 50:
                status = "UNCERTAIN"
            else:
                status = "LIKELY FAKE"

            return {"trust_score": trust, "status": status}
        except Exception as e:
            print(f"[WS-RT] Fast fact-check error: {e}")
            return {"trust_score": 50, "status": "UNCERTAIN"}

    def _ends_with_sentence(text: str) -> bool:
        """Check if text ends with sentence-ending punctuation."""
        stripped = text.rstrip()
        return stripped and stripped[-1] in '.!?'

    async def _fact_check_worker():
        """Process finalized segments from the queue independently of transcription."""
        while not stop_event.is_set():
            try:
                # Wait for segment with timeout to check stop_event
                segment_text = await asyncio.wait_for(fact_check_queue.get(), timeout=1.0)
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                break
                
            try:
                # Send "checking" state (moved to _transcription_loop for instant UI)
                
                if system_mode == "online":
                    from .verify_engine import verify_online
                    v_res = await verify_online(segment_text)
                    if not v_res:
                        v_res = {
                            "score": 50, 
                            "verdict": "UNCERTAIN", 
                            "explanation": "API Error or No Data", 
                            "source_url": "", 
                            "publisher": "Unknown"
                        }
                    
                    print(f"[WS-RT] ONLINE FINALIZED: '{segment_text[:60]}' → "
                          f"score={v_res.get('score')}, verdict={v_res.get('verdict')}")
                    
                    await websocket.send_json({
                        "transcript": segment_text,
                        "is_final": True,
                        "verification": v_res
                    })
                    
                else:
                    # Run fact-check
                    fc_result = await _fact_check_fast(segment_text)
                    trust_score = fc_result["trust_score"]
                    status = fc_result["status"]
    
                    finalized_segments.append({
                        "text": segment_text,
                        "trust_score": trust_score,
                        "status": status
                    })
    
                    print(f"[WS-RT] OFFLINE FINALIZED: '{segment_text[:60]}' → "
                          f"score={trust_score}, status={status}")
    
                    # Imposed brief delay so human can read "CHECKING" state
                    await asyncio.sleep(1.0)
    
                    # Unified finalized update
                    await websocket.send_json({
                        "transcript": segment_text,
                        "is_final": True,
                        "verification": {
                            "score": trust_score,
                            "verdict": status,
                            "explanation": "Verified via local Knowledge Base heuristics.",
                            "source_url": "",
                            "publisher": "Local System"
                        }
                    })
                
            except Exception as e:
                print(f"[WS-RT] Worker error: {e}")
            finally:
                fact_check_queue.task_done()

    async def _transcription_loop():
        """
        Every 250ms: transcribe the sliding window, detect new text,
        detect sentence finalization, push to fact_check_queue.
        """
        nonlocal current_partial, prev_window_text, finalized_segments

        stable_count = 0  # How many cycles the text hasn't changed
        loop = asyncio.get_running_loop()

        while not stop_event.is_set():
            await asyncio.sleep(0.25)

            # Consume all available chunks from audio_queue
            while not audio_queue.empty():
                try:
                    chunk_data = audio_queue.get_nowait()
                    ok = await loop.run_in_executor(
                        None, slider.append_audio, chunk_data
                    )
                    if not ok:
                        print(f"[WS-RT] Buffer limit exceeded.")
                        stop_event.set()
                        break
                except asyncio.QueueEmpty:
                    break

            if slider.buffer_duration_ms < 100:
                continue

            try:
                window_text = await loop.run_in_executor(
                    None, slider.transcribe_window, system_mode
                )
            except Exception as e:
                print(f"[WS-RT] Transcription error: {e}")
                continue

            if not window_text or not window_text.strip():
                # No speech in window — send keepalive
                try:
                    await websocket.send_json({
                        "partial_text": current_partial or "",
                        "is_final": False,
                        "trust_score": None,
                        "status": "LISTENING"
                    })
                except Exception:
                    break
                continue

            # Check if text is stable (same as last cycle)
            if window_text == prev_window_text:
                stable_count += 1
            else:
                stable_count = 0
            prev_window_text = window_text

            current_partial = window_text

            # Check for sentence finalization:
            # Text ends with punctuation AND has been stable for at least 1 cycle
            if _ends_with_sentence(window_text) and stable_count >= 1:
                # Finalize this segment
                segment_text = current_partial.strip()
                current_partial = ""
                prev_window_text = ""
                stable_count = 0
                slider.clear()  # Reset buffer for next segment

                try:
                    # Dual-Stream WebSocket: Send the transcript instantly but not final
                    await websocket.send_json({
                        "partial_text": "",
                        "is_final": False,
                        "trust_score": None,
                        "status": "CHECKING",
                        "checking_text": segment_text
                    })
                except Exception:
                    pass

                # Push to queue for the fact-check worker to process asynchronously
                await fact_check_queue.put(segment_text)
            else:
                # Send partial update — only the current window text
                try:
                    await websocket.send_json({
                        "partial_text": current_partial,
                        "is_final": False,
                        "trust_score": None,
                        "status": "TRANSCRIBING"
                    })
                except Exception:
                    break

    # Run both tasks concurrently
    try:
        await asyncio.gather(
            _receiver(),
            _transcription_loop(),
            _fact_check_worker(),
            return_exceptions=True,
        )
    except Exception as e:
        print(f"[WS-RT] Pipeline error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print(f"[WS-RT] Pipeline closed — {len(finalized_segments)} segments finalized")
        try:
            await websocket.close()
        except Exception:
            pass


import re

def process_final_score(best_kb_score, best_kb_match, online_result, category, request_text):
    online_score = online_result.get("score", 0.0)
    online_found = online_result.get("found", False)
    online_claims = online_result.get("claims", [])
    
    trust_score = 50.0 # Rule 4: The 50% Baseline
    verdict = "UNCERTAIN - NO DATA"
    matched_sources_list = []
    
    # Rule 2: Numerical Cross-Check
    if category == "CATEGORY_DATA" and online_found:
        # Simple cross-check logic: look for numbers in text, compare with snippets
        nums_in_text = re.findall(r'\d+', request_text)
        contradiction = False
        if "decrease" in request_text.lower():
            for c in online_claims:
                if "increase" in c.get("claim_text", "").lower() or "up" in c.get("claim_text", "").lower():
                    contradiction = True
        elif "increase" in request_text.lower():
            for c in online_claims:
                if "decrease" in c.get("claim_text", "").lower() or "down" in c.get("claim_text", "").lower():
                    contradiction = True
                    
        if contradiction:
            trust_score = 0.0 # Forced veto
            verdict = "LIKELY FAKE"
        else:
            trust_score = round(online_score * 100.0, 2)
            if trust_score == 0:
                trust_score = 50.0 # NO DATA baseline
            verdict = "UNCERTAIN" if trust_score == 50.0 else ("LIKELY REAL" if trust_score > 75 else "LIKELY FAKE")
    else:
        if best_kb_score > 0.85:
            # Case A: Information in Local KB but not Supremacy
            trust_score_raw = (best_kb_score * 0.7) + (online_score * 0.3)
            trust_score = round(trust_score_raw * 100.0, 2)
        elif online_found:
            trust_score = round(online_score * 100.0, 2)
            
        if trust_score >= 80.0:
            verdict = "LIKELY REAL"
        elif trust_score > 40.0:
            verdict = "UNCERTAIN"
        else:
            verdict = "LIKELY FAKE"
            
    # Rule 4: 50% Baseline (never 0%)
    if not online_found and best_kb_score <= 0.85:
        trust_score = 50.0
        verdict = "UNCERTAIN - NO DATA"

    # Formatting Sources
    if best_kb_score > 0.85 and best_kb_match:
        source_name = best_kb_match.get("category", "Knowledge Base")
        matched_sources_list.append({
            "id": 1,
            "agency": source_name,
            "title": best_kb_match.get("text", "Matched Statement"),
            "matchScore": round(best_kb_score * 10.0, 1),
            "logo": source_name[0].upper() if source_name else "K",
            "color": "bg-blue-500/20 text-blue-500 border-blue-500/30",
            "url": ""
        })

    TRUSTED_PUBLISHERS = ['reuters', 'ap', 'associated press', 'pib', 'the lancet', 'snopes', 'politifact', 'the hindu']
    if online_found and online_claims:
        for i, oc in enumerate(online_claims[:3]):
            publisher = oc.get("publisher", "Fact Checker")
            
            # Rule 3: Source Filtering boosts score
            is_trusted = any(tp in publisher.lower() for tp in TRUSTED_PUBLISHERS)
            
            # Additional visual boost for trusted
            color = "bg-emerald-500/20 text-emerald-400 border-emerald-500/30" if oc.get("score", 0) > 0.6 else "bg-red-500/20 text-red-400 border-red-500/30"
            if is_trusted and oc.get("score", 0) > 0.6:
                trust_score = min(100.0, trust_score + 10.0)
                color = "bg-green-500/30 text-green-400 border-green-500/50"

            matched_sources_list.append({
                "id": len(matched_sources_list) + 1,
                "agency": publisher,
                "title": f"{oc.get('rating', 'Reviewed')} — {oc.get('claim_text', '')[:80]}",
                "matchScore": round(oc.get("score", 0.5) * 10.0, 1),
                "logo": publisher[0].upper() if publisher else "F",
                "color": color,
                "url": oc.get("url", ""),
            })

    return float(trust_score), matched_sources_list, verdict
@app.post("/api/analyze")
async def analyze_text(request: TextAnalysisRequest):
    try:
        from .verify_engine import (
            calculate_trust_score, web_search_sync, veto_check,
            make_insufficient_data, _DDGS_AVAILABLE
        )
        from .fact_check_api import search_claims

        nlp = get_nlp_service()
        result = nlp.analyze_text(request.text)
        claims = result.get("claims", []) or [{"raw_text": request.text}]

        # [STAGE 1] Classify + Local KB
        category = nlp.classify_claim(request.text)
        print(f"[STAGE 1] Claim Classified as: {category} | System Mode: {request.system_mode}")

        best_kb_score = 0.0
        best_kb_match = None
        
        if request.system_mode == "offline":
            for claim in claims:
                claim_text = claim.get("raw_text", "")
                if not claim_text:
                    continue
                scored_matches = nlp.calculate_semantic_score(claim_text, top_k=3)
                
                for s, match in scored_matches:
                    kb_fact = match.get("text", "")
                    
                    # ── MIRROR-IMAGE LOGIC GATE ───────────────────────────────
                    # Run SVO reversal on ANY claim type, not just CATEGORY_DATA.
                    # This is the fix for "Sun revolves around Earth" → HARD VETO.
                    # Threshold lowered to 0.70 to catch near-miss reversals.
                    is_contradiction = False
                    is_svo_reversal = False
                    if s > 0.70:
                        is_contradiction = nlp.check_contradiction_nli(claim_text, kb_fact)
                        is_svo_reversal = nlp.check_svo_reversal(claim_text, kb_fact)
                    
                    if s > 0.70 and (is_contradiction or is_svo_reversal):
                        print(f"[STAGE 1] HARD VETO: Mirror-Image contradiction. Claim: '{claim_text[:60]}' | KB: '{kb_fact[:60]}'")
                        return {
                            "status": "success",
                            "trust_score": 5.0,
                            "verdict": "LIKELY FAKE",
                            "reasoning": "mirror_image_contradiction",
                            "sources": [{
                                "id": 1, 
                                "agency": "Knowledge Base (Contradicted)",
                                "title": f"⚠ Mirror-Image Reversal Detected — KB says: '{kb_fact[:80]}'",
                                "matchScore": round(s * 10, 1),
                                "logo": "K",
                                "color": "bg-red-500/30 text-red-500 border-red-500/50", 
                                "url": ""
                            }]
                        }
                    
                    if s > best_kb_score:
                        best_kb_score = s
                        best_kb_match = match
            print(f"[STAGE 1] Local KB best similarity (valid): {best_kb_score:.4f}")

            # Rule 1: Local Supremacy (>=0.92 cosine sim -> instant 100%)
            if best_kb_score > 0.92 and best_kb_match:
                source_name = best_kb_match.get("category", "Knowledge Base")
                print(f"[STAGE 1] LOCAL SUPREMACY triggered -- returning 100%")
                return {
                    "status": "success",
                    "trust_score": 100.0,
                    "verdict": "VERIFIED LOCAL",
                    "sources": [{
                        "id": 1, "agency": source_name,
                        "title": best_kb_match.get("text", "Matched Statement"),
                        "matchScore": round(best_kb_score * 10.0, 1),
                        "logo": source_name[0].upper() if source_name else "K",
                        "color": "bg-blue-500/20 text-blue-500 border-blue-500/30", "url": ""
                    }]
                }

        # [STAGE 2] Fact Check API (Veto role only)
        try:
            fc_result = await search_claims(request.text, source_filter=request.source_filter)
        except Exception as fc_err:
            print(f"[STAGE 2] Fact Check API ERROR: {fc_err}")
            fc_result = {"found": False, "score": 0.0, "claims": []}
        fc_count = len(fc_result.get("claims", []))
        print(f"[STAGE 2] Fact Check API Results: {fc_count} claim(s) found")

        # Check for immediate hard veto (explicit FALSE from trusted source)
        vetoed, veto_score, _ = veto_check(fc_result)
        if vetoed and veto_score <= 10.0:
            final = await calculate_trust_score(
                request.text, category, best_kb_score, best_kb_match,
                fc_result, []
            )
            return final

        # Signal frontend to show "Verifying via General Search..."
        if not fc_result.get("found", False) or category == "CATEGORY_DATA" or request.system_mode == "online":
            print(f"[STAGE 2] Triggering Fallback -- fc_found={fc_result.get('found')}, category={category}, mode={request.system_mode}")
            return {
                "status": "FALLBACK_REQUIRED",
                "category": category,
                "best_kb_score": best_kb_score,
                "best_kb_match": best_kb_match,
                "fc_result": fc_result,
            }

        # FC found results and no hard veto -- run consensus engine (no DDG needed)
        final = await calculate_trust_score(
            request.text, category, best_kb_score, best_kb_match,
            fc_result, [], request.system_mode
        )
        return final

    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[ANALYZE] Unhandled error: {e} -- returning INSUFFICIENT DATA")
        return {"status": "success", "trust_score": 50.0,
                "verdict": "INSUFFICIENT DATA", "sources": []}


@app.post("/api/analyze_fallback")
async def analyze_fallback(req: FallbackAnalysisRequest):
    """
    Consensus Reasoning Engine -- full pipeline with General Web Search.
    Fail-safe: NEVER raises an exception.
    """
    from .verify_engine import (
        calculate_trust_score, web_search_sync, make_insufficient_data, _DDGS_AVAILABLE
    )

    print(f"[STAGE 3] Consensus Engine starting -- Category={req.category}, "
          f"KB Score={req.best_kb_score:.4f}")

    if not _DDGS_AVAILABLE:
        print("[STAGE 3] WARNING: duckduckgo_search not installed -- "
              "Search API Key Missing: Defaulting to 50% score")

    try:
        # [STAGE 3] Timeout-shielded DDG search (top 5 snippets)
        loop = asyncio.get_running_loop()
        try:
            raw_snippets = await asyncio.wait_for(
                loop.run_in_executor(None, web_search_sync, req.text, 5),
                timeout=5.0,
            )
            print(f"[STAGE 3] DDG returned {len(raw_snippets)} raw snippet(s)")
        except asyncio.TimeoutError:
            print("[STAGE 3] General Search TIMEOUT (>5 s) -- continuing without snippets")
            raw_snippets = []
        except Exception as exc:
            print(f"[STAGE 3] General Search ERROR: {exc} -- continuing without snippets")
            raw_snippets = []

        fc_result = req.fc_result if req.fc_result else {"found": False, "score": 0.0, "claims": []}

        # [STAGE 4 + 5] Run full Consensus Reasoning Engine
        final = await calculate_trust_score(
            req.text, req.category,
            req.best_kb_score, req.best_kb_match,
            fc_result, raw_snippets, req.system_mode
        )
        return final

    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[FALLBACK] Unhandled error: {e} -- returning INSUFFICIENT DATA")
        return {"status": "success", "trust_score": 50.0,
                "verdict": "INSUFFICIENT DATA", "sources": []}
