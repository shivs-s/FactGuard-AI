import os
import io
import asyncio
import tempfile
import subprocess
import numpy as np
from faster_whisper import WhisperModel
from .stt_groq import transcribe_audio_groq


class Transcriber:
    def __init__(self, model_size="tiny.en"):
        """
        Initialize the Faster-Whisper model with specific hardware constraints.
        Using CPU and int8 to maximize speed on Ryzen 5 without GPU.
        beam_size=1 (greedy decoding) for maximum speed.
        """
        self.model_size = model_size
        self.device = "cpu"
        self.compute_type = "int8"
        
        print(f"Loading Faster-Whisper {self.model_size} on {self.device} with {self.compute_type} compute type...")
        self.model = WhisperModel(self.model_size, device=self.device, compute_type=self.compute_type)
        print("Model loaded successfully.")

    def transcribe_audio_file(self, audio_path: str, system_mode="offline") -> str:
        """
        Transcribe a complete audio file.
        Returns the concatenated text.
        """
        if system_mode == "online":
            # For offline compat we can run the asyncio loop manually for file transcription if needed,
            # but usually files aren't the primary path. Let's use it sync for file testing:
            try:
                loop = asyncio.get_event_loop()
                with open(audio_path, "rb") as f:
                    _bytes = f.read()
                return loop.run_until_complete(transcribe_audio_groq(_bytes))
            except Exception:
                pass
        segments, info = self.model.transcribe(
            audio_path,
            beam_size=1,
            language="en",
            vad_filter=True,
            vad_parameters=dict(
                min_silence_duration_ms=500,
            ),
        )
        text = ""
        for segment in segments:
            text += segment.text + " "
        return text.strip()

    def transcribe_audio_buffer(self, buffer: io.BytesIO) -> str:
        """
        Transcribe from an in-memory buffer.
        """
        buffer.seek(0)
        segments, _ = self.model.transcribe(buffer, beam_size=1, language="en")
        text = ""
        for segment in segments:
            text += segment.text + " "
        return text.strip()

    def transcribe_numpy(self, audio_np: np.ndarray) -> str:
        """
        Transcribe from a numpy float32 array (mono, 16kHz).
        faster-whisper accepts numpy arrays directly.
        """
        if audio_np is None or len(audio_np) < 1600:  # < 0.1s of audio
            return ""
        segments, _ = self.model.transcribe(
            audio_np,
            beam_size=1,
            language="en",
            vad_filter=True,
            vad_parameters=dict(
                min_silence_duration_ms=300,
            ),
        )
        text = ""
        for segment in segments:
            text += segment.text + " "
        return text.strip()

    async def transcribe_chunk(self, chunk_data: bytes, system_mode="offline") -> str:
        """
        Transcribe an individual audio chunk received from the browser's MediaRecorder.
        The browser sends WebM/Opus encoded blobs (not raw PCM).
        """
        if not chunk_data or len(chunk_data) < 200:
            print(f"Chunk too small ({len(chunk_data) if chunk_data else 0} bytes), skipping")
            return ""

        loop = asyncio.get_running_loop()
        
        if system_mode == "online":
            # Attempt Groq API explicitly
            try:
                # transcribe_audio_groq is async, so we await it directly
                text = await transcribe_audio_groq(chunk_data)
                if text:
                    return text
            except Exception as e:
                print(f"Groq API async error: {e}")
        
        tmp_path = ""

        try:
            with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
                tmp.write(chunk_data)
                tmp_path = tmp.name

            def _do_transcribe(p):
                segs, _info = self.model.transcribe(
                    p,
                    beam_size=1,
                    language="en",
                    vad_filter=True,
                    vad_parameters=dict(min_silence_duration_ms=500),
                )
                t = ""
                for seg in segs:
                    t += seg.text + " "
                return t.strip()

            text = await loop.run_in_executor(None, _do_transcribe, tmp_path)
            return text
        except Exception as e:
            print(f"Chunk transcription error: {type(e).__name__}: {e}")
            return ""
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass


# ──────────────────────────────────────────────────────────────────────────────
# Sliding Window Buffer — accumulates WebM bytes, decodes & transcribes
# ──────────────────────────────────────────────────────────────────────────────

SAMPLE_RATE = 16000          # 16 kHz mono (Whisper native)
WINDOW_SECONDS = 3           # Keep last 3s of PCM for transcription
WINDOW_SAMPLES = SAMPLE_RATE * WINDOW_SECONDS  # 48 000 samples
MAX_BUFFER_SIZE = 50 * 1024 * 1024  # 50MB safety limit for memory accumulation


class SlidingWindowTranscriber:
    """
    Real-time transcription via a sliding window approach.

    WebM chunks from MediaRecorder are NOT independently decodable —
    they share a container header that only the first chunk contains.
    So we accumulate ALL raw WebM bytes, write them to a temp file,
    use ffmpeg to decode the full stream to PCM, then keep only the
    last 3 seconds of PCM for Whisper transcription.

    This is called every ~500ms from the transcription loop.
    """

    def __init__(self, model: WhisperModel):
        self.model = model
        self._raw_webm = bytearray()   # Accumulated WebM bytes
        self._byte_count = 0

    def append_audio(self, webm_bytes: bytes) -> bool:
        """Append a raw WebM chunk to the accumulator."""
        if not webm_bytes or len(webm_bytes) < 10:
            return False

        # Security: Prevent unbounded memory accumulation
        if self._byte_count + len(webm_bytes) > MAX_BUFFER_SIZE:
            print(f"[SlidingWindow] MAX_BUFFER_SIZE ({MAX_BUFFER_SIZE} bytes) exceeded. Rejecting chunk.")
            return False

        self._raw_webm.extend(webm_bytes)
        self._byte_count += len(webm_bytes)
        return True

    def transcribe_window(self, system_mode="offline") -> str:
        """
        Decode the accumulated WebM to PCM, keep last 3s, transcribe.
        Returns the transcription text.
        """
        if len(self._raw_webm) < 500:
            return ""

        # ONLINE MODE: Use Groq API instead of ffmpeg pipeline
        if system_mode == "online":
            _webbytes = bytes(self._raw_webm)
            
            if len(_webbytes) > 25 * 1024 * 1024:
                return ""
            
            try:
                # asyncio.run() is correct for spawning a fresh loop in a thread (run_in_executor context)
                groq_text = asyncio.run(transcribe_audio_groq(_webbytes))
                if groq_text:
                    return groq_text
            except Exception as e:
                print(f"[SlidingWindow] Groq error (falling back to local Whisper): {e}")
        
        # Decode entire accumulated WebM via ffmpeg
        try:
            proc = subprocess.run(
                [
                    "ffmpeg", "-i", "pipe:0",
                    "-f", "f32le",
                    "-acodec", "pcm_f32le",
                    "-ac", "1",
                    "-ar", str(SAMPLE_RATE),
                    "pipe:1",
                ],
                input=bytes(self._raw_webm),
                capture_output=True,
                timeout=5,
            )
            if proc.returncode != 0:
                stderr_msg = proc.stderr.decode(errors='replace')[-200:]
                print(f"[SlidingWindow] ffmpeg error: {stderr_msg}")
                return ""
            raw_pcm = proc.stdout
            if len(raw_pcm) < 4:
                return ""
        except subprocess.TimeoutExpired:
            print("[SlidingWindow] ffmpeg timeout")
            return ""
        except Exception as e:
            print(f"[SlidingWindow] ffmpeg decode error: {e}")
            return ""

        pcm = np.frombuffer(raw_pcm, dtype=np.float32)

        # Keep only last 3 seconds for transcription window
        if len(pcm) > WINDOW_SAMPLES:
            pcm = pcm[-WINDOW_SAMPLES:]

        if len(pcm) < 1600:  # < 0.1s
            return ""

        # Transcribe using Whisper
        try:
            segments, _ = self.model.transcribe(
                pcm,
                beam_size=1,
                language="en",
                vad_filter=True,
                vad_parameters=dict(
                    min_silence_duration_ms=250,  # Low threshold — don't cut long sentences
                    speech_pad_ms=200,            # Keep audio context around speech
                ),
            )
            text = ""
            for segment in segments:
                text += segment.text + " "
            return text.strip()
        except Exception as e:
            print(f"[SlidingWindow] Whisper error: {e}")
            return ""

    def clear(self):
        """Reset the buffer for the next segment."""
        self._raw_webm = bytearray()
        self._byte_count = 0

    @property
    def buffer_duration_ms(self) -> int:
        """
        Approximate buffer duration based on byte count.
        WebM/Opus at ~32kbps ≈ 4000 bytes/sec.
        """
        if self._byte_count == 0:
            return 0
        return int(self._byte_count / 4000 * 1000)


# Global singleton with lazy loading
_transcriber_service = None

def get_transcriber_service():
    global _transcriber_service
    if _transcriber_service is None:
        _transcriber_service = Transcriber()
    return _transcriber_service
