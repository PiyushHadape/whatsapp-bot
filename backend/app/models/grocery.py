from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Float, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from ..database import Base

class GroceryCategory(Base):
    __tablename__ = "grocery_categories"
    
    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    products = relationship("GroceryProduct", back_populates="category")


class GroceryProduct(Base):
    __tablename__ = "grocery_products"
    
    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id", ondelete="CASCADE"), nullable=True)
    category_id = Column(Integer, ForeignKey("grocery_categories.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    price = Column(Float, nullable=False)
    unit = Column(String(20), default="piece")
    stock_quantity = Column(Integer, default=0)
    is_available = Column(Boolean, default=True)
    image_url = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    category = relationship("GroceryCategory", back_populates="products")


class GroceryCart(Base):
    __tablename__ = "grocery_carts"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="grocery_cart")
    items = relationship("GroceryCartItem", back_populates="cart", cascade="all, delete-orphan")


class GroceryCartItem(Base):
    __tablename__ = "grocery_cart_items"
    
    id = Column(Integer, primary_key=True, index=True)
    cart_id = Column(Integer, ForeignKey("grocery_carts.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("grocery_products.id"), nullable=False)
    quantity = Column(Float, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    cart = relationship("GroceryCart", back_populates="items")
    product = relationship("GroceryProduct")


class GroceryOrder(Base):
    __tablename__ = "grocery_orders"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=True)
    status = Column(String(50), default="pending")
    total_amount = Column(Float, default=0)
    delivery_address = Column(Text)
    delivery_instructions = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="grocery_orders")
    items = relationship("GroceryOrderItem", back_populates="order", cascade="all, delete-orphan")


class GroceryOrderItem(Base):
    __tablename__ = "grocery_order_items"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("grocery_orders.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("grocery_products.id"), nullable=False)
    quantity = Column(Float, nullable=False)
    unit_price = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    order = relationship("GroceryOrder", back_populates="items")
    product = relationship("GroceryProduct")
