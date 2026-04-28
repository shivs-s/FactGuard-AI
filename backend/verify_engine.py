"""
verify_engine.py — Consensus-Based Reasoning Engine

Hierarchy: Intuition (Self-Check) → Consensus (Web Search) → Veto (Fact-Check API)

Stage layout
------------
STAGE 0  Self-Check Baseline        — KB + keyword zero-shot heuristic
STAGE 1  Claim Classification       — CATEGORY_DATA vs CATEGORY_NEWS
STAGE 2  Fact-Check API (Veto only) — explicit FALSE from trusted source → <10 %
STAGE 3  Consensus Web Search       — top-5 snippets, supportive vs contradictory
STAGE 4  Direction Check            — numeric claim direction vs snippet direction
STAGE 5  Final Score Assembly       — merge layers into single trust_score + verdict
"""

import asyncio
import logging
import os
import re
import time
import requests
import json
import aiohttp
import google.generativeai as genai

log = logging.getLogger(__name__)

# ── API-key validation ────────────────────────────────────────────────────────
_GOOGLE_FC_KEY = os.environ.get("GOOGLE_FACTCHECK_API_KEY", "")
_SERPER_KEY    = os.environ.get("SERPER_API_KEY", "")

if not _GOOGLE_FC_KEY and not _SERPER_KEY:
    log.warning("[SEARCH API] Search API Key Missing: Defaulting to 50% score")
else:
    log.info("[SEARCH API] GOOGLE_FACTCHECK_API_KEY loaded OK.")

# ── DDG availability ──────────────────────────────────────────────────────────
try:
    from duckduckgo_search import DDGS
    _DDGS_AVAILABLE = True
    log.info("[DDG] duckduckgo_search available.")
except ImportError:
    _DDGS_AVAILABLE = False
    log.warning("[DDG] duckduckgo_search not installed — install: pip install duckduckgo-search")

# ── Constants ─────────────────────────────────────────────────────────────────
TRUSTED_PUBLISHERS = [
    'reuters', 'ap', 'associated press', 'pib', 'the lancet',
    'snopes', 'politifact', 'the hindu', 'bbc', 'factcheck.org',
]

# Keywords that mark a snippet as SUPPORTIVE of a claim
_SUPPORT_KEYWORDS = [
    "true", "correct", "confirmed", "proven", "indeed", "yes",
    "right", "accurate", "fact", "established", "verified",
]
# Keywords that mark a snippet as CONTRADICTORY to a claim
_CONTRADICT_KEYWORDS = [
    "false", "incorrect", "debunked", "myth", "wrong", "no ",
    "not true", "inaccurate", "misleading", "hoax", "fabricated",
]
# Directional language (increase / decrease families)
_INCREASE_WORDS = ["increase", "increas", "rose", "risen", "up ", "surged", "higher", "gained", "grow", "grew"]
_DECREASE_WORDS = ["decrease", "decreas", "fell", "fallen", "down ", "dropped", "lower", "lost", "shrink", "shrank"]

# Fact-Check ratings that constitute an explicit VETO (FALSE verdict)
_FALSE_RATINGS = ["false", "mostly false", "pants on fire", "incorrect",
                  "inaccurate", "fabricated", "fake", "wrong"]

# ── Safe defaults ─────────────────────────────────────────────────────────────
def _uncertain(note: str = "No data found — defaulting to 50%") -> dict:
    return {"found": False, "score": 0.5, "snippets": [], "note": note}


# ══════════════════════════════════════════════════════════════════════════════
# STAGE 0 — Self-Check Baseline
# ══════════════════════════════════════════════════════════════════════════════

# Scientific / mathematical / historical universal-truth markers
_UNIVERSAL_TRUTH_PATTERNS = re.compile(
    r'\b('
    r'speed of light|gravitational constant|planck constant|avogadro|'
    r'boiling point|melting point|atomic number|pi is|golden ratio|'
    r'earth revolves|earth orbits|sun is a star|moon orbits|'
    r'water is h2o|dna contains|speed of sound|light year|'
    r'pythagoras|newton\'s law|einstein|e=mc|'
    r'historical fact|world war|independence day|founded in|'
    r'capital of|population of|official language'
    r')\b',
    re.IGNORECASE,
)

def self_check_baseline(claim: str, kb_score: float) -> tuple[float, bool]:
    """
    STAGE 0: Zero-Shot Self-Check Baseline.

    Asks: 'Is this claim a widely accepted scientific constant,
           historical fact, or mathematical truth?'

    Returns (baseline_score, is_universal_truth).
      - is_universal_truth=True  → start at 90 %, skip Consensus penalty
      - is_universal_truth=False → baseline = 50 % (neutral prior)
    """
    # High KB cosine similarity → the fact is encoded in our knowledge base
    if kb_score >= 0.85:
        print(f"[STAGE 0] Self-Check: High KB similarity ({kb_score:.3f}) — universal truth baseline 90%")
        return 90.0, True

    # Pattern match for well-known truth domains
    if _UNIVERSAL_TRUTH_PATTERNS.search(claim):
        print("[STAGE 0] Self-Check: Universal truth pattern detected — baseline 90%")
        return 90.0, True

    print(f"[STAGE 0] Self-Check: No universal truth detected — neutral baseline 50%")
    return 50.0, False

# ══════════════════════════════════════════════════════════════════════════════
# STAGE 2.5 — Gemini 1.5 Flash Verification (ONLINE)
# ══════════════════════════════════════════════════════════════════════════════

async def verify_online(claim: str) -> dict:
    """Uses Serper.dev and Gemini 1.5 Flash API to process snippets and return a definitive JSON score."""
    # 1. Fetch from Serper.dev
    serper_key = os.environ.get("SERPER_API_KEY", "")
    snippets = []
    
    if serper_key and serper_key != "your-serper-key-here":
        try:
            async with aiohttp.ClientSession() as session:
                headers = {"X-API-KEY": serper_key, "Content-Type": "application/json"}
                payload = {"q": claim}
                async with session.post("https://google.serper.dev/search", headers=headers, json=payload) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        for org in data.get("organic", [])[:3]:
                            snippets.append({
                                "title": org.get("title", ""),
                                "snippet": org.get("snippet", ""),
                                "link": org.get("link", "")
                            })
        except Exception as e:
            print(f"[Serper API] Error: {e}")
    else:
        print("[Serper API] No SERPER_API_KEY provided.")

    # 2. Verify with Gemini
    gemini_key = os.environ.get("GEMINI_API_KEY", "")
    if not gemini_key or gemini_key == "your-gemini-key-here":
        return None
        
    context_text = "\\n".join([f"- {s.get('title', '')}: {s.get('snippet', '')} (URL: {s.get('link', 'N/A')})" for s in snippets])
    
    prompt = f"""
Claim: "{claim}".
Search Evidence:
{context_text}

Task: Check for logical reversals (e.g. A vs B, Subject-Object reversals) and numerical accuracy.
Return ONLY a JSON dictionary exactly matching this schema without markdown:
{{"score": <number 0-100>, "verdict": "<VERIFIED or FAKE or UNCERTAIN>", "explanation": "<Brief reasoning here...>", "source_url": "<best url from snippets or N/A>", "publisher": "<publisher name or N/A>"}}
"""
    
    try:
        genai.configure(api_key=gemini_key)
        # Using GenerativeModel with JSON response config if supported, otherwise standard prompt.
        # Since json schema might require specific SDK versions, we'll use the prompt structure.
        model = genai.GenerativeModel('gemini-1.5-flash', generation_config={"response_mime_type": "application/json"})
        # We need to run it in executor since genai generate_content is synchronous for the standard client unless we use generate_content_async
        response = await model.generate_content_async(prompt)
        text_res = response.text
        data = json.loads(text_res)
        print(f"[Gemini API] Verified: {data}")
        return {
            "score": data.get("score", 50),
            "verdict": data.get("verdict", "UNCERTAIN"),
            "explanation": data.get("explanation", ""),
            "source_url": data.get("source_url", ""),
            "publisher": data.get("publisher", "")
        }
    except Exception as e:
        print(f"[Gemini API] Exception: {e}")
        
    return None




# ══════════════════════════════════════════════════════════════════════════════
# STAGE 2 — Fact-Check API Veto
# ══════════════════════════════════════════════════════════════════════════════

def veto_check(fc_result: dict) -> tuple[bool, float, str]:
    """
    STAGE 2: Fact-Check API — used ONLY for explicit FALSE vetoes.

    Returns (vetoed, veto_score, veto_source).
    CRITICAL: 'No Results' must NOT penalize the score.
    """
    if not fc_result.get("found", False):
        print("[STAGE 2] Fact-Check API: 0 results — NOT penalizing (claim is not a trending rumor)")
        return False, 0.0, ""

    claims = fc_result.get("claims", [])
    for c in claims:
        publisher = c.get("publisher", "").lower()
        rating    = c.get("rating", "").lower()
        is_trusted = any(tp in publisher for tp in TRUSTED_PUBLISHERS)

        for false_kw in _FALSE_RATINGS:
            if false_kw in rating:
                if is_trusted:
                    print(f"[STAGE 2] VETO triggered by trusted source '{publisher}' "
                          f"with rating '{rating}' — score forced to <10%")
                    return True, 4.0, c.get("publisher", "Fact Checker")
                else:
                    print(f"[STAGE 2] Untrusted source '{publisher}' returned '{rating}' "
                          f"— soft penalty applied")
                    return True, 20.0, c.get("publisher", "Unverified Source")

    print(f"[STAGE 2] Fact-Check API: {len(claims)} claim(s) found, none are explicit FALSE vetoes")
    return False, 0.0, ""


# ══════════════════════════════════════════════════════════════════════════════
# STAGE 3 — Consensus Scorer (General Web Search)
# ══════════════════════════════════════════════════════════════════════════════

def _classify_snippet(snippet_text: str) -> str:
    """Return 'support', 'contradict', or 'neutral' for a single snippet."""
    t = snippet_text.lower()
    s_hits = sum(1 for kw in _SUPPORT_KEYWORDS    if kw in t)
    c_hits = sum(1 for kw in _CONTRADICT_KEYWORDS if kw in t)
    if s_hits > c_hits:
        return "support"
    if c_hits > s_hits:
        return "contradict"
    return "neutral"


_SEARCH_CACHE = {}
_CACHE_TTL = 4 * 3600  # 4 hours

def web_search_sync(query: str, max_results: int = 5) -> list[dict]:
    """
    Synchronous DDG search with 4-hour temporal caching. Returns raw result dicts or [].
    Must be called via run_in_executor.
    """
    if query in _SEARCH_CACHE:
        cached_time, cached_results = _SEARCH_CACHE[query]
        if time.time() - cached_time < _CACHE_TTL:
            print(f"[STAGE 3] Search Cache hit for query: '{query}'")
            return cached_results

    if not _DDGS_AVAILABLE:
        print("[STAGE 3] DDG unavailable — returning empty snippet list")
        return []
    try:
        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append(r)
        _SEARCH_CACHE[query] = (time.time(), results)
        return results
    except Exception as exc:
        print(f"[STAGE 3] DDG search error: {exc}")
        return []


def consensus_scorer(claim: str, raw_snippets: list[dict]) -> tuple[float, list[dict], str]:
    """
    STAGE 3: Consensus Scorer.

    Analyse top-5 snippets:
      - Count 'supportive' vs 'contradictory' mentions.
      - If >80 % are supportive → Consensus Score = 100 %
      - If >80 % are contradictory → Consensus Score = 0 %
      - Otherwise → proportional score.

    Returns (consensus_score_0_to_100, structured_claims, reasoning_note).
    """
    if not raw_snippets:
        print("[STAGE 3] Consensus: 0 snippets — cannot form consensus")
        return 50.0, [], "no_snippets"

    votes = {"support": 0, "contradict": 0, "neutral": 0}
    structured = []

    total = 0.0

    for r in raw_snippets:
        body      = r.get("body", r.get("title", ""))[:400]
        verdict   = _classify_snippet(body)
        url       = r.get("href", "").lower()
        title     = r.get("title", "Web Search").lower()
        
        weight = 1.0
        if ".gov" in url or ".edu" in url or any(tp in url or tp in title for tp in ["reuters", "ap", "pib", "the lancet", "snopes"]):
            weight = 1.5
        elif any(bp in url for bp in [".blogspot.", "reddit.com", "twitter.com", "facebook.com", "forum", "blog", "social"]):
            weight = 0.2
            
        # Ensure the score itself is influenced by weight before adding to structured
        snippet_score = 1.0 if verdict == "support" else (0.0 if verdict == "contradict" else 0.5)
        # Apply weight effect dynamically to proportional influence later

        votes[verdict] += weight
        total += weight

        structured.append({
            "claim_text": body,
            "publisher":  r.get("title", "Web Search"),
            "url":        r.get("href", ""),
            "score":      snippet_score,
            "rating":     f"Web Consensus ({verdict}) [wt:{weight}]",
            "_vote":      verdict,
        })
        print(f"  [STAGE 3] Snippet vote: {verdict!r} (wt: {weight}) — {body[:60]}…")

    if total == 0:
        return 50.0, structured, "no_weight"

    support = votes["support"]
    contra  = votes["contradict"]
    neutral = votes["neutral"]

    support_pct  = support  / total
    contra_pct   = contra   / total

    print(f"[STAGE 3] Consensus tally — Support: {support}, Contradict: {contra}, "
          f"Neutral: {neutral} (total {total})")

    if support_pct > 0.80:
        print("[STAGE 3] >80% supportive snippets — Consensus Score: 100%")
        return 100.0, structured, "strong_consensus"
    if contra_pct > 0.80:
        print("[STAGE 3] >80% contradictory snippets — Consensus Score: 0%")
        return 0.0, structured, "strong_contradiction"

    # Proportional blend
    consensus_score = round((support_pct * 100.0) - (contra_pct * 50.0), 2)
    consensus_score = max(5.0, min(95.0, consensus_score))  # clamp
    note = "mixed"
    print(f"[STAGE 3] Mixed consensus — proportional score: {consensus_score}%")
    return consensus_score, structured, note


# ══════════════════════════════════════════════════════════════════════════════
# STAGE 4 — Direction Check (numerical claims)
# ══════════════════════════════════════════════════════════════════════════════

def direction_check(claim: str, raw_snippets: list[dict]) -> tuple[bool, str]:
    """
    STAGE 4: Data Verification — Direction Check for CATEGORY_DATA claims.

    Extracts the directional claim from the user's text, then measures
    the opposing direction expressed in search snippets.

    Returns (is_contradicted, explanation).
    """
    claim_lower = claim.lower()

    claim_says_down = any(w in claim_lower for w in _DECREASE_WORDS)
    claim_says_up   = any(w in claim_lower for w in _INCREASE_WORDS)

    if not (claim_says_down or claim_says_up):
        print("[STAGE 4] Direction Check: no directional language detected — skipping")
        return False, "no_direction_in_claim"

    direction_label = "DECREASED" if claim_says_down else "INCREASED"
    opposite_words  = _INCREASE_WORDS if claim_says_down else _DECREASE_WORDS

    contradiction_votes = 0
    for r in raw_snippets:
        body = (r.get("body", r.get("title", "")) + r.get("title", "")).lower()
        if any(w in body for w in opposite_words):
            contradiction_votes += 1

    print(f"[STAGE 4] Direction Check — claim says {direction_label}, "
          f"{contradiction_votes}/{len(raw_snippets)} snippets show opposite direction")

    # If majority of snippets contradict the direction, it's a contradiction
    if raw_snippets and contradiction_votes / len(raw_snippets) >= 0.5:
        print("[STAGE 4] Direction CONTRADICTION detected — score set to 0%")
        return True, f"Claim says {direction_label} but data shows opposite"

    return False, "direction_consistent"


# ══════════════════════════════════════════════════════════════════════════════
# STAGE 5 — Final Score Assembly  (called from main.py)
# ══════════════════════════════════════════════════════════════════════════════

def build_sources(kb_score: float, kb_match: dict | None,
                  fc_claims: list[dict], snippet_claims: list[dict],
                  veto_source: str) -> list[dict]:
    """Build the sources list for the API response."""
    sources = []

    # KB match source
    if kb_match and kb_score >= 0.85:
        cat = kb_match.get("category", "Knowledge Base")
        sources.append({
            "id": len(sources) + 1,
            "agency": cat,
            "title": kb_match.get("text", "Matched Statement"),
            "matchScore": round(kb_score * 10.0, 1),
            "logo": cat[0].upper() if cat else "K",
            "color": "bg-blue-500/20 text-blue-500 border-blue-500/30",
            "url": "",
        })

    # Fact-check vetoing source (if any)
    if veto_source:
        sources.append({
            "id": len(sources) + 1,
            "agency": veto_source,
            "title": "⚠ Explicit FALSE verdict from fact-checker",
            "matchScore": 0.0,
            "logo": veto_source[0].upper() if veto_source else "F",
            "color": "bg-red-500/30 text-red-400 border-red-500/50",
            "url": "",
        })

    # Fact-check non-veto claims (informational)
    for oc in fc_claims[:2]:
        publisher = oc.get("publisher", "Fact Checker")
        is_trusted = any(tp in publisher.lower() for tp in TRUSTED_PUBLISHERS)
        color = ("bg-emerald-500/20 text-emerald-400 border-emerald-500/30"
                 if oc.get("score", 0) > 0.6 else
                 "bg-red-500/20 text-red-400 border-red-500/30")
        sources.append({
            "id": len(sources) + 1,
            "agency": publisher,
            "title": f"{oc.get('rating', 'Reviewed')} — {oc.get('claim_text', '')[:80]}",
            "matchScore": round(oc.get("score", 0.5) * 10.0, 1),
            "logo": publisher[0].upper() if publisher else "F",
            "color": color,
            "url": oc.get("url", ""),
        })

    # Web consensus snippets
    for sc in snippet_claims[:3]:
        vote  = sc.get("_vote", "neutral")
        color = ("bg-emerald-500/20 text-emerald-400 border-emerald-500/30" if vote == "support" else
                 "bg-red-500/20 text-red-400 border-red-500/30"             if vote == "contradict" else
                 "bg-slate-500/20 text-slate-400 border-slate-500/30")
        pub = sc.get("publisher", "Web Search")
        sources.append({
            "id": len(sources) + 1,
            "agency": "Web: " + pub[:30],
            "title": sc.get("claim_text", "")[:100],
            "matchScore": round(sc.get("score", 0.5) * 10.0, 1),
            "logo": "W",
            "color": color,
            "url": sc.get("url", ""),
        })

    return sources[:6]   # cap at 6 for UI


async def calculate_trust_score(
    claim: str,
    category: str,
    kb_score: float,
    kb_match: dict | None,
    fc_result: dict,
    raw_snippets: list[dict],
    system_mode: str = "offline",
) -> dict:
    """
    STAGE 5 — Final Score Assembly.

    Hierarchy (in precedence order):
      1. Direction contradiction (CATEGORY_DATA) → 0 %
      2. Trusted-source Veto (explicit FALSE)     → <10 %
      3. Universal truth (Self-Check confirmed)   → 90-100 %
      4. Consensus Score (web snippets)           → 0-100 %
      5. 50 % baseline if truly no data
    """
    print(f"\n{'='*60}")
    print(f"[STAGE 5] Final Score Assembly")
    print(f"  claim    : {claim[:80]}")
    print(f"  category : {category}")
    print(f"  kb_score : {kb_score:.4f}")
    print(f"{'='*60}")

    # ── STAGE 0: Self-Check ───────────────────────────────────────────────────
    baseline_score, is_universal_truth = self_check_baseline(claim, kb_score)

    # ── STAGE 2: Veto Check ───────────────────────────────────────────────────
    vetoed, veto_score, veto_source = veto_check(fc_result)

    # ── STAGE 3: Consensus ───────────────────────────────────────────────────
    consensus_score, snippet_claims, consensus_note = consensus_scorer(claim, raw_snippets)

    # ── STAGE 4: Direction Check ──────────────────────────────────────────────
    direction_contradicted = False
    direction_note = ""
    if category == "CATEGORY_DATA":
        direction_contradicted, direction_note = direction_check(claim, raw_snippets)

    # ── STAGE 5 (ONLINE Bypass): Gemini Verification ────────────────────────
    if system_mode == "online":
        print(f"[STAGE 5] Online Mode active — bypassing local logic for Gemini")
        gemini_result = await verify_online(claim)
            
        if gemini_result is not None:
            g_score = gemini_result.get("score", 50)
            g_verdict = gemini_result.get("verdict", "UNCERTAIN")
            g_url = gemini_result.get("source_url", "")
            g_pub = gemini_result.get("publisher", "Web Search")
            g_exp = gemini_result.get("explanation", "Verified via Gemini AI")
            
            # Formulate source
            gemini_source = {
                "id": 1,
                "agency": g_pub,
                "title": f"Verified via Gemini AI — {g_verdict}: {g_exp[:50]}...",
                "matchScore": round(g_score, 1),
                "logo": "G",
                "color": "bg-indigo-500/20 text-indigo-400 border-indigo-500/30",
                "url": g_url,
            }
            
            return {
                "status": "success",
                "trust_score": g_score,
                "verdict": g_verdict,
                "sources": [gemini_source],
                "reasoning": "gemini_online_verification",
                "explanation": g_exp,
                "source_url": g_url,
                "publisher": g_pub
            }
        else:
            print("[STAGE 5] Gemini failed or skipped, falling back to local heuristic.")


    # ── Assemble final score ──────────────────────────────────────────────────
    trust_score  = baseline_score
    verdict_note = ""

    if direction_contradicted:
        # Highest priority for DATA claims: direction contradiction → 0%
        trust_score  = 0.0
        verdict_note = "data_direction_contradiction"
        print(f"[STAGE 5] Rule: Direction Contradiction → 0%")

    elif vetoed:
        # Explicit FALSE from fact-checker overrides everything
        trust_score  = veto_score
        verdict_note = "fact_check_veto"
        print(f"[STAGE 5] Rule: Fact-Check Veto → {veto_score}%")

    elif is_universal_truth and consensus_note == "strong_consensus":
        # Both self-check AND consensus agree → max confidence
        trust_score  = 100.0
        verdict_note = "universal_consensus"
        print(f"[STAGE 5] Rule: Universal Truth + Strong Consensus → 100%")

    elif is_universal_truth:
        # Universal truth with mixed/no consensus: hold at baseline 90 %
        # Blend slightly with consensus so obviously wrong claims still lose points
        trust_score  = max(70.0, (baseline_score * 0.7) + (consensus_score * 0.3))
        trust_score  = round(trust_score, 2)
        verdict_note = "universal_truth_blend"
        print(f"[STAGE 5] Rule: Universal Truth blended → {trust_score}%")

    elif raw_snippets:
        # Standard consensus path
        trust_score  = round(consensus_score, 2)
        verdict_note = f"consensus_{consensus_note}"
        print(f"[STAGE 5] Rule: Consensus Score → {trust_score}%")

    else:
        # Zero data from all sources → 50% baseline
        trust_score  = 50.0
        verdict_note = "no_data"
        print(f"[STAGE 5] Rule: No Data — 50% Uncertain baseline")

    # Clamp to [0, 100]
    trust_score = round(max(0.0, min(100.0, trust_score)), 2)

    # Verdict label
    if trust_score >= 80.0:
        verdict = "LIKELY REAL"
    elif trust_score >= 50.0:
        verdict = "UNCERTAIN"
    elif trust_score > 5.0:
        verdict = "LIKELY FAKE"
    else:
        verdict = "LIKELY FAKE"   # < 5% — strong contradiction

    if verdict_note == "no_data":
        verdict = "INSUFFICIENT DATA"

    fc_claims = fc_result.get("claims", []) if fc_result else []
    sources   = build_sources(kb_score, kb_match, fc_claims, snippet_claims, veto_source)

    print(f"[STAGE 5] → Final Trust Score: {trust_score}% | Verdict: {verdict} | "
          f"Rule: {verdict_note}")

    return {
        "status":      "success",
        "trust_score": trust_score,
        "verdict":     verdict,
        "sources":     sources,
        "reasoning":   verdict_note,
    }


# ══════════════════════════════════════════════════════════════════════════════
# Helpers used by main.py
# ══════════════════════════════════════════════════════════════════════════════

def make_insufficient_data() -> dict:
    """Safe default when everything fails."""
    return {
        "status":      "success",
        "trust_score": 50.0,
        "verdict":     "INSUFFICIENT DATA",
        "sources":     [],
        "reasoning":   "all_search_failed",
    }


