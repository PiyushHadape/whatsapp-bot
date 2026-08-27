from typing import Optional, Tuple, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from passlib.context import CryptContext
from datetime import datetime, date

from ..models.vendor import Vendor
from ..models.gym import GymMember, GymMembership, GymMembershipPlan
from ..models.restaurant import RestaurantOrder, RestaurantOrderItem, RestaurantReservation, RestaurantMenuItem
from ..models.grocery import GroceryOrder, GroceryOrderItem, GroceryProduct
from ..models.conversation import Conversation, Message
from ..models.user import User
from ..utils.currency import format_inr

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _build_status_message(bot_type: str, order_id: int, new_status: str,
                          vendor_message: str = None, order=None) -> str:
    """Build a clean bot message for the user based on vendor action."""
    emoji = {
        'confirmed': '✅', 'preparing': '🍳', 'processing': '📦',
        'ready': '✅', 'shipped': '🚚', 'delivered': '🎉', 'cancelled': '❌'
    }
    e = emoji.get(new_status, '📋')

    vendor_label = {
        'restaurant': 'the restaurant',
        'grocery': 'the store',
        'gym': 'the gym admin',
    }.get(bot_type, 'the vendor')

    if new_status == 'confirmed':
        msg = (
            f"{e} Great news! Your order #{order_id} has been confirmed by {vendor_label}!\n\n"
            f"Your order is now being processed and will be with you soon."
        )
    elif new_status == 'preparing':
        msg = f"{e} Your order #{order_id} is now being prepared! Sit tight, delicious food is on the way."
    elif new_status == 'processing':
        msg = f"{e} Your order #{order_id} is now being packed and processed for delivery!"
    elif new_status == 'ready':
        msg = f"{e} Your order #{order_id} is ready for pickup/delivery!"
    elif new_status == 'shipped':
        msg = f"{e} Your order #{order_id} has been shipped! It will arrive on time."
    elif new_status == 'delivered':
        msg = f"{e} Your order #{order_id} has been delivered! Enjoy and thank you for ordering."
    elif new_status == 'cancelled':
        msg = (
            f"{e} Unfortunately, your order #{order_id} has been cancelled by {vendor_label}.\n\n"
            f"Please contact {vendor_label} for more details or try placing a new order."
        )
    else:
        msg = f"{e} Your order #{order_id} status has been updated to: {new_status}."

    if order and hasattr(order, 'total_amount'):
        msg += f"\n💰 Order Total: {format_inr(order.total_amount)}"

    if vendor_message:
        msg += f"\n\n💬 Message from {vendor_label}:\n\"{vendor_message}\""

    return msg


def _push_bot_message(db: Session, user_id: int, bot_type: str, text: str, vendor_id: int = None):
    """Insert a bot message directly into the user's conversation for a specific vendor."""
    query = db.query(Conversation).filter(
        Conversation.user_id == user_id,
        Conversation.bot_type == bot_type
    )
    if vendor_id:
        query = query.filter(Conversation.vendor_id == vendor_id)
    conversation = query.order_by(Conversation.updated_at.desc()).first()

    if not conversation:
        conversation = Conversation(
            user_id=user_id,
            bot_type=bot_type,
            vendor_id=vendor_id,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(conversation)
        db.flush()

    msg = Message(
        conversation_id=conversation.id,
        sender='bot',
        message=text,
        intent='vendor_notification',
        confidence=100,
        created_at=datetime.utcnow()
    )
    db.add(msg)
    conversation.updated_at = datetime.utcnow()
    db.flush()


class VendorService:
    def authenticate(self, db: Session, username: str, password: str) -> Tuple[Optional[Vendor], Optional[str]]:
        vendor = db.query(Vendor).filter(Vendor.username == username.lower().strip()).first()
        if not vendor:
            return None, "Invalid vendor credentials"
        if not pwd_context.verify(password, vendor.password_hash):
            return None, "Invalid vendor credentials"
        if not vendor.is_active:
            return None, "Vendor account is deactivated"
        return vendor, None

    def get_vendor_by_id(self, db: Session, vendor_id: int) -> Optional[Vendor]:
        return db.query(Vendor).filter(Vendor.id == vendor_id).first()

    # ── GYM VENDOR ──
    def get_gym_dashboard(self, db: Session, vendor_id: int = None) -> Dict[str, Any]:
        total_members = db.query(GymMember).count()
        active_members = db.query(GymMember).filter(
            GymMember.is_active == True, GymMember.membership_end >= date.today()
        ).count()
        expired_members = db.query(GymMember).filter(GymMember.membership_end < date.today()).count()
        total_revenue = db.query(func.sum(GymMembership.amount_paid)).scalar() or 0

        members = db.query(GymMember).order_by(GymMember.created_at.desc()).limit(50).all()
        member_list = []
        for m in members:
            user = db.query(User).filter(User.id == m.user_id).first()
            plan = db.query(GymMembershipPlan).filter(GymMembershipPlan.id == m.membership_plan_id).first()
            member_list.append({
                "id": m.id,
                "user": user.username if user else "Unknown",
                "email": user.email if user else "",
                "plan": plan.name if plan else "N/A",
                "start": m.membership_start.isoformat() if m.membership_start else None,
                "end": m.membership_end.isoformat() if m.membership_end else None,
                "is_active": m.is_active and (m.membership_end >= date.today() if m.membership_end else False),
                "goal": m.fitness_goal,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            })

        recent_payments = db.query(GymMembership).order_by(GymMembership.created_at.desc()).limit(20).all()
        payment_list = []
        for p in recent_payments:
            plan = db.query(GymMembershipPlan).filter(GymMembershipPlan.id == p.plan_id).first()
            member = db.query(GymMember).filter(GymMember.id == p.member_id).first()
            user = db.query(User).filter(User.id == member.user_id).first() if member else None
            payment_list.append({
                "id": p.id,
                "user": user.username if user else "Unknown",
                "plan": plan.name if plan else "N/A",
                "amount": p.amount_paid,
                "status": p.payment_status,
                "date": p.created_at.isoformat() if p.created_at else None,
            })

        return {
            "stats": {
                "total_members": total_members,
                "active_members": active_members,
                "expired_members": expired_members,
                "total_revenue": total_revenue,
            },
            "members": member_list,
            "payments": payment_list,
        }

    # ── RESTAURANT VENDOR ──
    # Statuses visible to vendor (NOT 'pending' — that's just a cart)
    _VENDOR_VISIBLE = ["pending_vendor", "confirmed", "preparing", "ready", "delivered", "cancelled"]

    def get_restaurant_dashboard(self, db: Session, vendor_id: int = None) -> Dict[str, Any]:
        def _vf(q):
            """Apply vendor filter if vendor_id is set"""
            if vendor_id:
                return q.filter(RestaurantOrder.vendor_id == vendor_id)
            return q

        total_orders = _vf(db.query(RestaurantOrder).filter(
            RestaurantOrder.status.in_(self._VENDOR_VISIBLE)
        )).count()
        pending_orders = _vf(db.query(RestaurantOrder).filter(
            RestaurantOrder.status.in_(["pending_vendor"])
        )).count()
        completed_orders = _vf(db.query(RestaurantOrder).filter(RestaurantOrder.status == "delivered")).count()
        total_revenue = _vf(db.query(func.sum(RestaurantOrder.total_amount)).filter(
            RestaurantOrder.status.in_(["confirmed", "preparing", "ready", "delivered"])
        )).scalar() or 0
        total_reservations = db.query(RestaurantReservation).filter(
            RestaurantReservation.reservation_date >= date.today()
        ).count()

        orders = _vf(db.query(RestaurantOrder).filter(
            RestaurantOrder.status.in_(self._VENDOR_VISIBLE)
        )).order_by(RestaurantOrder.created_at.desc()).limit(50).all()
        order_list = []
        for o in orders:
            user = db.query(User).filter(User.id == o.user_id).first()
            items = []
            for oi in o.items:
                mi = db.query(RestaurantMenuItem).filter(RestaurantMenuItem.id == oi.menu_item_id).first()
                items.append({
                    "name": mi.name if mi else "Unknown",
                    "quantity": oi.quantity,
                    "price": oi.unit_price,
                })
            order_list.append({
                "id": o.id,
                "user": user.username if user else "Unknown",
                "email": user.email if user else "",
                "user_id": o.user_id,
                "status": o.status,
                "type": o.order_type,
                "total": o.total_amount,
                "items": items,
                "created_at": o.created_at.isoformat() if o.created_at else None,
            })

        reservations = db.query(RestaurantReservation).filter(
            RestaurantReservation.reservation_date >= date.today()
        ).order_by(RestaurantReservation.reservation_date).limit(20).all()
        res_list = []
        for r in reservations:
            user = db.query(User).filter(User.id == r.user_id).first()
            res_list.append({
                "id": r.id,
                "user": user.username if user else "Unknown",
                "date": r.reservation_date.isoformat(),
                "time": r.reservation_time,
                "party_size": r.party_size,
                "status": r.status,
            })

        return {
            "stats": {
                "total_orders": total_orders,
                "pending_orders": pending_orders,
                "completed_orders": completed_orders,
                "total_revenue": total_revenue,
                "upcoming_reservations": total_reservations,
            },
            "orders": order_list,
            "reservations": res_list,
        }

    def update_restaurant_order_status(self, db: Session, order_id: int, status: str,
                                       vendor_id: int, vendor_message: str = None) -> Dict[str, Any]:
        order = db.query(RestaurantOrder).filter(RestaurantOrder.id == order_id).first()
        if not order:
            return {"success": False, "message": "Order not found"}
        order.status = status
        order.updated_at = datetime.utcnow()

        # Push bot message directly into user's conversation
        bot_msg = _build_status_message('restaurant', order_id, status, vendor_message, order)
        _push_bot_message(db, order.user_id, 'restaurant', bot_msg, vendor_id=order.vendor_id)

        db.commit()
        return {"success": True, "message": f"Order #{order_id} updated to {status}"}

    # ── GROCERY VENDOR ──
    _GROCERY_VENDOR_VISIBLE = ["pending_vendor", "confirmed", "processing", "shipped", "delivered", "cancelled"]

    def get_grocery_dashboard(self, db: Session, vendor_id: int = None) -> Dict[str, Any]:
        def _vf(q):
            if vendor_id:
                return q.filter(GroceryOrder.vendor_id == vendor_id)
            return q

        total_orders = _vf(db.query(GroceryOrder).filter(
            GroceryOrder.status.in_(self._GROCERY_VENDOR_VISIBLE)
        )).count()
        pending_orders = _vf(db.query(GroceryOrder).filter(
            GroceryOrder.status.in_(["pending_vendor"])
        )).count()
        completed_orders = _vf(db.query(GroceryOrder).filter(GroceryOrder.status == "delivered")).count()
        total_revenue = _vf(db.query(func.sum(GroceryOrder.total_amount)).filter(
            GroceryOrder.status.in_(["confirmed", "processing", "shipped", "delivered"])
        )).scalar() or 0

        orders = _vf(db.query(GroceryOrder).filter(
            GroceryOrder.status.in_(self._GROCERY_VENDOR_VISIBLE)
        )).order_by(GroceryOrder.created_at.desc()).limit(50).all()
        order_list = []
        for o in orders:
            user = db.query(User).filter(User.id == o.user_id).first()
            items = []
            for oi in o.items:
                prod = db.query(GroceryProduct).filter(GroceryProduct.id == oi.product_id).first()
                items.append({
                    "name": prod.name if prod else "Unknown",
                    "quantity": oi.quantity,
                    "unit": prod.unit if prod else "",
                    "price": oi.unit_price,
                })
            order_list.append({
                "id": o.id,
                "user": user.username if user else "Unknown",
                "email": user.email if user else "",
                "user_id": o.user_id,
                "status": o.status,
                "total": o.total_amount,
                "items": items,
                "created_at": o.created_at.isoformat() if o.created_at else None,
            })

        low_stock = db.query(GroceryProduct).filter(
            GroceryProduct.stock_quantity <= 10, GroceryProduct.is_available == True
        ).all()
        low_stock_list = [{"id": p.id, "name": p.name, "stock": p.stock_quantity, "unit": p.unit} for p in low_stock]

        return {
            "stats": {
                "total_orders": total_orders,
                "pending_orders": pending_orders,
                "completed_orders": completed_orders,
                "total_revenue": total_revenue,
                "low_stock_items": len(low_stock_list),
            },
            "orders": order_list,
            "low_stock": low_stock_list,
        }

    def update_grocery_order_status(self, db: Session, order_id: int, status: str,
                                     vendor_id: int, vendor_message: str = None) -> Dict[str, Any]:
        order = db.query(GroceryOrder).filter(GroceryOrder.id == order_id).first()
        if not order:
            return {"success": False, "message": "Order not found"}
        order.status = status
        order.updated_at = datetime.utcnow()

        bot_msg = _build_status_message('grocery', order_id, status, vendor_message, order)
        _push_bot_message(db, order.user_id, 'grocery', bot_msg, vendor_id=order.vendor_id)

        db.commit()
        return {"success": True, "message": f"Order #{order_id} updated to {status}"}


_vendor_service = None

def get_vendor_service() -> VendorService:
    global _vendor_service
    if _vendor_service is None:
        _vendor_service = VendorService()
    return _vendor_service
