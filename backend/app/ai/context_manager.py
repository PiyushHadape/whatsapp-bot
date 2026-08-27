from typing import Dict, Any, Optional, List

class ConversationContext:
    def __init__(self, user_id: int, bot_type: str, conversation_id: int):
        self.user_id = user_id
        self.bot_type = bot_type
        self.conversation_id = conversation_id
        self.current_intent: Optional[str] = None
        self.previous_intent: Optional[str] = None
        self.entities: Dict[str, Any] = {}
        self.conversation_state: Dict[str, Any] = {}
        self.pending_action: Optional[str] = None
        self.last_messages: List[Dict[str, Any]] = []
        self.cart: List[Dict[str, Any]] = []
        self.extra: Dict[str, Any] = {}
        self.language: Optional[str] = None  # Detected/preferred language (en, hi, mr, hinglish)

    def update_intent(self, intent: str):
        self.previous_intent = self.current_intent
        self.current_intent = intent

    def add_entities(self, entities: Dict[str, Any]):
        self.entities.update(entities)

    def clear_entities(self):
        self.entities = {}

    def set_pending_action(self, action: str, data: Dict[str, Any] = None):
        self.pending_action = action
        if data:
            self.conversation_state['pending_data'] = data

    def clear_pending_action(self):
        self.pending_action = None
        self.conversation_state.pop('pending_data', None)

    def add_message(self, sender: str, message: str):
        from datetime import datetime
        self.last_messages.append({
            'sender': sender,
            'message': message,
            'timestamp': datetime.utcnow().isoformat()
        })
        if len(self.last_messages) > 10:
            self.last_messages = self.last_messages[-10:]

    def get_state(self, key: str, default: Any = None) -> Any:
        return self.conversation_state.get(key, default)

    def set_state(self, key: str, value: Any):
        self.conversation_state[key] = value

    def to_dict(self) -> Dict[str, Any]:
        return {
            'user_id': self.user_id,
            'bot_type': self.bot_type,
            'conversation_id': self.conversation_id,
            'current_intent': self.current_intent,
            'previous_intent': self.previous_intent,
            'entities': self.entities,
            'conversation_state': self.conversation_state,
            'pending_action': self.pending_action,
            'last_messages': self.last_messages,
            'cart': self.cart,
            'extra': self.extra
        }


class ContextManager:
    def __init__(self):
        self._contexts: Dict[str, ConversationContext] = {}

    def _get_key(self, user_id: int, bot_type: str) -> str:
        return f"{user_id}:{bot_type}"

    def get_context(self, user_id: int, bot_type: str, conversation_id: int) -> ConversationContext:
        key = self._get_key(user_id, bot_type)
        if key not in self._contexts:
            self._contexts[key] = ConversationContext(user_id, bot_type, conversation_id)
        else:
            self._contexts[key].conversation_id = conversation_id
        return self._contexts[key]

    def clear_context(self, user_id: int, bot_type: str):
        key = self._get_key(user_id, bot_type)
        if key in self._contexts:
            del self._contexts[key]

    def should_use_previous_context(self, context: ConversationContext,
                                    new_intent: str, confidence: float) -> bool:
        if confidence < 0.6 and context.pending_action:
            return True
        if new_intent in ['confirm_yes', 'confirm_no']:
            return True
        generic_intents = ['select_monthly', 'select_quarterly', 'select_annual']
        if new_intent in generic_intents and context.current_intent:
            return True
        return False

    def get_contextual_intent(self, context: ConversationContext,
                              detected_intent: str, confidence: float) -> str:
        """Resolve intent using conversation context.
        
        IMPORTANT: confirm_yes and confirm_no stay as-is.
        The bot handlers check context.pending_action themselves.
        """
        if not self.should_use_previous_context(context, detected_intent, confidence):
            return detected_intent

        # Confirmations stay as confirm_yes/confirm_no — handlers check pending_action
        if detected_intent == 'confirm_yes':
            return 'confirm_yes'

        if detected_intent == 'confirm_no':
            return 'confirm_no'

        # Gym membership plan selection in context
        if context.bot_type == 'gym':
            if detected_intent in ['select_monthly', 'select_quarterly', 'select_annual']:
                if context.current_intent in ['gym_registration', 'membership_plans', 'renew_membership']:
                    return detected_intent

        return detected_intent


_context_manager = None

def get_context_manager() -> ContextManager:
    global _context_manager
    if _context_manager is None:
        _context_manager = ContextManager()
    return _context_manager
