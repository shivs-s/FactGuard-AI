import os
import sys
import json
import traceback

# Add current dir to path
sys.path.append(os.getcwd())

print("Loading nlp_service...")
from backend.nlp_service import nlp_service
print("nlp_service loaded.")

VERIFIED_SOURCES_PATH = os.path.join("backend", "verified_sources.json")
try:
    with open(VERIFIED_SOURCES_PATH, "r") as f:
        verified_sources = json.load(f)
    print(f"Loaded {len(verified_sources)} verified sources.")
except Exception as e:
    print(f"Failed to load verified sources: {e}")
    sys.exit(1)

verified_sources_embeddings = {}
for i, source_text in enumerate(verified_sources.keys()):
    try:
        print(f"[{i+1}/{len(verified_sources)}] Computing embedding for: {source_text}")
        verified_sources_embeddings[source_text] = nlp_service.get_embedding(source_text)
        print("Done.")
    except Exception as e:
        print(f"FAILED on source '{source_text}': {e}")
        traceback.print_exc()
        sys.exit(1)

print("All verified source embeddings computed successfully.")
