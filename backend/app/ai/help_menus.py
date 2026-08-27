"""Category-specific help menus with supported commands and examples."""

HELP_MENUS = {
    "grocery": """🛒 Here's everything I can help with:

📦 BROWSE & SEARCH
• "Show products" — View all available products
• "Show categories" — Browse by category
• "Show me fruits" — Products in a category
• "Do you have rice?" — Search for a product

🛒 CART MANAGEMENT
• "Add 2 bananas" — Add items to cart
• "Add 2 kg rice and 1 milk" — Add multiple items
• "Show my cart" — View cart contents
• "Remove rice" — Remove from cart
• "Clear cart" — Empty entire cart

📝 ORDERS
• "Place order" / "Checkout" — Place your order
• "Order status" — Track current order
• "Order history" — View past orders
• "Repeat last order" — Reorder previous items

💡 OTHER
• "Recommend products" — Get suggestions
• "Delivery info" — Delivery details
• "Help" — Show this menu

🗣️ I understand English, Hindi, Marathi & Hinglish!
Example: "2 kilo chawal cart me add kar do" ✅""",

    "restaurant": """🍽️ Here's everything I can help with:

📜 MENU
• "Show menu" — View full menu
• "Vegetarian options" — Veg dishes only
• "Non-veg options" — Non-veg dishes
• "Spicy food" — Spicy dishes
• "Recommend something" — Chef's picks

🛒 ORDERING
• "Order 2 paneer tikka" — Add to order
• "Show my order" — View current order
• "Place order" / "Confirm order" — Finalize
• "Cancel order" — Cancel current order
• "Order status" — Track your order
• "Order history" — Past orders

🪑 RESERVATIONS
• "Book table for 4" — Reserve a table
• "My reservations" — View bookings

ℹ️ INFO
• "Restaurant timings" — Opening hours
• "Location" — Address & contact
• "Delivery info" — Delivery details
• "Help" — Show this menu

🗣️ I understand English, Hindi, Marathi & Hinglish!""",

    "gym": """🏋️ Here's everything I can help with:

📋 MEMBERSHIPS
• "Show membership plans" — Available plans
• "Monthly plan" / "Annual plan" — Specific plan
• "My membership" — Your membership status
• "Renew membership" — Extend membership
• "Cancel membership" — Cancel plan

👤 TRAINERS
• "Show trainers" — Available trainers
• "I need a trainer" — Get personal training

🏃 FITNESS
• "Workout plan" — Get exercise recommendations
• "Diet plan" — Nutrition guidance
• "My attendance" — Gym visit history

ℹ️ INFO
• "Gym timings" — Opening hours
• "Location" — Gym address
• "Help" — Show this menu

🗣️ I understand English, Hindi, Marathi & Hinglish!"""
}

def get_help_menu(category: str, vendor_name: str = "") -> str:
    menu = HELP_MENUS.get(category, "I can help you with various services. What would you like to do?")
    if vendor_name:
        return f"Welcome to {vendor_name}!\n\n{menu}"
    return menu
