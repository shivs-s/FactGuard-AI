import sys
from unittest.mock import MagicMock
import os
import pytest

# Mock faster-whisper before importing the backend modules
# This prevents the slow and memory-intensive loading of the Whisper model during tests
sys.modules['faster_whisper'] = MagicMock()

from fastapi.testclient import TestClient
from backend.main import app
from backend.stt_service import transcriber_service

client = TestClient(app)

def test_health_check():
    """Verify the health check endpoint works as expected."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "FactGuard-AI Backend"}

def test_transcribe_endpoint_success(mocker):
    """
    Test the /transcribe endpoint for a successful audio file upload and transcription.
    Verifies that:
    1. The correct response is returned.
    2. The transcriber service is called with the temporary file path.
    3. The temporary file is properly deleted after processing.
    """
    # Create a mock for the transcriber service's method
    mock_transcript_text = "This is a test transcript."
    mock_transcribe = mocker.patch.object(
        transcriber_service,
        'transcribe_audio_file',
        return_value=mock_transcript_text
    )

    # Create a dummy file to upload
    file_content = b"fake audio content"
    files = {"file": ("test_audio.wav", file_content, "audio/wav")}

    response = client.post("/api/transcribe", files=files)

    # Verify response
    assert response.status_code == 200
    assert response.json() == {"transcript": mock_transcript_text}

    # Assert the mock was called once
    assert mock_transcribe.call_count == 1

    # Verify the temporary file is deleted
    called_args = mock_transcribe.call_args[0]
    tmp_file_path = called_args[0]

    # The endpoint should delete the file in the `finally` block
    assert not os.path.exists(tmp_file_path), f"Temporary file {tmp_file_path} was not deleted"

def test_transcribe_endpoint_processing_error(mocker):
    """
    Test the /transcribe endpoint when the transcriber service raises an error.
    Verifies that the temporary file is still deleted even if transcription fails.
    """
    # Create a mock that raises an exception
    mock_transcribe = mocker.patch.object(
        transcriber_service,
        'transcribe_audio_file',
        side_effect=Exception("Transcription failed due to a model error")
    )

    # Create a dummy file to upload
    file_content = b"fake audio content"
    files = {"file": ("error_audio.wav", file_content, "audio/wav")}

    # Expect the exception to propagate (FastAPI will handle it as a 500 error in a real app,
    # but TestClient raises it by default unless configured otherwise)
    with pytest.raises(Exception, match="Transcription failed due to a model error"):
        client.post("/api/transcribe", files=files)

    # Assert the mock was called
    assert mock_transcribe.call_count == 1

    # Verify the temporary file is deleted even when an exception occurs
    called_args = mock_transcribe.call_args[0]
    tmp_file_path = called_args[0]
    assert not os.path.exists(tmp_file_path), "Temporary file was not deleted after an error"

def test_transcribe_endpoint_missing_file():
    """
    Test the /transcribe endpoint when no file is provided.
    """
    response = client.post("/api/transcribe")

    # FastAPI should automatically return a 422 Unprocessable Entity
    # when a required file parameter is missing
    assert response.status_code == 422
    assert "detail" in response.json()
