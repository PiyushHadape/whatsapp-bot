"""
IntentLearningEngine — drop-in replacement for the old IntentEngine.
Preserves the same detect_intent(message, bot_type) -> (intent, confidence) API.

Resolution order:
  1. Active vendor-specific model (if exists)
  2. Active global model for bot_type
  3. Bootstrap model from seed data
  4. Legacy TF-IDF/fuzzy fallback
"""
import logging
import os
from typing import Tuple, Optional, Dict, Any

from .trainer import load_model, predict, DEFAULT_MODEL_DIR

logger = logging.getLogger(__name__)

# Cache loaded models
_model_cache: Dict[str, Any] = {}


def _cache_key(bot_type: str, vendor_id: Optional[int]) -> str:
    return f"{bot_type}:{vendor_id or 'global'}"


def _try_load_active_model(bot_type: str, vendor_id: Optional[int] = None) -> Optional[Dict]:
    """Try to load the active model from the database or filesystem."""
    key = _cache_key(bot_type, vendor_id)
    if key in _model_cache:
        return _model_cache[key]

    # Try to find model from DB
    try:
        from ...database import SessionLocal
        from .models import IntentModelVersion
        db = SessionLocal()
        q = db.query(IntentModelVersion).filter(
            IntentModelVersion.bot_type == bot_type,
            IntentModelVersion.status == 'active',
        )
        if vendor_id:
            q = q.filter(IntentModelVersion.vendor_id == vendor_id)
        else:
            q = q.filter(IntentModelVersion.vendor_id == None)

        version = q.order_by(IntentModelVersion.promoted_at.desc()).first()
        db.close()

        if version and version.artifact_path:
            model = load_model(version.artifact_path)
            if model:
                _model_cache[key] = model
                logger.info(f"Loaded model: {bot_type}/{key} v={version.version_name}")
                return model
    except Exception as e:
        logger.debug(f"No DB model for {key}: {e}")

    return None


def clear_cache(bot_type: str = None, vendor_id: int = None):
    """Clear model cache — call after training/promotion."""
    if bot_type:
        key = _cache_key(bot_type, vendor_id)
        _model_cache.pop(key, None)
    else:
        _model_cache.clear()


class IntentLearningEngine:
    """
    Drop-in replacement for IntentEngine.
    Uses neural MLP classifier with fallback to legacy TF-IDF/fuzzy.
    """

    def __init__(self):
        # Keep legacy engine as fallback
        from ..intent_engine import IntentEngine as LegacyEngine
        self._legacy = LegacyEngine()

    def detect_intent(
        self,
        message: str,
        bot_type: str,
        vendor_id: int = None,
        conversation_id: int = None,
    ) -> Tuple[str, float]:
        """
        Detect intent using the best available model.
        Returns (intent_tag, confidence_score).
        """
        # 1. Try vendor-specific model
        if vendor_id:
            model = _try_load_active_model(bot_type, vendor_id)
            if model:
                intent, conf, margin = predict(model, message)
                logger.debug(f"PREDICT vendor={vendor_id}: {intent} conf={conf:.3f} margin={margin:.3f}")
                return intent, conf

        # 2. Try global model
        model = _try_load_active_model(bot_type, None)
        if model:
            intent, conf, margin = predict(model, message)
            logger.debug(f"PREDICT global: {intent} conf={conf:.3f} margin={margin:.3f}")
            return intent, conf

        # 3. Legacy fallback (TF-IDF + fuzzy)
        intent, conf = self._legacy.detect_intent(message, bot_type)
        logger.debug(f"PREDICT legacy: {intent} conf={conf:.3f}")
        return intent, conf

    def get_all_intents(self, bot_type: str):
        return self._legacy.get_all_intents(bot_type)

    def get_response_template(self, intent: str, bot_type: str):
        return self._legacy.get_response_template(intent, bot_type)
