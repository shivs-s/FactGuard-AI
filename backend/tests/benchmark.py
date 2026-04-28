import asyncio
import httpx
import time
import os

API_URL = "http://localhost:8000/api/transcribe"
TEST_AUDIO_FILE = "test_audio.wav"

async def make_request(client, file_path):
    start_time = time.time()
    try:
        with open(file_path, "rb") as f:
            files = {"file": ("test_audio.wav", f, "audio/wav")}
            response = await client.post(API_URL, files=files)
            response.raise_for_status()
        end_time = time.time()
        return end_time - start_time, True
    except Exception as e:
        end_time = time.time()
        return end_time - start_time, False

async def run_benchmark(concurrency, total_requests):
    # Create a dummy audio file for testing
    if not os.path.exists(TEST_AUDIO_FILE):
        with open(TEST_AUDIO_FILE, "wb") as f:
            f.write(b"dummy audio content" * 1024)

    print(f"Starting benchmark: {concurrency} concurrent requests, {total_requests} total requests")

    async with httpx.AsyncClient(timeout=30.0) as client:
        start_time = time.time()
        tasks = []

        # We will use a semaphore to limit concurrency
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

    # Cleanup
    if os.path.exists(TEST_AUDIO_FILE):
        os.remove(TEST_AUDIO_FILE)

    return avg_latency

if __name__ == "__main__":
    asyncio.run(run_benchmark(concurrency=5, total_requests=20))
