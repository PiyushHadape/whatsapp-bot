import logging
import re
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from datetime import date, datetime
from rapidfuzz import fuzz

from .base_bot import BaseBot
from ..ai.context_manager import ConversationContext
from ..services.restaurant_service import get_restaurant_service

_logger = logging.getLogger(__name__)

# Canonical category phrases — ONLY exact phrases trigger category browsing.
_CATEGORY_BROWSE_PHRASES = {
    'beverages': ['show beverages', 'show drinks', 'beverages', 'drinks menu', 'drinks list'],
    'desserts': ['show desserts', 'desserts', 'desserts menu', 'sweets', 'sweet dishes'],
    'starters': ['show starters', 'starters', 'appetizers', 'show appetizers'],
    'main course': ['show main course', 'main course', 'mains', 'main dishes'],
    'soups': ['show soups', 'soups', 'soup menu'],
    'salads': ['show salads', 'salads', 'salad menu'],
    'breads': ['show breads', 'breads', 'bread menu', 'rotis'],
    'rice': ['show rice dishes', 'rice dishes', 'rice menu', 'biryani menu'],
    'sides': ['show sides', 'sides', 'side dishes'],
}

# Hindi/Hinglish menu tokens — if enough of these appear, it's a menu request.
_MENU_TOKENS = {
    'menu', 'dikhao', 'dikha', 'batao', 'khana', 'khane', 'food',
}
_MENU_EXACT = [
    'show menu', 'view menu', 'menu', 'show the menu', 'show me the menu',
    'show me menu', 'show food', 'show items', 'show dishes', 'what do you have',
    'what do you serve', 'food menu', 'full menu', 'list menu',
    'menu dikhao', 'mujhe menu dikhao', 'muze menu dikhao',
    'menu dikha do', 'menu batao', 'khana dikhao',
    'aaj ka menu', 'aaj ka menu dikhao', 'aaj ka menu dikha do',
    'aaj ka menu batao', 'ajka menu dikhao', 'ajka menu dikha do',
    'muze ajka menu dikhao',
]
_MENU_HINDI = ['मेनू दिखाओ', 'मुझे मेनू दिखाओ', 'आज का मेनू दिखाओ', 'खाना दिखाओ', 'मेनू बताओ']

# Cart/order view phrases — checked BEFORE action keyword guard
_CART_PHRASES = [
    'view my cart', 'show my cart', 'view cart', 'show cart',
    'my cart', 'view my order', 'show my order',
    'show my current order', 'what is in my order',
    "what's in my order", 'order summary', 'current order',
    'cart dikhao', 'mera cart dikhao', 'mera order dikhao',
    'order mein kya hai', 'cart mein kya hai', 'mera cart',
    'mera order', 'order details', 'view order',
]


class RestaurantBot(BaseBot):
    def __init__(self):
        super().__init__('restaurant')
        self.restaurant_service = get_restaurant_service()

    def _vid(self):
        return self._vendor_context.get("vendor_id") if self._vendor_context else None

    def _search_food(self, db, query):
        return self.restaurant_service.search_food(db, query, vendor_id=self._vid())

    def _is_menu_request(self, message: str) -> bool:
        msg = message.lower().strip()
        # Exact match
        if any(msg == p or msg.startswith(p) for p in _MENU_EXACT):
            return True
        # Devanagari match
        if any(p in msg for p in _MENU_HINDI):
            return True
        # Token-based: if message contains 2+ menu tokens, treat as menu request
        # This catches variations like "kya aap muze ajka menu dikha sakte ho"
        words = set(re.split(r'\s+', msg))
        if len(words & _MENU_TOKENS) >= 2:
            return True
        # Partial token: "menu" anywhere + any display verb
        if 'menu' in msg and any(v in msg for v in ['dikha', 'dikhao', 'batao', 'show', 'view', 'list', 'dekhao']):
            return True
        return False

    def _is_cart_request(self, message: str) -> bool:
        """Check cart/order view. Evaluated BEFORE action keyword checks.
        'show my order' must match even though 'order' is an action keyword."""
        msg = message.lower().strip()
        return any(msg == p or msg.startswith(p) for p in _CART_PHRASES)

    def _is_action_command(self, message: str) -> bool:
        """Check if message is an explicit add/remove/cancel command."""
        msg = message.lower().strip()
        action_starts = [
            'add ', 'order ', 'remove ', 'cancel ', 'delete ', 'confirm ',
            'place order', 'place my order', 'book ',
            'hatao', 'nikal', 'hata do', 'daalo', 'daal do',
        ]
        return any(msg.startswith(a) for a in action_starts)

    def _is_category_browse(self, message: str) -> bool:
        msg = message.lower().strip()
        if self._is_action_command(msg):
            return False
        for phrases in _CATEGORY_BROWSE_PHRASES.values():
            if any(msg == p or msg.startswith(p) for p in phrases):
                return True
        return False

    def _resolve_category(self, message: str, categories: list):
        msg = message.lower().strip()
        for canon_name, phrases in _CATEGORY_BROWSE_PHRASES.items():
            if any(msg == p or msg.startswith(p) for p in phrases):
                for cat in categories:
                    if fuzz.partial_ratio(canon_name, cat.name.lower()) > 70:
                        return cat
        return None

    def _build_context_data(self, db, user_id, message, entities, context):
        parts = [f"Bot type: {self.bot_type}"]
        if self.get_vendor_name():
            parts.append(f"Business: {self.get_vendor_name()}")
        if context.pending_action:
            parts.append(f"Pending action: {context.pending_action}")
        parts.append(f"User said: {message}")
        items = self.restaurant_service.get_menu(db, vendor_id=self._vid())
        if items:
            parts.append(f"\nMenu items ({len(items)} total):")
            for item in items[:20]:
                veg = "Veg" if item.is_vegetarian else "Non-Veg"
                parts.append(f"• {item.name} — ₹{item.price} ({veg})")
        else:
            parts.append("\nNo menu items available yet.")
        return "\n".join(parts)

    def handle_intent(self, db: Session, user_id: int, intent: str,
                      entities: Dict[str, Any], context: ConversationContext) -> str:
        user_msg = context.last_messages[-1]['message'] if context.last_messages else ''

        # Priority 1: Explicit action commands (add/remove/cancel) — go to intent handler
        if self._is_action_command(user_msg):
            pass  # Fall through to handler dispatch below

        # Priority 2: Menu request
        elif self._is_menu_request(user_msg):
            return self._handle_menu(db, user_id, entities, context)

        # Priority 3: Cart/order view (must be before category browse)
        elif self._is_cart_request(user_msg):
            return self._handle_view_order(db, user_id, entities, context)

        # Priority 4: Category browse
        elif self._is_category_browse(user_msg):
            categories = self.restaurant_service.get_categories(db, vendor_id=self._vid())
            matched = self._resolve_category(user_msg, categories)
            if matched:
                return self._handle_category_search(db, user_id, user_msg, context)

        # Priority 5: Intent handler dispatch
        handlers = {
            'greeting': self._handle_greeting,
            'goodbye': self._handle_goodbye,
            'help': self._handle_help,
            'restaurant_menu': self._handle_menu,
            'food_search': self._handle_food_search,
            'food_recommendation': self._handle_recommendation,
            'vegetarian_food': self._handle_vegetarian,
            'non_vegetarian_food': self._handle_non_vegetarian,
            'spicy_food': self._handle_spicy,
            'place_order': self._handle_place_order,
            'remove_from_order': self._handle_remove_from_order,
            'modify_order': self._handle_modify_order,
            'cancel_order': self._handle_cancel_order,
            'order_status': self._handle_order_status,
            'order_history': self._handle_order_history,
            'view_current_order': self._handle_view_order,
            'table_booking': self._handle_table_booking,
            'reservation_status': self._handle_reservation_status,
            'restaurant_timings': self._handle_timings,
            'restaurant_location': self._handle_location,
            'delivery_information': self._handle_delivery_info,
            'confirm_yes': self._handle_confirm_yes,
            'confirm_no': self._handle_confirm_no,
        }
        handler = handlers.get(intent, self._handle_unknown)
        return handler(db, user_id, entities, context)

    def get_quick_replies(self, intent: str, context: ConversationContext) -> List[Dict[str, str]]:
        if context.pending_action == 'confirm_order':
            return [{"label": "Yes, Place Order", "value": "Yes"}, {"label": "Add More", "value": "Show menu"}, {"label": "Cancel", "value": "No"}]
        if context.pending_action:
            return [{"label": "Yes", "value": "Yes"}, {"label": "No", "value": "No"}]
        qr: dict = {
            'greeting': [{"label": "View Menu", "value": "Show menu"}, {"label": "Popular", "value": "Recommend something"}, {"label": "My Orders", "value": "Order history"}],
            'place_order': [{"label": "Place Order", "value": "Place order"}, {"label": "Add More", "value": "Show menu"}, {"label": "View Cart", "value": "Show my order"}],
            'view_current_order': [{"label": "Place Order", "value": "Place order"}, {"label": "Add More", "value": "Show menu"}, {"label": "Cancel", "value": "Cancel order"}],
        }
        return qr.get(intent, [{"label": "View Menu", "value": "Show menu"}, {"label": "Help", "value": "Help"}])

    # ── Handlers ──

    def _handle_greeting(self, db, user_id, entities, context):
        if self.is_vendor_bot() and self.get_vendor_greeting():
            return self.get_vendor_greeting()
        name = self.get_vendor_name() or "our restaurant"
        return f"Welcome to {name}! 🍽️ I can help you explore our menu, place orders, or make reservations."

    def _handle_goodbye(self, db, user_id, entities, context):
        return f"Thank you for choosing {self.get_vendor_name() or 'us'}! 🍴 Come back soon!"

    def _handle_help(self, db, user_id, entities, context):
        from ..ai.help_menus import get_help_menu
        return get_help_menu("restaurant", self.get_vendor_name())

    def _handle_menu(self, db, user_id, entities, context):
        categories = self.restaurant_service.get_categories(db, vendor_id=self._vid())
        all_items = self.restaurant_service.get_menu(db, vendor_id=self._vid())
        if not all_items:
            return "No menu items available yet. Check back soon!"
        if not categories:
            lines = ["🍽️ Our Menu:\n"]
            for item in all_items[:15]:
                veg = "🥗" if item.is_vegetarian else "🍖"
                spicy = " 🌶️" if item.is_spicy else ""
                lines.append(f"{veg} {item.name} — {self.price(item.price)}{spicy}")
            lines.append("\nSay 'order [item name]' to add to your order!")
            return "\n".join(lines)
        lines = ["🍽️ Our Menu:\n"]
        for category in categories:
            items = [i for i in all_items if i.category_id == category.id]
            if items:
                lines.append(f"{category.name}")
                for item in items[:6]:
                    veg = "🥗" if item.is_vegetarian else "🍖"
                    spicy = " 🌶️" if item.is_spicy else ""
                    lines.append(f"  {veg} {item.name} — {self.price(item.price)}{spicy}")
                lines.append("")
        lines.append("Say 'order [item name]' to add to your order!")
        return "\n".join(lines)

    def _handle_category_search(self, db, user_id, message, context):
        categories = self.restaurant_service.get_categories(db, vendor_id=self._vid())
        matched = self._resolve_category(message, categories)
        if matched:
            items = self.restaurant_service.get_menu(db, matched.id, vendor_id=self._vid())
            if items:
                lines = [f"📂 {matched.name}:\n"]
                for item in items[:10]:
                    veg = "🥗" if item.is_vegetarian else "🍖"
                    spicy = " 🌶️" if item.is_spicy else ""
                    lines.append(f"{veg} {item.name} — {self.price(item.price)}{spicy}")
                lines.append("\nSay 'order [item]' to add!")
                return "\n".join(lines)
            return f"No items in {matched.name} right now."
        return self._handle_food_search(db, user_id, {}, context)

    def _handle_food_search(self, db, user_id, entities, context):
        product_mention = self.entity_extractor.extract_product_mention(
            context.last_messages[-1]['message'] if context.last_messages else ''
        )
        if not product_mention:
            return "What food are you looking for?"
        items = self._search_food(db, product_mention)
        if not items:
            return f"Sorry, '{product_mention}' is not on our menu. Say 'show menu' to browse."
        lines = [f"Found {len(items)} item(s):\n"]
        for item in items[:5]:
            veg = "🥗" if item.is_vegetarian else "🍖"
            lines.append(f"{veg} {item.name} — {self.price(item.price)}")
        lines.append("\nSay 'order [item]' to add!")
        return "\n".join(lines)

    def _handle_recommendation(self, db, user_id, entities, context):
        items = self.restaurant_service.get_recommendations(db, entities.get('food_type'), vendor_id=self._vid())
        if not items:
            return "No recommendations right now."
        lines = ["⭐ Recommendations:\n"]
        for item in items:
            veg = "🥗" if item.is_vegetarian else "🍖"
            lines.append(f"{veg} {item.name} — {self.price(item.price)}")
        return "\n".join(lines)

    def _handle_vegetarian(self, db, user_id, entities, context):
        items = self.restaurant_service.get_vegetarian_items(db, vendor_id=self._vid())
        if not items:
            return "No vegetarian items available right now."
        lines = ["🥗 Vegetarian Options:\n"]
        for item in items[:8]:
            lines.append(f"• {item.name} — {self.price(item.price)}")
        return "\n".join(lines)

    def _handle_non_vegetarian(self, db, user_id, entities, context):
        items = self.restaurant_service.get_non_vegetarian_items(db, vendor_id=self._vid())
        if not items:
            return "No non-veg items available right now."
        lines = ["🍖 Non-Veg Options:\n"]
        for item in items[:8]:
            lines.append(f"• {item.name} — {self.price(item.price)}")
        return "\n".join(lines)

    def _handle_spicy(self, db, user_id, entities, context):
        items = self.restaurant_service.get_spicy_items(db, vendor_id=self._vid())
        if not items:
            return "No spicy items right now."
        lines = ["🌶️ Spicy:\n"]
        for item in items[:8]:
            lines.append(f"• {item.name} — {self.price(item.price)}")
        return "\n".join(lines)

    def _handle_place_order(self, db, user_id, entities, context):
        product_mention = self.entity_extractor.extract_product_mention(
            context.last_messages[-1]['message'] if context.last_messages else ''
        )
        quantity = int(entities.get('quantity', 1))
        if product_mention:
            items = self._search_food(db, product_mention)
            if items:
                item = items[0]
                vid = self._vid()
                result = self.restaurant_service.add_to_order(db, user_id, item.id, quantity, vendor_id=vid)
                _logger.info(f"ADD: user={user_id} vendor={vid} item={item.name} qty={quantity} ok={result['success']}")
                if result['success']:
                    db.flush()
                    order = self.restaurant_service.get_current_order(db, user_id, vendor_id=vid)
                    db.refresh(order)
                    total = sum(oi.quantity * oi.unit_price for oi in order.items)
                    _logger.info(f"ORDER: id={order.id} vendor={order.vendor_id} status={order.status} items={len(order.items)} total={total}")
                    context.clear_pending_action()
                    return (
                        f"✅ Added {quantity} x {item.name} to your order.\n\n"
                        f"Price: {self.price(item.price)}\n"
                        f"Quantity: {quantity}\n"
                        f"Subtotal: {self.price(item.price * quantity)}\n\n"
                        f"📝 Order Total: {self.price(total)}\n\n"
                        f"Add more or say 'place order'!"
                    )
                return result['message']
            return f"Sorry, '{product_mention}' not found. Say 'show menu'."
        if context.pending_action == 'confirm_order':
            return self._handle_confirm_yes(db, user_id, entities, context)
        order = self.restaurant_service.get_current_order(db, user_id, vendor_id=self._vid())
        if not order or not order.items:
            return "Your order is empty. Say 'show menu'!"
        context.set_pending_action('confirm_order')
        lines = ["📦 Order Summary:\n"]
        for oi in order.items:
            lines.append(f"• {oi.quantity}x {oi.menu_item.name} — {self.price(oi.quantity * oi.unit_price)}")
        lines.append(f"\nTotal: {self.price(order.total_amount)}\n")
        lines.append("Say 'yes' to confirm.")
        return "\n".join(lines)

    def _handle_remove_from_order(self, db, user_id, entities, context):
        product_mention = self.entity_extractor.extract_product_mention(
            context.last_messages[-1]['message'] if context.last_messages else ''
        )
        if not product_mention:
            return "Which item to remove? Say 'remove [item name]'."
        order = self.restaurant_service.get_current_order(db, user_id, vendor_id=self._vid())
        if not order or not order.items:
            return "Your order is empty."
        best_match, best_score = None, 0
        for oi in order.items:
            score = fuzz.partial_ratio(product_mention.lower(), oi.menu_item.name.lower())
            if score > best_score:
                best_score = score
                best_match = oi
        if best_match and best_score > 50:
            result = self.restaurant_service.remove_from_order(db, user_id, best_match.menu_item_id, vendor_id=self._vid())
            if result['success']:
                return f"✅ Removed {best_match.menu_item.name} from your order."
            return result['message']
        return f"'{product_mention}' not in your order. Say 'view order'."

    def _handle_modify_order(self, db, user_id, entities, context):
        return "• 'Add [item]'\n• 'Remove [item]'\n• 'View order'"

    def _handle_view_order(self, db, user_id, entities, context):
        vid = self._vid()
        _logger.info(f"VIEW_ORDER: user={user_id} vendor={vid}")
        order = self.restaurant_service.get_current_order(db, user_id, vendor_id=vid)
        _logger.info(f"VIEW_ORDER_RESULT: {'#'+str(order.id)+' items='+str(len(order.items)) if order else 'NONE'}")
        if not order or not order.items:
            return "Your order is empty. Say 'show menu'!"
        lines = ["🛒 Your Order:\n"]
        for item in order.items:
            lines.append(f"• {item.quantity}x {item.menu_item.name} — {self.price(item.quantity * item.unit_price)}")
        lines.append(f"\nTotal: {self.price(order.total_amount)}\n")
        lines.append("Say 'place order', 'remove [item]', or 'cancel order'.")
        context.set_pending_action('confirm_order')
        return "\n".join(lines)

    def _handle_cancel_order(self, db, user_id, entities, context):
        context.clear_pending_action()
        return self.restaurant_service.cancel_order(db, user_id, vendor_id=self._vid())['message']

    def _handle_order_status(self, db, user_id, entities, context):
        result = self.restaurant_service.get_order_status(db, user_id, vendor_id=self._vid())
        if not result['success']:
            return result['message']
        o = result['order']
        s = 'Awaiting confirmation' if o.status == 'pending_vendor' else o.status.title()
        return f"Order #{o.id}:\n📊 {s}\n💰 {self.price(o.total_amount)}\n📅 {o.created_at.strftime('%b %d %I:%M %p')}"

    def _handle_order_history(self, db, user_id, entities, context):
        orders = self.restaurant_service.get_order_history(db, user_id, limit=5)
        if not orders:
            return "No orders yet."
        lines = ["📜 Recent Orders:\n"]
        for o in orders:
            s = 'Awaiting' if o.status == 'pending_vendor' else o.status.title()
            lines.append(f"#{o.id} — {s} | {self.price(o.total_amount)}")
        return "\n".join(lines)

    def _handle_table_booking(self, db, user_id, entities, context):
        ps = entities.get('party_size')
        rd = entities.get('date')
        rt = entities.get('time')
        if ps and rd and rt:
            try:
                return self.restaurant_service.make_reservation(db, user_id, datetime.strptime(rd, '%Y-%m-%d').date(), rt, ps)['message']
            except Exception:
                pass
        context.set_pending_action('table_booking')
        if ps:
            context.set_state('party_size', ps)
            return f"Table for {ps}. Date and time?"
        return "How many people, and when?"

    def _handle_reservation_status(self, db, user_id, entities, context):
        reservations = self.restaurant_service.get_reservations(db, user_id)
        if not reservations:
            return "No reservations."
        lines = ["🪑 Reservations:\n"]
        for r in reservations:
            lines.append(f"📅 {r.reservation_date.strftime('%b %d')} at {r.reservation_time} | {r.party_size} people | {r.status.title()}")
        return "\n".join(lines)

    def _handle_timings(self, db, user_id, entities, context):
        n = self.get_vendor_name() or "Restaurant"
        return f"🕐 {n}: Daily 11AM-11PM, Kitchen closes 10:30PM"

    def _handle_location(self, db, user_id, entities, context):
        n = self.get_vendor_name() or "Restaurant"
        loc = self._vendor_context.get("vendor_location", "") if self._vendor_context else ""
        return f"📍 {n}: {loc or 'Contact for details'}"

    def _handle_delivery_info(self, db, user_id, entities, context):
        return f"🚚 Free delivery above {self.price(500)}. Fee: {self.price(49)}. Time: 30-45 min."

    def _handle_confirm_yes(self, db, user_id, entities, context):
        pending = context.pending_action
        if pending == 'confirm_order':
            result = self.restaurant_service.confirm_order(db, user_id, vendor_id=self._vid())
            context.clear_pending_action()
            if result['success']:
                o = result.get('order')
                if o:
                    o.status = 'pending_vendor'
                    db.commit()
                return f"🎉 Order #{o.id if o else ''} placed! Total: {self.price(o.total_amount if o else 0)}. Sent to restaurant."
            return result['message']
        if pending == 'table_booking':
            ps = context.get_state('party_size', 2)
            from datetime import timedelta
            return self.restaurant_service.make_reservation(db, user_id, date.today() + timedelta(days=1), "19:00", ps)['message']
        return "What to confirm?"

    def _handle_confirm_no(self, db, user_id, entities, context):
        context.clear_pending_action()
        return "OK! Anything else?"

    def _handle_unknown(self, db, user_id, entities, context):
        from ..ai.help_menus import get_help_menu
        return "Not sure I understand.\n\n" + get_help_menu("restaurant", self.get_vendor_name())


def get_restaurant_bot() -> RestaurantBot:
    return RestaurantBot()
