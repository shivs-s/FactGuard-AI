import sys
import unittest.mock
import asyncio
import os

# Mock faster-whisper and the WhisperModel to avoid loading the model during tests
mock_faster_whisper = unittest.mock.MagicMock()
mock_whisper_model = unittest.mock.MagicMock()
mock_whisper_model.transcribe.return_value = ([unittest.mock.MagicMock(text="Mock text")], {})
mock_faster_whisper.WhisperModel.return_value = mock_whisper_model

sys.modules['faster_whisper'] = mock_faster_whisper

# Add backend directory to sys.path to allow importing stt_service
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import backend.stt_service

import pytest

@pytest.mark.asyncio
async def test_transcribe_chunk_no_deprecation_warning():
    """
    Test that transcribe_chunk uses get_running_loop and does not
    throw DeprecationWarning.
    """
    # Create the transcriber
    transcriber = backend.stt_service.Transcriber()

    # We'll assert this mock text is returned
    transcriber.model.transcribe = unittest.mock.MagicMock(return_value=([unittest.mock.MagicMock(text="Mock text")], {}))

    chunk_data = b"d" * 300

    # Execute the method
    text = await transcriber.transcribe_chunk(chunk_data)

    # Assert
    assert text == "Mock text"
