"""
Google Fact Check Claim Search API integration.

Uses the free Google Fact Check Tools API to search for existing
fact-checks on a given claim. No billing required — just an API key.

If no API key is configured, falls back gracefully so the rest of
the scoring pipeline still works.

API docs: https://developers.google.com/fact-check/tools/api/reference/rest
"""

import os
import httpx
import asyncio
from typing import Optional

GOOGLE_FACTCHECK_API_KEY = os.environ.get("GOOGLE_FACTCHECK_API_KEY", "")
FACTCHECK_ENDPOINT = "https://factchecktools.googleapis.com/v1alpha1/claims:search"

# Rating text → normalised confidence score (0-1)
_RATING_MAP = {
    "true": 1.0,
    "mostly true": 0.85,
    "half true": 0.55,
    "mostly false": 0.25,
    "false": 0.0,
    "pants on fire": 0.0,
    "correct": 1.0,
    "incorrect": 0.0,
    "mixture": 0.5,
    "unproven": 0.35,
    "misleading": 0.2,
    "partly false": 0.3,
    "accurate": 1.0,
    "inaccurate": 0.0,
}


def _normalise_rating(rating_text: str) -> float:
    """Convert a human-readable fact-check rating into a 0-1 score."""
    lower = rating_text.strip().lower()
    for key, value in _RATING_MAP.items():
        if key in lower:
            return value
    # If we can't parse the rating, treat as neutral
    return 0.5


TRUSTED_PUBLISHERS = [
    'indian times', 'times of india', 'reuters', 'associated press', 
    'the lancet', 'factcheck.org', 'bbc news', 'the hindu', 'pib fact check'
]

async def search_claims(query: str, language_code: str = "en", source_filter: str = "all") -> dict:
    """
    Query the Google Fact Check Claim Search API.

    Returns a dict with:
        - found (bool): whether any fact-checks were found
        - score (float 0-1): best normalised score from fact-check ratings
        - claims (list[dict]): top matching claims with metadata
    """
    if not GOOGLE_FACTCHECK_API_KEY:
        return {"found": False, "score": 0.0, "claims": [], "error": "No API key configured"}

    params = {
        "query": query,
        "languageCode": language_code,
        "key": GOOGLE_FACTCHECK_API_KEY,
    }

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(FACTCHECK_ENDPOINT, params=params)
            resp.raise_for_status()
            data = resp.json()

        raw_claims = data.get("claims", [])
        if not raw_claims:
            return {"found": False, "score": 0.0, "claims": []}

        parsed = []
        weighted_scores = []
        total_weight = 0.0

        for item in raw_claims[:10]:  # Fetch up to 10 to allow filtering
            text = item.get("text", "")
            claimant = item.get("claimant", "Unknown")

            for review in item.get("claimReview", []):
                publisher_name = review.get("publisher", {}).get("name", "Unknown")
                rating = review.get("textualRating", "")
                url = review.get("url", "")
                
                # Apply Source Filters
                if source_filter == "academic":
                    # Keep only if .edu or journals
                    if ".edu" not in url.lower() and "journal" not in url.lower():
                        continue
                elif source_filter == "media":
                    # Keep only if it's in the allowlist
                    if publisher_name.lower() not in TRUSTED_PUBLISHERS:
                        continue

                # Source Credibility Filter (Anti-Manipulation)
                is_trusted = publisher_name.lower() in TRUSTED_PUBLISHERS
                weight = 1.0 if is_trusted else 0.2
                display_publisher = publisher_name if is_trusted else f"{publisher_name} (Unverified Source)"

                score = _normalise_rating(rating)
                
                weighted_scores.append(score * weight)
                total_weight += weight

                parsed.append({
                    "claim_text": text,
                    "claimant": claimant,
                    "publisher": display_publisher,
                    "rating": rating,
                    "score": score,
                    "url": url,
                })

        if not parsed:
            return {"found": False, "score": 0.0, "claims": []}

        # Calculate average of all confidence scores
        # If a claim has multiple ratings (e.g. False (0.0) and Mostly False (0.25)),
        # we average them based on their credibility weights.
        avg_score = sum(weighted_scores) / total_weight if total_weight > 0 else 0.5

        return {
            "found": True,
            "score": avg_score,
            "claims": parsed,
        }

    except httpx.TimeoutException:
        print("Fact Check API: timeout")
        return {"found": False, "score": 0.0, "claims": [], "error": "timeout"}
    except Exception as e:
        print(f"Fact Check API error: {e}")
        return {"found": False, "score": 0.0, "claims": [], "error": str(e)}
