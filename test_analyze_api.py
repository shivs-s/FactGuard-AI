from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_analyze():
    response = client.post("/api/analyze", json={"text": "This is a test claim."})
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")

if __name__ == "__main__":
    import asyncio
    test_analyze()
