"""
Database Migration: Smart Packing List Generator
Adds tables for packing lists, items, and categories
"""

import sqlite3

def upgrade_database(db_path='travel_assistant.db'):
    """Add packing list related tables to existing database"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # 1. Packing Lists Table (one per trip/itinerary)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS packing_lists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                itinerary_id INTEGER,
                destination TEXT NOT NULL,
                trip_type TEXT NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                days INTEGER NOT NULL,
                weather_type TEXT,
                temperature_range TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (itinerary_id) REFERENCES itineraries(id)
            )
        ''')
        
        # 2. Packing Items Table (specific items in a list)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS packing_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                packing_list_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                item_name TEXT NOT NULL,
                quantity INTEGER DEFAULT 1,
                is_checked INTEGER DEFAULT 0,
                is_essential INTEGER DEFAULT 0,
                notes TEXT,
                FOREIGN KEY (packing_list_id) REFERENCES packing_lists(id) ON DELETE CASCADE
            )
        ''')
        
        # 3. Item Templates Table (pre-defined item suggestions)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS item_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                item_name TEXT NOT NULL,
                applicable_trip_types TEXT NOT NULL,
                weather_conditions TEXT,
                is_essential INTEGER DEFAULT 0,
                min_days INTEGER DEFAULT 1,
                notes TEXT
            )
        ''')
        
        # 4. User Custom Items (personalized recurring items)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_custom_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                item_name TEXT NOT NULL,
                is_always_include INTEGER DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        
        conn.commit()
        
        # Populate item templates with smart defaults
        populate_item_templates(conn)
        
        print("✅ Database migration completed successfully!")
        print("   - Created packing_lists table")
        print("   - Created packing_items table")
        print("   - Created item_templates table")
        print("   - Created user_custom_items table")
        print("   - Populated item templates with defaults")
        
    except sqlite3.Error as e:
        print(f"❌ Database error: {e}")
        conn.rollback()
    finally:
        conn.close()

def populate_item_templates(conn):
    """Populate item templates with comprehensive defaults"""
    cursor = conn.cursor()
    
    # Check if already populated
    count = cursor.execute('SELECT COUNT(*) FROM item_templates').fetchone()[0]
    if count > 0:
        print("   Item templates already populated, skipping...")
        return
    
    templates = [
        # CLOTHING - General
        ('Clothing', 'Underwear', 'all', 'all', 1, 1, 'Pack at least one per day'),
        ('Clothing', 'Socks', 'all', 'all', 1, 1, 'Pack extras for comfort'),
        ('Clothing', 'T-shirts/Tops', 'all', 'all', 1, 1, 'Casual daily wear'),
        ('Clothing', 'Pants/Jeans', 'all', 'all', 1, 1, '2-3 pairs recommended'),
        ('Clothing', 'Sleepwear', 'all', 'all', 1, 1, 'Comfortable pajamas'),
        
        # CLOTHING - Weather specific
        ('Clothing', 'Light jacket', 'all', 'cool,cold', 0, 1, 'For cooler evenings'),
        ('Clothing', 'Heavy winter jacket', 'mountain,city,adventure', 'cold', 1, 1, 'Essential for cold climates'),
        ('Clothing', 'Rain jacket/Poncho', 'all', 'rainy', 0, 1, 'Waterproof recommended'),
        ('Clothing', 'Sweaters/Hoodies', 'all', 'cool,cold', 0, 2, 'Layering essential'),
        ('Clothing', 'Thermal underwear', 'mountain,adventure', 'cold', 0, 3, 'For extreme cold'),
        ('Clothing', 'Swimsuit', 'beach', 'hot,warm', 1, 1, 'Essential for beach trips'),
        ('Clothing', 'Sun hat', 'beach,city', 'hot', 0, 1, 'Protect from sun'),
        ('Clothing', 'Beanie/Winter hat', 'mountain,adventure', 'cold', 0, 1, 'Keep head warm'),
        ('Clothing', 'Gloves', 'mountain,adventure', 'cold', 0, 1, 'Thermal or waterproof'),
        ('Clothing', 'Scarf', 'all', 'cold,cool', 0, 2, 'Versatile accessory'),
        
        # CLOTHING - Activity specific
        ('Clothing', 'Hiking boots', 'mountain,adventure', 'all', 1, 1, 'Broken-in and waterproof'),
        ('Clothing', 'Comfortable walking shoes', 'city,heritage,history', 'all', 1, 1, 'Lots of walking expected'),
        ('Clothing', 'Sandals/Flip-flops', 'beach', 'hot,warm', 1, 1, 'Beach essential'),
        ('Clothing', 'Formal outfit', 'city', 'all', 0, 3, 'For nice restaurants/events'),
        ('Clothing', 'Workout clothes', 'all', 'all', 0, 3, 'If hotel has gym'),
        ('Clothing', 'Quick-dry clothes', 'beach,adventure', 'all', 0, 2, 'Practical for activities'),
        
        # TOILETRIES - Essential
        ('Toiletries', 'Toothbrush', 'all', 'all', 1, 1, 'Travel-size recommended'),
        ('Toiletries', 'Toothpaste', 'all', 'all', 1, 1, 'TSA compliant size'),
        ('Toiletries', 'Shampoo', 'all', 'all', 1, 1, 'Travel-size or hotel provided'),
        ('Toiletries', 'Soap/Body wash', 'all', 'all', 1, 1, 'Travel-size'),
        ('Toiletries', 'Deodorant', 'all', 'all', 1, 1, 'Essential daily item'),
        ('Toiletries', 'Razor', 'all', 'all', 0, 2, 'Disposable or electric'),
        ('Toiletries', 'Sunscreen', 'beach,city', 'hot,warm', 1, 1, 'SPF 30+ recommended'),
        ('Toiletries', 'Lip balm with SPF', 'all', 'hot,cold', 0, 1, 'Prevents chapped lips'),
        ('Toiletries', 'Moisturizer', 'all', 'all', 0, 1, 'Travel-size'),
        ('Toiletries', 'Hair brush/comb', 'all', 'all', 0, 1, 'Compact travel version'),
        ('Toiletries', 'Feminine hygiene products', 'all', 'all', 0, 1, 'As needed'),
        ('Toiletries', 'Medications', 'all', 'all', 1, 1, 'Prescriptions + pain relievers'),
        ('Toiletries', 'First aid kit', 'adventure,mountain', 'all', 1, 1, 'Band-aids, antiseptic'),
        ('Toiletries', 'Insect repellent', 'beach,adventure', 'hot,warm', 0, 1, 'DEET-based recommended'),
        ('Toiletries', 'Hand sanitizer', 'all', 'all', 1, 1, 'Travel essential'),
        ('Toiletries', 'Tissues/Wet wipes', 'all', 'all', 0, 1, 'Multi-purpose'),
        
        # DOCUMENTS - Essential
        ('Documents', 'Passport', 'all', 'all', 1, 1, 'Check expiration date!'),
        ('Documents', 'Visa documents', 'all', 'all', 1, 1, 'If required for destination'),
        ('Documents', 'Travel insurance', 'all', 'all', 1, 1, 'Print and digital copy'),
        ('Documents', 'Flight tickets', 'all', 'all', 1, 1, 'Digital + printed backup'),
        ('Documents', 'Hotel confirmations', 'all', 'all', 1, 1, 'All accommodation bookings'),
        ('Documents', 'Driver license', 'all', 'all', 0, 1, 'If planning to rent car'),
        ('Documents', 'Credit/Debit cards', 'all', 'all', 1, 1, 'Notify bank of travel'),
        ('Documents', 'Cash (local currency)', 'all', 'all', 1, 1, 'For tips and small purchases'),
        ('Documents', 'Emergency contacts list', 'all', 'all', 1, 1, 'Physical copy'),
        ('Documents', 'Vaccination certificate', 'all', 'all', 0, 1, 'If required'),
        ('Documents', 'Travel itinerary', 'all', 'all', 0, 1, 'Printed copy'),
        ('Documents', 'Photocopies of passport', 'all', 'all', 1, 1, 'Keep separate from original'),
        
        # ELECTRONICS
        ('Electronics', 'Phone', 'all', 'all', 1, 1, 'Essential communication'),
        ('Electronics', 'Phone charger', 'all', 'all', 1, 1, 'Don\'t forget!'),
        ('Electronics', 'Power bank', 'all', 'all', 1, 1, '10000mAh+ recommended'),
        ('Electronics', 'Universal adapter', 'all', 'all', 1, 1, 'Check destination plug type'),
        ('Electronics', 'Camera', 'all', 'all', 0, 2, 'If not using phone'),
        ('Electronics', 'Camera charger', 'all', 'all', 0, 2, 'If bringing camera'),
        ('Electronics', 'Headphones/Earbuds', 'all', 'all', 0, 1, 'For flights/entertainment'),
        ('Electronics', 'E-reader/Tablet', 'all', 'all', 0, 3, 'For long flights'),
        ('Electronics', 'Laptop', 'city', 'all', 0, 3, 'If working remotely'),
        ('Electronics', 'Laptop charger', 'city', 'all', 0, 3, 'If bringing laptop'),
        ('Electronics', 'Memory cards', 'all', 'all', 0, 2, 'Extra storage for photos'),
        ('Electronics', 'Charging cables', 'all', 'all', 1, 1, 'Multiple devices'),
        
        # ACCESSORIES
        ('Accessories', 'Backpack/Daypack', 'all', 'all', 1, 1, 'For daily excursions'),
        ('Accessories', 'Reusable water bottle', 'all', 'all', 1, 1, 'Stay hydrated'),
        ('Accessories', 'Sunglasses', 'beach,city', 'hot,warm', 0, 1, 'UV protection'),
        ('Accessories', 'Travel pillow', 'all', 'all', 0, 2, 'For long flights'),
        ('Accessories', 'Eye mask', 'all', 'all', 0, 2, 'Better sleep on flights'),
        ('Accessories', 'Earplugs', 'all', 'all', 0, 2, 'For noisy accommodations'),
        ('Accessories', 'Travel locks', 'all', 'all', 0, 1, 'TSA-approved'),
        ('Accessories', 'Luggage tags', 'all', 'all', 1, 1, 'Identify your bags'),
        ('Accessories', 'Packing cubes', 'all', 'all', 0, 2, 'Organize efficiently'),
        ('Accessories', 'Ziplock bags', 'all', 'all', 0, 1, 'Liquids, wet items'),
        ('Accessories', 'Umbrella', 'all', 'rainy', 0, 1, 'Compact travel size'),
        ('Accessories', 'Beach bag', 'beach', 'all', 0, 1, 'For beach days'),
        ('Accessories', 'Laundry bag', 'all', 'all', 0, 3, 'Separate dirty clothes'),
        ('Accessories', 'Shopping bag (foldable)', 'all', 'all', 0, 3, 'For souvenirs'),
        
        # ENTERTAINMENT
        ('Entertainment', 'Book/Magazine', 'all', 'all', 0, 3, 'For downtime'),
        ('Entertainment', 'Travel journal', 'all', 'all', 0, 3, 'Document memories'),
        ('Entertainment', 'Playing cards', 'all', 'all', 0, 3, 'Group entertainment'),
        ('Entertainment', 'Downloaded movies/shows', 'all', 'all', 0, 3, 'Offline entertainment'),
        
        # BEACH SPECIFIC
        ('Beach Gear', 'Beach towel', 'beach', 'all', 1, 1, 'Quick-dry recommended'),
        ('Beach Gear', 'Snorkel gear', 'beach', 'all', 0, 2, 'If planning water activities'),
        ('Beach Gear', 'Waterproof phone case', 'beach', 'all', 0, 2, 'Protect electronics'),
        ('Beach Gear', 'Beach umbrella', 'beach', 'all', 0, 3, 'For shade'),
        ('Beach Gear', 'Cooler bag', 'beach', 'all', 0, 3, 'Keep drinks cold'),
        
        # ADVENTURE SPECIFIC
        ('Adventure Gear', 'Trekking poles', 'mountain,adventure', 'all', 0, 2, 'Reduces knee strain'),
        ('Adventure Gear', 'Headlamp/Flashlight', 'adventure,mountain', 'all', 1, 1, 'Essential for camping'),
        ('Adventure Gear', 'Multi-tool/Swiss knife', 'adventure', 'all', 0, 2, 'Various uses'),
        ('Adventure Gear', 'Water purification tablets', 'adventure', 'all', 0, 2, 'Safe drinking water'),
        ('Adventure Gear', 'Emergency whistle', 'adventure,mountain', 'all', 0, 2, 'Safety item'),
        ('Adventure Gear', 'Rope/Paracord', 'adventure', 'all', 0, 3, 'Multi-purpose'),
        ('Adventure Gear', 'Camping gear', 'adventure', 'all', 0, 3, 'If camping - tent, sleeping bag'),
        
        # HEALTH & SAFETY
        ('Health & Safety', 'Travel insurance card', 'all', 'all', 1, 1, 'Keep accessible'),
        ('Health & Safety', 'Prescription medications', 'all', 'all', 1, 1, 'Original containers'),
        ('Health & Safety', 'Motion sickness meds', 'all', 'all', 0, 2, 'For prone travelers'),
        ('Health & Safety', 'Allergy medications', 'all', 'all', 0, 1, 'If needed'),
        ('Health & Safety', 'Vitamins/Supplements', 'all', 'all', 0, 3, 'Daily routine'),
        ('Health & Safety', 'Face masks', 'all', 'all', 0, 1, 'Extra precaution'),
        ('Health & Safety', 'Altitude sickness meds', 'mountain', 'all', 0, 1, 'For high altitudes'),
    ]
    
    cursor.executemany(
        'INSERT INTO item_templates (category, item_name, applicable_trip_types, weather_conditions, is_essential, min_days, notes) VALUES (?, ?, ?, ?, ?, ?, ?)',
        templates
    )
    
    conn.commit()
    print(f"   Populated {len(templates)} item templates")

if __name__ == '__main__':
    upgrade_database()
