import asyncio
import websockets
import sys

async def test_ws():
    uri = "ws://localhost:8000/api/transcribe/chunk"
    try:
        async with websockets.connect(uri) as websocket:
            print("Connected to STT websocket.")
            # Send an empty or small buffer mimicking an audio chunk
            # The backend needs at least 100 bytes according to stt_service.py
            dummy_data = b'\x00' * 200
            await websocket.send(dummy_data)
            print("Sent dummy audio data.")
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                print(f"Received: {response}")
            except asyncio.TimeoutError:
                print("No response from STT websocket (expected if data is just zeroes).")
    except Exception as e:
        print(f"WS error: {e}")

if __name__ == "__main__":
    asyncio.run(test_ws())
