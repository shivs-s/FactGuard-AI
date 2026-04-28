import asyncio
import traceback
import sys

def test_nlp():
    print("--- Testing NLP ---")
    try:
        from backend.nlp_service import get_nlp_service
        nlp = get_nlp_service()
        res = nlp.analyze_text("This is a test claim.")
        print("NLP Result:", res)
    except Exception as e:
        traceback.print_exc()

async def test_stt():
    print("--- Testing STT ---")
    try:
        from backend.stt_service import get_transcriber_service
        stt = get_transcriber_service()
        print("STT initialized successfully")
    except Exception as e:
        traceback.print_exc()

if __name__ == "__main__":
    # add current dir to path to find backend module
    import os
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    test_nlp()
    asyncio.run(test_stt())
