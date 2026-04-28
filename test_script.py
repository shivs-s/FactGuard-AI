import asyncio
from backend.main import calculate_trust_score
from backend.fact_check_api import search_claims

async def main():
    print("Testing with 'Media Only' filter...")
    res1 = await search_claims("vaccines cause autism", source_filter="media")
    print("Media Only claims:", len(res1.get("claims", [])))
    
    print("\nTesting full score block (Unverified vs Verified)...")
    claims = [{"raw_text": "The Earth is flat"}]
    # This should be Case B (Not in local KB)
    score, sources, verdict = await calculate_trust_score(claims, "The Earth is flat", source_filter="all")
    print(f"Score: {score}, Verdict: {verdict}")
    for s in sources:
        print(f"Source: {s['agency']} - {s['title']}")

if __name__ == "__main__":
    asyncio.run(main())
