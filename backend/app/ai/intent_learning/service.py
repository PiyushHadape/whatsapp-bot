"""Orchestration service — records observations, manages training."""
import logging
from typing import Optional
from sqlalchemy.orm import Session

from .models import IntentObservation

logger = logging.getLogger(__name__)


def record_observation(
    db: Session,
    message_id: int,
    conversation_id: int,
    user_id: int,
    bot_type: str,
    vendor_id: Optional[int],
    raw_text: str,
    normalized_text: str,
    language: str,
    predicted_intent: str,
    predicted_confidence: float,
    prediction_margin: Optional[float] = None,
    model_version_id: Optional[int] = None,
    is_action_intent: bool = False,
):
    """Record every customer message as an intent observation."""
    try:
        obs = IntentObservation(
            message_id=message_id,
            conversation_id=conversation_id,
            user_id=user_id,
            bot_type=bot_type,
            vendor_id=vendor_id,
            raw_text=raw_text,
            normalized_text=normalized_text,
            language=language,
            predicted_intent=predicted_intent,
            predicted_confidence=round(predicted_confidence, 4),
            prediction_margin=round(prediction_margin, 4) if prediction_margin else None,
            model_version_id=model_version_id,
            is_action_intent=is_action_intent,
            status='unreviewed',
        )
        db.add(obs)
        db.commit()
        logger.debug(f"OBS: msg={message_id} intent={predicted_intent} conf={predicted_confidence:.3f} vendor={vendor_id}")
    except Exception as e:
        logger.error(f"Failed to record observation: {e}")
        db.rollback()
