import asyncio
import httpx
import time
import os
import sys
from unittest.mock import patch, MagicMock
from httpx import ASGITransport

sys.modules['faster_whisper'] = MagicMock()
sys.modules['spacy'] = MagicMock()
sys.modules['fastcoref'] = MagicMock()
sys.modules['sentence_transformers'] = MagicMock()

with patch("faster_whisper.WhisperModel", return_value=MagicMock()):
    from backend.main import app
    from backend.stt_service import transcriber_service
    transcriber_service.transcribe_audio_file = MagicMock(return_value="Mocked transcript")

TEST_AUDIO_FILE = "test_audio.wav"

async def make_request(client, file_path):
    start_time = time.time()
    try:
        with open(file_path, "rb") as f:
            files = {"file": ("test_audio.wav", f, "audio/wav")}
            response = await client.post("http://test/api/transcribe", files=files)
            response.raise_for_status()
        end_time = time.time()
        return end_time - start_time, True
    except Exception as e:
        print(f"Request failed: {e}")
        import traceback
        traceback.print_exc()
        end_time = time.time()
        return end_time - start_time, False

async def run_benchmark(concurrency, total_requests):
    if not os.path.exists(TEST_AUDIO_FILE):
        with open(TEST_AUDIO_FILE, "wb") as f:
            f.write(b"dummy audio content" * 1024)

    print(f"Starting benchmark: {concurrency} concurrent requests, {total_requests} total requests")

    # We use ASGITransport to bypass actual network I/O and just test the async processing queue
    transport = ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        start_time = time.time()
        tasks = []

        sem = asyncio.Semaphore(concurrency)

        async def sem_request():
            async with sem:
                return await make_request(client, TEST_AUDIO_FILE)

        tasks = [sem_request() for _ in range(total_requests)]
        results = await asyncio.gather(*tasks)

        total_time = time.time() - start_time

    success_count = sum(1 for _, success in results if success)
    fail_count = total_requests - success_count
    latencies = [latency for latency, success in results if success]

    if latencies:
        avg_latency = sum(latencies) / len(latencies)
        max_latency = max(latencies)
        min_latency = min(latencies)
    else:
        avg_latency = max_latency = min_latency = 0

    throughput = total_requests / total_time

    print("\n--- Benchmark Results ---")
    print(f"Total Time: {total_time:.2f} seconds")
    print(f"Total Requests: {total_requests}")
    print(f"Successful Requests: {success_count}")
    print(f"Failed Requests: {fail_count}")
    print(f"Throughput: {throughput:.2f} requests/second")
    print(f"Average Latency: {avg_latency:.2f} seconds")
    print(f"Max Latency: {max_latency:.2f} seconds")
    print(f"Min Latency: {min_latency:.2f} seconds")

    if os.path.exists(TEST_AUDIO_FILE):
        os.remove(TEST_AUDIO_FILE)

if __name__ == "__main__":
    asyncio.run(run_benchmark(concurrency=5, total_requests=20))
