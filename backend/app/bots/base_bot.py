from abc import ABC, abstractmethod
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from ..ai.intent_learning.engine import IntentLearningEngine
from ..ai.entity_extractor import get_entity_extractor
from ..ai.context_manager import get_context_manager, ConversationContext
from ..ai.response_generator import get_response_generator
from ..ai import openai_service
from ..ai.language_utils import (
    detect_language,
    detect_explicit_language_switch,
    normalize_message_for_intent,
    localize_quick_replies,
    language_confirmation_message,
)
from ..services.conversation_service import get_conversation_service
from ..services.memory_service import get_memory_service
from ..utils.currency import format_inr

# Intents where the backend response contains critical action data
_ACTION_INTENTS = {
    'place_order', 'confirm_yes', 'confirm_no', 'cancel_order',
    'add_to_cart', 'remove_from_cart', 'remove_from_order', 'view_cart', 'clear_cart',
    'order_status', 'order_history', 'view_current_order', 'modify_order',
    'gym_registration', 'renew_membership', 'cancel_membership',
    'membership_status', 'attendance',
    'table_booking', 'reservation_status',
}


class BaseBot(ABC):
    def __init__(self, bot_type: str):
        self.bot_type = bot_type
        self.intent_engine = IntentLearningEngine()
        self.entity_extractor = get_entity_extractor()
        self.context_manager = get_context_manager()
        self.response_generator = get_response_generator()
        self.conversation_service = get_conversation_service()
        self.memory_service = get_memory_service()

        self.high_confidence = 0.7
        self.low_confidence = 0.4
        self._vendor_context: Dict[str, Any] = {}

    def get_vendor_name(self) -> str:
        return self._vendor_context.get("vendor_business_name", "")

    def get_bot_display_name(self) -> str:
        return self._vendor_context.get("vendor_bot_name", "")

    def get_vendor_greeting(self) -> str:
        return self._vendor_context.get("vendor_bot_greeting", "")

    def is_vendor_bot(self) -> bool:
        return bool(self._vendor_context.get("vendor_bot_id"))

    def process_message(self, db: Session, user_id: int, message: str,
                        conversation_id: int = None) -> Dict[str, Any]:
        if not conversation_id:
            conversation = self.conversation_service.get_or_create_conversation(
                db, user_id, self.bot_type
            )
            conversation_id = conversation.id

        context = self.context_manager.get_context(user_id, self.bot_type, conversation_id)

        from ..models.conversation import Conversation as ConvModel
        conv_obj = db.query(ConvModel).filter(ConvModel.id == conversation_id).first()

        # Load persisted language if available
        if not context.language and conv_obj and conv_obj.language:
            context.language = conv_obj.language

        # 1) Explicit language switch request
        requested_language = detect_explicit_language_switch(message)
        if requested_language:
            context.language = requested_language
            if conv_obj:
                conv_obj.language = requested_language
                db.commit()

            user_msg = self.conversation_service.add_message(
                db, conversation_id, 'user', message,
                intent='language_switch', confidence=100, entities={'language': requested_language}
            )
            reply = language_confirmation_message(requested_language)
            bot_msg = self.conversation_service.add_message(
                db, conversation_id, 'bot', reply,
                intent='language_switch', confidence=100
            )
            context.add_message('user', message)
            context.add_message('bot', reply)
            return {
                'success': True,
                'message': reply,
                'intent': 'language_switch',
                'confidence': 1.0,
                'entities': {'language': requested_language},
                'conversation_id': conversation_id,
                'message_id': user_msg.id,
                'bot_message_id': bot_msg.id,
                'quick_replies': localize_quick_replies(self.get_default_quick_replies(), requested_language),
            }

        # 2) Detect language from this message (unless user already explicitly set one)
        detected_language = detect_language(message)
        if not context.language:
            context.language = detected_language
            if conv_obj:
                conv_obj.language = detected_language
                db.commit()

        # 3) Normalize multilingual text into canonical English for intent/entity layer
        normalized_message = normalize_message_for_intent(message)

        vendor_id = self._vendor_context.get("vendor_id") if self._vendor_context else None
        intent, confidence = self.intent_engine.detect_intent(
            normalized_message, self.bot_type,
            vendor_id=vendor_id, conversation_id=conversation_id
        )
        entities = self.entity_extractor.extract(normalized_message, intent, self.bot_type)
        resolved_intent = self.context_manager.get_contextual_intent(context, intent, confidence)

        context.update_intent(resolved_intent)
        context.add_entities(entities)
        context.add_message('user', message)

        user_msg = self.conversation_service.add_message(
            db, conversation_id, 'user', message,
            intent=resolved_intent,
            confidence=int(confidence * 100),
            entities={**entities, 'detected_language': detected_language}
        )

        # Record intent observation for the learning pipeline
        try:
            from ..ai.intent_learning.service import record_observation
            record_observation(
                db=db,
                message_id=user_msg.id,
                conversation_id=conversation_id,
                user_id=user_id,
                bot_type=self.bot_type,
                vendor_id=vendor_id,
                raw_text=message,
                normalized_text=normalized_message,
                language=detected_language,
                predicted_intent=resolved_intent,
                predicted_confidence=confidence,
                is_action_intent=resolved_intent in _ACTION_INTENTS,
            )
        except Exception:
            pass  # Don't block the message flow

        # ── DECISION: Always use backend for actions, AI-direct only for informational ──
        use_ai_direct = False

        # Action intents MUST go through backend regardless of confidence
        # (otherwise AI claims success but nothing happens in the database)
        is_action = resolved_intent in _ACTION_INTENTS or context.pending_action

        if confidence >= self.high_confidence or is_action:
            # High confidence OR action intent — use backend handler
            backend_response = self.handle_intent(
                db, user_id, resolved_intent, entities, context
            )
            quick_replies = self.get_quick_replies(resolved_intent, context)
        elif openai_service.is_available():
            # Low/medium confidence, non-action, OpenAI available — AI handles directly
            use_ai_direct = True
            backend_response = self._build_context_data(db, user_id, message, entities, context)
            quick_replies = self.get_default_quick_replies()
        else:
            # Low confidence, no OpenAI — use fallback
            if confidence < self.low_confidence:
                backend_response = self.response_generator.generate_clarification(context)
            else:
                backend_response = self.handle_low_confidence(
                    db, user_id, resolved_intent, confidence, entities, context
                )
            quick_replies = self.get_default_quick_replies()

        # ── OpenAI rephrasing / direct response ──
        response = backend_response

        if openai_service.is_available():
            history = self._build_history(context)
            conv_language = getattr(context, 'language', None)

            if is_action and not use_ai_direct:
                # ACTION INTENT: backend response is authoritative and deterministic.
                # Do NOT let the LLM rewrite prices, quantities, confirmations, or cart state.
                # Only allow AI to generate quick replies for non-action intents.
                pass
            else:
                # NON-ACTION or AI-DIRECT: let OpenAI generate/rephrase the response.
                ai_result = openai_service.generate_response(
                    bot_type=self.bot_type,
                    user_message=message,
                    backend_result=backend_response,
                    conversation_history=history,
                    intent=resolved_intent if not use_ai_direct else None,
                    vendor_context=self._vendor_context,
                    language=conv_language,
                )

                if ai_result and ai_result.get("message"):
                    response = ai_result["message"]

                    ai_qr = ai_result.get("quick_replies", [])
                    if ai_qr:
                        quick_replies = ai_qr

        # Always localize quick reply labels to the active language.
        # The internal quick reply value remains canonical English.
        quick_replies = localize_quick_replies(quick_replies, getattr(context, 'language', None))

        context.add_message('bot', response)

        bot_msg = self.conversation_service.add_message(
            db, conversation_id, 'bot', response,
            intent=resolved_intent,
            confidence=int(confidence * 100)
        )

        return {
            'success': True,
            'message': response,
            'intent': resolved_intent,
            'confidence': confidence,
            'entities': entities,
            'conversation_id': conversation_id,
            'message_id': user_msg.id,
            'bot_message_id': bot_msg.id,
            'quick_replies': quick_replies,
        }

    def _build_context_data(self, db: Session, user_id: int, message: str,
                            entities: Dict, context: ConversationContext) -> str:
        """Build rich context data for AI-direct mode (when intent engine has low confidence).
        Override in subclasses for category-specific context."""
        parts = [f"Bot type: {self.bot_type}"]
        if self.get_vendor_name():
            parts.append(f"Business: {self.get_vendor_name()}")
        if context.pending_action:
            parts.append(f"Pending action: {context.pending_action}")
        parts.append(f"User said: {message}")
        parts.append("The intent engine couldn't confidently classify this message.")
        parts.append("Use conversation history and your understanding to respond helpfully.")
        parts.append("If the user is asking about products/services, provide relevant information.")
        parts.append("If the user wants to perform an action, guide them on how to do it.")
        return "\n".join(parts)

    def _build_history(self, context: ConversationContext) -> List[Dict[str, str]]:
        history = []
        for msg in context.last_messages[-7:-1]:
            role = "user" if msg["sender"] == "user" else "assistant"
            history.append({"role": role, "content": msg["message"]})
        return history

    def handle_low_confidence(self, db: Session, user_id: int, intent: str,
                              confidence: float, entities: Dict,
                              context: ConversationContext) -> str:
        return self.response_generator.generate_low_confidence_response(
            intent, confidence, self.bot_type
        )

    @abstractmethod
    def handle_intent(self, db: Session, user_id: int, intent: str,
                      entities: Dict[str, Any], context: ConversationContext) -> str:
        pass

    @abstractmethod
    def get_quick_replies(self, intent: str, context: ConversationContext) -> List[Dict[str, str]]:
        pass

    def get_default_quick_replies(self) -> List[Dict[str, str]]:
        return [{"label": "Help", "value": "help"}]

    def price(self, amount: float) -> str:
        return format_inr(amount)
