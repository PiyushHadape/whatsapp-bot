import logging
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from datetime import datetime

from ..database import get_db
from ..schemas.bot import BotMessageRequest, BotMessageResponse, QuickReply
from ..bots.gym_bot import get_gym_bot
from ..bots.restaurant_bot import get_restaurant_bot
from ..bots.grocery_bot import get_grocery_bot
from ..models.vendor import VendorBot, Vendor
from ..models.conversation import Conversation
from .auth import require_auth

router = APIRouter(prefix="/api/bots", tags=["Bots"])
logger = logging.getLogger(__name__)


def _build_response(result: dict) -> BotMessageResponse:
    qr = [QuickReply(label=q["label"], value=q["value"]) for q in result.get("quick_replies", [])]
    return BotMessageResponse(
        success=result['success'],
        message=result['message'],
        intent=result['intent'],
        confidence=result['confidence'],
        entities=result['entities'],
        conversation_id=result['conversation_id'],
        message_id=result['message_id'],
        bot_message_id=result['bot_message_id'],
        timestamp=datetime.utcnow(),
        quick_replies=qr,
    )


def _get_vendor_bot_context(db: Session, vendor_bot_id: int) -> dict:
    """Look up vendor bot config to pass to the bot handler."""
    if not vendor_bot_id:
        return {}
    vbot = db.query(VendorBot).filter(VendorBot.id == vendor_bot_id).first()
    if not vbot:
        return {}
    vendor = db.query(Vendor).filter(Vendor.id == vbot.vendor_id).first()
    return {
        "vendor_bot_id": vbot.id,
        "vendor_bot_name": vbot.bot_name,
        "vendor_bot_greeting": vbot.greeting or "",
        "vendor_bot_description": vbot.description or "",
        "vendor_bot_tone": vbot.tone or "friendly",
        "vendor_business_name": vendor.business_name if vendor else "",
        "vendor_location": vendor.location if vendor else "",
        "vendor_id": vbot.vendor_id,
    }


def _resolve_vendor_context(db: Session, request_data: BotMessageRequest) -> dict:
    """
    Resolve vendor context from EITHER:
      1. vendor_bot_id in the request (first message)
      2. conversation's persisted bot_id/vendor_id (subsequent messages)
    
    The conversation is the source of truth. If vendor_bot_id is in the request
    AND the conversation has a different bot_id, reject the mismatch.
    """
    vendor_ctx = {}
    resolved_bot_id = request_data.vendor_bot_id

    # If conversation_id exists, validate ownership and use persisted vendor scope
    if request_data.conversation_id:
        conv = db.query(Conversation).filter(Conversation.id == request_data.conversation_id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
        if conv.bot_id:
            if resolved_bot_id and resolved_bot_id != conv.bot_id:
                raise HTTPException(
                    status_code=400,
                    detail="vendor_bot_id does not match conversation's bot"
                )
            resolved_bot_id = conv.bot_id

    if resolved_bot_id:
        vendor_ctx = _get_vendor_bot_context(db, resolved_bot_id)

    logger.info(
        f"BOT REQUEST: conv_id={request_data.conversation_id}, "
        f"req_vendor_bot_id={request_data.vendor_bot_id}, "
        f"resolved_bot_id={resolved_bot_id}, "
        f"vendor_id={vendor_ctx.get('vendor_id', 'NONE')}"
    )

    return vendor_ctx


def _process_bot_message(db: Session, user_id: int, request_data: BotMessageRequest, bot_type: str):
    """Unified bot message processing with vendor bot support."""
    # Validate conversation ownership
    if request_data.conversation_id:
        conv = db.query(Conversation).filter(Conversation.id == request_data.conversation_id).first()
        if conv and conv.user_id != user_id:
            raise HTTPException(status_code=403, detail="Conversation does not belong to this user")

    vendor_ctx = _resolve_vendor_context(db, request_data)

    bot_map = {
        "gym": get_gym_bot,
        "restaurant": get_restaurant_bot,
        "grocery": get_grocery_bot,
    }
    bot_factory = bot_map.get(bot_type)
    if not bot_factory:
        raise HTTPException(status_code=400, detail=f"Unknown bot type: {bot_type}")

    bot = bot_factory()
    if vendor_ctx:
        bot._vendor_context = vendor_ctx

    result = bot.process_message(db, user_id, request_data.message, request_data.conversation_id)
    return _build_response(result)


@router.post("/gym/message", response_model=BotMessageResponse)
def gym_bot_message(request_data: BotMessageRequest, request: Request, db: Session = Depends(get_db)):
    user_id = require_auth(request)
    return _process_bot_message(db, user_id, request_data, "gym")


@router.post("/restaurant/message", response_model=BotMessageResponse)
def restaurant_bot_message(request_data: BotMessageRequest, request: Request, db: Session = Depends(get_db)):
    user_id = require_auth(request)
    return _process_bot_message(db, user_id, request_data, "restaurant")


@router.post("/grocery/message", response_model=BotMessageResponse)
def grocery_bot_message(request_data: BotMessageRequest, request: Request, db: Session = Depends(get_db)):
    user_id = require_auth(request)
    return _process_bot_message(db, user_id, request_data, "grocery")


@router.get("/info")
def get_bots_info():
    return {
        "bots": [
            {"id": "gym", "name": "Gym Assistant", "emoji": "🏋️", "description": "Your fitness companion."},
            {"id": "restaurant", "name": "Restaurant Assistant", "emoji": "🍽️", "description": "Order food and reservations."},
            {"id": "grocery", "name": "Grocery Assistant", "emoji": "🛒", "description": "Shop for groceries."},
        ]
    }
