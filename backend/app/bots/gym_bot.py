from typing import Dict, Any, List
from sqlalchemy.orm import Session

from .base_bot import BaseBot
from ..ai.context_manager import ConversationContext
from ..services.gym_service import get_gym_service


class GymBot(BaseBot):
    def __init__(self):
        super().__init__('gym')
        self.gym_service = get_gym_service()

    def _vid(self):
        return self._vendor_context.get("vendor_id") if self._vendor_context else None

    def handle_intent(self, db: Session, user_id: int, intent: str,
                      entities: Dict[str, Any], context: ConversationContext) -> str:
        handlers = {
            'greeting': self._handle_greeting,
            'goodbye': self._handle_goodbye,
            'help': self._handle_help,
            'gym_registration': self._handle_registration,
            'membership_plans': self._handle_membership_plans,
            'membership_price': self._handle_membership_price,
            'membership_status': self._handle_membership_status,
            'renew_membership': self._handle_renew_membership,
            'cancel_membership': self._handle_cancel_membership,
            'personal_training': self._handle_personal_training,
            'trainer_information': self._handle_trainer_info,
            'workout_plan': self._handle_workout_plan,
            'diet_plan': self._handle_diet_plan,
            'gym_timings': self._handle_timings,
            'gym_location': self._handle_location,
            'attendance': self._handle_attendance,
            'select_monthly': self._handle_plan_selection,
            'select_quarterly': self._handle_plan_selection,
            'select_annual': self._handle_plan_selection,
            'confirm_yes': self._handle_confirmation,
            'confirm_no': self._handle_cancellation,
        }
        handler = handlers.get(intent, self._handle_unknown)
        return handler(db, user_id, entities, context)

    def get_quick_replies(self, intent: str, context: ConversationContext) -> List[Dict[str, str]]:
        qr = {
            'greeting': [
                {"label": "Membership Plans", "value": "Show membership plans"},
                {"label": "My Membership", "value": "Check my membership"},
                {"label": "Workout Plan", "value": "Suggest a workout plan"},
                {"label": "Diet Plan", "value": "Give me a diet plan"},
            ],
            'help': [
                {"label": "Membership Plans", "value": "Show membership plans"},
                {"label": "My Membership", "value": "Check my membership"},
                {"label": "Trainers", "value": "Show trainers"},
                {"label": "Gym Timings", "value": "Gym timings"},
            ],
            'membership_plans': [
                {"label": "Monthly", "value": "Monthly plan"},
                {"label": "Quarterly", "value": "Quarterly plan"},
                {"label": "Annual", "value": "Annual plan"},
            ],
            'membership_price': [
                {"label": "Monthly", "value": "Monthly plan"},
                {"label": "Quarterly", "value": "Quarterly plan"},
                {"label": "Annual", "value": "Annual plan"},
            ],
            'gym_registration': [
                {"label": "Monthly", "value": "Monthly plan"},
                {"label": "Quarterly", "value": "Quarterly plan"},
                {"label": "Annual", "value": "Annual plan"},
            ],
            'membership_status': [
                {"label": "Renew Membership", "value": "Renew my membership"},
                {"label": "Workout Plan", "value": "Suggest a workout plan"},
                {"label": "My Attendance", "value": "Show my attendance"},
            ],
            'renew_membership': [
                {"label": "Monthly", "value": "Monthly plan"},
                {"label": "Quarterly", "value": "Quarterly plan"},
                {"label": "Annual", "value": "Annual plan"},
            ],
            'workout_plan': [
                {"label": "Diet Plan", "value": "Give me a diet plan"},
                {"label": "My Membership", "value": "Check my membership"},
                {"label": "Trainers", "value": "Show trainers"},
            ],
            'diet_plan': [
                {"label": "Workout Plan", "value": "Suggest a workout plan"},
                {"label": "My Membership", "value": "Check my membership"},
            ],
            'trainer_information': [
                {"label": "Membership Plans", "value": "Show membership plans"},
                {"label": "Workout Plan", "value": "Suggest a workout plan"},
            ],
            'personal_training': [
                {"label": "Membership Plans", "value": "Show membership plans"},
                {"label": "Workout Plan", "value": "Suggest a workout plan"},
            ],
        }

        if context.pending_action:
            return [
                {"label": "Yes, proceed", "value": "Yes"},
                {"label": "No, cancel", "value": "No"},
            ]

        return qr.get(intent, [
            {"label": "Membership Plans", "value": "Show membership plans"},
            {"label": "Help", "value": "Help"},
        ])

    # --- Handlers ---

    def _handle_greeting(self, db, user_id, entities, context):
        if self.is_vendor_bot() and self.get_vendor_greeting():
            return self.get_vendor_greeting()
        name = self.get_vendor_name() or "FitLife Gym"
        status = self.gym_service.check_membership_status(db, user_id)
        if status['is_member'] and status['status'] == 'active':
            return f"Welcome back! 💪 Your membership is active with {status['days_remaining']} days remaining. How can I help you today?"
        elif status['is_member'] and status['status'] == 'expired':
            return "Hello! I noticed your membership has expired. Would you like to renew it?"
        return f"Hello! Welcome to {name}! 🏋️ I can help you with memberships, workout plans, personal training, and more. Would you like to join?"

    def _handle_goodbye(self, db, user_id, entities, context):
        return "Goodbye! Keep crushing those fitness goals! 💪 See you at the gym!"

    def _handle_help(self, db, user_id, entities, context):
        from ..ai.help_menus import get_help_menu
        return get_help_menu("gym", self.get_vendor_name())

    def _handle_registration(self, db, user_id, entities, context):
        status = self.gym_service.check_membership_status(db, user_id)
        if status['is_member'] and status['status'] == 'active':
            return f"You're already a member! Your membership expires on {status['end_date'].strftime('%B %d, %Y')}."

        # Check if user specified plan type directly ("book monthly plan")
        membership_type = entities.get('membership_type')
        if membership_type:
            plan = self.gym_service.get_plan_by_name(db, membership_type, vendor_id=self._vid())
            if plan:
                context.set_pending_action('confirm_registration')
                context.set_state('selected_plan_id', plan.id)
                return f"Great choice! The {plan.name} is {self.price(plan.price)} for {plan.duration_months} month(s). Would you like to proceed?"

        context.set_pending_action('registration')
        return self._get_plans_message(db)

    def _handle_membership_plans(self, db, user_id, entities, context):
        context.set_pending_action('view_plans')
        return self._get_plans_message(db)

    def _get_plans_message(self, db):
        plans = self.gym_service.get_membership_plans(db, vendor_id=self._vid())
        if not plans:
            return "Sorry, no membership plans are currently available."
        lines = ["Here are our membership plans:\n"]
        for plan in plans:
            lines.append(f"📋 {plan.name} - {self.price(plan.price)}")
            lines.append(f"   Duration: {plan.duration_months} month(s)")
            if plan.description:
                lines.append(f"   {plan.description}")
            lines.append("")
        lines.append("Which plan would you like? (Monthly, Quarterly, or Annual)")
        return "\n".join(lines)

    def _handle_membership_price(self, db, user_id, entities, context):
        return self._get_plans_message(db)

    def _handle_membership_status(self, db, user_id, entities, context):
        status = self.gym_service.check_membership_status(db, user_id)
        if not status['is_member']:
            return "You're not registered as a gym member yet. Would you like to see our membership plans?"
        if status['status'] == 'active':
            member = status['member']
            plan = status['plan']
            lines = [
                "Your Membership Status:\n",
                f"📋 Plan: {plan.name if plan else 'N/A'}",
                f"📅 Expires: {status['end_date'].strftime('%B %d, %Y')}",
                f"⏳ Days Remaining: {status['days_remaining']}",
            ]
            if member.trainer:
                lines.append(f"👤 Trainer: {member.trainer.name}")
            return "\n".join(lines)
        return f"Your membership has expired {status['days_expired']} days ago. Would you like to renew?"

    def _handle_renew_membership(self, db, user_id, entities, context):
        status = self.gym_service.check_membership_status(db, user_id)
        if not status['is_member']:
            return "You're not registered yet. Would you like to see our membership plans to join?"
        context.set_pending_action('renewal')
        if 'membership_type' in entities:
            plan = self.gym_service.get_plan_by_name(db, entities['membership_type'], vendor_id=self._vid())
            if plan:
                context.set_state('selected_plan_id', plan.id)
                return f"You've selected the {plan.name} ({self.price(plan.price)}). Shall I proceed with the renewal?"
        return self._get_plans_message(db) + "\n\nWhich plan would you like to renew with?"

    def _handle_cancel_membership(self, db, user_id, entities, context):
        status = self.gym_service.check_membership_status(db, user_id)
        if not status['is_member'] or status['status'] != 'active':
            return "You don't have an active membership to cancel."
        context.set_pending_action('cancel_membership')
        return "Are you sure you want to cancel your membership? You'll still have access until your current period ends."

    def _handle_personal_training(self, db, user_id, entities, context):
        status = self.gym_service.check_membership_status(db, user_id)
        if not status['is_member']:
            return "You need to be a gym member to get a personal trainer. Would you like to see our membership plans?"
        trainers = self.gym_service.get_trainers(db, vendor_id=self._vid())
        if not trainers:
            return "Sorry, no trainers are currently available."
        context.set_pending_action('assign_trainer')
        lines = ["Here are our available personal trainers:\n"]
        for t in trainers:
            lines.append(f"🏋️ {t.name}")
            lines.append(f"   Specialization: {t.specialization or 'General Fitness'}")
            lines.append(f"   Experience: {t.experience_years or 'N/A'} years")
            lines.append(f"   Rate: {self.price(t.hourly_rate)}/hour")
            lines.append("")
        lines.append("Would you like me to assign you a trainer?")
        return "\n".join(lines)

    def _handle_trainer_info(self, db, user_id, entities, context):
        trainers = self.gym_service.get_trainers(db, vendor_id=self._vid())
        if not trainers:
            return "No trainers are currently available."
        lines = ["Our Fitness Trainers:\n"]
        for t in trainers:
            lines.append(f"🏋️ {t.name}")
            if t.specialization:
                lines.append(f"   Specialization: {t.specialization}")
            if t.experience_years:
                lines.append(f"   Experience: {t.experience_years} years")
            if t.bio:
                lines.append(f"   {t.bio}")
            lines.append("")
        return "\n".join(lines)

    def _handle_workout_plan(self, db, user_id, entities, context):
        workout_type = entities.get('workout_type')
        result = self.gym_service.get_workout_recommendation(db, user_id, workout_type)
        workout = result['workout']
        lines = [f"{workout['name']}\n"]
        for i, ex in enumerate(workout['exercises'], 1):
            detail = ""
            if 'sets' in ex:
                detail = f" - {ex['sets']} sets x {ex['reps']}"
            elif 'duration' in ex:
                detail = f" - {ex['duration']}"
            lines.append(f"{i}. {ex['name']}{detail}")
        lines.append("\n💡 Remember to warm up before and cool down after!")
        return "\n".join(lines)

    def _handle_diet_plan(self, db, user_id, entities, context):
        diet = self.gym_service.get_diet_recommendation(db, user_id)
        lines = [f"{diet['title']}\n"]
        for meal in diet['meals']:
            lines.append(f"🍽️ {meal['time']}: {meal['suggestion']}")
        lines.append("\nTips:")
        for tip in diet['tips']:
            lines.append(f"• {tip}")
        return "\n".join(lines)

    def _handle_timings(self, db, user_id, entities, context):
        name = self.get_vendor_name() or "FitLife Gym"
        return (
            f"{name} Hours:\n\n"
            "⏰ Monday - Saturday: 5:00 AM - 11:00 PM\n"
            "⏰ Sunday: 6:00 AM - 9:00 PM\n\n"
            "🏊 Pool Hours: 6:00 AM - 9:00 PM (daily)\n"
            "🧘 Yoga Classes: Check schedule at reception"
        )

    def _handle_location(self, db, user_id, entities, context):
        name = self.get_vendor_name() or "FitLife Gym"
        loc = self._vendor_context.get("vendor_location", "123 Fitness Street, Health District") if self._vendor_context else "123 Fitness Street, Health District"
        return (
            f"{name} Location:\n\n"
            f"📍 {loc}\n"
            "🚗 Free parking available\n"
            "🚇 Near Metro Station\n\n"
            "📞 Contact: (555) 123-4567"
        )

    def _handle_attendance(self, db, user_id, entities, context):
        attendance = self.gym_service.get_attendance(db, user_id, days=30)
        if not attendance:
            return "No attendance records found for the past 30 days. Keep visiting the gym! 💪"
        lines = [f"Your Gym Visits (Last 30 Days): {len(attendance)} visits\n"]
        for record in attendance[:5]:
            lines.append(f"📅 {record.check_in.strftime('%B %d, %Y at %I:%M %p')}")
        if len(attendance) > 5:
            lines.append(f"\n...and {len(attendance) - 5} more visits")
        return "\n".join(lines)

    def _handle_plan_selection(self, db, user_id, entities, context):
        plan_type = context.current_intent.replace('select_', '')
        plan = self.gym_service.get_plan_by_name(db, plan_type, vendor_id=self._vid())
        if not plan:
            return "Sorry, that plan is not available."
        context.set_state('selected_plan_id', plan.id)
        pending = context.pending_action
        if pending in ['registration', 'renewal', 'view_plans']:
            context.set_pending_action(f'confirm_{pending}')
            return f"Great choice! The {plan.name} is {self.price(plan.price)} for {plan.duration_months} month(s). Would you like to proceed?"
        return f"The {plan.name} costs {self.price(plan.price)}. Would you like to sign up?"

    def _handle_confirmation(self, db, user_id, entities, context):
        pending = context.pending_action
        plan_id = context.get_state('selected_plan_id')
        if pending in ['confirm_registration', 'confirm_view_plans'] and plan_id:
            try:
                member = self.gym_service.register_member(db, user_id, plan_id)
                plan = self.gym_service.get_plan_by_id(db, plan_id)
                context.clear_pending_action()
                return (
                    f"🎉 Your membership request has been submitted!\n\n"
                    f"📋 Plan: {plan.name if plan else 'N/A'}\n"
                    f"💰 Amount: {self.price(plan.price) if plan else 'N/A'}\n"
                    f"📅 Valid until: {member.membership_end.strftime('%B %d, %Y')}\n\n"
                    f"Your request has been sent to the gym admin for confirmation. Welcome to FitLife Gym!"
                )
            except Exception:
                return "Sorry, there was an error processing your membership. Please try again."
        elif pending == 'confirm_renewal' and plan_id:
            result = self.gym_service.renew_membership(db, user_id, plan_id)
            context.clear_pending_action()
            return result['message']
        elif pending == 'cancel_membership':
            result = self.gym_service.cancel_membership(db, user_id)
            context.clear_pending_action()
            return result['message']
        return "I'm not sure what you're confirming. How can I help you?"

    def _handle_cancellation(self, db, user_id, entities, context):
        context.clear_pending_action()
        return "No problem! Let me know if there's anything else I can help you with."

    def _handle_unknown(self, db, user_id, entities, context):
        from ..ai.help_menus import get_help_menu
        return "I'm not sure I understand.\n\n" + get_help_menu("gym", self.get_vendor_name())


def get_gym_bot() -> GymBot:
    return GymBot()
