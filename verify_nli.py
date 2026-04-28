import os
import sys

# Ensure backend imports work
sys.path.append(os.getcwd())

from backend.nlp_service import get_nlp_service

def verify():
    print("Loading NLP Service (this takes a moment)...")
    nlp = get_nlp_service()
    
    # Test case: Swapped SVO Contradiction
    kb_fact = "Earth revolves around the Sun"
    claim = "The Sun revolves around the Earth"
    
    print(f"\n[NLI TEST] KB: '{kb_fact}' | Claim: '{claim}'")
    is_contradiction = nlp.check_contradiction_nli(claim, kb_fact)
    print(f"Result: {'CONTRADICTION FOUND' if is_contradiction else 'NO CONTRADICTION'}")
    
    # Test case: Swapped SVO check
    is_reversal = nlp.check_svo_reversal(claim, kb_fact)
    print(f"[SVO TEST] Swapped: {'REVERSAL FOUND' if is_reversal else 'NO REVERSAL'}")
    
    # Test case: Non-contradicting
    kb_fact_2 = "Water boils at 100 degrees Celsius"
    claim_2 = "Water is hot at 100 degrees"
    print(f"\n[NLI TEST] KB: '{kb_fact_2}' | Claim: '{claim_2}'")
    is_contradiction_2 = nlp.check_contradiction_nli(claim_2, kb_fact_2)
    print(f"Result: {'CONTRADICTION FOUND' if is_contradiction_2 else 'NO CONTRADICTION'}")

if __name__ == "__main__":
    verify()
