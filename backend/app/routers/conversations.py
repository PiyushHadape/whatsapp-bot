from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..schemas.conversation import ConversationCreate, ConversationResponse, MessageResponse, ConversationListItem
from ..services.conversation_service import get_conversation_service
from .auth import require_auth

router = APIRouter(prefix="/api/conversations", tags=["Conversations"])


@router.get("", response_model=List[ConversationListItem])
def get_conversations(request: Request, db: Session = Depends(get_db)):
    """Get all conversations for current user"""
    user_id = require_auth(request)
    conversation_service = get_conversation_service()
    
    conversations = conversation_service.get_user_conversations(db, user_id)
    
    result = []
    for conv in conversations:
        last_msg = conv.messages[-1] if conv.messages else None
        # Look up vendor bot name if available
        bot_display_name = None
        if conv.bot_id:
            from ..models.vendor import VendorBot
            vbot = db.query(VendorBot).filter(VendorBot.id == conv.bot_id).first()
            if vbot:
                bot_display_name = vbot.bot_name
        
        result.append(ConversationListItem(
            id=conv.id,
            bot_type=conv.bot_type,
            bot_id=conv.bot_id,
            vendor_id=conv.vendor_id,
            bot_name=bot_display_name,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            last_message=last_msg.message if last_msg else None,
            last_message_time=last_msg.created_at if last_msg else None
        ))
    
    return result


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    conv_data: ConversationCreate,
    request: Request,
    db: Session = Depends(get_db)
):
    """Create a new conversation"""
    user_id = require_auth(request)
    conversation_service = get_conversation_service()
    
    conversation = conversation_service.get_or_create_conversation(
        db, user_id, conv_data.bot_type, vendor_bot_id=conv_data.vendor_bot_id
    )
    
    return ConversationResponse(
        id=conversation.id,
        user_id=conversation.user_id,
        bot_type=conversation.bot_type,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        messages=[MessageResponse.model_validate(m) for m in conversation.messages],
        last_message=MessageResponse.model_validate(conversation.messages[-1]) if conversation.messages else None
    )


@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(
    conversation_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Get a specific conversation with messages"""
    user_id = require_auth(request)
    conversation_service = get_conversation_service()
    
    conversation = conversation_service.get_conversation(db, conversation_id, user_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    return ConversationResponse(
        id=conversation.id,
        user_id=conversation.user_id,
        bot_type=conversation.bot_type,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        messages=[MessageResponse.model_validate(m) for m in conversation.messages],
        last_message=MessageResponse.model_validate(conversation.messages[-1]) if conversation.messages else None
    )


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Delete a conversation"""
    user_id = require_auth(request)
    conversation_service = get_conversation_service()
    
    if not conversation_service.delete_conversation(db, conversation_id, user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )


@router.get("/{conversation_id}/messages", response_model=List[MessageResponse])
def get_messages(
    conversation_id: int,
    request: Request,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get messages for a conversation"""
    user_id = require_auth(request)
    conversation_service = get_conversation_service()
    
    # Verify conversation belongs to user
    conversation = conversation_service.get_conversation(db, conversation_id, user_id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    messages = conversation_service.get_messages(db, conversation_id, limit)
    return [MessageResponse.model_validate(m) for m in messages]


@router.get("/{conversation_id}/messages/new", response_model=List[MessageResponse])
def get_new_messages(
    conversation_id: int,
    after_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Get messages newer than a given message ID (for polling)"""
    user_id = require_auth(request)
    conversation_service = get_conversation_service()

    conversation = conversation_service.get_conversation(db, conversation_id, user_id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )

    from ..models.conversation import Message as MessageModel
    new_messages = db.query(MessageModel).filter(
        MessageModel.conversation_id == conversation_id,
        MessageModel.id > after_id
    ).order_by(MessageModel.created_at.asc()).all()

    return [MessageResponse.model_validate(m) for m in new_messages]
