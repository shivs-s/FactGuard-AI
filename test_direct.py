import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from backend.main import analyze_text, TextAnalysisRequest, process_final_score, analyze_fallback, FallbackAnalysisRequest

async def run_test(claim: str):
    print(f"\n--- Testing Claim: '{claim}' ---")
    req = TextAnalysisRequest(text=claim, source_filter="all")
    res1 = await analyze_text(req)
    
    if isinstance(res1, dict) and res1.get("status") == "FALLBACK_REQUIRED":
        print("Status: FALLBACK_REQUIRED -> Triggering General Search...")
        req2 = FallbackAnalysisRequest(
            text=claim,
            source_filter="all",
            best_kb_score=res1["best_kb_score"],
            best_kb_match=res1["best_kb_match"],
            category=res1["category"],
            fc_result=res1["fc_result"]
        )
        res2 = await analyze_fallback(req2)
        final_res = res2
    else:
        final_res = res1
        
    print(f"Final Score: {final_res.get('trust_score')}%")
    print(f"Verdict: {final_res.get('verdict')}")
    if final_res.get("sources"):
        print(f"Sources: {final_res['sources'][0]['agency']}")

async def main():
    await run_test("Earth revolves around the Sun")
    await run_test("Gold price in India decreased 30% in 3 years")

if __name__ == "__main__":
    asyncio.run(main())
