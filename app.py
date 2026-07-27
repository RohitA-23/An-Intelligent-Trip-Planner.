# app.py
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from sqlite3 import Error
import json
import random
import requests  # For currency conversion API (using free API as placeholder)
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'super_secret_key'  # Change this in production

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

class User(UserMixin):
    def __init__(self, id, username, email, password):
        self.id = id
        self.username = username
        self.email = email
        self.password = password

@login_manager.user_loader
def load_user(user_id):
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    if user:
        return User(user['id'], user['username'], user['email'], user['password'])
    return None

# Database connection
def get_db_connection():
    conn = sqlite3.connect('travel_assistant.db')
    conn.row_factory = sqlite3.Row
    return conn

# Initialize database with sample data
def init_db():
    conn = get_db_connection()
    try:
        # Create users table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL
            )
        ''')
        
        # Create destinations table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS destinations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL,  -- e.g., beach, adventure, city
                budget_range TEXT NOT NULL,  -- low, medium, high
                description TEXT
            )
        ''')
        
        # Create itineraries table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS itineraries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                destination_id INTEGER,
                days INTEGER,
                schedule TEXT,  -- JSON string
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (destination_id) REFERENCES destinations(id)
            )
        ''')
        
        # Create expenses table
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
        
        # Insert sample destinations if not exist
        existing = conn.execute('SELECT COUNT(*) FROM destinations').fetchone()[0]
        if existing == 0:
            samples = [
                ('Paris', 'city', 'medium', 'Romantic city with Eiffel Tower.'),
                ('Bali', 'beach', 'low', 'Beautiful beaches and culture.'),
                ('Swiss Alps', 'adventure', 'high', 'Mountains for skiing and hiking.'),
                ('New York', 'city', 'high', 'Bustling metropolis with skyscrapers.'),
                ('Thailand', 'beach', 'low', 'Exotic beaches and street food.')
            ]
            conn.executemany('INSERT INTO destinations (name, type, budget_range, description) VALUES (?, ?, ?, ?)', samples)
        
        conn.commit()
    except Error as e:
        print(e)
    finally:
        conn.close()

init_db()

# Routes

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)', (username, email, password))
            conn.commit()
            flash('Registration successful! Please log in.')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Email already registered.')
        finally:
            conn.close()
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            user_obj = User(user['id'], user['username'], user['email'], user['password'])
            login_user(user_obj)
            return redirect(url_for('dashboard'))
        flash('Invalid email or password.')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

# Objective 1: Personalized destination suggestions
@app.route('/suggest_destinations', methods=['GET', 'POST'])
@login_required
def suggest_destinations():
    if request.method == 'POST':
        preferences = request.form['preferences'].lower()  # e.g., beach, adventure
        budget = request.form['budget'].lower()  # low, medium, high
        
        conn = get_db_connection()
        destinations = conn.execute(
            'SELECT * FROM destinations WHERE type LIKE ? AND budget_range = ?',
            (f'%{preferences}%', budget)
        ).fetchall()
        conn.close()
        
        if not destinations:
            destinations = conn.execute('SELECT * FROM destinations WHERE budget_range = ?', (budget,)).fetchall()
        
        return render_template('suggest_destinations.html', destinations=destinations)
    return render_template('suggest_form.html')

# Objective 2: Automated itinerary planner
@app.route('/plan_itinerary', methods=['GET', 'POST'])
@login_required
def plan_itinerary():
    if request.method == 'POST':
        destination_id = request.form['destination_id']
        days = int(request.form['days'])
        
        # Simple optimization: Random activities per day
        activities = ['Sightseeing', 'Shopping', 'Dining', 'Relaxing', 'Adventure']
        schedule = {}
        for day in range(1, days + 1):
            schedule[day] = random.sample(activities, 3)
        
        conn = get_db_connection()
        conn.execute(
            'INSERT INTO itineraries (user_id, destination_id, days, schedule) VALUES (?, ?, ?, ?)',
            (current_user.id, destination_id, days, json.dumps(schedule))
        )
        itinerary_id = conn.lastrowid
        conn.commit()
        conn.close()
        
        return render_template('itinerary.html', schedule=schedule, days=days)
    conn = get_db_connection()
    destinations = conn.execute('SELECT * FROM destinations').fetchall()
    conn.close()
    return render_template('plan_form.html', destinations=destinations)

# Objective 3: Flight and hotel booking (simulated with dummy data and price alerts)
@app.route('/bookings', methods=['GET', 'POST'])
@login_required
def bookings():
    if request.method == 'POST':
        # Simulate booking
        flight_price = random.randint(100, 1000)
        hotel_price = random.randint(50, 500)
        deals = f'Flight: ${flight_price}, Hotel: ${hotel_price}'
        # In real: Integrate with API like Amadeus
        return render_template('bookings.html', deals=deals)
    return render_template('bookings_form.html')

# Objective 4: Nearby attractions (using GPS - JS will handle location)
@app.route('/nearby')
@login_required
def nearby():
    # Backend can fetch from DB, but real would use Google Maps API
    attractions = ['Eiffel Tower', 'Louvre Museum', 'Seine River']
    restaurants = ['Cafe de Flore', 'Le Jules Verne']
    return render_template('nearby.html', attractions=attractions, restaurants=restaurants)

# Objective 5: AI chatbot (simple rule-based, or integrate with xAI API placeholder)
@app.route('/chatbot', methods=['POST'])
@login_required
def chatbot():
    message = request.json['message']
    # Simple responses
    responses = {
        'hello': 'Hi! How can I help with your travel?',
        'weather': 'Weather is sunny!',  # Real: API call
        'default': 'Sorry, I didn\'t understand.'
    }
    response = responses.get(message.lower(), responses['default'])
    # For real AI: Use xAI API - redirect to https://x.ai/api for details
    return jsonify({'response': response})

# Objective 6: Budget planner and expense tracker
@app.route('/budget', methods=['GET', 'POST'])
@login_required
def budget():
    if request.method == 'POST':
        itinerary_id = request.form['itinerary_id']
        category = request.form['category']
        amount = float(request.form['amount'])
        currency = request.form['currency']
        
        # Live currency conversion (using free API)
        try:
            api_url = f'https://api.exchangerate-api.com/v4/latest/USD'  # Placeholder API
            rates = requests.get(api_url).json()['rates']
            converted = amount / rates.get(currency, 1)  # Convert to USD
        except:
            converted = amount
        
        conn = get_db_connection()
        conn.execute(
            'INSERT INTO expenses (user_id, itinerary_id, category, amount, currency, date) VALUES (?, ?, ?, ?, ?, ?)',
            (current_user.id, itinerary_id, category, converted, 'USD', datetime.now().date())
        )
        conn.commit()
        
        expenses = conn.execute('SELECT * FROM expenses WHERE user_id = ?', (current_user.id,)).fetchall()
        total = sum(exp['amount'] for exp in expenses)
        conn.close()
        
        return render_template('budget.html', expenses=expenses, total=total)
    
    conn = get_db_connection()
    itineraries = conn.execute('SELECT * FROM itineraries WHERE user_id = ?', (current_user.id,)).fetchall()
    expenses = conn.execute('SELECT * FROM expenses WHERE user_id = ?', (current_user.id,)).fetchall()
    total = sum(exp['amount'] for exp in expenses)
    conn.close()
    return render_template('budget_form.html', itineraries=itineraries, expenses=expenses, total=total)

if __name__ == '__main__':
    app.run(debug=True)