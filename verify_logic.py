from fastapi.testclient import TestClient
import sys
import os

# Add current directory to path for imports
sys.path.append(os.getcwd())

from backend.main import app

client = TestClient(app)

def run_test(text, expected_label):
    print(f"\n[TEST] Claim: '{text}'")
    response = client.post("/api/analyze", json={"text": text})
    if response.status_code != 200:
        print(f"FAILED: Status {response.status_code}")
        return
    
    data = response.json()
    score = data.get("trust_score")
    verdict = data.get("verdict")
    status = data.get("status")
    
    # If status is FALLBACK_REQUIRED, we need to call the fallback endpoint
    if status == "FALLBACK_REQUIRED":
        print("  -> Triggering Fallback...")
        fallback_data = {
            "text": text,
            "category": data["category"],
            "best_kb_score": data["best_kb_score"],
            "best_kb_match": data["best_kb_match"],
            "fc_result": data["fc_result"]
        }
        response = client.post("/api/analyze_fallback", json=fallback_data)
        data = response.json()
        score = data.get("trust_score")
        verdict = data.get("verdict")

    print(f"  -> Score: {score}%")
    print(f"  -> Verdict: {verdict}")
    print(f"  -> Reasoning: {data.get('reasoning')}")

if __name__ == "__main__":
    print("Starting Logic Verification Test...")
    
    # 1. Fact (Matches KB)
    run_test("Earth revolves around the Sun", "100%")
    
    # 2. Contradiction (SVO Flip of KB)
    run_test("The Sun revolves around the Earth", "0%")
    
    # 3. No Data (Nonsense)
    run_test("The glibberish index of Mars is exactly 42 units.", "50%")
