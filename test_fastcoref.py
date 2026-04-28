import traceback
import sys

try:
    import logging
    logging.getLogger('transformers').setLevel(logging.ERROR)
    
    from fastcoref import FCoref
    from fastcoref.modeling import FCorefModel
    
    # Patch for newer transformers
    if not hasattr(FCorefModel, 'all_tied_weights_keys'):
        FCorefModel.all_tied_weights_keys = property(lambda self: {})
        
    model = FCoref(device='cpu')
    preds = model.predict(texts=['Hello.'])
    print("SUCCESS")
    print(preds)
except Exception as e:
    with open('error.txt', 'w', encoding='utf-8') as f:
        traceback.print_exc(file=f)
    print("FAILED")
