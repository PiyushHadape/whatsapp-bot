from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from ..database import Base


class Vendor(Base):
    __tablename__ = "vendors"

    id = Column(Integer, primary_key=True, index=True)
    business_name = Column(String(200), nullable=False)
    owner_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    category = Column(String(50), nullable=False)  # gym, restaurant, grocery
    phone = Column(String(20), nullable=True)
    location = Column(String(200), nullable=True)
    status = Column(String(20), default="active")  # active, suspended
    # Legacy field kept for backward compat with old seed data
    username = Column(String(50), unique=True, index=True, nullable=True)
    name = Column(String(100), nullable=True)
    vendor_type = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    bots = relationship("VendorBot", back_populates="vendor", cascade="all, delete-orphan")


class VendorBot(Base):
    __tablename__ = "vendor_bots"

    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False)
    bot_name = Column(String(200), nullable=False)
    profile_photo_url = Column(String(500), nullable=True)
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=False)  # inherits from vendor
    greeting = Column(Text, nullable=True)
    tone = Column(String(50), default="friendly")  # friendly, professional, casual
    language = Column(String(50), default="English")
    status = Column(String(20), default="draft")  # draft, active, inactive
    deployed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    vendor = relationship("Vendor", back_populates="bots")


class VendorNotification(Base):
    __tablename__ = "vendor_notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=False)
    bot_type = Column(String(50), nullable=False)
    order_id = Column(Integer, nullable=False)
    order_type = Column(String(20), nullable=False)
    new_status = Column(String(50), nullable=False)
    vendor_message = Column(Text, nullable=True)
    is_delivered = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
