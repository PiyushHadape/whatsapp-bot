from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime, timedelta

from ..database import get_db
from ..models.user import User
from ..models.direct_message import DirectConversation, DirectMessage
from .auth import require_auth

router = APIRouter(prefix="/api/dm", tags=["Direct Messages"])

# ── In-memory typing state (no DB needed) ──
# { "conv_id:user_id": expiry_datetime }
_typing_state: dict = {}


class SendMessageRequest(BaseModel):
    message: str


class DMMessageResponse(BaseModel):
    id: int
    conversation_id: int
    sender_id: int
    sender_username: str
    message: str
    is_read: bool
    created_at: str

    class Config:
        from_attributes = True


class DMConversationResponse(BaseModel):
    id: int
    other_user_id: int
    other_username: str
    last_message: Optional[str] = None
    last_message_time: Optional[str] = None
    unread_count: int = 0
    other_user_online: bool = False
    other_user_last_seen: Optional[str] = None
    other_user_typing: bool = False

    class Config:
        from_attributes = True


class UserSearchResult(BaseModel):
    id: int
    username: str

    class Config:
        from_attributes = True


def _is_online(user: User) -> bool:
    """User is online if last_seen within 30 seconds"""
    if not user.last_seen:
        return False
    return (datetime.utcnow() - user.last_seen).total_seconds() < 30


def _format_last_seen(user: User) -> Optional[str]:
    if not user.last_seen:
        return None
    return user.last_seen.isoformat()


def _is_typing(conv_id: int, user_id: int) -> bool:
    key = f"{conv_id}:{user_id}"
    expiry = _typing_state.get(key)
    if expiry and datetime.utcnow() < expiry:
        return True
    if key in _typing_state:
        del _typing_state[key]
    return False


# ── Heartbeat (updates last_seen) ──
@router.post("/heartbeat")
def heartbeat(request: Request, db: Session = Depends(get_db)):
    user_id = require_auth(request)
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.last_seen = datetime.utcnow()
        db.commit()
    return {"ok": True}


# ── Typing indicator ──
@router.post("/typing/{conv_id}")
def set_typing(conv_id: int, request: Request, db: Session = Depends(get_db)):
    """Signal that current user is typing in a conversation"""
    user_id = require_auth(request)
    _get_conv_or_404(db, conv_id, user_id)
    key = f"{conv_id}:{user_id}"
    _typing_state[key] = datetime.utcnow() + timedelta(seconds=4)
    return {"ok": True}


@router.delete("/typing/{conv_id}")
def clear_typing(conv_id: int, request: Request, db: Session = Depends(get_db)):
    """Clear typing indicator"""
    user_id = require_auth(request)
    key = f"{conv_id}:{user_id}"
    _typing_state.pop(key, None)
    return {"ok": True}


# ── Search users ──
@router.get("/users/search", response_model=List[UserSearchResult])
def search_users(q: str, request: Request, db: Session = Depends(get_db)):
    user_id = require_auth(request)
    query = q.strip().lower()
    if len(query) < 2:
        return []
    users = db.query(User).filter(
        User.username.ilike(f"%{query}%"),
        User.id != user_id,
        User.is_active == True
    ).limit(10).all()
    return [UserSearchResult(id=u.id, username=u.username) for u in users]


# ── List conversations (only those with messages) ──
@router.get("/conversations", response_model=List[DMConversationResponse])
def list_dm_conversations(request: Request, db: Session = Depends(get_db)):
    user_id = require_auth(request)
    convs = db.query(DirectConversation).filter(
        or_(
            DirectConversation.user1_id == user_id,
            DirectConversation.user2_id == user_id
        )
    ).order_by(DirectConversation.updated_at.desc()).all()

    result = []
    for c in convs:
        # Only show conversations that have at least 1 message
        msg_count = db.query(DirectMessage).filter(
            DirectMessage.conversation_id == c.id
        ).count()
        if msg_count == 0:
            continue

        other_id = c.user2_id if c.user1_id == user_id else c.user1_id
        other_user = db.query(User).filter(User.id == other_id).first()
        if not other_user:
            continue

        last_msg = db.query(DirectMessage).filter(
            DirectMessage.conversation_id == c.id
        ).order_by(DirectMessage.created_at.desc()).first()

        unread = db.query(DirectMessage).filter(
            DirectMessage.conversation_id == c.id,
            DirectMessage.sender_id != user_id,
            DirectMessage.is_read == False
        ).count()

        result.append(DMConversationResponse(
            id=c.id,
            other_user_id=other_id,
            other_username=other_user.username,
            last_message=last_msg.message if last_msg else None,
            last_message_time=last_msg.created_at.isoformat() if last_msg else None,
            unread_count=unread,
            other_user_online=_is_online(other_user),
            other_user_last_seen=_format_last_seen(other_user),
            other_user_typing=_is_typing(c.id, other_id),
        ))
    return result


# ── Get or create conversation ──
@router.post("/conversations/{other_user_id}", response_model=DMConversationResponse)
def get_or_create_dm(other_user_id: int, request: Request, db: Session = Depends(get_db)):
    user_id = require_auth(request)
    if other_user_id == user_id:
        raise HTTPException(status_code=400, detail="Cannot message yourself")

    other_user = db.query(User).filter(User.id == other_user_id).first()
    if not other_user:
        raise HTTPException(status_code=404, detail="User not found")

    conv = db.query(DirectConversation).filter(
        or_(
            and_(DirectConversation.user1_id == user_id, DirectConversation.user2_id == other_user_id),
            and_(DirectConversation.user1_id == other_user_id, DirectConversation.user2_id == user_id),
        )
    ).first()

    if not conv:
        conv = DirectConversation(
            user1_id=user_id,
            user2_id=other_user_id,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

    last_msg = db.query(DirectMessage).filter(
        DirectMessage.conversation_id == conv.id
    ).order_by(DirectMessage.created_at.desc()).first()

    return DMConversationResponse(
        id=conv.id,
        other_user_id=other_user_id,
        other_username=other_user.username,
        last_message=last_msg.message if last_msg else None,
        last_message_time=last_msg.created_at.isoformat() if last_msg else None,
        unread_count=0,
        other_user_online=_is_online(other_user),
        other_user_last_seen=_format_last_seen(other_user),
        other_user_typing=False,
    )


# ── Get messages ──
@router.get("/conversations/{conv_id}/messages", response_model=List[DMMessageResponse])
def get_dm_messages(conv_id: int, request: Request, db: Session = Depends(get_db)):
    user_id = require_auth(request)
    _get_conv_or_404(db, conv_id, user_id)

    db.query(DirectMessage).filter(
        DirectMessage.conversation_id == conv_id,
        DirectMessage.sender_id != user_id,
        DirectMessage.is_read == False
    ).update({"is_read": True})
    db.commit()

    msgs = db.query(DirectMessage).filter(
        DirectMessage.conversation_id == conv_id
    ).order_by(DirectMessage.created_at.asc()).limit(200).all()

    return [_msg_to_response(m) for m in msgs]


# ── Send message ──
@router.post("/conversations/{conv_id}/messages", response_model=DMMessageResponse)
def send_dm(conv_id: int, body: SendMessageRequest, request: Request, db: Session = Depends(get_db)):
    user_id = require_auth(request)
    if not body.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    conv = _get_conv_or_404(db, conv_id, user_id)

    msg = DirectMessage(
        conversation_id=conv_id,
        sender_id=user_id,
        message=body.message.strip(),
        is_read=False,
        created_at=datetime.utcnow()
    )
    db.add(msg)
    conv.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(msg)

    # Clear typing indicator after sending
    _typing_state.pop(f"{conv_id}:{user_id}", None)

    return _msg_to_response(msg)


# ── Poll new messages ──
@router.get("/conversations/{conv_id}/messages/new", response_model=List[DMMessageResponse])
def get_new_dm_messages(conv_id: int, after_id: int, request: Request, db: Session = Depends(get_db)):
    user_id = require_auth(request)
    _get_conv_or_404(db, conv_id, user_id)

    db.query(DirectMessage).filter(
        DirectMessage.conversation_id == conv_id,
        DirectMessage.sender_id != user_id,
        DirectMessage.is_read == False,
        DirectMessage.id > after_id
    ).update({"is_read": True})
    db.commit()

    msgs = db.query(DirectMessage).filter(
        DirectMessage.conversation_id == conv_id,
        DirectMessage.id > after_id
    ).order_by(DirectMessage.created_at.asc()).all()

    return [_msg_to_response(m) for m in msgs]


# ── Get status of other user in a conversation ──
@router.get("/conversations/{conv_id}/status")
def get_dm_status(conv_id: int, request: Request, db: Session = Depends(get_db)):
    """Get online/typing status of other user + read receipt updates"""
    user_id = require_auth(request)
    conv = _get_conv_or_404(db, conv_id, user_id)
    other_id = conv.user2_id if conv.user1_id == user_id else conv.user1_id
    other_user = db.query(User).filter(User.id == other_id).first()

    # Get IDs of my messages that have been read by the other user
    read_message_ids = [m.id for m in db.query(DirectMessage).filter(
        DirectMessage.conversation_id == conv_id,
        DirectMessage.sender_id == user_id,
        DirectMessage.is_read == True
    ).all()]

    if not other_user:
        return {"online": False, "typing": False, "last_seen": None, "read_message_ids": []}
    return {
        "online": _is_online(other_user),
        "typing": _is_typing(conv_id, other_id),
        "last_seen": _format_last_seen(other_user),
        "read_message_ids": read_message_ids,
    }


# ── Helpers ──
def _get_conv_or_404(db, conv_id, user_id):
    conv = db.query(DirectConversation).filter(
        DirectConversation.id == conv_id,
        or_(DirectConversation.user1_id == user_id, DirectConversation.user2_id == user_id)
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv


def _msg_to_response(msg):
    return DMMessageResponse(
        id=msg.id,
        conversation_id=msg.conversation_id,
        sender_id=msg.sender_id,
        sender_username=msg.sender.username if msg.sender else "Unknown",
        message=msg.message,
        is_read=msg.is_read,
        created_at=msg.created_at.isoformat() if msg.created_at else "",
    )
