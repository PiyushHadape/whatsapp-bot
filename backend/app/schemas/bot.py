from pydantic import BaseModel
from typing import Optional, Any, Dict, List
from datetime import datetime


class QuickReply(BaseModel):
    label: str
    value: str


class BotMessageRequest(BaseModel):
    message: str
    conversation_id: Optional[int] = None
    vendor_bot_id: Optional[int] = None


class BotMessageResponse(BaseModel):
    success: bool
    message: str
    intent: Optional[str] = None
    confidence: Optional[float] = None
    entities: Optional[Dict[str, Any]] = None
    conversation_id: int
    message_id: int
    bot_message_id: int
    timestamp: datetime
    quick_replies: List[QuickReply] = []

    class Config:
        from_attributes = True


class BotContext(BaseModel):
    user_id: int
    bot_type: str
    conversation_id: int
    current_intent: Optional[str] = None
    entities: Dict[str, Any] = {}
    conversation_state: Dict[str, Any] = {}
    pending_action: Optional[str] = None
