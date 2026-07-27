"""
Smart Packing List Generator - Utility Functions
AI-powered packing suggestions based on destination, weather, and trip details
"""

import sqlite3
import requests
from datetime import datetime, timedelta
import json

def get_weather_for_destination(destination, start_date):
    """
    Fetch weather forecast for destination.
    Uses OpenWeatherMap API (you'll need to add your API key)
    Falls back to seasonal estimates if API unavailable
    """
    # TODO: Add your OpenWeatherMap API key
    API_KEY = 'YOUR_OPENWEATHER_API_KEY'
    
    try:
        # Try to get weather forecast
        url = f'http://api.openweathermap.org/data/2.5/forecast?q={destination}&appid={API_KEY}&units=metric'
        response = requests.get(url, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            # Extract temperature range and conditions
            temps = [item['main']['temp'] for item in data['list'][:8]]  # Next 24 hours
            conditions = [item['weather'][0]['main'].lower() for item in data['list'][:8]]
            
            avg_temp = sum(temps) / len(temps)
            
            # Determine weather type
            if 'rain' in conditions or 'drizzle' in conditions:
                weather_type = 'rainy'
            elif avg_temp < 10:
                weather_type = 'cold'
            elif avg_temp < 20:
                weather_type = 'cool'
            elif avg_temp < 28:
                weather_type = 'warm'
            else:
                weather_type = 'hot'
            
            temp_range = f"{min(temps):.0f}°C - {max(temps):.0f}°C"
            
            return weather_type, temp_range
    except:
        pass
    
    # Fallback: Estimate based on destination and season
    return estimate_weather_by_season(destination, start_date)

def estimate_weather_by_season(destination, start_date):
    """Estimate weather based on destination and season"""
    dest_lower = destination.lower()
    date_obj = datetime.strptime(start_date, '%Y-%m-%d') if isinstance(start_date, str) else start_date
    month = date_obj.month
    
    # Simple heuristics
    beach_destinations = ['goa', 'bali', 'thailand', 'maldives', 'phuket', 'miami', 'hawaii']
    cold_destinations = ['swiss', 'alps', 'iceland', 'norway', 'alaska', 'lapland', 'manali']
    tropical_destinations = ['singapore', 'malaysia', 'indonesia', 'philippines']
    
    # Beach destinations (usually warm/hot)
    if any(beach in dest_lower for beach in beach_destinations):
        if month in [6, 7, 8]:  # Monsoon season in some areas
            return 'rainy', '25°C - 32°C'
        return 'hot', '28°C - 35°C'
    
    # Cold/Mountain destinations
    if any(cold in dest_lower for cold in cold_destinations):
        if month in [12, 1, 2]:
            return 'cold', '-5°C - 5°C'
        elif month in [6, 7, 8]:
            return 'cool', '10°C - 20°C'
        return 'cold', '0°C - 10°C'
    
    # Tropical (hot and humid year-round)
    if any(trop in dest_lower for trop in tropical_destinations):
        return 'hot', '27°C - 33°C'
    
    # Default: Temperate seasonal pattern (Northern Hemisphere)
    if month in [12, 1, 2]:
        return 'cold', '0°C - 10°C'
    elif month in [3, 4, 5]:
        return 'cool', '10°C - 20°C'
    elif month in [6, 7, 8]:
        return 'warm', '20°C - 30°C'
    else:  # 9, 10, 11
        return 'cool', '10°C - 20°C'

def generate_smart_packing_list(user_id, itinerary_id, destination, trip_type, start_date, end_date, db_path='travel_assistant.db'):
    """
    Generate intelligent packing list based on trip parameters
    Returns packing_list_id
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    try:
        # Calculate trip duration
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        days = (end - start).days + 1
        
        # Get weather info
        weather_type, temp_range = get_weather_for_destination(destination, start_date)
        
        # Create packing list record
        cursor.execute('''
            INSERT INTO packing_lists (user_id, itinerary_id, destination, trip_type, start_date, end_date, days, weather_type, temperature_range)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, itinerary_id, destination, trip_type, start_date, end_date, days, weather_type, temp_range))
        
        packing_list_id = cursor.lastrowid
        
        # Fetch relevant item templates
        items = cursor.execute('''
            SELECT * FROM item_templates
            WHERE (applicable_trip_types = 'all' OR applicable_trip_types LIKE ?)
            AND (weather_conditions = 'all' OR weather_conditions LIKE ?)
            AND min_days <= ?
        ''', (f'%{trip_type}%', f'%{weather_type}%', days)).fetchall()
        
        # Insert items into packing list
        for item in items:
            # Smart quantity calculation
            quantity = calculate_smart_quantity(item['item_name'], item['category'], days)
            
            cursor.execute('''
                INSERT INTO packing_items (packing_list_id, category, item_name, quantity, is_essential, notes)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (packing_list_id, item['category'], item['item_name'], quantity, item['is_essential'], item['notes']))
        
        # Add user's custom items
        custom_items = cursor.execute('''
            SELECT * FROM user_custom_items
            WHERE user_id = ? AND is_always_include = 1
        ''', (user_id,)).fetchall()
        
        for custom in custom_items:
            cursor.execute('''
                INSERT INTO packing_items (packing_list_id, category, item_name, quantity, is_essential, notes)
                VALUES (?, ?, ?, 1, 0, 'User custom item')
            ''', (packing_list_id, custom['category'], custom['item_name']))
        
        conn.commit()
        
        return packing_list_id, weather_type, temp_range
        
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def calculate_smart_quantity(item_name, category, days):
    """Calculate intelligent quantity based on item type and trip duration"""
    item_lower = item_name.lower()
    
    # Daily items (one per day + extras)
    if 'underwear' in item_lower or 'socks' in item_lower:
        return days + 2  # Extra pairs
    
    # Every 2-3 days
    if 't-shirt' in item_lower or 'top' in item_lower or 'shirt' in item_lower:
        return max(3, (days // 2) + 1)
    
    # Weekly items
    if 'pants' in item_lower or 'jeans' in item_lower:
        return max(2, (days // 5) + 1)
    
    # Single items (regardless of duration)
    single_items = ['jacket', 'hat', 'sunglasses', 'camera', 'charger', 'passport', 
                   'pillow', 'towel', 'brush', 'razor', 'phone']
    if any(single in item_lower for single in single_items):
        return 1
    
    # Default: 1-2 based on trip length
    return 1 if days <= 3 else 2

def get_packing_list_with_items(packing_list_id, db_path='travel_assistant.db'):
    """Retrieve complete packing list with all items, grouped by category"""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    
    try:
        # Get packing list details
        packing_list = conn.execute('''
            SELECT * FROM packing_lists WHERE id = ?
        ''', (packing_list_id,)).fetchone()
        
        if not packing_list:
            return None
        
        # Get all items grouped by category
        items = conn.execute('''
            SELECT 
                category,
                item_name,
                quantity,
                is_checked,
                is_essential,
                notes,
                id
            FROM packing_items
            WHERE packing_list_id = ?
            ORDER BY is_essential DESC, category, item_name
        ''', (packing_list_id,)).fetchall()
        
        # Group items by category
        grouped_items = {}
        for item in items:
            category = item['category']
            if category not in grouped_items:
                grouped_items[category] = []
            grouped_items[category].append(dict(item))
        
        # Calculate progress
        total_items = len(items)
        checked_items = sum(1 for item in items if item['is_checked'])
        progress_percent = (checked_items / total_items * 100) if total_items > 0 else 0
        
        return {
            'details': dict(packing_list),
            'items_by_category': grouped_items,
            'total_items': total_items,
            'checked_items': checked_items,
            'progress_percent': progress_percent
        }
        
    finally:
        conn.close()

def toggle_item_checked(item_id, db_path='travel_assistant.db'):
    """Toggle the checked status of a packing item"""
    conn = sqlite3.connect(db_path)
    try:
        conn.execute('''
            UPDATE packing_items 
            SET is_checked = 1 - is_checked
            WHERE id = ?
        ''', (item_id,))
        conn.commit()
        return True
    except:
        conn.rollback()
        return False
    finally:
        conn.close()

def add_custom_item_to_list(packing_list_id, category, item_name, quantity=1, notes='', db_path='travel_assistant.db'):
    """Add a custom item to an existing packing list"""
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO packing_items (packing_list_id, category, item_name, quantity, is_essential, notes)
            VALUES (?, ?, ?, ?, 0, ?)
        ''', (packing_list_id, category, item_name, quantity, notes))
        conn.commit()
        return cursor.lastrowid
    except:
        conn.rollback()
        return None
    finally:
        conn.close()

def remove_item_from_list(item_id, db_path='travel_assistant.db'):
    """Remove an item from packing list"""
    conn = sqlite3.connect(db_path)
    try:
        conn.execute('DELETE FROM packing_items WHERE id = ?', (item_id,))
        conn.commit()
        return True
    except:
        conn.rollback()
        return False
    finally:
        conn.close()

def get_user_packing_lists(user_id, db_path='travel_assistant.db'):
    """Get all packing lists for a user"""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    
    try:
        lists = conn.execute('''
            SELECT 
                pl.*,
                COUNT(pi.id) as total_items,
                SUM(pi.is_checked) as checked_items
            FROM packing_lists pl
            LEFT JOIN packing_items pi ON pl.id = pi.packing_list_id
            WHERE pl.user_id = ?
            GROUP BY pl.id
            ORDER BY pl.created_at DESC
        ''', (user_id,)).fetchall()
        
        return [dict(row) for row in lists]
    finally:
        conn.close()

def send_packing_reminder(packing_list_id, days_before=2, db_path='travel_assistant.db'):
    """
    Check if reminder should be sent (2 days before departure)
    In production, this would trigger email/SMS notification
    Returns True if reminder should be sent
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    
    try:
        packing_list = conn.execute('''
            SELECT * FROM packing_lists WHERE id = ?
        ''', (packing_list_id,)).fetchone()
        
        if not packing_list:
            return False
        
        start_date = datetime.strptime(packing_list['start_date'], '%Y-%m-%d')
        today = datetime.now()
        days_until_trip = (start_date - today).days
        
        if days_until_trip == days_before:
            # Get checked status
            items = conn.execute('''
                SELECT COUNT(*) as total, SUM(is_checked) as checked
                FROM packing_items WHERE packing_list_id = ?
            ''', (packing_list_id,)).fetchone()
            
            if items['checked'] < items['total']:
                # TODO: Send email/SMS reminder
                print(f"⏰ REMINDER: {days_until_trip} days until your trip to {packing_list['destination']}!")
                print(f"   Progress: {items['checked']}/{items['total']} items packed")
                return True
        
        return False
        
    finally:
        conn.close()

def export_packing_list_pdf(packing_list_id, output_path, db_path='travel_assistant.db'):
    """
    Export packing list as printable PDF
    Requires reportlab library
    """
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        
        data = get_packing_list_with_items(packing_list_id, db_path)
        if not data:
            return False
        
        doc = SimpleDocTemplate(output_path, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()
        
        # Title
        title = Paragraph(f"<b>Packing List - {data['details']['destination']}</b>", styles['Heading1'])
        elements.append(title)
        elements.append(Spacer(1, 12))
        
        # Trip details
        details_text = f"""
        <b>Trip Duration:</b> {data['details']['days']} days<br/>
        <b>Dates:</b> {data['details']['start_date']} to {data['details']['end_date']}<br/>
        <b>Weather:</b> {data['details']['weather_type'].title()} ({data['details']['temperature_range']})<br/>
        <b>Progress:</b> {data['checked_items']}/{data['total_items']} items packed
        """
        elements.append(Paragraph(details_text, styles['Normal']))
        elements.append(Spacer(1, 20))
        
        # Items by category
        for category, items in data['items_by_category'].items():
            # Category header
            cat_header = Paragraph(f"<b>{category}</b>", styles['Heading2'])
            elements.append(cat_header)
            elements.append(Spacer(1, 6))
            
            # Create table
            table_data = [['☐', 'Item', 'Qty', 'Notes']]
            for item in items:
                checkbox = '☑' if item['is_checked'] else '☐'
                essential = '⭐' if item['is_essential'] else ''
                table_data.append([
                    checkbox,
                    f"{essential} {item['item_name']}",
                    str(item['quantity']),
                    item['notes'] or ''
                ])
            
            table = Table(table_data, colWidths=[30, 200, 40, 200])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            elements.append(table)
            elements.append(Spacer(1, 12))
        
        doc.build(elements)
        return True
        
    except ImportError:
        print("reportlab library not installed. Run: pip install reportlab")
        return False
    except Exception as e:
        print(f"Error generating PDF: {e}")
        return False
