from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime, date, timedelta

from ..models.gym import (
    GymMember, GymMembership, GymMembershipPlan, 
    GymTrainer, GymAttendance, GymWorkoutPlan
)


class GymService:
    def get_membership_plans(self, db: Session, vendor_id: int = None) -> List[GymMembershipPlan]:
        """Get active membership plans scoped to vendor"""
        q = db.query(GymMembershipPlan).filter(GymMembershipPlan.is_active == True)
        if vendor_id: q = q.filter(GymMembershipPlan.vendor_id == vendor_id)
        return q.order_by(GymMembershipPlan.duration_months).all()
    
    def get_plan_by_id(self, db: Session, plan_id: int) -> Optional[GymMembershipPlan]:
        """Get a specific membership plan"""
        return db.query(GymMembershipPlan).filter(
            GymMembershipPlan.id == plan_id
        ).first()
    
    def get_plan_by_name(self, db: Session, name: str, vendor_id: int = None) -> Optional[GymMembershipPlan]:
        """Get plan by name scoped to vendor"""
        name_map = {'monthly': 1, 'quarterly': 3, 'annual': 12, 'yearly': 12}
        duration = name_map.get(name.lower())
        if duration:
            q = db.query(GymMembershipPlan).filter(
                GymMembershipPlan.duration_months == duration,
                GymMembershipPlan.is_active == True
            )
            if vendor_id: q = q.filter(GymMembershipPlan.vendor_id == vendor_id)
            return q.first()
        return None
    
    def get_member(self, db: Session, user_id: int) -> Optional[GymMember]:
        """Get gym member by user ID"""
        return db.query(GymMember).filter(GymMember.user_id == user_id).first()
    
    def register_member(self, db: Session, user_id: int, plan_id: int, 
                       fitness_goal: str = None) -> GymMember:
        """Register a new gym member"""
        plan = self.get_plan_by_id(db, plan_id)
        if not plan:
            raise ValueError("Invalid membership plan")
        
        # Check if already a member
        existing = self.get_member(db, user_id)
        if existing:
            # Update existing membership
            existing.membership_plan_id = plan_id
            existing.membership_start = date.today()
            existing.membership_end = date.today() + timedelta(days=plan.duration_months * 30)
            existing.fitness_goal = fitness_goal or existing.fitness_goal
            existing.is_active = True
            existing.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(existing)
            return existing
        
        # Create new member
        member = GymMember(
            user_id=user_id,
            membership_plan_id=plan_id,
            membership_start=date.today(),
            membership_end=date.today() + timedelta(days=plan.duration_months * 30),
            fitness_goal=fitness_goal,
            is_active=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(member)
        
        # Record membership history
        membership = GymMembership(
            member_id=member.id,
            plan_id=plan_id,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=plan.duration_months * 30),
            amount_paid=plan.price,
            payment_status="completed",
            created_at=datetime.utcnow()
        )
        
        db.commit()
        db.refresh(member)
        
        # Add membership record
        membership.member_id = member.id
        db.add(membership)
        db.commit()
        
        return member
    
    def check_membership_status(self, db: Session, user_id: int) -> Dict[str, Any]:
        """Check user's membership status"""
        member = self.get_member(db, user_id)
        
        if not member:
            return {
                'is_member': False,
                'status': 'not_registered',
                'message': "You're not registered as a gym member yet."
            }
        
        today = date.today()
        
        if member.membership_end < today:
            days_expired = (today - member.membership_end).days
            return {
                'is_member': True,
                'status': 'expired',
                'member': member,
                'plan': member.membership_plan,
                'days_expired': days_expired,
                'message': f"Your membership expired {days_expired} days ago."
            }
        
        days_remaining = (member.membership_end - today).days
        return {
            'is_member': True,
            'status': 'active',
            'member': member,
            'plan': member.membership_plan,
            'days_remaining': days_remaining,
            'end_date': member.membership_end,
            'message': f"Your membership is active and expires in {days_remaining} days ({member.membership_end.strftime('%B %d, %Y')})."
        }
    
    def renew_membership(self, db: Session, user_id: int, plan_id: int = None) -> Dict[str, Any]:
        """Renew membership"""
        member = self.get_member(db, user_id)
        
        if not member:
            return {'success': False, 'message': "You're not registered. Please register first."}
        
        # Use existing plan if not specified
        if not plan_id:
            plan_id = member.membership_plan_id
        
        plan = self.get_plan_by_id(db, plan_id)
        if not plan:
            return {'success': False, 'message': "Invalid membership plan."}
        
        # Extend from end date if still active, otherwise from today
        start_date = max(member.membership_end, date.today())
        end_date = start_date + timedelta(days=plan.duration_months * 30)
        
        member.membership_plan_id = plan_id
        member.membership_end = end_date
        member.is_active = True
        member.updated_at = datetime.utcnow()
        
        # Record renewal
        membership = GymMembership(
            member_id=member.id,
            plan_id=plan_id,
            start_date=start_date,
            end_date=end_date,
            amount_paid=plan.price,
            payment_status="completed",
            created_at=datetime.utcnow()
        )
        db.add(membership)
        db.commit()
        
        return {
            'success': True,
            'message': f"Membership renewed! Your new expiry date is {end_date.strftime('%B %d, %Y')}.",
            'plan': plan,
            'end_date': end_date
        }
    
    def cancel_membership(self, db: Session, user_id: int) -> Dict[str, Any]:
        """Cancel membership"""
        member = self.get_member(db, user_id)
        
        if not member:
            return {'success': False, 'message': "You don't have an active membership."}
        
        member.is_active = False
        member.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            'success': True,
            'message': "Your membership has been cancelled. You can still access the gym until your current period ends."
        }
    
    def get_trainers(self, db: Session, vendor_id: int = None) -> List[GymTrainer]:
        """Get available trainers scoped to vendor"""
        q = db.query(GymTrainer).filter(GymTrainer.is_available == True)
        if vendor_id: q = q.filter(GymTrainer.vendor_id == vendor_id)
        return q.all()
    
    def get_trainer_by_id(self, db: Session, trainer_id: int) -> Optional[GymTrainer]:
        """Get a specific trainer"""
        return db.query(GymTrainer).filter(GymTrainer.id == trainer_id).first()
    
    def assign_trainer(self, db: Session, user_id: int, trainer_id: int) -> Dict[str, Any]:
        """Assign a trainer to a member"""
        member = self.get_member(db, user_id)
        if not member:
            return {'success': False, 'message': "You need to be a member to get a trainer."}
        
        trainer = self.get_trainer_by_id(db, trainer_id)
        if not trainer:
            return {'success': False, 'message': "Trainer not found."}
        
        member.trainer_id = trainer_id
        member.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            'success': True,
            'message': f"Great! {trainer.name} has been assigned as your personal trainer.",
            'trainer': trainer
        }
    
    def record_attendance(self, db: Session, user_id: int) -> Dict[str, Any]:
        """Record gym check-in"""
        member = self.get_member(db, user_id)
        if not member:
            return {'success': False, 'message': "You're not a registered member."}
        
        status = self.check_membership_status(db, user_id)
        if status['status'] == 'expired':
            return {'success': False, 'message': "Your membership has expired. Please renew to check in."}
        
        attendance = GymAttendance(
            member_id=member.id,
            check_in=datetime.utcnow(),
            created_at=datetime.utcnow()
        )
        db.add(attendance)
        db.commit()
        
        return {
            'success': True,
            'message': "Check-in recorded! Have a great workout! 💪"
        }
    
    def get_attendance(self, db: Session, user_id: int, days: int = 30) -> List[GymAttendance]:
        """Get attendance history"""
        member = self.get_member(db, user_id)
        if not member:
            return []
        
        since = datetime.utcnow() - timedelta(days=days)
        return db.query(GymAttendance).filter(
            GymAttendance.member_id == member.id,
            GymAttendance.check_in >= since
        ).order_by(GymAttendance.check_in.desc()).all()
    
    def get_workout_recommendation(self, db: Session, user_id: int, 
                                   workout_type: str = None) -> Dict[str, Any]:
        """Generate workout recommendation"""
        member = self.get_member(db, user_id)
        goal = member.fitness_goal if member else "general fitness"
        
        workouts = {
            'weight_loss': {
                'name': 'Fat Burning Workout',
                'exercises': [
                    {'name': 'Jumping Jacks', 'sets': 3, 'reps': '30 seconds'},
                    {'name': 'Burpees', 'sets': 3, 'reps': 10},
                    {'name': 'Mountain Climbers', 'sets': 3, 'reps': '30 seconds'},
                    {'name': 'High Knees', 'sets': 3, 'reps': '30 seconds'},
                    {'name': 'Plank', 'sets': 3, 'reps': '45 seconds'},
                ]
            },
            'muscle_building': {
                'name': 'Strength Training',
                'exercises': [
                    {'name': 'Bench Press', 'sets': 4, 'reps': 8},
                    {'name': 'Squats', 'sets': 4, 'reps': 10},
                    {'name': 'Deadlifts', 'sets': 4, 'reps': 8},
                    {'name': 'Pull-ups', 'sets': 3, 'reps': 'Max'},
                    {'name': 'Shoulder Press', 'sets': 3, 'reps': 10},
                ]
            },
            'cardio': {
                'name': 'Cardio Session',
                'exercises': [
                    {'name': 'Treadmill', 'duration': '20 minutes', 'intensity': 'Moderate'},
                    {'name': 'Cycling', 'duration': '15 minutes', 'intensity': 'High'},
                    {'name': 'Rowing', 'duration': '10 minutes', 'intensity': 'Moderate'},
                    {'name': 'Jump Rope', 'duration': '5 minutes', 'intensity': 'High'},
                ]
            },
            'general': {
                'name': 'Full Body Workout',
                'exercises': [
                    {'name': 'Squats', 'sets': 3, 'reps': 12},
                    {'name': 'Push-ups', 'sets': 3, 'reps': 15},
                    {'name': 'Lunges', 'sets': 3, 'reps': '10 each leg'},
                    {'name': 'Dumbbell Rows', 'sets': 3, 'reps': 12},
                    {'name': 'Plank', 'sets': 3, 'reps': '30 seconds'},
                ]
            }
        }
        
        # Select workout based on goal or type
        workout_key = 'general'
        if workout_type:
            workout_key = workout_type.lower().replace(' ', '_')
        elif goal:
            if 'weight' in goal.lower() or 'fat' in goal.lower() or 'lose' in goal.lower():
                workout_key = 'weight_loss'
            elif 'muscle' in goal.lower() or 'strength' in goal.lower() or 'build' in goal.lower():
                workout_key = 'muscle_building'
        
        workout = workouts.get(workout_key, workouts['general'])
        
        return {
            'workout': workout,
            'goal': goal,
            'message': f"Here's a {workout['name']} for you!"
        }
    
    def get_diet_recommendation(self, db: Session, user_id: int) -> Dict[str, Any]:
        """Generate basic diet recommendation"""
        member = self.get_member(db, user_id)
        goal = member.fitness_goal if member else "general fitness"
        
        recommendations = {
            'general': {
                'title': 'Balanced Diet Plan',
                'meals': [
                    {'time': 'Breakfast', 'suggestion': 'Oatmeal with fruits and nuts, 2 eggs'},
                    {'time': 'Mid-Morning', 'suggestion': 'Greek yogurt with berries'},
                    {'time': 'Lunch', 'suggestion': 'Grilled chicken with quinoa and vegetables'},
                    {'time': 'Evening Snack', 'suggestion': 'Handful of almonds, banana'},
                    {'time': 'Dinner', 'suggestion': 'Fish with brown rice and salad'},
                ],
                'tips': ['Drink 8-10 glasses of water daily', 'Avoid processed foods', 'Eat protein with every meal']
            }
        }
        
        return recommendations['general']


# Singleton
_gym_service = None

def get_gym_service() -> GymService:
    global _gym_service
    if _gym_service is None:
        _gym_service = GymService()
    return _gym_service
