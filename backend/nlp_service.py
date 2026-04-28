import spacy
from sentence_transformers import SentenceTransformer, util, CrossEncoder
from functools import lru_cache

try:
    import logging
    logging.getLogger('transformers').setLevel(logging.ERROR)
    from fastcoref import FCoref
    from fastcoref.modeling import FCorefModel
    if not hasattr(FCorefModel, 'all_tied_weights_keys'):
        FCorefModel.all_tied_weights_keys = property(lambda self: {})
except ImportError:
    pass

import os

class ClaimInterpreter:
    def __init__(self, spacy_model="en_core_web_md", transformer_model="BAAI/bge-m3"):
        """
        Initialize the NLP components for claim extraction and interpretation.
        - spacy: for entity extraction and base NLP.
        - fastcoref: for coreference resolution.
        - sentence-transformers: for generating embeddings for claim comparison.
        """
        print(f"DEBUG: Entering ClaimInterpreter.__init__")
        print(f"DEBUG: Loading SpaCy model: {spacy_model}...")
        try:
            self.nlp = spacy.load(spacy_model)
            print("DEBUG: SpaCy loaded.")
        except Exception as e:
            print(f"DEBUG: SpaCy failed: {e}")
            raise
        
        print("DEBUG: Loading F-Coref model...")
        try:
            self.coref_model = FCoref(device='cpu')
            print("DEBUG: F-Coref loaded.")
        except Exception as e:
            print(f"DEBUG: F-Coref failed: {e}")
            raise
        
        print(f"DEBUG: Loading Sentence-Transformer: {transformer_model}...")
        try:
            self.transformer = SentenceTransformer(transformer_model, device='cpu')
            print("DEBUG: Sentence-Transformer loaded.")
        except Exception as e:
            print(f"DEBUG: Sentence-Transformer failed: {e}")
            raise

        print("DEBUG: Loading Cross-Encoder (NLI) model...")
        try:
            # Using a fast, small NLI model suitable for CPU
            self.cross_encoder = CrossEncoder('cross-encoder/nli-deberta-v3-small', device='cpu')
            print("DEBUG: Cross-Encoder loaded.")
        except Exception as e:
            print(f"DEBUG: Cross-Encoder failed: {e}")
            raise
        
        # Load knowledge base and pre-compute embeddings
        self.kb = []
        self.kb_embeddings = []
        print("DEBUG: Calling _load_knowledge_base...")
        self._load_knowledge_base()
        print("DEBUG: _load_knowledge_base finished.")

        print("ClaimInterpreter initialized successfully.")

    def _load_knowledge_base(self):
        """Loads the knowledge base and pre-computes embeddings."""
        kb_path = os.path.join(os.path.dirname(__file__), "knowledge_base.json")
        try:
            import json
            with open(kb_path, "r") as f:
                self.kb = json.load(f)

            print(f"Loaded {len(self.kb)} statements from knowledge base.")

            # Pre-compute embeddings for the knowledge base
            for item in self.kb:
                emb = self.get_embedding(item["text"])
                self.kb_embeddings.append(emb)
            print("Knowledge base embeddings pre-computed.")
        except Exception as e:
            print(f"Failed to load knowledge base: {e}")

    def calculate_semantic_score(self, input_claim: str, top_k: int = 3):
        """
        Calculates cosine similarity between the input claim and the KB.
        Returns a sorted list of top-K tuples: [(score, match_dict), ...]
        """
        if not self.kb_embeddings:
            return []

        claim_embedding = self.get_embedding(input_claim)
        
        scored_matches = []
        for i, kb_emb in enumerate(self.kb_embeddings):
            score = self.calculate_similarity(claim_embedding, kb_emb)
            scored_matches.append((score, self.kb[i]))
            
        # Sort descending by score
        scored_matches.sort(key=lambda x: x[0], reverse=True)
        return scored_matches[:top_k]

    def check_contradiction_nli(self, claim: str, kb_fact: str) -> bool:
        """
        Runs the Cross-Encoder NLI model to check if the claim CONTRADICTS the KB fact.
        Models like nli-deberta-v3-small output logits for [Contradiction, Entailment, Neutral].
        """
        print(f"[NLI CHECK] Claim: '{claim}' | KB Fact: '{kb_fact}'")
        try:
            # The order usually dictates: premise (KB fact) -> hypothesis (User claim)
            scores = self.cross_encoder.predict([(kb_fact, claim)])[0]
            # typical mapping for nli-deberta: 0=Contradiction, 1=Entailment, 2=Neutral
            pred_class_idx = scores.argmax()
            
            if pred_class_idx == 0:
                print(f"  -> RESULT: CONTRADICTION (logits: {scores})")
                return True
            else:
                print(f"  -> RESULT: OK (logits: {scores})")
                return False
        except Exception as e:
            print(f"  -> NLI Error: {e}")
            return False

    def check_svo_reversal(self, claim: str, kb_fact: str) -> bool:
        """
        Checks if the Subject and Object are swapped between the claim and the KB fact.
        Useful for catching 'Sun revolves around Earth' (claim) vs 'Earth revolves around Sun' (KB).
        """
        print(f"[SVO CHECK] Claim: '{claim}' | KB Fact: '{kb_fact}'")
        try:
            claim_doc = self.nlp(claim)
            kb_doc = self.nlp(kb_fact)
            
            claim_triplets = self._extract_triplets(claim_doc)
            kb_triplets = self._extract_triplets(kb_doc)
            
            if not claim_triplets or not kb_triplets:
                return False
                
            # For simplicity, compare the first extracted triplet
            ct = claim_triplets[0]
            kt = kb_triplets[0]
            
            # Extract core lemmas for comparison
            def get_lemmas(text):
                return {token.lemma_.lower() for token in self.nlp(text) if not token.is_stop and token.is_alpha}
                
            c_subj = get_lemmas(ct['subject'])
            c_obj = get_lemmas(ct['object'])
            k_subj = get_lemmas(kt['subject'])
            k_obj = get_lemmas(kt['object'])
            
            print(f"  -> Claim SVO: Subj:{c_subj}, Verb:{ct['predicate']}, Obj:{c_obj}")
            print(f"  -> KB SVO: Subj:{k_subj}, Verb:{kt['predicate']}, Obj:{k_obj}")
            
            # Check for reversal: Claim Subject is KB Object AND Claim Object is KB Subject
            if c_subj and c_obj and k_subj and k_obj:
                subj_flipped = len(c_subj.intersection(k_obj)) > 0
                obj_flipped = len(c_obj.intersection(k_subj)) > 0
                
                if subj_flipped and obj_flipped:
                    print(f"  -> RESULT: SVO REVERSAL DETECTED")
                    return True
                    
            print("  -> RESULT: OK (No reversal)")
            return False
            
        except Exception as e:
            print(f"  -> SVO Error: {e}")
            return False

    def resolve_references(self, text: str) -> str:
        """
        Resolves coreferences in the text using F-Coref.
        Returns the text with resolved references by replacing pronouns/mentions 
        with the primary object in the cluster.
        """
        # Selective Coreference Resolution (PRON check)
        doc = self.nlp(text)
        has_pronoun = any(token.pos_ == "PRON" for token in doc)
        if not has_pronoun:
            return text

        preds = self.coref_model.predict(texts=[text])
        prediction = preds[0]
        clusters = prediction.get_clusters(as_strings=False)
        if not clusters:
            return text
            
        # Sort mentions by start index in reverse to avoid index shifting
        mentions = []
        for cluster in clusters:
            # First mention is usually the representative (antecedent)
            main_mention_start, main_mention_end = cluster[0]
            main_mention_text = text[main_mention_start:main_mention_end]
            
            for i in range(1, len(cluster)):
                start, end = cluster[i]
                mentions.append((start, end, main_mention_text))
        
        # Sort by start index descending to replace from end of string to start
        mentions.sort(key=lambda x: x[0], reverse=True)
        
        resolved_text = text
        for start, end, replacement in mentions:
            resolved_text = resolved_text[:start] + replacement + resolved_text[end:]
            
        return resolved_text

    def _extract_triplets(self, doc):
        """
        Extract Subject-Predicate-Object triplets from a SpaCy Doc.
        Improved to handle multiple verbs and clauses per sentence.
        """
        triplets = []
        for sent in doc.sents:
            for token in sent:
                # Target verbs as the anchor for a triplet
                if token.pos_ == "VERB":
                    predicate = token.lemma_
                    subject = ""
                    obj = ""
                    raw_text = "".join([t.text_with_ws for t in token.sent]).strip()
                    
                    # Look for subject and object in immediate children
                    for child in token.children:
                        if "subj" in child.dep_:
                            # Get the full subject phrase (e.g. "The Hindu")
                            subject = "".join([t.text_with_ws for t in child.subtree]).strip()
                        if "obj" in child.dep_:
                            # Get the full object phrase
                            obj = "".join([t.text_with_ws for t in child.subtree]).strip()
                    
                    # If we found a subject for this verb, record the triplet
                    if subject:
                        triplets.append({
                            "subject": subject,
                            "predicate": predicate,
                            "object": obj,
                            "raw_text": raw_text
                        })
        return triplets

    def get_embedding(self, text: str):
        """
        Generates embedding for a given text.
        Returns a list of floats.
        """
        embedding = self.transformer.encode(text, convert_to_tensor=True)
        return embedding

    def calculate_similarity(self, embedding1, embedding2) -> float:
        """
        Calculates cosine similarity between two embeddings.
        Returns a float.
        """
        cos_sim = util.cos_sim(embedding1, embedding2)
        return cos_sim.item()

    def classify_claim(self, text: str) -> str:
        """
        Stage 1: The Claim Classifier
        Classifies incoming claims into CATEGORY_DATA or CATEGORY_NEWS.
        """
        import re
        data_pattern = re.compile(r'\d+%?|\$|₹|price|rate|percent|decrease|increase', re.IGNORECASE)
        if data_pattern.search(text):
            return "CATEGORY_DATA"
        return "CATEGORY_NEWS"

    def analyze_text(self, text: str):
        """
        Analyzes text: resolves coreferences, extracts claims, and performs triplet extraction.
        """
        resolved_text = self.resolve_references(text)
        doc = self.nlp(resolved_text)
        
        triplets = self._extract_triplets(doc)
        
        return {
            "original_text": text,
            "resolved_text": resolved_text,
            "claims": triplets,
            "status": "success"
        }

# Global singleton with lazy loading
_nlp_service = None

def get_nlp_service():
    global _nlp_service
    if _nlp_service is None:
        _nlp_service = ClaimInterpreter()
    return _nlp_service

# For backward compatibility if needed, but better to use get_nlp_service()
# nlp_service = ClaimInterpreter() 
