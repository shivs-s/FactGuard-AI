import sys
from unittest.mock import MagicMock
sys.modules['faster_whisper'] = MagicMock()
sys.modules['spacy'] = MagicMock()
sys.modules['fastcoref'] = MagicMock()
sys.modules['sentence_transformers'] = MagicMock()
