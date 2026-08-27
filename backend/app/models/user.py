from sqlalchemy import Column, Integer, String, DateTime, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from ..database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    last_seen = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
    memories = relationship("UserMemory", back_populates="user", cascade="all, delete-orphan")
    gym_member = relationship("GymMember", back_populates="user", uselist=False, cascade="all, delete-orphan")
    restaurant_orders = relationship("RestaurantOrder", back_populates="user", cascade="all, delete-orphan")
    restaurant_reservations = relationship("RestaurantReservation", back_populates="user", cascade="all, delete-orphan")
    grocery_cart = relationship("GroceryCart", back_populates="user", uselist=False, cascade="all, delete-orphan")
    grocery_orders = relationship("GroceryOrder", back_populates="user", cascade="all, delete-orphan")
