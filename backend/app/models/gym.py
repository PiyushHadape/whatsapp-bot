from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Float, Boolean, Date
from sqlalchemy.orm import relationship
from datetime import datetime
from ..database import Base

class GymMembershipPlan(Base):
    __tablename__ = "gym_membership_plans"
    
    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(100), nullable=False)
    duration_months = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    description = Column(Text)
    features = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class GymTrainer(Base):
    __tablename__ = "gym_trainers"
    
    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(100), nullable=False)
    specialization = Column(String(100))
    experience_years = Column(Integer)
    bio = Column(Text)
    is_available = Column(Boolean, default=True)
    hourly_rate = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)


class GymMember(Base):
    __tablename__ = "gym_members"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    membership_start = Column(Date)
    membership_end = Column(Date)
    membership_plan_id = Column(Integer, ForeignKey("gym_membership_plans.id"))
    trainer_id = Column(Integer, ForeignKey("gym_trainers.id"), nullable=True)
    fitness_goal = Column(String(200))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="gym_member")
    membership_plan = relationship("GymMembershipPlan")
    trainer = relationship("GymTrainer")
    attendances = relationship("GymAttendance", back_populates="member", cascade="all, delete-orphan")
    workout_plans = relationship("GymWorkoutPlan", back_populates="member", cascade="all, delete-orphan")


class GymMembership(Base):
    __tablename__ = "gym_memberships"
    
    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("gym_members.id", ondelete="CASCADE"), nullable=False)
    plan_id = Column(Integer, ForeignKey("gym_membership_plans.id"), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    amount_paid = Column(Float, nullable=False)
    payment_status = Column(String(20), default="completed")
    created_at = Column(DateTime, default=datetime.utcnow)
    
    plan = relationship("GymMembershipPlan")


class GymAttendance(Base):
    __tablename__ = "gym_attendances"
    
    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("gym_members.id", ondelete="CASCADE"), nullable=False)
    check_in = Column(DateTime, nullable=False)
    check_out = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    member = relationship("GymMember", back_populates="attendances")


class GymWorkoutPlan(Base):
    __tablename__ = "gym_workout_plans"
    
    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("gym_members.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    exercises = Column(Text)
    frequency = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    member = relationship("GymMember", back_populates="workout_plans")
