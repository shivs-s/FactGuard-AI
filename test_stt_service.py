import sys
from unittest.mock import MagicMock

# Mock faster_whisper before importing stt_service
sys.modules['faster_whisper'] = MagicMock()

from backend.stt_service import Transcriber

def test_transcribe_audio_file():
    transcriber = Transcriber(model_size="tiny")

    # Mock the return value of self.model.transcribe
    # It returns a tuple of (segments, info)
    mock_segment_1 = MagicMock()
    mock_segment_1.text = "Hello"
    mock_segment_2 = MagicMock()
    mock_segment_2.text = "world"

    mock_segments = [mock_segment_1, mock_segment_2]
    mock_info = MagicMock()

    transcriber.model.transcribe.return_value = (mock_segments, mock_info)

    # Call the method
    result = transcriber.transcribe_audio_file("fake/path.wav")

    # Check the result
    assert result == "Hello world"

    # Check that transcribe was called correctly
    transcriber.model.transcribe.assert_called_once_with(
        "fake/path.wav",
        beam_size=1,
        language="en",
        vad_filter=True,
        vad_parameters={'min_silence_duration_ms': 500}
    )
