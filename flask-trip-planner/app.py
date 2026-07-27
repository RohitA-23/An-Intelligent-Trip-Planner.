# app.py
import os
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
import sqlite3
from sqlite3 import Error
import json
import random
import requests
from datetime import datetime

# --- Import utility functions ---
from utils import plan_itinerary_for, chatbot_response, get_nearby_places, convert_currency, mock_search_flights, mock_search_hotels, recommend_destinations

# --- 2FACTOR.IN OTP Configuration (Keep as is) ---
API_KEY = 'd46afcf9-baf8-11f0-bdde-0200cd936042'
BASE_URL = 'https://2factor.in/API/V1'

def send_otp_to_mobile(mobile_number):
    """Sends an OTP using 2Factor.in AUTOGEN endpoint and returns the Session ID (Details)."""
    if mobile_number.startswith('+'):
        mobile_number = mobile_number[1:] 
    url = f"{BASE_URL}/{API_KEY}/SMS/{mobile_number}/AUTOGEN"
    try:
        response = requests.get(url)
        data = response.json()
        if data.get('Status') == 'Success':
            session_id = data.get('Details') 
            print(f"\n--- 2FACTOR.IN OTP Request Sent. Session ID: {session_id} to {mobile_number} ---\n")
            return session_id 
        else:
            print(f"2Factor.in Send OTP Error: {data.get('Details', 'Unknown error')}")
            return None
    except requests.exceptions.RequestException as e:
        print(f"HTTP Request Error during 2Factor.in Send OTP: {e}")
        return None

def verify_otp_for_mobile(session_id, otp_code):
    """Verifies an OTP against 2Factor.in VERIFY endpoint."""
    url = f"{BASE_URL}/{API_KEY}/SMS/VERIFY/{session_id}/{otp_code}"
    try:
        response = requests.get(url)
        data = response.json()
        if data.get('Status') == 'Success' and data.get('Details') == 'OTP Matched':
            return True
        else:
            print(f"2Factor.in Verify OTP Failed: {data.get('Details', 'OTP Mismatch/Expired')}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"HTTP Request Error during 2Factor.in Verify OTP: {e}")
        return False

app = Flask(__name__)
app.secret_key = 'super_secret_key' 

# Database connection
def get_db_connection():
    conn = sqlite3.connect('travel_assistant.db')
    conn.row_factory = sqlite3.Row
    return conn

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

class User(UserMixin):
    def __init__(self, id, username, email, mobile_number, is_verified=0):
        self.id = id
        self.username = username
        self.email = email
        self.mobile_number = mobile_number
        self.is_verified = bool(is_verified)
    
    @property
    def is_active(self):
        return self.is_verified

@login_manager.user_loader
def load_user(user_id):
    conn = get_db_connection()
    user = None
    try:
        user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    finally:
        conn.close() # Ensure connection closes after lookup
        
    if user:
        return User(user['id'], user['username'], user['email'], user['mobile_number'], user['is_verified'])
    return None

# Database Initialization
def init_db():
    conn = get_db_connection()
    try:
        # User Table (used for OTP flow)
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                email TEXT NOT NULL,
                mobile_number TEXT NOT NULL UNIQUE,
                is_verified INTEGER DEFAULT 0
            )
        ''')
        # Destinations Table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS destinations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                budget_range TEXT NOT NULL,
                description TEXT
            )
        ''')
        # Itineraries Table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS itineraries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                destination_id INTEGER,
                days INTEGER,
                schedule TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (destination_id) REFERENCES destinations(id)
            )
        ''')
        # Expenses Table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                itinerary_id INTEGER,
                category TEXT,
                amount REAL,
                currency TEXT,
                date DATE,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (itinerary_id) REFERENCES itineraries(id)
            )
        ''')
        
        # Insert a more comprehensive set of sample destinations if not exist
        existing = conn.execute('SELECT COUNT(*) FROM destinations').fetchone()[0]
        if existing == 0:
            samples = [
                ('Paris', 'city', 'medium', 'Romantic city with Eiffel Tower.'),
                ('Bali', 'beach', 'low', 'Beautiful beaches and culture.'),
                ('Swiss Alps', 'adventure', 'high', 'Mountains for skiing and hiking.'),
                ('New York', 'city', 'high', 'Bustling metropolis with skyscrapers.'),
                ('Thailand', 'beach', 'low', 'Exotic beaches and street food.'),
                ('Goa', 'beach', 'low', 'Sun, sand, and vibrant nightlife.'),
                ('Jaipur', 'heritage', 'low', 'The Pink City with historical forts and palaces.'),
                ('Manali', 'mountain', 'medium', 'Himalayan resort town for adventure sports.'),
                ('Rome', 'history', 'medium', 'Ancient ruins and cultural landmarks.'),
                ('Tokyo', 'city', 'high', 'Futuristic metropolis with deep traditions.')
            ]
            conn.executemany('INSERT INTO destinations (name, type, budget_range, description) VALUES (?, ?, ?, ?)', samples)
        
        conn.commit()
    except Error as e:
        print(f"Database error during init: {e}")
    finally:
        conn.close()

# --- Authentication Routes ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        mobile_number = request.form['mobile_number']
        
        conn = get_db_connection()
        try:
            existing_user = conn.execute('SELECT * FROM users WHERE mobile_number = ?', (mobile_number,)).fetchone()
            if existing_user:
                flash('Mobile number already registered. Please login.', 'danger')
                return redirect(url_for('login'))
                
            conn.execute('INSERT INTO users (username, email, mobile_number, is_verified) VALUES (?, ?, ?, ?)', 
                         (username, email, mobile_number, 0))
            conn.commit()
            
            session_id = send_otp_to_mobile(mobile_number) 
            
            if session_id:
                flash(f'Registration initiated. An OTP has been sent to {mobile_number}.', 'info')
                return redirect(url_for('verify_otp', session_id=session_id, flow='register', mobile_number=mobile_number))
            else:
                flash('Failed to send OTP. Check mobile number format or API key.', 'danger')
                return redirect(url_for('register'))
        except sqlite3.IntegrityError:
            flash('Email or Mobile number already registered.', 'danger')
            return render_template('register.html')
        except Exception as e:
            flash(f'An unexpected error occurred: {e}', 'danger')
            return render_template('register.html')
        finally:
            conn.close() # Connection closed in all scenarios
            
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        mobile_number = request.form['mobile_number']
        
        conn = get_db_connection()
        user = None
        try:
            user = conn.execute('SELECT * FROM users WHERE mobile_number = ?', (mobile_number,)).fetchone()
        finally:
            conn.close()
        
        if user:
            session_id = send_otp_to_mobile(mobile_number)
            if session_id:
                flash(f'An OTP has been sent to {mobile_number} for login.', 'info')
                return redirect(url_for('verify_otp', session_id=session_id, flow='login', mobile_number=mobile_number))
            else:
                flash('Failed to send OTP. Please try again.', 'danger')
                return redirect(url_for('login'))
        else:
            flash('Mobile number not found. Please register first.', 'danger')
    return render_template('login.html')

@app.route('/verify_otp', methods=['GET', 'POST'])
def verify_otp():
    session_id = request.args.get('session_id') or request.form.get('session_id')
    mobile_number = request.args.get('mobile_number') or request.form.get('mobile_number')
    flow = request.args.get('flow') or request.form.get('flow')

    if request.method == 'POST':
        otp = request.form['otp']
        
        is_verified_by_service = verify_otp_for_mobile(session_id, otp)
        
        if is_verified_by_service:
            conn = get_db_connection()
            try:
                user_data = conn.execute('SELECT * FROM users WHERE mobile_number = ?', (mobile_number,)).fetchone()
                
                if not user_data:
                    flash("User data not found after successful verification.", 'danger')
                    return redirect(url_for('login'))

                user_obj = User(user_data['id'], user_data['username'], user_data['email'], user_data['mobile_number'], user_data['is_verified'])
                
                if flow == 'register' and not user_obj.is_verified:
                    conn.execute('UPDATE users SET is_verified = 1 WHERE id = ?', (user_obj.id,))
                    conn.commit()
                    user_obj.is_verified = 1
                    flash('Registration successful and account verified! You are now logged in.', 'success')
                elif flow == 'login' and not user_obj.is_verified:
                    flash('Account is not verified. Please complete registration or contact support.', 'danger')
                    return redirect(url_for('login'))
                elif flow == 'login':
                    flash('Login successful!', 'success')
                
                login_user(user_obj)
                return redirect(url_for('dashboard'))

            except Exception as e:
                flash(f"An unexpected database error occurred during login/verification: {e}", 'danger')
                return redirect(url_for('login'))
            finally:
                conn.close()
        else:
            flash('Invalid or expired OTP.', 'danger')
            return render_template('otp_verify.html', session_id=session_id, mobile_number=mobile_number, flow=flow)

    if not mobile_number or not flow or not session_id:
        flash('Verification failed: Missing required parameters. Please restart the process.', 'danger')
        return redirect(url_for('index'))
        
    return render_template('otp_verify.html', session_id=session_id, mobile_number=mobile_number, flow=flow)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

# --- Feature Routes ---

@app.route('/suggest_destinations', methods=['GET', 'POST'])
@login_required
def suggest_destinations():
    if request.method == 'POST':
        user_preferences = request.form['preferences'].lower().strip()
        user_budget_str = request.form['budget'].lower().strip()
        
        budget_map = {'high': 1000, 'medium': 700, 'low': 500}
        mock_budget_value = budget_map.get(user_budget_str, 1000)
        
        class MockPreferences:
            def __init__(self, interests, budget_value, budget_range_str):
                self.interests = interests
                self.budget = budget_value
                self.budget_range = budget_range_str

        mock_pref = MockPreferences(user_preferences, mock_budget_value, user_budget_str)
        destinations = recommend_destinations(mock_pref)
        
        if not destinations:
            flash("We couldn't find destinations matching your preferences. Try a broader search!", 'warning')
            
        return render_template('suggest_destinations.html', 
                               destinations=destinations, 
                               budget=user_budget_str, 
                               preferences=user_preferences)
        
    return render_template('suggest_form.html')

# Objective 2: Automated itinerary planner (FIXED)
@app.route('/plan_itinerary', methods=['GET', 'POST'])
@login_required
def plan_itinerary():
    # Fetch destinations for the form (GET and POST path initial)
    conn = get_db_connection()
    destinations_db = []
    try:
        destinations_db = conn.execute('SELECT * FROM destinations').fetchall()
    finally:
        conn.close()

    if request.method == 'POST':
        destination_id = request.form['destination_id']
        days = int(request.form['days'])
        
        conn = get_db_connection()
        try:
            # 1. READ: Get destination name
            destination_data = conn.execute('SELECT name FROM destinations WHERE id = ?', (destination_id,)).fetchone()
            
            if not destination_data:
                flash("Invalid destination selected.", 'danger')
                return redirect(url_for('plan_itinerary'))

            # Use the utility function for AI-driven itinerary planning
            destination_name = destination_data['name']
            schedule_list = plan_itinerary_for(destination_name, days)
            schedule = {item['day']: item['activities'] for item in schedule_list}
            
            # 2. WRITE: Insert itinerary (FIXED: Use explicit cursor for lastrowid)
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO itineraries (user_id, destination_id, days, schedule) VALUES (?, ?, ?, ?)',
                (current_user.id, destination_id, days, json.dumps(schedule))
            )
            itinerary_id = cursor.lastrowid # Correctly fetch lastrowid from cursor
            conn.commit()
            
            flash(f"Itinerary for {destination_name} planned successfully (ID: {itinerary_id}).", 'success')
            return render_template('itinerary.html', schedule=schedule, days=days, destination=destination_name)
        
        except sqlite3.OperationalError as e:
            flash(f"Database error (locked): {e}. Please try again.", 'danger')
            return redirect(url_for('plan_itinerary'))
            
        finally:
            conn.close()

    return render_template('plan_form.html', destinations=destinations_db)

@app.route('/bookings', methods=['GET', 'POST'])
@login_required
def bookings():
    if request.method == 'POST':
        origin = 'DEL'
        dest = 'BOM'
        depart = datetime.now().strftime('%Y-%m-%d')
        checkin = datetime.now().strftime('%Y-%m-%d')
        nights = 3
        
        flights = mock_search_flights(origin, dest, depart)
        hotels = mock_search_hotels(dest, checkin, nights)
        
        return render_template('bookings.html', flights=flights, hotels=hotels, search_performed=True)
    return render_template('bookings_form.html', search_performed=False)

@app.route('/nearby')
@login_required
def nearby():
    return render_template('nearby.html')

@app.route('/api/nearby', methods=['POST'])
@login_required
def api_nearby():
    data = request.json
    try:
        lat = float(data['lat'])
        lon = float(data['lon'])
        kind = data.get('kind', 'restaurant')
        
        places = get_nearby_places(lat, lon, kind)
        
        return jsonify({'status': 'success', 'places': places})
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Invalid coordinates or internal error: {e}'}), 400

@app.route('/chatbot', methods=['POST'])
@login_required
def chatbot():
    message = request.json.get('message', '')
    response_text = chatbot_response(message, current_user.id)
    return jsonify({'response': response_text})

# Objective 6: Budget planner and expense tracker (FIXED)
@app.route('/budget', methods=['GET', 'POST'])
@login_required
def budget():
    user_id = current_user.id
    itineraries_list = []
    expenses = []
    total = '0.00'
    
    # 1. Fetch data required for rendering (READ operations)
    conn = get_db_connection()
    try:
        # Fetch Itineraries
        itineraries = conn.execute('SELECT id, destination_id FROM itineraries WHERE user_id = ?', (user_id,)).fetchall()
        
        dest_map = {}
        for d in itineraries:
            dest_data = conn.execute('SELECT name FROM destinations WHERE id = ?', (d['destination_id'],)).fetchone()
            if dest_data:
                dest_map[d['id']] = dest_data['name']
        
        itineraries_list = [{'id': it['id'], 'name': f"Trip to {dest_map.get(it['id'], 'Unknown')}"} for it in itineraries]
        
        # Fetch Expenses
        expenses = conn.execute('SELECT * FROM expenses WHERE user_id = ? ORDER BY date DESC', (user_id,)).fetchall()
        total = sum(exp['amount'] for exp in expenses if exp['currency'] == 'USD') 
        total = f'{total:.2f}'

    except Exception as e:
        flash(f"Error fetching data: {e}", 'danger')
    finally:
        conn.close()

    # 2. Handle POST (WRITE operation)
    if request.method == 'POST':
        itinerary_id = request.form['itinerary_id']
        category = request.form['category']
        try:
            amount = float(request.form['amount'])
        except ValueError:
            flash("Invalid amount entered.", 'danger')
            return redirect(url_for('budget'))
            
        currency = request.form['currency'].upper()
        
        converted_amount = convert_currency(amount, currency, 'USD')
        
        final_amount = amount
        final_currency = currency
        flash_category = 'warning'
        flash_msg = f'Expense added, but currency conversion failed. Amount recorded as {final_amount:.2f} {final_currency}.'
        
        if converted_amount is not None:
            final_amount = converted_amount
            final_currency = 'USD'
            flash_msg = f'Expense of {amount} {currency} added and converted to ${final_amount:.2f} USD.'
            flash_category = 'success'

        conn_write = get_db_connection()
        try:
            conn_write.execute(
                'INSERT INTO expenses (user_id, itinerary_id, category, amount, currency, date) VALUES (?, ?, ?, ?, ?, ?)',
                (user_id, itinerary_id, category, final_amount, final_currency, datetime.now().date())
            )
            conn_write.commit()
            flash(flash_msg, flash_category)
        except sqlite3.OperationalError as e:
             flash(f"Database error (locked) during expense addition: {e}. Please try again.", 'danger')
        finally:
            conn_write.close()
        
        # Redirect after POST to refresh data (prevents form resubmission)
        return redirect(url_for('budget'))
    
    return render_template('budget_form.html', itineraries=itineraries_list, expenses=expenses, total=total)

if __name__ == '__main__':
    init_db() 
    app.run(debug=True, port=8000)