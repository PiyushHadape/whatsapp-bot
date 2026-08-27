"""
Database seed script - Run this to populate the database with sample data
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, init_db
from app.models import *
from datetime import datetime
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def seed_gym_data(db):
    """Gym data is now managed by vendors through the vendor panel"""
    print("  ℹ Gym data: Vendors add plans/trainers through the panel.")
    return
    # Legacy seed data below — no longer used
    plans = [
        GymMembershipPlan(
            name="Monthly Plan",
            duration_months=1,
            price=49.99,
            description="Perfect for trying out our gym",
            features="Full gym access, Locker room, Free WiFi",
            is_active=True
        ),
        GymMembershipPlan(
            name="Quarterly Plan",
            duration_months=3,
            price=129.99,
            description="Save 15% with our 3-month plan",
            features="Full gym access, Locker room, Free WiFi, 2 PT sessions",
            is_active=True
        ),
        GymMembershipPlan(
            name="Annual Plan",
            duration_months=12,
            price=449.99,
            description="Best value - Save 25%",
            features="Full gym access, Locker room, Free WiFi, 12 PT sessions, Nutrition consultation",
            is_active=True
        ),
    ]
    
    for plan in plans:
        existing = db.query(GymMembershipPlan).filter(GymMembershipPlan.name == plan.name).first()
        if not existing:
            db.add(plan)
    
    # Trainers
    trainers = [
        GymTrainer(
            name="Mike Johnson",
            specialization="Weight Training & Bodybuilding",
            experience_years=8,
            bio="Certified personal trainer specializing in muscle building and strength training.",
            is_available=True,
            hourly_rate=50.00
        ),
        GymTrainer(
            name="Sarah Williams",
            specialization="Cardio & HIIT",
            experience_years=5,
            bio="Expert in high-intensity training and weight loss programs.",
            is_available=True,
            hourly_rate=45.00
        ),
        GymTrainer(
            name="David Chen",
            specialization="Yoga & Flexibility",
            experience_years=10,
            bio="Certified yoga instructor with expertise in mobility and recovery.",
            is_available=True,
            hourly_rate=55.00
        ),
    ]
    
    for trainer in trainers:
        existing = db.query(GymTrainer).filter(GymTrainer.name == trainer.name).first()
        if not existing:
            db.add(trainer)
    
    db.commit()
    print("Gym data seeded!")


def seed_restaurant_data(db):
    """Restaurant data is now managed by vendors through the vendor panel"""
    print("  ℹ Restaurant data: Vendors add menu items through the panel.")
    return
    
    # Categories
    categories_data = [
        ("Appetizers", "Start your meal with our delicious starters"),
        ("Main Course", "Hearty and satisfying main dishes"),
        ("Pizza", "Hand-tossed pizzas with fresh toppings"),
        ("Burgers", "Juicy burgers made with premium beef"),
        ("Salads", "Fresh and healthy salad options"),
        ("Beverages", "Refreshing drinks and beverages"),
        ("Desserts", "Sweet treats to end your meal"),
    ]
    
    categories = {}
    for name, desc in categories_data:
        existing = db.query(RestaurantCategory).filter(RestaurantCategory.name == name).first()
        if not existing:
            cat = RestaurantCategory(name=name, description=desc, is_active=True)
            db.add(cat)
            db.flush()
            categories[name] = cat.id
        else:
            categories[name] = existing.id
    
    # Menu Items
    menu_items = [
        # Appetizers
        ("Spring Rolls", "Appetizers", "Crispy vegetable spring rolls with sweet chili sauce", 6.99, True, False, 0),
        ("Chicken Wings", "Appetizers", "Spicy buffalo wings with blue cheese dip", 9.99, False, True, 3),
        ("Garlic Bread", "Appetizers", "Toasted bread with garlic butter and herbs", 4.99, True, False, 0),
        
        # Main Course
        ("Grilled Salmon", "Main Course", "Fresh Atlantic salmon with lemon butter sauce", 18.99, False, False, 0),
        ("Chicken Tikka Masala", "Main Course", "Tender chicken in creamy tomato curry", 14.99, False, True, 2),
        ("Vegetable Stir Fry", "Main Course", "Mixed vegetables in Asian sauce with rice", 12.99, True, False, 1),
        ("Beef Steak", "Main Course", "8oz ribeye steak with mashed potatoes", 24.99, False, False, 0),
        
        # Pizza
        ("Margherita Pizza", "Pizza", "Classic tomato, mozzarella, and fresh basil", 12.99, True, False, 0),
        ("Pepperoni Pizza", "Pizza", "Loaded with pepperoni and melted cheese", 14.99, False, False, 0),
        ("BBQ Chicken Pizza", "Pizza", "BBQ sauce, grilled chicken, and onions", 15.99, False, False, 0),
        ("Spicy Veggie Pizza", "Pizza", "Jalapeños, peppers, and hot sauce", 13.99, True, True, 3),
        
        # Burgers
        ("Classic Cheeseburger", "Burgers", "Beef patty with cheese, lettuce, tomato", 10.99, False, False, 0),
        ("Spicy Jalapeño Burger", "Burgers", "With jalapeños, pepper jack cheese", 12.99, False, True, 3),
        ("Veggie Burger", "Burgers", "Plant-based patty with all the fixings", 11.99, True, False, 0),
        
        # Salads
        ("Caesar Salad", "Salads", "Romaine lettuce, parmesan, croutons", 8.99, True, False, 0),
        ("Greek Salad", "Salads", "Fresh vegetables, feta cheese, olives", 9.99, True, False, 0),
        
        # Beverages
        ("Fresh Lemonade", "Beverages", "Freshly squeezed lemonade", 3.99, True, False, 0),
        ("Iced Tea", "Beverages", "Refreshing iced tea", 2.99, True, False, 0),
        ("Cola", "Beverages", "Classic cola drink", 2.49, True, False, 0),
        
        # Desserts
        ("Chocolate Cake", "Desserts", "Rich chocolate layer cake", 6.99, True, False, 0),
        ("Ice Cream Sundae", "Desserts", "Vanilla ice cream with toppings", 5.99, True, False, 0),
        ("Cheesecake", "Desserts", "New York style cheesecake", 7.99, True, False, 0),
    ]
    
    for item_data in menu_items:
        name, category, desc, price, is_veg, is_spicy, spice_level = item_data
        existing = db.query(RestaurantMenuItem).filter(RestaurantMenuItem.name == name).first()
        if not existing:
            item = RestaurantMenuItem(
                category_id=categories[category],
                name=name,
                description=desc,
                price=price,
                is_vegetarian=is_veg,
                is_spicy=is_spicy,
                spice_level=spice_level,
                is_available=True,
                preparation_time=15
            )
            db.add(item)
    
    db.commit()
    print("Restaurant data seeded!")


def seed_grocery_data(db):
    """Grocery data is now managed by vendors through the vendor panel"""
    print("  ℹ Grocery data: Vendors add products through the panel.")
    return
    
    # Categories
    categories_data = [
        ("Fruits & Vegetables", "Fresh produce"),
        ("Dairy & Eggs", "Milk, cheese, eggs, and more"),
        ("Grains & Cereals", "Rice, wheat, oats, and breakfast cereals"),
        ("Beverages", "Juices, soft drinks, and water"),
        ("Snacks", "Chips, cookies, and munchies"),
        ("Meat & Seafood", "Fresh and frozen meats"),
        ("Pantry Staples", "Oils, spices, and cooking essentials"),
    ]
    
    categories = {}
    for name, desc in categories_data:
        existing = db.query(GroceryCategory).filter(GroceryCategory.name == name).first()
        if not existing:
            cat = GroceryCategory(name=name, description=desc, is_active=True)
            db.add(cat)
            db.flush()
            categories[name] = cat.id
        else:
            categories[name] = existing.id
    
    # Products — realistic Indian prices
    products = [
        # Fruits & Vegetables (piece-based items use "piece", weight-based use "kg")
        ("Bananas", "Fruits & Vegetables", "Fresh yellow bananas", 8, "piece", 200),
        ("Apples", "Fruits & Vegetables", "Fresh Shimla apples", 120, "kg", 80),
        ("Tomatoes", "Fruits & Vegetables", "Fresh ripe tomatoes", 40, "kg", 100),
        ("Onions", "Fruits & Vegetables", "Fresh onions", 35, "kg", 150),
        ("Potatoes", "Fruits & Vegetables", "Fresh potatoes", 30, "kg", 120),
        ("Carrots", "Fruits & Vegetables", "Fresh carrots", 45, "kg", 90),
        
        # Dairy & Eggs
        ("Milk", "Dairy & Eggs", "Amul full cream milk", 65, "litre", 50),
        ("Eggs", "Dairy & Eggs", "Farm fresh eggs (dozen)", 85, "dozen", 40),
        ("Butter", "Dairy & Eggs", "Amul salted butter 100g", 55, "pack", 35),
        ("Cheese", "Dairy & Eggs", "Amul cheese slices", 120, "pack", 25),
        ("Curd", "Dairy & Eggs", "Fresh curd 400g", 40, "pack", 30),
        
        # Grains & Cereals
        ("Rice", "Grains & Cereals", "Sona Masoori rice", 55, "kg", 100),
        ("Basmati Rice", "Grains & Cereals", "Premium basmati rice", 90, "kg", 60),
        ("Wheat Flour", "Grains & Cereals", "Aashirvaad atta", 45, "kg", 80),
        ("Oats", "Grains & Cereals", "Quaker rolled oats 400g", 140, "pack", 45),
        ("Toor Dal", "Grains & Cereals", "Premium toor dal", 145, "kg", 50),
        ("Poha", "Grains & Cereals", "Thick poha flakes", 40, "kg", 60),
        
        # Beverages
        ("Orange Juice", "Beverages", "Real fruit juice 1L", 99, "pack", 30),
        ("Cola", "Beverages", "Coca-Cola 2L bottle", 95, "bottle", 50),
        ("Water", "Beverages", "Bisleri water 5L", 55, "bottle", 100),
        ("Tea", "Beverages", "Tata tea gold 500g", 260, "pack", 40),
        ("Coffee", "Beverages", "Nescafe classic 100g", 310, "pack", 30),
        
        # Snacks
        ("Potato Chips", "Snacks", "Lays classic salted 130g", 30, "pack", 60),
        ("Parle-G", "Snacks", "Parle-G biscuits 800g", 55, "pack", 80),
        ("Maggi", "Snacks", "Maggi 2-minute noodles pack of 4", 56, "pack", 60),
        ("Nuts Mix", "Snacks", "Mixed dry fruits 250g", 250, "pack", 25),
        
        # Meat & Seafood
        ("Chicken", "Meat & Seafood", "Fresh chicken whole", 180, "kg", 40),
        ("Mutton", "Meat & Seafood", "Fresh goat meat", 650, "kg", 20),
        ("Fish", "Meat & Seafood", "Fresh rohu fish", 220, "kg", 30),
        
        # Pantry Staples
        ("Sunflower Oil", "Pantry Staples", "Fortune sunflower oil 1L", 140, "bottle", 40),
        ("Mustard Oil", "Pantry Staples", "Fortune mustard oil 1L", 170, "bottle", 60),
        ("Sugar", "Pantry Staples", "White granulated sugar", 45, "kg", 80),
        ("Salt", "Pantry Staples", "Tata salt 1kg", 25, "pack", 100),
        ("Turmeric", "Pantry Staples", "MDH turmeric powder 100g", 45, "pack", 40),
        ("Red Chili Powder", "Pantry Staples", "MDH red chili powder 100g", 55, "pack", 40),
        ("Ghee", "Pantry Staples", "Amul ghee 500ml", 310, "pack", 30),
        ("Paneer", "Pantry Staples", "Fresh paneer 200g", 80, "pack", 25),
        ("Bread", "Pantry Staples", "Fresh bread loaf", 40, "pack", 50),
    ]
    
    for product_data in products:
        name, category, desc, price, unit, stock = product_data
        existing = db.query(GroceryProduct).filter(GroceryProduct.name == name).first()
        if not existing:
            product = GroceryProduct(
                category_id=categories[category],
                name=name,
                description=desc,
                price=price,
                unit=unit,
                stock_quantity=stock,
                is_available=True
            )
            db.add(product)
    
    db.commit()
    print("Grocery data seeded!")


def seed_vendors(db):
    """Seed default vendor accounts with new schema"""
    print("Seeding vendor accounts...")

    vendors = [
        {
            "username": "gym_vendor",
            "password": "Vendor@123",
            "name": "FitLife Gym Admin",
            "vendor_type": "gym",
            "business_name": "FitLife Gym",
            "owner_name": "Admin",
            "email": "gym@vendor.com",
            "category": "gym",
            "phone": "9876543210",
            "location": "Panvel",
        },
        {
            "username": "restaurant_vendor",
            "password": "Vendor@123",
            "name": "Tasty Bites Admin",
            "vendor_type": "restaurant",
            "business_name": "Tasty Bites",
            "owner_name": "Admin",
            "email": "restaurant@vendor.com",
            "category": "restaurant",
            "phone": "9876543211",
            "location": "Mumbai",
        },
        {
            "username": "grocery_vendor",
            "password": "Vendor@123",
            "name": "FreshMart Admin",
            "vendor_type": "grocery",
            "business_name": "FreshMart",
            "owner_name": "Admin",
            "email": "grocery@vendor.com",
            "category": "grocery",
            "phone": "9876543212",
            "location": "Pune",
        },
    ]

    for v in vendors:
        existing = db.query(Vendor).filter(Vendor.username == v["username"]).first()
        if not existing:
            vendor = Vendor(
                username=v["username"],
                password_hash=pwd_context.hash(v["password"]),
                name=v["name"],
                vendor_type=v["vendor_type"],
                business_name=v.get("business_name", v["name"]),
                owner_name=v.get("owner_name", ""),
                email=v.get("email", ""),
                category=v.get("category", v["vendor_type"]),
                phone=v.get("phone", ""),
                location=v.get("location", ""),
                is_active=True,
            )
            db.add(vendor)

    db.commit()
    print("Vendor accounts seeded!")
    print("  gym@vendor.com / Vendor@123")
    print("  restaurant@vendor.com / Vendor@123")
    print("  grocery@vendor.com / Vendor@123")


def main():
    """Main seed function"""
    print("Initializing database...")
    init_db()
    
    db = SessionLocal()
    try:
        seed_gym_data(db)
        seed_restaurant_data(db)
        seed_grocery_data(db)
        seed_vendors(db)
        print("\n✅ Database seeded successfully!")
    except Exception as e:
        print(f"\n❌ Error seeding database: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
