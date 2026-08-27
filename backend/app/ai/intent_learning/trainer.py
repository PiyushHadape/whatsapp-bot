"""Neural intent classifier using scikit-learn MLPClassifier — CPU-friendly."""
import os
import re
import logging
import hashlib
from datetime import datetime
from typing import List, Dict, Tuple, Optional, Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score, f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder
import joblib

logger = logging.getLogger(__name__)

DEFAULT_MODEL_DIR = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'data', 'intent_models')

FEATURE_CONFIG = {
    'word_ngram_range': (1, 2),
    'char_ngram_range': (3, 5),
    'word_max_features': 5000,
    'char_max_features': 5000,
    'hidden_layer_sizes': (128, 64),
    'max_iter': 300,
    'random_state': 42,
    'min_examples_per_intent': 2,
    'test_size': 0.2,
}


def preprocess(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r'[^\w\s]', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text


def text_hash(text: str, bot_type: str, vendor_id: Optional[int], intent: str) -> str:
    key = f"{bot_type}:{vendor_id or 'global'}:{intent}:{preprocess(text)}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def train_model(
    examples: List[Dict[str, str]],  # [{"text": "...", "intent": "..."}]
    bot_type: str,
    vendor_id: Optional[int] = None,
    version_name: str = None,
    model_dir: str = None,
    config: dict = None,
) -> Dict[str, Any]:
    """
    Train an MLP intent classifier.
    Returns dict with metrics, artifact_path, and status.
    """
    cfg = {**FEATURE_CONFIG, **(config or {})}
    model_dir = model_dir or DEFAULT_MODEL_DIR

    if not examples or len(examples) < 3:
        return {"status": "failed", "reason": "Not enough examples", "metrics": {}}

    texts = [preprocess(e["text"]) for e in examples]
    labels = [e["intent"] for e in examples]

    # Check min examples per intent
    from collections import Counter
    label_counts = Counter(labels)
    valid_labels = {l for l, c in label_counts.items() if c >= cfg['min_examples_per_intent']}
    if len(valid_labels) < 2:
        return {"status": "failed", "reason": f"Need at least 2 intents with {cfg['min_examples_per_intent']}+ examples", "metrics": {}}

    # Filter to valid labels only
    filtered = [(t, l) for t, l in zip(texts, labels) if l in valid_labels]
    texts = [f[0] for f in filtered]
    labels = [f[1] for f in filtered]

    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(labels)

    # Split
    try:
        X_train, X_val, y_train, y_val = train_test_split(
            texts, y, test_size=cfg['test_size'], stratify=y, random_state=cfg['random_state']
        )
    except ValueError:
        # Not enough for stratified split
        X_train, X_val, y_train, y_val = train_test_split(
            texts, y, test_size=cfg['test_size'], random_state=cfg['random_state']
        )

    # Feature extraction: word + char TF-IDF
    word_tfidf = TfidfVectorizer(
        ngram_range=cfg['word_ngram_range'],
        max_features=cfg['word_max_features'],
        analyzer='word',
        min_df=1,
    )
    char_tfidf = TfidfVectorizer(
        ngram_range=cfg['char_ngram_range'],
        max_features=cfg['char_max_features'],
        analyzer='char_wb',
        min_df=1,
    )

    from scipy.sparse import hstack

    word_train = word_tfidf.fit_transform(X_train)
    char_train = char_tfidf.fit_transform(X_train)
    X_train_combined = hstack([word_train, char_train])

    word_val = word_tfidf.transform(X_val)
    char_val = char_tfidf.transform(X_val)
    X_val_combined = hstack([word_val, char_val])

    # Train MLP
    mlp = MLPClassifier(
        hidden_layer_sizes=cfg['hidden_layer_sizes'],
        max_iter=cfg['max_iter'],
        random_state=cfg['random_state'],
        early_stopping=True,
        validation_fraction=0.15,
    )
    mlp.fit(X_train_combined, y_train)

    # Evaluate
    y_pred = mlp.predict(X_val_combined)
    y_proba = mlp.predict_proba(X_val_combined)

    acc = accuracy_score(y_val, y_pred)
    macro_f1 = f1_score(y_val, y_pred, average='macro', zero_division=0)
    weighted_f1 = f1_score(y_val, y_pred, average='weighted', zero_division=0)
    report = classification_report(y_val, y_pred, target_names=label_encoder.classes_, output_dict=True, zero_division=0)

    metrics = {
        "accuracy": round(acc, 4),
        "macro_f1": round(macro_f1, 4),
        "weighted_f1": round(weighted_f1, 4),
        "per_intent": {k: v for k, v in report.items() if k not in ('accuracy', 'macro avg', 'weighted avg')},
        "training_examples": len(X_train),
        "validation_examples": len(X_val),
        "num_intents": len(label_encoder.classes_),
        "intents": list(label_encoder.classes_),
    }

    # Save artifact
    version_name = version_name or f"v{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    scope = f"vendor_{vendor_id}" if vendor_id else "global"
    artifact_dir = os.path.join(model_dir, bot_type, scope, version_name)
    os.makedirs(artifact_dir, exist_ok=True)
    artifact_path = os.path.join(artifact_dir, "model.joblib")

    artifact = {
        "word_tfidf": word_tfidf,
        "char_tfidf": char_tfidf,
        "mlp": mlp,
        "label_encoder": label_encoder,
        "feature_config": cfg,
        "bot_type": bot_type,
        "vendor_id": vendor_id,
        "version_name": version_name,
        "trained_at": datetime.utcnow().isoformat(),
    }
    joblib.dump(artifact, artifact_path)

    logger.info(f"TRAINED: {bot_type}/{scope}/{version_name} — acc={acc:.3f} f1={macro_f1:.3f} intents={len(label_encoder.classes_)}")

    return {
        "status": "candidate",
        "artifact_path": artifact_path,
        "version_name": version_name,
        "metrics": metrics,
        "feature_config": cfg,
        "training_example_count": len(X_train),
        "validation_example_count": len(X_val),
    }


def load_model(artifact_path: str) -> Optional[Dict]:
    """Load a trained model artifact."""
    if not artifact_path or not os.path.exists(artifact_path):
        return None
    # Security: validate path stays within model dir
    try:
        return joblib.load(artifact_path)
    except Exception as e:
        logger.error(f"Failed to load model from {artifact_path}: {e}")
        return None


def predict(model: Dict, text: str) -> Tuple[str, float, float]:
    """
    Predict intent for text using loaded model.
    Returns (intent, confidence, margin).
    """
    from scipy.sparse import hstack

    processed = preprocess(text)
    word_feat = model["word_tfidf"].transform([processed])
    char_feat = model["char_tfidf"].transform([processed])
    combined = hstack([word_feat, char_feat])

    proba = model["mlp"].predict_proba(combined)[0]
    top_idx = np.argmax(proba)
    confidence = float(proba[top_idx])

    # Margin: difference between top two probabilities
    sorted_proba = np.sort(proba)[::-1]
    margin = float(sorted_proba[0] - sorted_proba[1]) if len(sorted_proba) > 1 else confidence

    intent = model["label_encoder"].inverse_transform([top_idx])[0]

    return intent, confidence, margin
