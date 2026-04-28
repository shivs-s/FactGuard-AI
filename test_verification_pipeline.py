import asyncio
import sys

# Ensure backend module can be imported
sys.path.append('.')

from backend.main import TextAnalysisRequest, analyze_text
from backend.nlp_service import get_nlp_service

async def run_test():
    # Warm up NLP service to download any models (e.g. deberta v3)
    print("Warming up NLP service...")
    nlp = get_nlp_service()
    print("Models loaded successfully.")
    
    print("\n--- Running Test ---")
    query = "The Sun revolves around the Earth."
    req = TextAnalysisRequest(text=query, source_filter="all")
    print(f"Query: {query}")
    print("Sending to analyze_text...")
    
    res = await analyze_text(req)
    print("\n--- Result ---")
    print(f"Status: {res.get('status')}")
    print(f"Trust Score: {res.get('trust_score')}%")
    print(f"Verdict: {res.get('verdict')}")
    print(f"Reasoning: {res.get('reasoning')}")
    if res.get('sources'):
         print(f"Source 1: {res['sources'][0].get('agency')} - {res['sources'][0].get('title')}")
    
if __name__ == "__main__":
    asyncio.run(run_test())
