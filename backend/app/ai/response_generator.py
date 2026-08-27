from typing import Dict, Any, Optional, List
from .context_manager import ConversationContext
import random

class ResponseGenerator:
    def __init__(self):
        self.clarification_templates = [
            "I'm not quite sure what you mean. Could you please rephrase that?",
            "I didn't quite catch that. Could you be more specific?",
            "I'm having trouble understanding. Could you try saying it differently?",
        ]
        
        self.error_templates = [
            "I'm sorry, something went wrong. Please try again.",
            "Oops! There was an error processing your request. Please try again.",
        ]
    
    def generate_clarification(self, context: ConversationContext, 
                               possible_intents: List[str] = None) -> str:
        """Generate clarification request"""
        if possible_intents and len(possible_intents) > 1:
            options = ", ".join([self._intent_to_readable(i) for i in possible_intents[:3]])
            return f"I'm not sure what you'd like to do. Did you mean: {options}?"
        
        return random.choice(self.clarification_templates)
    
    def generate_error(self, error_type: str = None) -> str:
        """Generate error message"""
        if error_type == "not_found":
            return "I couldn't find what you're looking for. Please try again."
        elif error_type == "invalid_input":
            return "That doesn't seem right. Could you check and try again?"
        elif error_type == "unauthorized":
            return "You need to be logged in to do that."
        
        return random.choice(self.error_templates)
    
    def generate_low_confidence_response(self, intent: str, confidence: float, 
                                         bot_type: str) -> str:
        """Generate response when confidence is low"""
        readable_intent = self._intent_to_readable(intent)
        
        responses = [
            f"I think you might be asking about {readable_intent}. Is that correct?",
            f"Did you mean {readable_intent}? Please confirm.",
            f"Just to make sure - are you asking about {readable_intent}?",
        ]
        
        return random.choice(responses)
    
    def _intent_to_readable(self, intent: str) -> str:
        """Convert intent tag to readable format"""
        readable_map = {
            # Gym
            'gym_registration': 'joining the gym',
            'membership_plans': 'membership plans',
            'membership_price': 'membership prices',
            'membership_status': 'your membership status',
            'renew_membership': 'renewing your membership',
            'cancel_membership': 'canceling your membership',
            'personal_training': 'personal training',
            'trainer_information': 'trainer information',
            'workout_plan': 'workout plans',
            'diet_plan': 'diet plans',
            'gym_timings': 'gym timings',
            'gym_location': 'gym location',
            'attendance': 'attendance records',
            
            # Restaurant
            'restaurant_menu': 'viewing the menu',
            'food_search': 'finding food',
            'food_recommendation': 'food recommendations',
            'place_order': 'placing an order',
            'order_status': 'order status',
            'table_booking': 'booking a table',
            'vegetarian_food': 'vegetarian options',
            'spicy_food': 'spicy food options',
            
            # Grocery
            'product_search': 'finding products',
            'add_to_cart': 'adding to cart',
            'view_cart': 'viewing your cart',
            'place_order': 'placing an order',
            'order_status': 'order status',
        }
        
        return readable_map.get(intent, intent.replace('_', ' '))
    
    def format_list(self, items: List[str], conjunction: str = "and") -> str:
        """Format a list into natural language"""
        if not items:
            return ""
        if len(items) == 1:
            return items[0]
        if len(items) == 2:
            return f"{items[0]} {conjunction} {items[1]}"
        
        return f"{', '.join(items[:-1])}, {conjunction} {items[-1]}"
    
    def format_price(self, price: float) -> str:
        """Format price"""
        from ..utils.currency import format_inr
        return format_inr(price)
    
    def format_date(self, date_str: str) -> str:
        """Format date for display"""
        from datetime import datetime
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d')
            return date.strftime('%B %d, %Y')
        except:
            return date_str


# Singleton
_response_generator = None

def get_response_generator() -> ResponseGenerator:
    global _response_generator
    if _response_generator is None:
        _response_generator = ResponseGenerator()
    return _response_generator
