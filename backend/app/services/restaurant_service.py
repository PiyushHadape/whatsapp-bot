from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime, date, timedelta
from rapidfuzz import fuzz

from ..models.restaurant import (
    RestaurantCategory, RestaurantMenuItem, 
    RestaurantOrder, RestaurantOrderItem, RestaurantReservation
)


class RestaurantService:
    def get_categories(self, db: Session, vendor_id: int = None) -> List[RestaurantCategory]:
        """Get active categories scoped to vendor"""
        q = db.query(RestaurantCategory).filter(RestaurantCategory.is_active == True)
        if vendor_id:
            q = q.filter(RestaurantCategory.vendor_id == vendor_id)
        return q.all()
    
    def get_menu(self, db: Session, category_id: int = None, vendor_id: int = None) -> List[RestaurantMenuItem]:
        """Get menu items scoped to vendor"""
        query = db.query(RestaurantMenuItem).filter(RestaurantMenuItem.is_available == True)
        if vendor_id:
            query = query.filter(RestaurantMenuItem.vendor_id == vendor_id)
        if category_id:
            query = query.filter(RestaurantMenuItem.category_id == category_id)
        return query.all()
    
    def get_menu_item(self, db: Session, item_id: int) -> Optional[RestaurantMenuItem]:
        """Get a specific menu item"""
        return db.query(RestaurantMenuItem).filter(RestaurantMenuItem.id == item_id).first()
    
    def search_food(self, db: Session, query: str, vendor_id: int = None) -> List[RestaurantMenuItem]:
        """Search for food items scoped to vendor"""
        query_lower = query.lower()
        q = db.query(RestaurantMenuItem).filter(RestaurantMenuItem.is_available == True)
        if vendor_id:
            q = q.filter(RestaurantMenuItem.vendor_id == vendor_id)
        items = q.all()
        
        # Fuzzy search
        results = []
        for item in items:
            name_score = fuzz.partial_ratio(query_lower, item.name.lower())
            desc_score = fuzz.partial_ratio(query_lower, (item.description or '').lower())
            if name_score > 60 or desc_score > 60:
                results.append((item, max(name_score, desc_score)))
        
        # Sort by relevance
        results.sort(key=lambda x: x[1], reverse=True)
        return [item for item, score in results[:10]]
    
    def get_vegetarian_items(self, db: Session, vendor_id: int = None) -> List[RestaurantMenuItem]:
        q = db.query(RestaurantMenuItem).filter(RestaurantMenuItem.is_available == True, RestaurantMenuItem.is_vegetarian == True)
        if vendor_id: q = q.filter(RestaurantMenuItem.vendor_id == vendor_id)
        return q.all()
    
    def get_non_vegetarian_items(self, db: Session, vendor_id: int = None) -> List[RestaurantMenuItem]:
        q = db.query(RestaurantMenuItem).filter(RestaurantMenuItem.is_available == True, RestaurantMenuItem.is_vegetarian == False)
        if vendor_id: q = q.filter(RestaurantMenuItem.vendor_id == vendor_id)
        return q.all()
    
    def get_spicy_items(self, db: Session, vendor_id: int = None) -> List[RestaurantMenuItem]:
        q = db.query(RestaurantMenuItem).filter(RestaurantMenuItem.is_available == True, RestaurantMenuItem.is_spicy == True)
        if vendor_id: q = q.filter(RestaurantMenuItem.vendor_id == vendor_id)
        return q.all()
    
    def get_recommendations(self, db: Session, food_type: str = None, vendor_id: int = None) -> List[RestaurantMenuItem]:
        query = db.query(RestaurantMenuItem).filter(RestaurantMenuItem.is_available == True)
        if vendor_id: query = query.filter(RestaurantMenuItem.vendor_id == vendor_id)
        if food_type == 'vegetarian': query = query.filter(RestaurantMenuItem.is_vegetarian == True)
        elif food_type == 'non_vegetarian': query = query.filter(RestaurantMenuItem.is_vegetarian == False)
        elif food_type == 'spicy': query = query.filter(RestaurantMenuItem.is_spicy == True)
        return query.limit(5).all()
    
    # Order Management
    def get_current_order(self, db: Session, user_id: int, vendor_id: int = None) -> Optional[RestaurantOrder]:
        """Get user's current pending order scoped to vendor"""
        q = db.query(RestaurantOrder).filter(
            RestaurantOrder.user_id == user_id,
            RestaurantOrder.status == 'pending'
        )
        if vendor_id:
            q = q.filter(RestaurantOrder.vendor_id == vendor_id)
        return q.first()
    
    def create_order(self, db: Session, user_id: int, order_type: str = 'delivery', vendor_id: int = None) -> RestaurantOrder:
        """Create a new order"""
        order = RestaurantOrder(
            user_id=user_id,
            vendor_id=vendor_id,
            status='pending',
            order_type=order_type,
            total_amount=0,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(order)
        db.commit()
        db.refresh(order)
        return order
    
    def get_or_create_order(self, db: Session, user_id: int, vendor_id: int = None) -> RestaurantOrder:
        """Get current order or create new one, scoped to vendor"""
        order = self.get_current_order(db, user_id, vendor_id=vendor_id)
        if not order:
            order = self.create_order(db, user_id, vendor_id=vendor_id)
        return order
    
    def add_to_order(self, db: Session, user_id: int, item_id: int, 
                    quantity: int = 1, special_requests: str = None, vendor_id: int = None) -> Dict[str, Any]:
        """Add item to order"""
        item = self.get_menu_item(db, item_id)
        if not item:
            return {'success': False, 'message': "Menu item not found."}
        
        if not item.is_available:
            return {'success': False, 'message': f"Sorry, {item.name} is currently unavailable."}
        
        order = self.get_or_create_order(db, user_id, vendor_id=vendor_id)
        
        # Check if item already in order
        existing = db.query(RestaurantOrderItem).filter(
            RestaurantOrderItem.order_id == order.id,
            RestaurantOrderItem.menu_item_id == item_id
        ).first()
        
        if existing:
            existing.quantity += quantity
            existing.special_requests = special_requests or existing.special_requests
        else:
            order_item = RestaurantOrderItem(
                order_id=order.id,
                menu_item_id=item_id,
                quantity=quantity,
                unit_price=item.price,
                special_requests=special_requests,
                created_at=datetime.utcnow()
            )
            db.add(order_item)
        
        # Update total
        self._update_order_total(db, order)
        
        return {
            'success': True,
            'message': f"Added {quantity}x {item.name} to your order.",
            'order': order,
            'item': item
        }
    
    def remove_from_order(self, db: Session, user_id: int, item_id: int, vendor_id: int = None) -> Dict[str, Any]:
        """Remove item from order"""
        order = self.get_current_order(db, user_id, vendor_id=vendor_id)
        if not order:
            return {'success': False, 'message': "You don't have an active order."}
        
        order_item = db.query(RestaurantOrderItem).filter(
            RestaurantOrderItem.order_id == order.id,
            RestaurantOrderItem.menu_item_id == item_id
        ).first()
        
        if not order_item:
            return {'success': False, 'message': "Item not found in your order."}
        
        item_name = order_item.menu_item.name
        db.delete(order_item)
        self._update_order_total(db, order)
        
        return {
            'success': True,
            'message': f"Removed {item_name} from your order."
        }
    
    def update_quantity(self, db: Session, user_id: int, item_id: int, quantity: int, vendor_id: int = None) -> Dict[str, Any]:
        """Update item quantity in order"""
        if quantity <= 0:
            return self.remove_from_order(db, user_id, item_id, vendor_id=vendor_id)
        
        order = self.get_current_order(db, user_id, vendor_id=vendor_id)
        if not order:
            return {'success': False, 'message': "You don't have an active order."}
        
        order_item = db.query(RestaurantOrderItem).filter(
            RestaurantOrderItem.order_id == order.id,
            RestaurantOrderItem.menu_item_id == item_id
        ).first()
        
        if not order_item:
            return {'success': False, 'message': "Item not found in your order."}
        
        order_item.quantity = quantity
        self._update_order_total(db, order)
        
        return {
            'success': True,
            'message': f"Updated {order_item.menu_item.name} quantity to {quantity}."
        }
    
    def _update_order_total(self, db: Session, order: RestaurantOrder):
        """Update order total amount"""
        db.flush()  # Ensure new items are visible
        db.refresh(order)  # Reload relationships
        total = sum(item.quantity * item.unit_price for item in order.items)
        order.total_amount = total
        order.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(order)
    
    def get_order_details(self, db: Session, order_id: int, user_id: int) -> Optional[RestaurantOrder]:
        """Get order details"""
        return db.query(RestaurantOrder).filter(
            RestaurantOrder.id == order_id,
            RestaurantOrder.user_id == user_id
        ).first()
    
    def confirm_order(self, db: Session, user_id: int, delivery_address: str = None, vendor_id: int = None) -> Dict[str, Any]:
        """Confirm and place order"""
        order = self.get_current_order(db, user_id, vendor_id=vendor_id)
        if not order:
            return {'success': False, 'message': "You don't have an active order."}
        
        if not order.items:
            return {'success': False, 'message': "Your order is empty."}
        
        order.status = 'confirmed'
        order.delivery_address = delivery_address
        order.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            'success': True,
            'message': f"Order #{order.id} confirmed! Total: ₹{order.total_amount:.0f}. Estimated time: 30-45 minutes.",
            'order': order
        }
    
    def cancel_order(self, db: Session, user_id: int, order_id: int = None, vendor_id: int = None) -> Dict[str, Any]:
        """Cancel an order"""
        if order_id:
            order = self.get_order_details(db, order_id, user_id)
        else:
            order = self.get_current_order(db, user_id, vendor_id=vendor_id)
        
        if not order:
            return {'success': False, 'message': "Order not found."}
        
        if order.status not in ['pending', 'confirmed']:
            return {'success': False, 'message': "This order cannot be cancelled."}
        
        order.status = 'cancelled'
        order.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            'success': True,
            'message': f"Order #{order.id} has been cancelled."
        }
    
    def get_order_status(self, db: Session, user_id: int, vendor_id: int = None) -> Dict[str, Any]:
        """Get status of most recent non-pending order"""
        q = db.query(RestaurantOrder).filter(
            RestaurantOrder.user_id == user_id,
            RestaurantOrder.status != 'pending'
        )
        if vendor_id:
            q = q.filter(RestaurantOrder.vendor_id == vendor_id)
        order = q.order_by(RestaurantOrder.created_at.desc()).first()
        
        if not order:
            return {'success': False, 'message': "No recent orders found."}
        
        status_messages = {
            'pending_vendor': 'Your order has been sent to the restaurant for confirmation.',
            'confirmed': 'Your order has been confirmed and is being prepared.',
            'preparing': 'Your food is being prepared by our chefs.',
            'ready': 'Your order is ready for pickup/delivery.',
            'delivered': 'Your order has been delivered.',
            'cancelled': 'This order was cancelled.'
        }
        
        return {
            'success': True,
            'order': order,
            'message': status_messages.get(order.status, f"Order status: {order.status}")
        }
    
    def get_order_history(self, db: Session, user_id: int, limit: int = 10) -> List[RestaurantOrder]:
        """Get user's order history"""
        return db.query(RestaurantOrder).filter(
            RestaurantOrder.user_id == user_id
        ).order_by(RestaurantOrder.created_at.desc()).limit(limit).all()
    
    # Reservations
    def make_reservation(self, db: Session, user_id: int, reservation_date: date,
                        reservation_time: str, party_size: int, 
                        special_requests: str = None) -> Dict[str, Any]:
        """Make a table reservation"""
        # Validate date
        if reservation_date < date.today():
            return {'success': False, 'message': "Cannot book for past dates."}
        
        reservation = RestaurantReservation(
            user_id=user_id,
            reservation_date=reservation_date,
            reservation_time=reservation_time,
            party_size=party_size,
            status='confirmed',
            special_requests=special_requests,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(reservation)
        db.commit()
        db.refresh(reservation)
        
        return {
            'success': True,
            'message': f"Table for {party_size} booked on {reservation_date.strftime('%B %d, %Y')} at {reservation_time}.",
            'reservation': reservation
        }
    
    def get_reservations(self, db: Session, user_id: int) -> List[RestaurantReservation]:
        """Get user's reservations"""
        return db.query(RestaurantReservation).filter(
            RestaurantReservation.user_id == user_id,
            RestaurantReservation.reservation_date >= date.today()
        ).order_by(RestaurantReservation.reservation_date).all()
    
    def cancel_reservation(self, db: Session, user_id: int, 
                          reservation_id: int) -> Dict[str, Any]:
        """Cancel a reservation"""
        reservation = db.query(RestaurantReservation).filter(
            RestaurantReservation.id == reservation_id,
            RestaurantReservation.user_id == user_id
        ).first()
        
        if not reservation:
            return {'success': False, 'message': "Reservation not found."}
        
        reservation.status = 'cancelled'
        reservation.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            'success': True,
            'message': "Your reservation has been cancelled."
        }


# Singleton
_restaurant_service = None

def get_restaurant_service() -> RestaurantService:
    global _restaurant_service
    if _restaurant_service is None:
        _restaurant_service = RestaurantService()
    return _restaurant_service
