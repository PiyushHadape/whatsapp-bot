from typing import List, Optional
from sqlalchemy.orm import Session
from datetime import datetime

from ..models.conversation import Conversation, Message


class ConversationService:
    def get_user_conversations(self, db: Session, user_id: int) -> List[Conversation]:
        """Get all conversations for a user"""
        return db.query(Conversation).filter(
            Conversation.user_id == user_id
        ).order_by(Conversation.updated_at.desc()).all()
    
    def get_conversation(self, db: Session, conversation_id: int, user_id: int) -> Optional[Conversation]:
        """Get a specific conversation"""
        return db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id
        ).first()
    
    def get_or_create_conversation(self, db: Session, user_id: int, bot_type: str, 
                                     vendor_bot_id: int = None) -> Conversation:
        """Get existing conversation or create new one"""
        query = db.query(Conversation).filter(
            Conversation.user_id == user_id,
            Conversation.bot_type == bot_type
        )
        # If vendor_bot_id provided, scope to that specific vendor bot
        if vendor_bot_id:
            query = query.filter(Conversation.bot_id == vendor_bot_id)
        else:
            query = query.filter(Conversation.bot_id == None)
        
        conversation = query.first()
        
        if not conversation:
            # Look up vendor_id from bot
            v_id = None
            if vendor_bot_id:
                from ..models.vendor import VendorBot
                vbot = db.query(VendorBot).filter(VendorBot.id == vendor_bot_id).first()
                if vbot:
                    v_id = vbot.vendor_id
            
            conversation = Conversation(
                user_id=user_id,
                bot_type=bot_type,
                bot_id=vendor_bot_id,
                vendor_id=v_id,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
        
        return conversation
    
    def create_conversation(self, db: Session, user_id: int, bot_type: str) -> Conversation:
        """Create a new conversation"""
        conversation = Conversation(
            user_id=user_id,
            bot_type=bot_type,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        return conversation
    
    def delete_conversation(self, db: Session, conversation_id: int, user_id: int) -> bool:
        """Delete a conversation"""
        conversation = self.get_conversation(db, conversation_id, user_id)
        if conversation:
            db.delete(conversation)
            db.commit()
            return True
        return False
    
    def add_message(self, db: Session, conversation_id: int, sender: str, message: str,
                    intent: str = None, confidence: int = None, 
                    entities: dict = None, extra_data: dict = None) -> Message:
        """Add a message to a conversation"""
        msg = Message(
            conversation_id=conversation_id,
            sender=sender,
            message=message,
            intent=intent,
            confidence=confidence,
            entities=entities,
            extra_data=extra_data,
            created_at=datetime.utcnow()
        )
        db.add(msg)
        
        # Update conversation timestamp
        conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if conversation:
            conversation.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(msg)
        return msg
    
    def get_messages(self, db: Session, conversation_id: int, limit: int = 100) -> List[Message]:
        """Get messages for a conversation"""
        return db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at.asc()).limit(limit).all()
    
    def get_recent_messages(self, db: Session, conversation_id: int, count: int = 5) -> List[Message]:
        """Get recent messages for context"""
        return db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at.desc()).limit(count).all()[::-1]


# Singleton
_conversation_service = None

def get_conversation_service() -> ConversationService:
    global _conversation_service
    if _conversation_service is None:
        _conversation_service = ConversationService()
    return _conversation_service
