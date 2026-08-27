from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Float, Boolean, Date
from sqlalchemy.orm import relationship
from datetime import datetime
from ..database import Base

class RestaurantCategory(Base):
    __tablename__ = "restaurant_categories"
    
    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    items = relationship("RestaurantMenuItem", back_populates="category")


class RestaurantMenuItem(Base):
    __tablename__ = "restaurant_menu_items"
    
    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id", ondelete="CASCADE"), nullable=True)
    category_id = Column(Integer, ForeignKey("restaurant_categories.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    price = Column(Float, nullable=False)
    is_vegetarian = Column(Boolean, default=False)
    is_spicy = Column(Boolean, default=False)
    spice_level = Column(Integer, default=0)
    is_available = Column(Boolean, default=True)
    preparation_time = Column(Integer, default=15)
    image_url = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    category = relationship("RestaurantCategory", back_populates="items")


class RestaurantOrder(Base):
    __tablename__ = "restaurant_orders"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=True)
    status = Column(String(50), default="pending")
    order_type = Column(String(20), default="delivery")
    total_amount = Column(Float, default=0)
    special_instructions = Column(Text)
    delivery_address = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="restaurant_orders")
    items = relationship("RestaurantOrderItem", back_populates="order", cascade="all, delete-orphan")


class RestaurantOrderItem(Base):
    __tablename__ = "restaurant_order_items"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("restaurant_orders.id", ondelete="CASCADE"), nullable=False)
    menu_item_id = Column(Integer, ForeignKey("restaurant_menu_items.id"), nullable=False)
    quantity = Column(Integer, default=1)
    unit_price = Column(Float, nullable=False)
    special_requests = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    order = relationship("RestaurantOrder", back_populates="items")
    menu_item = relationship("RestaurantMenuItem")


class RestaurantReservation(Base):
    __tablename__ = "restaurant_reservations"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    reservation_date = Column(Date, nullable=False)
    reservation_time = Column(String(10), nullable=False)
    party_size = Column(Integer, nullable=False)
    status = Column(String(20), default="pending")
    special_requests = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="restaurant_reservations")
