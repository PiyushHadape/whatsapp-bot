import json
import os
import re
from typing import Dict, List, Tuple, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from rapidfuzz import fuzz

class IntentEngine:
    def __init__(self):
        self.intents: Dict[str, Dict] = {}
        self.vectorizers: Dict[str, TfidfVectorizer] = {}
        self.pattern_vectors: Dict[str, np.ndarray] = {}
        self.patterns_list: Dict[str, List[str]] = {}
        self.intent_tags: Dict[str, List[str]] = {}
        self._load_training_data()
    
    def _load_training_data(self):
        """Load and process training data for all bot types"""
        training_dir = os.path.join(os.path.dirname(__file__), 'training_data')
        
        for bot_type in ['gym', 'restaurant', 'grocery']:
            file_path = os.path.join(training_dir, f'{bot_type}_intents.json')
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    data = json.load(f)
                    self.intents[bot_type] = data['intents']
                    self._prepare_vectorizer(bot_type)
    
    def _prepare_vectorizer(self, bot_type: str):
        """Prepare TF-IDF vectorizer for a bot type"""
        patterns = []
        tags = []
        
        for intent in self.intents[bot_type]:
            for pattern in intent['patterns']:
                patterns.append(self._preprocess(pattern))
                tags.append(intent['tag'])
        
        self.patterns_list[bot_type] = patterns
        self.intent_tags[bot_type] = tags
        
        if patterns:
            vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
            self.pattern_vectors[bot_type] = vectorizer.fit_transform(patterns)
            self.vectorizers[bot_type] = vectorizer
    
    def _preprocess(self, text: str) -> str:
        """Preprocess text for matching"""
        text = text.lower().strip()
        text = re.sub(r'[^\w\s]', '', text)
        text = re.sub(r'\s+', ' ', text)
        return text
    
    def detect_intent(self, message: str, bot_type: str) -> Tuple[str, float]:
        """Detect intent from user message"""
        if bot_type not in self.vectorizers:
            return "unknown", 0.0
        
        preprocessed = self._preprocess(message)
        
        # Try exact/fuzzy match first
        best_fuzzy_match = self._fuzzy_match(preprocessed, bot_type)
        
        # TF-IDF cosine similarity
        tfidf_match = self._tfidf_match(preprocessed, bot_type)
        
        # Combine results - prefer higher confidence
        if best_fuzzy_match[1] > tfidf_match[1]:
            return best_fuzzy_match
        return tfidf_match
    
    def _fuzzy_match(self, text: str, bot_type: str) -> Tuple[str, float]:
        """Use fuzzy matching for intent detection"""
        best_score = 0
        best_intent = "unknown"
        
        for intent in self.intents[bot_type]:
            for pattern in intent['patterns']:
                preprocessed_pattern = self._preprocess(pattern)
                
                # Exact match
                if preprocessed_pattern == text:
                    return intent['tag'], 1.0
                
                # Fuzzy ratio
                ratio = fuzz.ratio(text, preprocessed_pattern) / 100
                
                # Partial ratio for substring matches
                partial = fuzz.partial_ratio(text, preprocessed_pattern) / 100
                
                # Token sort ratio for word order independence
                token_sort = fuzz.token_sort_ratio(text, preprocessed_pattern) / 100
                
                # Weighted average
                score = (ratio * 0.3 + partial * 0.4 + token_sort * 0.3)
                
                if score > best_score:
                    best_score = score
                    best_intent = intent['tag']
        
        return best_intent, best_score
    
    def _tfidf_match(self, text: str, bot_type: str) -> Tuple[str, float]:
        """Use TF-IDF cosine similarity for intent detection"""
        vectorizer = self.vectorizers[bot_type]
        patterns_matrix = self.pattern_vectors[bot_type]
        
        try:
            text_vector = vectorizer.transform([text])
            similarities = cosine_similarity(text_vector, patterns_matrix).flatten()
            
            best_idx = np.argmax(similarities)
            best_score = similarities[best_idx]
            best_intent = self.intent_tags[bot_type][best_idx]
            
            return best_intent, float(best_score)
        except:
            return "unknown", 0.0
    
    def get_response_template(self, intent: str, bot_type: str) -> Optional[str]:
        """Get a response template for an intent"""
        for intent_data in self.intents.get(bot_type, []):
            if intent_data['tag'] == intent and intent_data.get('responses'):
                import random
                return random.choice(intent_data['responses'])
        return None
    
    def get_all_intents(self, bot_type: str) -> List[str]:
        """Get all intent tags for a bot type"""
        return [intent['tag'] for intent in self.intents.get(bot_type, [])]


# Singleton instance
_intent_engine = None

def get_intent_engine() -> IntentEngine:
    global _intent_engine
    if _intent_engine is None:
        _intent_engine = IntentEngine()
    return _intent_engine
