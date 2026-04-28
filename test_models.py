from sentence_transformers import SentenceTransformer
import sys

try:
    print("Testing SentenceTransformer('BAAI/bge-m3')...")
    model = SentenceTransformer('BAAI/bge-m3', device='cpu')
    print("SentenceTransformer loaded successfully.")
except Exception as e:
    print(f"SentenceTransformer failed: {e}")
    import traceback
    traceback.print_exc()

try:
    import logging
    logging.getLogger('transformers').setLevel(logging.ERROR)
    
    from fastcoref import FCoref
    from fastcoref.modeling import FCorefModel
    
    # Patch for newer transformers compatibility
    if not hasattr(FCorefModel, 'all_tied_weights_keys'):
        FCorefModel.all_tied_weights_keys = property(lambda self: {})

    print("Testing FCoref(device='cpu')...")
    model = FCoref(device='cpu')
    print("FCoref loaded successfully.")
    print("Testing FCoref encoding/prediction...")
    preds = model.predict(texts=["The Hindu is a newspaper."])
    print("FCoref prediction successful.")
except Exception as e:
    print(f"FCoref failed: {e}")
    import traceback
    traceback.print_exc()

try:
    from sentence_transformers import SentenceTransformer
    print("Testing SentenceTransformer encoding...")
    model = SentenceTransformer('BAAI/bge-m3', device='cpu')
    emb = model.encode("The Hindu is a newspaper.", convert_to_tensor=True)
    print(f"SentenceTransformer encoding successful. Shape: {emb.shape}")
except Exception as e:
    print(f"SentenceTransformer failed: {e}")
    import traceback
    traceback.print_exc()
