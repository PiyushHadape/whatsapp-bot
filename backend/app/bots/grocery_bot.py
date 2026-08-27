from typing import Dict, Any, List
from sqlalchemy.orm import Session

from .base_bot import BaseBot
from ..ai.context_manager import ConversationContext
from ..services.grocery_service import get_grocery_service


class GroceryBot(BaseBot):
    def __init__(self):
        super().__init__('grocery')
        self.grocery_service = get_grocery_service()

    def _vid(self):
        return self._vendor_context.get("vendor_id") if self._vendor_context else None

    def _search(self, db, name):
        """Search products scoped to current vendor"""
        return self.grocery_service.search_products(db, name, vendor_id=self._vid())

    def _build_context_data(self, db, user_id, message, entities, context):
        """Override: provide product data when AI handles directly"""
        parts = [f"Bot type: {self.bot_type}"]
        if self.get_vendor_name():
            parts.append(f"Business: {self.get_vendor_name()}")
        if context.pending_action:
            parts.append(f"Pending action: {context.pending_action}")
        parts.append(f"User said: {message}")
        
        # Include available products so AI can answer product questions
        products = self.grocery_service.get_products(db, vendor_id=self._vid())
        if products:
            parts.append(f"\nAvailable products ({len(products)} total):")
            for p in products[:20]:
                stock = "In Stock" if p.stock_quantity > 0 else "Out of Stock"
                parts.append(f"• {p.name} — ₹{p.price}/{p.unit} ({stock})")
        else:
            parts.append("\nNo products available yet.")
        
        # Include cart info
        cart = self._cart(db, user_id)
        if not cart['empty']:
            parts.append(f"\nUser's cart ({len(cart['items'])} items, total ₹{cart['total']}):")
            for item in cart['items']:
                parts.append(f"• {int(item['quantity'])} {item['product'].unit} {item['product'].name}")
        
        parts.append("\nRespond helpfully based on the products listed above.")
        return "\n".join(parts)

    def _cart(self, db, user_id):
        """View cart scoped to current vendor"""
        return self.grocery_service.view_cart(db, user_id, vendor_id=self._vid())

    def _show_all_products(self, db):
        """Show all available products for current vendor"""
        products = self.grocery_service.get_products(db, vendor_id=self._vid())
        if not products:
            return "No products are available yet. Check back soon!"
        lines = ["📦 Available Products:\n"]
        for p in products[:15]:
            stock = "✅" if p.stock_quantity > 0 else "❌"
            lines.append(f"{stock} {p.name} — {self.price(p.price)}/{p.unit}")
        if len(products) > 15:
            lines.append(f"\n...and {len(products) - 15} more products")
        lines.append("\nSay 'add [product]' to add to your cart!")
        return "\n".join(lines)

    def _is_browse_request(self, message: str) -> bool:
        """Check if message is asking to browse/show products"""
        msg = message.lower().strip()
        browse_phrases = [
            'show products', 'show all products', 'show available products',
            'view menu', 'view products', 'show menu', 'menu',
            'show me products', 'show me the products', 'list products',
            'available products', 'what products', 'what do you have',
            'what all do you have', 'show everything', 'show items',
            'browse products', 'browse', 'products',
        ]
        return any(msg == p or msg.startswith(p) for p in browse_phrases)

    def handle_intent(self, db: Session, user_id: int, intent: str,
                      entities: Dict[str, Any], context: ConversationContext) -> str:
        handlers = {
            'greeting': self._handle_greeting,
            'goodbye': self._handle_goodbye,
            'help': self._handle_help,
            'product_search': self._handle_search,
            'product_availability': self._handle_availability,
            'product_price': self._handle_price,
            'add_to_cart': self._handle_add_to_cart,
            'remove_from_cart': self._handle_remove_from_cart,
            'update_cart': self._handle_update_cart,
            'view_cart': self._handle_view_cart,
            'clear_cart': self._handle_clear_cart,
            'place_order': self._handle_place_order,
            'cancel_order': self._handle_cancel_order,
            'order_status': self._handle_order_status,
            'order_history': self._handle_order_history,
            'repeat_order': self._handle_repeat_order,
            'product_recommendation': self._handle_recommendations,
            'grocery_list': self._handle_grocery_list,
            'budget_shopping': self._handle_budget,
            'delivery_information': self._handle_delivery_info,
            'category_browse': self._handle_categories,
            'confirm_yes': self._handle_confirm_yes,
            'confirm_no': self._handle_confirm_no,
        }

        # Intercept: if user message is clearly a browse request, show products regardless of intent
        user_msg = context.last_messages[-1]['message'] if context.last_messages else ''
        if self._is_browse_request(user_msg):
            return self._show_all_products(db)
        handler = handlers.get(intent, self._handle_unknown)
        return handler(db, user_id, entities, context)

    def get_quick_replies(self, intent: str, context: ConversationContext) -> List[Dict[str, str]]:
        qr = {
            'greeting': [
                {"label": "Browse Products", "value": "Show categories"},
                {"label": "My Cart", "value": "Show my cart"},
                {"label": "My Orders", "value": "Order history"},
                {"label": "Repeat Last Order", "value": "Repeat last order"},
            ],
            'help': [
                {"label": "Browse Products", "value": "Show categories"},
                {"label": "My Cart", "value": "Show my cart"},
                {"label": "My Orders", "value": "Order history"},
            ],
            'product_search': [
                {"label": "Add to Cart", "value": "Add to cart"},
                {"label": "View Cart", "value": "Show my cart"},
                {"label": "Search Again", "value": "Search products"},
            ],
            'add_to_cart': [
                {"label": "View Cart", "value": "Show my cart"},
                {"label": "Continue Shopping", "value": "Show categories"},
                {"label": "Checkout", "value": "Place order"},
            ],
            'view_cart': [
                {"label": "Checkout", "value": "Place order"},
                {"label": "Continue Shopping", "value": "Show categories"},
                {"label": "Clear Cart", "value": "Clear cart"},
            ],
            'place_order': [
                {"label": "Yes, Place Order", "value": "Yes"},
                {"label": "Continue Shopping", "value": "Show categories"},
                {"label": "Cancel", "value": "No"},
            ],
            'order_status': [
                {"label": "Browse Products", "value": "Show categories"},
                {"label": "Order History", "value": "Order history"},
            ],
            'order_history': [
                {"label": "Repeat Last Order", "value": "Repeat last order"},
                {"label": "Browse Products", "value": "Show categories"},
            ],
            'category_browse': [
                {"label": "My Cart", "value": "Show my cart"},
                {"label": "Recommendations", "value": "Recommend products"},
            ],
        }
        if context.pending_action:
            return [
                {"label": "Yes, proceed", "value": "Yes"},
                {"label": "No, cancel", "value": "No"},
            ]
        return qr.get(intent, [
            {"label": "Browse Products", "value": "Show categories"},
            {"label": "Help", "value": "Help"},
        ])

    def _handle_greeting(self, db, user_id, entities, context):
        # Use vendor greeting if available
        if self.is_vendor_bot() and self.get_vendor_greeting():
            return self.get_vendor_greeting()
        
        name = self.get_vendor_name() or "FreshMart"
        cart = self._cart(db, user_id)
        if not cart['empty']:
            return f"Welcome back to {name}! 🛒 You have {len(cart['items'])} item(s) in your cart. Would you like to continue shopping or checkout?"
        return f"Welcome to {name}! 🛒 I can help you find products, manage your cart, and place orders. What are you looking for today?"

    def _handle_goodbye(self, db, user_id, entities, context):
        return "Thank you for shopping at FreshMart! 🛍️ Have a great day!"

    def _handle_help(self, db, user_id, entities, context):
        from ..ai.help_menus import get_help_menu
        return get_help_menu("grocery", self.get_vendor_name())

    def _handle_search(self, db, user_id, entities, context):
        product_name = entities.get('product_name')
        if not product_name:
            product_name = self.entity_extractor.extract_product_mention(
                context.last_messages[-1]['message'] if context.last_messages else ''
            )
        
        # If no specific product or generic query, show all vendor products
        generic_terms = {'products', 'items', 'available', 'all', 'everything', 'show', 'list', ''}
        if not product_name or product_name.strip().lower() in generic_terms:
            return self._show_all_products(db)
        
        # Check if user is asking for a category
        categories = self.grocery_service.get_categories(db, vendor_id=self._vid())
        for cat in categories:
            if product_name.lower() in cat.name.lower() or cat.name.lower() in product_name.lower():
                products = self.grocery_service.get_products(db, category_id=cat.id, vendor_id=self._vid())
                if products:
                    lines = [f"📂 {cat.name}:\n"]
                    for p in products[:10]:
                        stock = "✅" if p.stock_quantity > 0 else "❌"
                        lines.append(f"{stock} {p.name} — {self.price(p.price)}/{p.unit}")
                    lines.append("\nSay 'add [product]' to add to your cart!")
                    return "\n".join(lines)
        
        products = self._search(db, product_name)
        if not products:
            return f"Sorry, '{product_name}' is not available. Would you like to see what we have?"
        lines = [f"Found {len(products)} product(s):\n"]
        for p in products[:6]:
            stock = "✅ In Stock" if p.stock_quantity > 0 else "❌ Out of Stock"
            lines.append(f"• {p.name} - {self.price(p.price)}/{p.unit}")
            lines.append(f"   {stock}")
        lines.append("\nSay 'add [product] to cart' to add items!")
        return "\n".join(lines)

    def _handle_availability(self, db, user_id, entities, context):
        product_name = entities.get('product_name')
        if not product_name:
            return "Which product would you like to check?"
        products = self._search(db, product_name)
        if not products:
            return f"Sorry, '{product_name}' is not in our inventory."
        product = products[0]
        stock_info = self.grocery_service.check_stock(db, product.id)
        return f"{product.name}: {stock_info['status']} ({stock_info['stock']} available)"

    def _handle_price(self, db, user_id, entities, context):
        product_name = entities.get('product_name')
        if not product_name:
            product_name = self.entity_extractor.extract_product_mention(
                context.last_messages[-1]['message'] if context.last_messages else ''
            )
        if not product_name:
            return "Which product's price would you like to know?"
        products = self._search(db, product_name)
        if not products:
            return f"Sorry, I couldn't find '{product_name}'."
        product = products[0]
        return f"{product.name}: {self.price(product.price)} per {product.unit}"

    def _handle_add_to_cart(self, db, user_id, entities, context):
        """Handle adding one or multiple items to cart."""
        user_msg = context.last_messages[-1]['message'] if context.last_messages else ''
        
        # Try to extract multiple items from the message
        items_to_add = self._parse_multi_items(user_msg)
        
        if not items_to_add:
            # Fallback to single item from entities
            product_name = entities.get('product_name')
            quantity = entities.get('quantity', 1)
            if not product_name:
                product_name = self.entity_extractor.extract_product_mention(user_msg)
            if not product_name:
                return "What would you like to add to your cart?"
            items_to_add = [{"name": product_name, "qty": quantity}]
        
        results = []
        for item in items_to_add:
            products = self._search(db, item["name"])
            if products:
                product = products[0]
                qty = item["qty"]
                result = self.grocery_service.add_to_cart(db, user_id, product.id, qty, vendor_id=self._vid())
                if result['success']:
                    subtotal = product.price * qty
                    results.append(f"✅ {int(qty)} {product.unit} {product.name} — {self.price(subtotal)}")
                else:
                    results.append(f"❌ {product.name}: {result['message']}")
            else:
                results.append(f"❌ Couldn't find '{item['name']}'")
        
        if not results:
            return "What would you like to add to your cart?"
        
        cart = self._cart(db, user_id)
        lines = ["Added to cart:\n"]
        lines.extend(results)
        lines.append(f"\n🛒 Cart Total: {self.price(cart['total'])} ({len(cart['items'])} products)")
        return "\n".join(lines)
    
    def _parse_multi_items(self, message: str):
        """Parse multiple items from a single message like 'add 2 bananas and 3 potatoes'."""
        import re
        msg = message.lower()
        
        # Remove command words
        for word in ['add', 'also', 'please', 'can you', 'i want', 'i need', 'get me', 
                     'put', 'buy', 'to cart', 'to my cart', 'in cart', 'in my cart']:
            msg = msg.replace(word, '')
        
        # Split by 'and', ',', '&'
        parts = re.split(r'\s+and\s+|\s*,\s*|\s*&\s*', msg)
        parts = [p.strip() for p in parts if p.strip()]
        
        if len(parts) < 2:
            return None  # Single item, let normal flow handle it
        
        items = []
        for part in parts:
            # Extract quantity + product name
            match = re.match(r'(\d+(?:\.\d+)?)\s*(?:kg|g|litre|liter|l|ml|pack|packs|piece|pieces|dozen|bottle|bottles)?\s*(.*)', part)
            if match:
                qty = float(match.group(1))
                name = match.group(2).strip()
                if name:
                    items.append({"name": name, "qty": qty})
            else:
                # No quantity specified, default to 1
                name = part.strip()
                if name and len(name) > 1:
                    items.append({"name": name, "qty": 1})
        
        return items if items else None

    def _handle_remove_from_cart(self, db, user_id, entities, context):
        product_name = entities.get('product_name')
        if not product_name:
            product_name = self.entity_extractor.extract_product_mention(
                context.last_messages[-1]['message'] if context.last_messages else ''
            )
        if not product_name:
            return "What would you like to remove from your cart?"
        products = self._search(db, product_name)
        if not products:
            return f"I couldn't find '{product_name}' in your cart."
        result = self.grocery_service.remove_from_cart(db, user_id, products[0].id, vendor_id=self._vid())
        return result['message']

    def _handle_update_cart(self, db, user_id, entities, context):
        return "To update your cart:\n• 'Add more [product]'\n• 'Remove [product]'\n• 'View cart'"

    def _handle_view_cart(self, db, user_id, entities, context):
        cart = self._cart(db, user_id)
        if cart['empty']:
            return "🛒 Your cart is empty. Would you like to browse our products?"
        lines = ["🛒 Your Cart:\n"]
        for item in cart['items']:
            p = item['product']
            qty = int(item['quantity']) if item['quantity'] == int(item['quantity']) else item['quantity']
            lines.append(f"• {qty} {p.unit} {p.name} — {self.price(p.price)}/{p.unit} = {self.price(item['subtotal'])}")
        lines.append(f"\nTotal: {self.price(cart['total'])} ({len(cart['items'])} products)\n")
        lines.append("Say 'checkout' or 'place order' to complete your purchase!")
        return "\n".join(lines)

    def _handle_clear_cart(self, db, user_id, entities, context):
        context.set_pending_action('clear_cart')
        return "Are you sure you want to clear your entire cart?"

    def _handle_place_order(self, db, user_id, entities, context):
        # If already pending, user saying "checkout"/"place order" again means confirm
        if context.pending_action in ['place_order', 'checkout']:
            return self._handle_confirm_yes(db, user_id, entities, context)

        cart = self._cart(db, user_id)
        if cart['empty']:
            return "Your cart is empty. Add some items first!"
        context.set_pending_action('place_order')
        lines = ["📦 Order Summary:\n"]
        for item in cart['items']:
            p = item['product']
            qty = int(item['quantity']) if item['quantity'] == int(item['quantity']) else item['quantity']
            lines.append(f"• {qty} {p.unit} {p.name} — {self.price(item['subtotal'])}")
        lines.append(f"\nTotal: {self.price(cart['total'])}")
        lines.append(f"🚚 Delivery: Free (orders over {self.price(500)})\n")
        lines.append("Would you like to place this order? Say 'yes' to confirm.")
        return "\n".join(lines)

    def _handle_cancel_order(self, db, user_id, entities, context):
        orders = self.grocery_service.get_order_history(db, user_id, limit=1)
        if not orders:
            return "You don't have any orders to cancel."
        order = orders[0]
        if order.status in ['pending', 'confirmed', 'pending_vendor']:
            result = self.grocery_service.cancel_order(db, user_id, order.id)
            return result['message']
        return f"Order #{order.id} cannot be cancelled as it's already {order.status}."

    def _handle_order_status(self, db, user_id, entities, context):
        result = self.grocery_service.get_order_status(db, user_id)
        if not result['success']:
            return result['message']
        order = result['order']
        emoji = {'pending': '⏳', 'pending_vendor': '📋', 'confirmed': '✅', 'processing': '📦', 'shipped': '🚚', 'delivered': '🎉', 'cancelled': '❌'}
        status_label = 'Awaiting vendor confirmation' if order.status == 'pending_vendor' else order.status.title()
        return (
            f"Order #{order.id}\n\n"
            f"{emoji.get(order.status, '📋')} Status: {status_label}\n"
            f"💰 Total: {self.price(order.total_amount)}\n"
            f"📅 Placed: {order.created_at.strftime('%B %d, %Y')}"
        )

    def _handle_order_history(self, db, user_id, entities, context):
        orders = self.grocery_service.get_order_history(db, user_id, limit=5)
        if not orders:
            return "You haven't placed any orders yet. Start shopping!"
        lines = ["📜 Your Recent Orders:\n"]
        for order in orders:
            status_label = 'Awaiting confirmation' if order.status == 'pending_vendor' else order.status.title()
            lines.append(f"Order #{order.id} - {status_label}")
            lines.append(f"  💰 {self.price(order.total_amount)} | 📅 {order.created_at.strftime('%b %d')}")
        lines.append("\nSay 'repeat order' to reorder your last purchase!")
        return "\n".join(lines)

    def _handle_repeat_order(self, db, user_id, entities, context):
        result = self.grocery_service.repeat_last_order(db, user_id, vendor_id=self._vid())
        if result['success']:
            cart = self._cart(db, user_id)
            return f"{result['message']}\n\n🛒 Cart Total: {self.price(cart['total'])}\n\nSay 'checkout' to place your order!"
        return result['message']

    def _handle_recommendations(self, db, user_id, entities, context):
        products = self.grocery_service.get_recommendations(db, vendor_id=self._vid())
        if not products:
            return "Let me find some recommendations for you..."
        lines = ["✨ Recommended for You:\n"]
        for p in products:
            lines.append(f"• {p.name} - {self.price(p.price)}/{p.unit}")
        return "\n".join(lines)

    def _handle_grocery_list(self, db, user_id, entities, context):
        return (
            "📝 Create a Grocery List\n\n"
            "Tell me what you need:\n"
            "• 'Add milk, eggs, and bread'\n"
            "• 'I need rice, oil, and vegetables'\n\n"
            "Or say 'show categories' to browse!"
        )

    def _handle_budget(self, db, user_id, entities, context):
        budget = entities.get('budget')
        if budget:
            return f"Great! I'll help you shop within {self.price(budget)}. What items do you need?"
        return "What's your budget? I can help you find great deals!"

    def _handle_delivery_info(self, db, user_id, entities, context):
        return (
            "🚚 Delivery Information:\n\n"
            f"✅ Free delivery for orders above {self.price(500)}\n"
            f"💰 Delivery fee: {self.price(49)} for smaller orders\n"
            "⏱️ Same-day delivery for orders before 2 PM\n"
            "📅 Next-day delivery available"
        )

    def _handle_categories(self, db, user_id, entities, context):
        categories = self.grocery_service.get_categories(db, vendor_id=self._vid())
        if not categories:
            # No categories — show all products directly
            products = self.grocery_service.get_products(db, vendor_id=self._vid())
            if not products:
                return "No products are available yet. Check back soon!"
            lines = ["📦 Available Products:\n"]
            for p in products[:15]:
                stock = "✅" if p.stock_quantity > 0 else "❌"
                lines.append(f"{stock} {p.name} — {self.price(p.price)}/{p.unit}")
            if len(products) > 15:
                lines.append(f"\n...and {len(products) - 15} more products")
            lines.append("\nSay 'add [product]' to add to your cart!")
            return "\n".join(lines)
        
        # Show categories with product counts
        lines = ["📂 Product Categories:\n"]
        for cat in categories:
            count = len([p for p in cat.products if p.is_available and (not self._vid() or p.vendor_id == self._vid())])
            lines.append(f"• {cat.name} ({count} items)")
        lines.append("\nSay a category name to see products, or 'show all products'!")
        return "\n".join(lines)

    def _handle_confirm_yes(self, db, user_id, entities, context):
        pending = context.pending_action
        if pending in ['checkout', 'place_order']:
            vid = self._vendor_context.get("vendor_id") if self._vendor_context else None
            result = self.grocery_service.place_order(db, user_id, vendor_id=vid)
            context.clear_pending_action()
            if result['success']:
                # Update order status to pending_vendor
                order = result.get('order')
                if order:
                    order.status = 'pending_vendor'
                    db.commit()
                return (
                    f"🎉 Your order has been placed!\n\n"
                    f"📋 Order #{order.id if order else ''}\n"
                    f"💰 Total: {self.price(order.total_amount if order else 0)}\n\n"
                    f"📋 Your order has been sent to the vendor for confirmation. "
                    f"You'll receive a confirmation message shortly!"
                )
            return result['message']
        if pending == 'clear_cart':
            result = self.grocery_service.clear_cart(db, user_id, vendor_id=self._vid())
            context.clear_pending_action()
            return result['message']
        return "What would you like me to confirm?"

    def _handle_confirm_no(self, db, user_id, entities, context):
        context.clear_pending_action()
        return "No problem! Is there anything else I can help you with?"

    def _handle_unknown(self, db, user_id, entities, context):
        from ..ai.help_menus import get_help_menu
        return "I'm not sure I understand. Here's what I can do:\n\n" + get_help_menu("grocery", self.get_vendor_name())


def get_grocery_bot() -> GroceryBot:
    return GroceryBot()
