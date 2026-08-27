"""Vendor registration, login, bot creation, deployment, and management."""
from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from sqlalchemy.orm import Session
from typing import Optional, List
from pydantic import BaseModel, EmailStr, field_validator
from passlib.context import CryptContext
from datetime import datetime
import re

from ..database import get_db
from ..models.vendor import Vendor, VendorBot

router = APIRouter(prefix="/api/vendors", tags=["Vendor Management"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
_vendor_sessions: dict = {}

# ── Schemas ──────────────────────────────────────────────────────────────────

VALID_CATEGORIES = ["gym", "restaurant", "grocery"]

class VendorRegister(BaseModel):
    business_name: str
    owner_name: str
    email: EmailStr
    password: str
    confirm_password: str
    category: str
    phone: str = ""
    location: str = ""

    @field_validator("business_name")
    @classmethod
    def val_bname(cls, v):
        if len(v.strip()) < 2: raise ValueError("Business name is required")
        return v.strip()

    @field_validator("owner_name")
    @classmethod
    def val_oname(cls, v):
        if len(v.strip()) < 2: raise ValueError("Owner name is required")
        return v.strip()

    @field_validator("password")
    @classmethod
    def val_pw(cls, v):
        if len(v) < 8: raise ValueError("Password must be at least 8 characters")
        if not re.search(r"[A-Z]", v): raise ValueError("Password needs an uppercase letter")
        if not re.search(r"[a-z]", v): raise ValueError("Password needs a lowercase letter")
        if not re.search(r"[0-9]", v): raise ValueError("Password needs a number")
        return v

    @field_validator("confirm_password")
    @classmethod
    def val_cpw(cls, v, info):
        if "password" in info.data and v != info.data["password"]:
            raise ValueError("Passwords do not match")
        return v

    @field_validator("category")
    @classmethod
    def val_cat(cls, v):
        if v.lower() not in VALID_CATEGORIES:
            raise ValueError(f"Category must be one of: {', '.join(VALID_CATEGORIES)}")
        return v.lower()

class VendorLogin(BaseModel):
    email: str
    password: str

class BotCreate(BaseModel):
    bot_name: str
    description: str = ""
    greeting: str = ""
    tone: str = "friendly"
    language: str = "English"
    profile_photo_url: str = ""

    @field_validator("bot_name")
    @classmethod
    def val_name(cls, v):
        if len(v.strip()) < 2: raise ValueError("Bot name is required")
        return v.strip()

class BotUpdate(BaseModel):
    bot_name: Optional[str] = None
    description: Optional[str] = None
    greeting: Optional[str] = None
    tone: Optional[str] = None
    language: Optional[str] = None
    profile_photo_url: Optional[str] = None

# ── Auth helpers ─────────────────────────────────────────────────────────────

def _get_vendor_id(request: Request) -> Optional[int]:
    sid = request.cookies.get("vendor_session_id")
    # Check new sessions first, then old vendor router sessions
    if sid and sid in _vendor_sessions:
        return _vendor_sessions[sid]
    # Also check old vendor router's sessions for backward compat
    from .vendor import _vendor_sessions as old_sessions
    if sid and sid in old_sessions:
        return old_sessions[sid]
    return None

def _require_vendor(request: Request) -> int:
    vid = _get_vendor_id(request)
    if not vid:
        raise HTTPException(status_code=401, detail="Vendor not authenticated")
    return vid

# ── Vendor Registration & Login ──────────────────────────────────────────────

@router.post("/register", status_code=201)
def register_vendor(data: VendorRegister, response: Response, db: Session = Depends(get_db)):
    if db.query(Vendor).filter(Vendor.email == data.email.lower()).first():
        raise HTTPException(400, "Email already registered")

    vendor = Vendor(
        business_name=data.business_name,
        owner_name=data.owner_name,
        email=data.email.lower(),
        password_hash=pwd_context.hash(data.password),
        category=data.category,
        phone=data.phone,
        location=data.location,
        status="active",
        is_active=True,
        username=data.email.lower(),
        name=data.business_name,
        vendor_type=data.category,
    )
    db.add(vendor)
    db.commit()
    db.refresh(vendor)

    # Auto-login after registration
    import uuid
    sid = str(uuid.uuid4())
    _vendor_sessions[sid] = vendor.id
    response.set_cookie(key="vendor_session_id", value=sid, httponly=True, samesite="lax", max_age=86400*7)

    return {
        "success": True,
        "vendor_id": vendor.id,
        "message": "Vendor registered successfully",
        "vendor": {
            "id": vendor.id,
            "business_name": vendor.business_name,
            "owner_name": vendor.owner_name,
            "category": vendor.category,
        }
    }


@router.post("/login")
def login_vendor(data: VendorLogin, response: Response, db: Session = Depends(get_db)):
    vendor = db.query(Vendor).filter(Vendor.email == data.email.lower()).first()
    # Fallback: try username for legacy vendors
    if not vendor:
        vendor = db.query(Vendor).filter(Vendor.username == data.email.lower()).first()
    if not vendor or not pwd_context.verify(data.password, vendor.password_hash):
        raise HTTPException(401, "Invalid credentials")
    if not vendor.is_active:
        raise HTTPException(403, "Account suspended")

    import uuid
    sid = str(uuid.uuid4())
    _vendor_sessions[sid] = vendor.id
    response.set_cookie(key="vendor_session_id", value=sid, httponly=True, samesite="lax", max_age=86400*7)

    return {
        "success": True,
        "vendor": {
            "id": vendor.id,
            "business_name": vendor.business_name or vendor.name,
            "owner_name": vendor.owner_name or "",
            "email": vendor.email or "",
            "category": vendor.category or vendor.vendor_type,
            "phone": vendor.phone or "",
            "location": vendor.location or "",
            "vendor_type": vendor.category or vendor.vendor_type,
        }
    }


@router.get("/me")
def get_vendor_me(request: Request, db: Session = Depends(get_db)):
    vid = _require_vendor(request)
    v = db.query(Vendor).filter(Vendor.id == vid).first()
    if not v: raise HTTPException(404, "Vendor not found")
    return {
        "id": v.id,
        "business_name": v.business_name or v.name,
        "owner_name": v.owner_name or "",
        "email": v.email or "",
        "category": v.category or v.vendor_type,
        "phone": v.phone or "",
        "location": v.location or "",
        "vendor_type": v.category or v.vendor_type,
    }


@router.post("/logout")
def logout_vendor(request: Request, response: Response):
    sid = request.cookies.get("vendor_session_id")
    _vendor_sessions.pop(sid, None)
    response.delete_cookie("vendor_session_id")
    return {"success": True}

# ── Analytics ────────────────────────────────────────────────────────────────

@router.get("/analytics")
def vendor_analytics(request: Request, db: Session = Depends(get_db)):
    """Full vendor analytics dashboard data"""
    vid = _require_vendor(request)
    v = db.query(Vendor).filter(Vendor.id == vid).first()
    if not v: raise HTTPException(404, "Vendor not found")

    cat = v.category or v.vendor_type
    from ..models.vendor import VendorBot
    bots = db.query(VendorBot).filter(VendorBot.vendor_id == vid).all()
    bot_list = [{"id": b.id, "name": b.bot_name, "status": b.status, "category": b.category,
                 "deployed_at": b.deployed_at.isoformat() if b.deployed_at else None} for b in bots]

    analytics: dict = {
        "vendor": {
            "id": v.id, "business_name": v.business_name or v.name,
            "owner_name": v.owner_name or "", "category": cat,
            "location": v.location or "", "phone": v.phone or "",
        },
        "bots": bot_list,
        "bots_count": len(bots),
        "active_bots": sum(1 for b in bots if b.status == "active"),
    }

    if cat == "grocery":
        from ..models.grocery import GroceryProduct, GroceryCategory, GroceryOrder
        from sqlalchemy import func
        products = db.query(GroceryProduct).filter(GroceryProduct.vendor_id == vid).all()
        categories = db.query(GroceryCategory).filter(GroceryCategory.vendor_id == vid).all()
        orders = db.query(GroceryOrder).filter(GroceryOrder.vendor_id == vid).all()
        revenue = sum(o.total_amount for o in orders if o.status not in ('cancelled', 'pending'))
        # Products by category
        cat_counts = {}
        for p in products:
            cn = p.category.name if p.category else "Uncategorized"
            cat_counts[cn] = cat_counts.get(cn, 0) + 1
        # Best selling: count how many times each product appears in order items
        from ..models.grocery import GroceryOrderItem
        best = db.query(GroceryOrderItem.product_id, func.sum(GroceryOrderItem.quantity).label("total_qty")
            ).join(GroceryOrder).filter(GroceryOrder.vendor_id == vid
            ).group_by(GroceryOrderItem.product_id).order_by(func.sum(GroceryOrderItem.quantity).desc()).limit(5).all()
        best_selling = []
        for pid, qty in best:
            prod = db.query(GroceryProduct).filter(GroceryProduct.id == pid).first()
            if prod: best_selling.append({"name": prod.name, "total_sold": float(qty), "unit": prod.unit, "price": prod.price})
        analytics.update({
            "total_products": len(products),
            "total_categories": len(categories),
            "products_by_category": cat_counts,
            "total_orders": len(orders),
            "pending_orders": sum(1 for o in orders if o.status in ('pending_vendor', 'confirmed')),
            "completed_orders": sum(1 for o in orders if o.status == 'delivered'),
            "cancelled_orders": sum(1 for o in orders if o.status == 'cancelled'),
            "total_revenue": revenue,
            "best_selling": best_selling,
        })

    elif cat == "restaurant":
        from ..models.restaurant import RestaurantMenuItem, RestaurantCategory, RestaurantOrder
        from sqlalchemy import func
        items = db.query(RestaurantMenuItem).filter(RestaurantMenuItem.vendor_id == vid).all()
        categories = db.query(RestaurantCategory).filter(RestaurantCategory.vendor_id == vid).all()
        orders = db.query(RestaurantOrder).filter(RestaurantOrder.vendor_id == vid).all()
        revenue = sum(o.total_amount for o in orders if o.status not in ('cancelled', 'pending'))
        cat_counts = {}
        for item in items:
            cn = item.category.name if item.category else "Uncategorized"
            cat_counts[cn] = cat_counts.get(cn, 0) + 1
        from ..models.restaurant import RestaurantOrderItem
        best = db.query(RestaurantOrderItem.menu_item_id, func.sum(RestaurantOrderItem.quantity).label("total_qty")
            ).join(RestaurantOrder).filter(RestaurantOrder.vendor_id == vid
            ).group_by(RestaurantOrderItem.menu_item_id).order_by(func.sum(RestaurantOrderItem.quantity).desc()).limit(5).all()
        best_selling = []
        for mid, qty in best:
            mi = db.query(RestaurantMenuItem).filter(RestaurantMenuItem.id == mid).first()
            if mi: best_selling.append({"name": mi.name, "total_sold": int(qty), "price": mi.price})
        analytics.update({
            "total_products": len(items), "total_categories": len(categories),
            "products_by_category": cat_counts,
            "total_orders": len(orders),
            "pending_orders": sum(1 for o in orders if o.status in ('pending_vendor', 'confirmed')),
            "completed_orders": sum(1 for o in orders if o.status == 'delivered'),
            "cancelled_orders": sum(1 for o in orders if o.status == 'cancelled'),
            "total_revenue": revenue, "best_selling": best_selling,
        })

    elif cat == "gym":
        from ..models.gym import GymMembershipPlan, GymTrainer
        plans = db.query(GymMembershipPlan).filter(GymMembershipPlan.vendor_id == vid).all()
        trainers = db.query(GymTrainer).filter(GymTrainer.vendor_id == vid).all()
        analytics.update({
            "total_products": len(plans), "total_trainers": len(trainers),
            "products_by_category": {"Membership Plans": len(plans), "Trainers": len(trainers)},
            "total_orders": 0, "total_revenue": 0, "best_selling": [],
        })

    return analytics

# ── Bot CRUD ─────────────────────────────────────────────────────────────────

@router.post("/bots", status_code=201)
def create_bot(data: BotCreate, request: Request, db: Session = Depends(get_db)):
    vid = _require_vendor(request)
    vendor = db.query(Vendor).filter(Vendor.id == vid).first()
    if not vendor: raise HTTPException(404, "Vendor not found")

    bot = VendorBot(
        vendor_id=vid,
        bot_name=data.bot_name,
        description=data.description,
        category=vendor.category or vendor.vendor_type,
        greeting=data.greeting,
        tone=data.tone,
        language=data.language,
        profile_photo_url=data.profile_photo_url,
        status="draft",
    )
    db.add(bot)
    db.commit()
    db.refresh(bot)
    return {"success": True, "bot": _bot_dict(bot, vendor)}


@router.get("/bots")
def list_vendor_bots(request: Request, db: Session = Depends(get_db)):
    vid = _require_vendor(request)
    vendor = db.query(Vendor).filter(Vendor.id == vid).first()
    bots = db.query(VendorBot).filter(VendorBot.vendor_id == vid).order_by(VendorBot.created_at.desc()).all()
    return [_bot_dict(b, vendor) for b in bots]


@router.get("/bots/{bot_id}")
def get_vendor_bot(bot_id: int, request: Request, db: Session = Depends(get_db)):
    vid = _require_vendor(request)
    bot = db.query(VendorBot).filter(VendorBot.id == bot_id, VendorBot.vendor_id == vid).first()
    if not bot: raise HTTPException(404, "Bot not found")
    vendor = db.query(Vendor).filter(Vendor.id == vid).first()
    return _bot_dict(bot, vendor)


@router.put("/bots/{bot_id}")
def update_vendor_bot(bot_id: int, data: BotUpdate, request: Request, db: Session = Depends(get_db)):
    vid = _require_vendor(request)
    bot = db.query(VendorBot).filter(VendorBot.id == bot_id, VendorBot.vendor_id == vid).first()
    if not bot: raise HTTPException(404, "Bot not found")
    for field, val in data.model_dump(exclude_none=True).items():
        setattr(bot, field, val)
    bot.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(bot)
    vendor = db.query(Vendor).filter(Vendor.id == vid).first()
    return {"success": True, "bot": _bot_dict(bot, vendor)}


@router.post("/bots/{bot_id}/deploy")
def deploy_bot(bot_id: int, request: Request, db: Session = Depends(get_db)):
    vid = _require_vendor(request)
    bot = db.query(VendorBot).filter(VendorBot.id == bot_id, VendorBot.vendor_id == vid).first()
    if not bot: raise HTTPException(404, "Bot not found")
    if not bot.bot_name: raise HTTPException(400, "Bot name is required before deployment")
    bot.status = "active"
    bot.deployed_at = datetime.utcnow()
    bot.updated_at = datetime.utcnow()
    db.commit()
    return {"success": True, "message": "Bot deployed successfully. It is now available to users."}


@router.post("/bots/{bot_id}/deactivate")
def deactivate_bot(bot_id: int, request: Request, db: Session = Depends(get_db)):
    vid = _require_vendor(request)
    bot = db.query(VendorBot).filter(VendorBot.id == bot_id, VendorBot.vendor_id == vid).first()
    if not bot: raise HTTPException(404, "Bot not found")
    bot.status = "inactive"
    bot.updated_at = datetime.utcnow()
    db.commit()
    return {"success": True, "message": "Bot deactivated."}


class BotTestRequest(BaseModel):
    message: str = "hello"

@router.post("/bots/{bot_id}/test")
def test_bot(bot_id: int, body: BotTestRequest, request: Request, db: Session = Depends(get_db)):
    """Test a bot with a sample message — returns detailed debug info"""
    vid = _require_vendor(request)
    bot = db.query(VendorBot).filter(VendorBot.id == bot_id, VendorBot.vendor_id == vid).first()
    if not bot: raise HTTPException(404, "Bot not found")
    vendor = db.query(Vendor).filter(Vendor.id == vid).first()

    from ..routers.bots import _get_vendor_bot_context
    vendor_ctx = _get_vendor_bot_context(db, bot_id)

    from ..ai.intent_engine import get_intent_engine
    from ..ai.entity_extractor import get_entity_extractor
    from ..ai.language_utils import detect_language, normalize_message_for_intent
    engine = get_intent_engine()
    extractor = get_entity_extractor()

    test_message = body.message
    detected_lang = detect_language(test_message)
    normalized = normalize_message_for_intent(test_message)

    intent, confidence = engine.detect_intent(normalized, bot.category)
    entities = extractor.extract(normalized, intent, bot.category)

    # Determine if this would be an action or AI-direct
    from ..bots.base_bot import _ACTION_INTENTS
    is_action = intent in _ACTION_INTENTS
    mode = "BACKEND (action)" if is_action or confidence >= 0.7 else "AI-DIRECT (low confidence)" if confidence >= 0.4 else "FALLBACK (very low confidence)"

    return {
        "bot_name": bot.bot_name,
        "category": bot.category,
        "status": bot.status,
        "greeting": bot.greeting or "(default)",
        "tone": bot.tone or "friendly",
        "vendor_name": vendor.business_name if vendor else "",
        "test_message": test_message,
        "normalized_message": normalized,
        "detected_language": detected_lang,
        "detected_intent": intent,
        "confidence": round(confidence, 3),
        "confidence_pct": f"{round(confidence * 100, 1)}%",
        "is_action_intent": is_action,
        "processing_mode": mode,
        "entities": entities,
    }


def _bot_dict(bot: VendorBot, vendor: Vendor = None) -> dict:
    return {
        "id": bot.id,
        "vendor_id": bot.vendor_id,
        "bot_name": bot.bot_name,
        "profile_photo_url": bot.profile_photo_url,
        "description": bot.description,
        "category": bot.category,
        "greeting": bot.greeting,
        "tone": bot.tone,
        "language": bot.language,
        "status": bot.status,
        "deployed_at": bot.deployed_at.isoformat() if bot.deployed_at else None,
        "created_at": bot.created_at.isoformat() if bot.created_at else None,
        "business_name": vendor.business_name if vendor else "",
        "location": vendor.location if vendor else "",
    }

# ── Public Bot Discovery (for users) ────────────────────────────────────────

@router.get("/public/bots")
def discover_bots(q: str = "", category: str = "", db: Session = Depends(get_db)):
    """Search active bots — accessible to authenticated users."""
    query = db.query(VendorBot).filter(VendorBot.status == "active")
    if category:
        query = query.filter(VendorBot.category == category.lower())
    if q:
        search = f"%{q.lower()}%"
        query = query.filter(
            (VendorBot.bot_name.ilike(search)) |
            (VendorBot.description.ilike(search)) |
            (VendorBot.category.ilike(search))
        )
    bots = query.order_by(VendorBot.deployed_at.desc()).limit(50).all()

    results = []
    for b in bots:
        vendor = db.query(Vendor).filter(Vendor.id == b.vendor_id).first()
        results.append(_bot_dict(b, vendor))
    return results


@router.get("/public/bots/{bot_id}")
def get_public_bot(bot_id: int, db: Session = Depends(get_db)):
    bot = db.query(VendorBot).filter(VendorBot.id == bot_id, VendorBot.status == "active").first()
    if not bot: raise HTTPException(404, "Bot not found")
    vendor = db.query(Vendor).filter(Vendor.id == bot.vendor_id).first()
    return _bot_dict(bot, vendor)
