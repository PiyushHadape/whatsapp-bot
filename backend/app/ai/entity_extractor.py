import re
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

class EntityExtractor:
    def __init__(self):
        self.quantity_patterns = [
            r'(\d+(?:\.\d+)?)\s*(kg|kilogram|kilo|g|gram|liter|l|litre|ml|piece|pieces|pack|packs|dozen|box|boxes)',
            r'(\d+(?:\.\d+)?)\s*(?:of\s+)?(\w+)',
        ]
        
        self.time_patterns = {
            'today': 0,
            'tomorrow': 1,
            'day after tomorrow': 2,
            'next week': 7,
        }
        
        self.number_words = {
            'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
            'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
            'a': 1, 'an': 1, 'couple': 2, 'few': 3, 'several': 4
        }
    
    def extract(self, message: str, intent: str, bot_type: str) -> Dict[str, Any]:
        """Extract entities based on message, intent, and bot type"""
        entities = {}
        message_lower = message.lower()
        
        # Common extractions
        entities.update(self._extract_quantity(message_lower))
        entities.update(self._extract_time(message_lower))
        entities.update(self._extract_numbers(message_lower))
        
        # Bot-specific extractions
        if bot_type == 'gym':
            entities.update(self._extract_gym_entities(message_lower, intent))
        elif bot_type == 'restaurant':
            entities.update(self._extract_restaurant_entities(message_lower, intent))
        elif bot_type == 'grocery':
            entities.update(self._extract_grocery_entities(message_lower, intent))
        
        return entities
    
    def _extract_quantity(self, message: str) -> Dict[str, Any]:
        """Extract quantity and unit"""
        entities = {}
        
        for pattern in self.quantity_patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                groups = match.groups()
                if len(groups) >= 2:
                    try:
                        entities['quantity'] = float(groups[0])
                    except:
                        pass
                    entities['unit'] = groups[1] if len(groups) > 1 else 'piece'
                break
        
        return entities
    
    def _extract_time(self, message: str) -> Dict[str, Any]:
        """Extract time-related entities"""
        entities = {}
        
        # Check for relative days
        for term, days in self.time_patterns.items():
            if term in message:
                target_date = datetime.now() + timedelta(days=days)
                entities['date'] = target_date.strftime('%Y-%m-%d')
                break
        
        # Extract specific time (HH:MM pattern)
        time_match = re.search(r'(\d{1,2}):?(\d{2})?\s*(am|pm|AM|PM)?', message)
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2)) if time_match.group(2) else 0
            period = time_match.group(3)
            
            if period and period.lower() == 'pm' and hour < 12:
                hour += 12
            elif period and period.lower() == 'am' and hour == 12:
                hour = 0
            
            entities['time'] = f"{hour:02d}:{minute:02d}"
        
        # Check for time words
        if 'morning' in message:
            entities['time_period'] = 'morning'
        elif 'afternoon' in message:
            entities['time_period'] = 'afternoon'
        elif 'evening' in message:
            entities['time_period'] = 'evening'
        elif 'night' in message:
            entities['time_period'] = 'night'
        
        return entities
    
    def _extract_numbers(self, message: str) -> Dict[str, Any]:
        """Extract numeric values"""
        entities = {}
        
        # Check for number words
        for word, value in self.number_words.items():
            if re.search(rf'\b{word}\b', message):
                if 'quantity' not in entities:
                    entities['quantity'] = value
                break
        
        # Direct number extraction
        numbers = re.findall(r'\b(\d+(?:\.\d+)?)\b', message)
        if numbers and 'quantity' not in entities:
            entities['quantity'] = float(numbers[0])
        
        return entities
    
    def _extract_gym_entities(self, message: str, intent: str) -> Dict[str, Any]:
        """Extract gym-specific entities"""
        entities = {}
        
        # Membership type
        if 'monthly' in message or 'month' in message:
            entities['membership_type'] = 'monthly'
        elif 'quarterly' in message or 'quarter' in message or '3 month' in message:
            entities['membership_type'] = 'quarterly'
        elif 'annual' in message or 'yearly' in message or 'year' in message:
            entities['membership_type'] = 'annual'
        
        # Workout preferences
        workout_types = ['cardio', 'strength', 'yoga', 'hiit', 'crossfit', 'weight training', 
                        'muscle building', 'fat loss', 'weight loss', 'endurance']
        for workout in workout_types:
            if workout in message:
                entities['workout_type'] = workout
                break
        
        # Fitness goals
        goals = ['lose weight', 'gain muscle', 'build strength', 'improve fitness', 
                'stay healthy', 'tone up', 'bulk up']
        for goal in goals:
            if goal in message:
                entities['fitness_goal'] = goal
                break
        
        return entities
    
    def _extract_restaurant_entities(self, message: str, intent: str) -> Dict[str, Any]:
        """Extract restaurant-specific entities"""
        entities = {}
        
        # Party size
        party_match = re.search(r'(?:table\s+for|party\s+of|for)\s+(\d+|' + '|'.join(self.number_words.keys()) + ')', message)
        if party_match:
            size = party_match.group(1)
            if size in self.number_words:
                entities['party_size'] = self.number_words[size]
            else:
                entities['party_size'] = int(size)
        
        # Food preferences
        if 'vegetarian' in message or 'veg' in message:
            entities['food_type'] = 'vegetarian'
        elif 'non-veg' in message or 'non veg' in message or 'meat' in message:
            entities['food_type'] = 'non_vegetarian'
        
        if 'spicy' in message:
            entities['spicy'] = True
        if 'mild' in message:
            entities['spicy'] = False
        
        # Order type
        if 'delivery' in message:
            entities['order_type'] = 'delivery'
        elif 'dine' in message or 'eat here' in message:
            entities['order_type'] = 'dine_in'
        elif 'takeaway' in message or 'take away' in message or 'pickup' in message:
            entities['order_type'] = 'takeaway'
        
        return entities
    
    def _extract_grocery_entities(self, message: str, intent: str) -> Dict[str, Any]:
        """Extract grocery-specific entities"""
        entities = {}
        
        # Common grocery items
        common_items = ['rice', 'wheat', 'flour', 'sugar', 'salt', 'oil', 'milk', 
                       'bread', 'butter', 'eggs', 'vegetables', 'fruits', 'meat',
                       'chicken', 'fish', 'dal', 'pulses', 'spices', 'tea', 'coffee']
        
        for item in common_items:
            if item in message:
                entities['product_name'] = item
                break
        
        # Budget constraints
        budget_match = re.search(r'(?:under|below|less than|within|budget of)\s*\$?\s*(\d+)', message)
        if budget_match:
            entities['budget'] = float(budget_match.group(1))
        
        return entities
    
    def extract_product_mention(self, message: str) -> Optional[str]:
        """Extract product/item name from message"""
        cleaned = message.lower().strip()
        
        # Remove common command phrases (longest first to avoid partial matches)
        remove_phrases = [
            'add to cart', 'add to order', 'add to my cart', 'add to my order',
            'remove from cart', 'remove from order',
            'place my order', 'place order', 'place an order',
            'confirm order', 'confirm my order', 'cancel order',
            'i want to order', 'i want to buy', 'i want to add',
            'i would like', 'i will take', 'i will have',
            'do you have', 'is there', 'show me', 'can you',
            'proceed to checkout',
            'i want', 'i need', 'i ll take', 'i ll have',
            'get me', 'give me',
            'add', 'remove', 'delete', 'buy', 'order',
            'find', 'search', 'please', 'some', 'the', 'a', 'an',
            'confirm', 'place', 'checkout', 'check out',
            'yes', 'no', 'ok', 'okay', 'sure', 'proceed',
            'to cart', 'to order', 'my', 'me',
        ]
        
        for phrase in remove_phrases:
            cleaned = cleaned.replace(phrase, '')
        
        # Remove quantity patterns
        cleaned = re.sub(r'\d+(?:\.\d+)?\s*(kg|kilogram|g|gram|liter|l|litre|ml|piece|pieces|pack|packs|dozen|bottle|bottles)', '', cleaned)
        cleaned = re.sub(r'\b(one|two|three|four|five|six|seven|eight|nine|ten)\b', '', cleaned)
        # Remove standalone numbers
        cleaned = re.sub(r'\b\d+\b', '', cleaned)
        
        # Clean up
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        # Don't return very short strings that are likely noise
        if not cleaned or len(cleaned) < 2:
            return None
        
        return cleaned


# Singleton
_entity_extractor = None

def get_entity_extractor() -> EntityExtractor:
    global _entity_extractor
    if _entity_extractor is None:
        _entity_extractor = EntityExtractor()
    return _entity_extractor
