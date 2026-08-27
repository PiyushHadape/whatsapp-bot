from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime
from rapidfuzz import fuzz

from ..models.grocery import (
    GroceryCategory, GroceryProduct, GroceryCart, 
    GroceryCartItem, GroceryOrder, GroceryOrderItem
)


class GroceryService:
    def get_categories(self, db: Session, vendor_id: int = None) -> List[GroceryCategory]:
        """Get active categories scoped to vendor"""
        q = db.query(GroceryCategory).filter(GroceryCategory.is_active == True)
        if vendor_id:
            q = q.filter(GroceryCategory.vendor_id == vendor_id)
        return q.all()
    
    def get_products(self, db: Session, category_id: int = None, vendor_id: int = None) -> List[GroceryProduct]:
        """Get products, optionally filtered by category and vendor"""
        query = db.query(GroceryProduct).filter(GroceryProduct.is_available == True)
        if vendor_id:
            query = query.filter(GroceryProduct.vendor_id == vendor_id)
        if category_id:
            query = query.filter(GroceryProduct.category_id == category_id)
        return query.all()
    
    def get_product(self, db: Session, product_id: int) -> Optional[GroceryProduct]:
        """Get a specific product"""
        return db.query(GroceryProduct).filter(GroceryProduct.id == product_id).first()
    
    def search_products(self, db: Session, query: str, vendor_id: int = None) -> List[GroceryProduct]:
        """Search for products scoped to vendor"""
        query_lower = query.lower()
        q = db.query(GroceryProduct).filter(GroceryProduct.is_available == True)
        if vendor_id:
            q = q.filter(GroceryProduct.vendor_id == vendor_id)
        products = q.all()
        
        results = []
        for product in products:
            name_score = fuzz.partial_ratio(query_lower, product.name.lower())
            desc_score = fuzz.partial_ratio(query_lower, (product.description or '').lower())
            if name_score > 50 or desc_score > 50:
                results.append((product, max(name_score, desc_score)))
        
        results.sort(key=lambda x: x[1], reverse=True)
        return [product for product, score in results[:10]]
    
    def check_stock(self, db: Session, product_id: int) -> Dict[str, Any]:
        """Check product stock"""
        product = self.get_product(db, product_id)
        if not product:
            return {'success': False, 'message': "Product not found."}
        
        if product.stock_quantity > 10:
            status = "In Stock"
        elif product.stock_quantity > 0:
            status = f"Low Stock ({product.stock_quantity} left)"
        else:
            status = "Out of Stock"
        
        return {
            'success': True,
            'product': product,
            'stock': product.stock_quantity,
            'status': status
        }
    
    def get_product_price(self, db: Session, product_id: int) -> Dict[str, Any]:
        """Get product price"""
        product = self.get_product(db, product_id)
        if not product:
            return {'success': False, 'message': "Product not found."}
        
        return {
            'success': True,
            'product': product,
            'price': product.price,
            'unit': product.unit,
            'message': f"{product.name}: ₹{product.price:.0f} per {product.unit}"
        }
    
    # Cart Management
    def get_cart(self, db: Session, user_id: int, vendor_id: int = None) -> GroceryCart:
        """Get or create user's cart scoped to vendor"""
        import logging
        logger = logging.getLogger(__name__)
        
        q = db.query(GroceryCart).filter(GroceryCart.user_id == user_id)
        if vendor_id:
            q = q.filter(GroceryCart.vendor_id == vendor_id)
        cart = q.first()
        if not cart:
            cart = GroceryCart(
                user_id=user_id,
                vendor_id=vendor_id,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.add(cart)
            db.commit()
            db.refresh(cart)
            logger.info(f"CART: Created new cart_id={cart.id} for user_id={user_id}, vendor_id={vendor_id}")
        else:
            logger.info(f"CART: Found existing cart_id={cart.id} for user_id={user_id}, vendor_id={vendor_id}, items={len(cart.items)}")
        return cart
    
    def add_to_cart(self, db: Session, user_id: int, product_id: int, 
                   quantity: float = 1, vendor_id: int = None) -> Dict[str, Any]:
        """Add product to cart scoped to vendor"""
        product = self.get_product(db, product_id)
        if not product:
            return {'success': False, 'message': "Product not found."}
        
        if not product.is_available:
            return {'success': False, 'message': f"{product.name} is currently unavailable."}
        
        if product.stock_quantity < quantity:
            return {'success': False, 'message': f"Sorry, only {product.stock_quantity} {product.unit}(s) available."}
        
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"ADD TO CART: user_id={user_id}, vendor_id={vendor_id}, product={product.name}, qty={quantity}")
        
        cart = self.get_cart(db, user_id, vendor_id=vendor_id)
        
        # Check if product already in cart
        cart_item = db.query(GroceryCartItem).filter(
            GroceryCartItem.cart_id == cart.id,
            GroceryCartItem.product_id == product_id
        ).first()
        
        if cart_item:
            cart_item.quantity += quantity
            cart_item.updated_at = datetime.utcnow()
        else:
            cart_item = GroceryCartItem(
                cart_id=cart.id,
                product_id=product_id,
                quantity=quantity,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.add(cart_item)
        
        cart.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            'success': True,
            'message': f"Added {int(quantity)} {product.unit} of {product.name} to your cart.",
            'product': product,
            'quantity': quantity
        }
    
    def remove_from_cart(self, db: Session, user_id: int, product_id: int, vendor_id: int = None) -> Dict[str, Any]:
        """Remove product from cart"""
        cart = self.get_cart(db, user_id, vendor_id=vendor_id)
        
        cart_item = db.query(GroceryCartItem).filter(
            GroceryCartItem.cart_id == cart.id,
            GroceryCartItem.product_id == product_id
        ).first()
        
        if not cart_item:
            return {'success': False, 'message': "Product not in your cart."}
        
        product_name = cart_item.product.name
        db.delete(cart_item)
        cart.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            'success': True,
            'message': f"Removed {product_name} from your cart."
        }
    
    def update_cart_quantity(self, db: Session, user_id: int, product_id: int, 
                            quantity: float, vendor_id: int = None) -> Dict[str, Any]:
        """Update product quantity in cart"""
        if quantity <= 0:
            return self.remove_from_cart(db, user_id, product_id, vendor_id=vendor_id)
        
        cart = self.get_cart(db, user_id, vendor_id=vendor_id)
        
        cart_item = db.query(GroceryCartItem).filter(
            GroceryCartItem.cart_id == cart.id,
            GroceryCartItem.product_id == product_id
        ).first()
        
        if not cart_item:
            return {'success': False, 'message': "Product not in your cart."}
        
        product = cart_item.product
        if product.stock_quantity < quantity:
            return {'success': False, 'message': f"Sorry, only {product.stock_quantity} available."}
        
        cart_item.quantity = quantity
        cart_item.updated_at = datetime.utcnow()
        cart.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            'success': True,
            'message': f"Updated {product.name} quantity to {quantity}."
        }
    
    def view_cart(self, db: Session, user_id: int, vendor_id: int = None) -> Dict[str, Any]:
        """View cart contents scoped to vendor"""
        cart = self.get_cart(db, user_id, vendor_id=vendor_id)
        
        if not cart.items:
            return {
                'success': True,
                'empty': True,
                'message': "Your cart is empty.",
                'items': [],
                'total': 0
            }
        
        items = []
        total = 0
        for item in cart.items:
            subtotal = item.product.price * item.quantity
            total += subtotal
            items.append({
                'product': item.product,
                'quantity': item.quantity,
                'subtotal': subtotal
            })
        
        return {
            'success': True,
            'empty': False,
            'items': items,
            'total': total,
            'message': f"You have {len(items)} item(s) in your cart. Total: ₹{total:.0f}"
        }
    
    def clear_cart(self, db: Session, user_id: int, vendor_id: int = None) -> Dict[str, Any]:
        """Clear all items from cart"""
        cart = self.get_cart(db, user_id, vendor_id=vendor_id)
        
        db.query(GroceryCartItem).filter(
            GroceryCartItem.cart_id == cart.id
        ).delete()
        
        cart.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            'success': True,
            'message': "Your cart has been cleared."
        }
    
    # Order Management
    def place_order(self, db: Session, user_id: int, vendor_id: int = None,
                   delivery_address: str = None) -> Dict[str, Any]:
        """Place order from cart"""
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"PLACE ORDER: user_id={user_id}, vendor_id={vendor_id}")
        
        cart = self.get_cart(db, user_id, vendor_id=vendor_id)
        logger.info(f"PLACE ORDER: cart_id={cart.id}, cart_vendor_id={cart.vendor_id}, items_count={len(cart.items)}")
        
        if not cart.items:
            return {'success': False, 'message': "Your cart is empty."}
        
        # Validate stock
        for cart_item in cart.items:
            if cart_item.product.stock_quantity < cart_item.quantity:
                return {
                    'success': False, 
                    'message': f"Sorry, only {cart_item.product.stock_quantity} of {cart_item.product.name} available."
                }
        
        # Calculate total
        total = sum(item.product.price * item.quantity for item in cart.items)
        
        # Create order
        order = GroceryOrder(
            user_id=user_id,
            vendor_id=vendor_id,
            status='confirmed',
            total_amount=total,
            delivery_address=delivery_address,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(order)
        db.commit()
        db.refresh(order)
        
        # Create order items and update stock
        for cart_item in cart.items:
            order_item = GroceryOrderItem(
                order_id=order.id,
                product_id=cart_item.product_id,
                quantity=cart_item.quantity,
                unit_price=cart_item.product.price,
                created_at=datetime.utcnow()
            )
            db.add(order_item)
            
            # Update stock
            cart_item.product.stock_quantity -= cart_item.quantity
        
        # Clear cart
        db.query(GroceryCartItem).filter(
            GroceryCartItem.cart_id == cart.id
        ).delete()
        
        db.commit()
        
        return {
            'success': True,
            'message': f"Order #{order.id} placed successfully! Total: ₹{total:.0f}. Expected delivery: Today/Tomorrow.",
            'order': order
        }
    
    def cancel_order(self, db: Session, user_id: int, order_id: int) -> Dict[str, Any]:
        """Cancel an order"""
        order = db.query(GroceryOrder).filter(
            GroceryOrder.id == order_id,
            GroceryOrder.user_id == user_id
        ).first()
        
        if not order:
            return {'success': False, 'message': "Order not found."}
        
        if order.status not in ['pending', 'confirmed']:
            return {'success': False, 'message': "This order cannot be cancelled."}
        
        # Restore stock
        for item in order.items:
            item.product.stock_quantity += item.quantity
        
        order.status = 'cancelled'
        order.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            'success': True,
            'message': f"Order #{order.id} has been cancelled."
        }
    
    def get_order_status(self, db: Session, user_id: int) -> Dict[str, Any]:
        """Get most recent order status"""
        order = db.query(GroceryOrder).filter(
            GroceryOrder.user_id == user_id
        ).order_by(GroceryOrder.created_at.desc()).first()
        
        if not order:
            return {'success': False, 'message': "No orders found."}
        
        status_messages = {
            'pending': 'Your order is being processed.',
            'pending_vendor': 'Your order has been sent to the store for confirmation.',
            'confirmed': 'Your order has been confirmed.',
            'processing': 'Your order is being packed.',
            'shipped': 'Your order is out for delivery.',
            'delivered': 'Your order has been delivered.',
            'cancelled': 'This order was cancelled.'
        }
        
        return {
            'success': True,
            'order': order,
            'message': status_messages.get(order.status, f"Order status: {order.status}")
        }
    
    def get_order_history(self, db: Session, user_id: int, limit: int = 10) -> List[GroceryOrder]:
        """Get user's order history"""
        return db.query(GroceryOrder).filter(
            GroceryOrder.user_id == user_id
        ).order_by(GroceryOrder.created_at.desc()).limit(limit).all()
    
    def repeat_last_order(self, db: Session, user_id: int, vendor_id: int = None) -> Dict[str, Any]:
        """Repeat last order by adding items to cart"""
        last_order = db.query(GroceryOrder).filter(
            GroceryOrder.user_id == user_id,
            GroceryOrder.status != 'cancelled'
        ).order_by(GroceryOrder.created_at.desc()).first()
        
        if not last_order:
            return {'success': False, 'message': "No previous orders found."}
        
        for order_item in last_order.items:
            self.add_to_cart(db, user_id, order_item.product_id, order_item.quantity, vendor_id=vendor_id)
        
        return {
            'success': True,
            'message': f"Added {len(last_order.items)} item(s) from your last order to cart."
        }
    
    def get_recommendations(self, db: Session, vendor_id: int = None) -> List[GroceryProduct]:
        """Get product recommendations scoped to vendor"""
        q = db.query(GroceryProduct).filter(
            GroceryProduct.is_available == True,
            GroceryProduct.stock_quantity > 0
        )
        if vendor_id:
            q = q.filter(GroceryProduct.vendor_id == vendor_id)
        return q.limit(5).all()


# Singleton
_grocery_service = None

def get_grocery_service() -> GroceryService:
    global _grocery_service
    if _grocery_service is None:
        _grocery_service = GroceryService()
    return _grocery_service
