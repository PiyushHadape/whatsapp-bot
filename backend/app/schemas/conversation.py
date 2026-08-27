from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import Optional, List, Any

class ConversationCreate(BaseModel):
    bot_type: str
    vendor_bot_id: Optional[int] = None
    
    @field_validator('bot_type')
    @classmethod
    def validate_bot_type(cls, v):
        allowed = ['gym', 'restaurant', 'grocery']
        if v not in allowed:
            raise ValueError(f'Bot type must be one of: {", ".join(allowed)}')
        return v


class MessageCreate(BaseModel):
    message: str
    
    @field_validator('message')
    @classmethod
    def validate_message(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('Message cannot be empty')
        if len(v) > 2000:
            raise ValueError('Message is too long (max 2000 characters)')
        return v.strip()


class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    sender: str
    message: str
    intent: Optional[str] = None
    confidence: Optional[int] = None
    entities: Optional[dict] = None
    extra_data: Optional[dict] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class ConversationResponse(BaseModel):
    id: int
    user_id: int
    bot_type: str
    created_at: datetime
    updated_at: datetime
    messages: List[MessageResponse] = []
    last_message: Optional[MessageResponse] = None
    
    class Config:
        from_attributes = True


class ConversationListItem(BaseModel):
    id: int
    bot_type: str
    bot_id: Optional[int] = None
    vendor_id: Optional[int] = None
    bot_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    last_message: Optional[str] = None
    last_message_time: Optional[datetime] = None
    
    class Config:
        from_attributes = True
