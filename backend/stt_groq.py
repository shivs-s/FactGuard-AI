import os
import io
import asyncio
from groq import AsyncGroq

async def transcribe_audio_groq(audio_bytes: bytes) -> str:
    """Asynchronous transcription using Groq API for zero-latency STT."""
    key = os.environ.get("GROQ_API_KEY", "")
    if not key or key == "your-groq-key-here":
        print("[Groq STT] Missing GROQ_API_KEY")
        return ""
        
    try:
        client = AsyncGroq(api_key=key)
        
        # We wrap the bytes in a tuple required by the Groq client: (filename, bytes)
        file_tuple = ("audio.webm", audio_bytes)
        
        # Using whisper-large-v3-turbo for max speed as requested
        transcription = await client.audio.transcriptions.create(
            file=file_tuple,
            model="whisper-large-v3-turbo",
            response_format="json",
            language="en"
        )
        print("[Groq STT] ⚡ Transcribed via Groq")
        return transcription.text.strip()
            
    except Exception as e:
        print(f"[Groq STT] Error: {e}")
        return ""
