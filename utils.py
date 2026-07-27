import random
from geopy.distance import geodesic
from datetime import timedelta, datetime
import requests

# --- Destination recommender (simple rules + random boost)

def recommend_destinations(pref):
    # pref: Preference object or None
    base_pool = [
        {'name':'Goa','type':'beach','cost':700},
        {'name':'Jaipur','type':'heritage','cost':500},
        {'name':'Manali','type':'mountain','cost':600},
        {'name':'Mumbai','type':'city','cost':800},
        {'name':'Darjeeling','type':'hill','cost':650}
    ]
    if not pref:
        return random.sample(base_pool, 3)
    interests = (pref.interests or '').lower().split(',')
    filtered = [p for p in base_pool if any(i.strip() in p['type'] or i.strip() in p['name'].lower() for i in interests if i.strip())]
    if not filtered:
        filtered = base_pool
    # budget filter
    filtered = [p for p in filtered if p['cost'] <= (pref.budget or 1000)]
    return filtered[:3]

# --- Itinerary planner (very simple day-wise split)

def plan_itinerary_for(destination, days=3, preferences=None):
    # Returns a list of day-wise activities (mock)
    activities = {
        'beach': ['Relax on beach','Water sports','Sunset dinner'],
        'heritage': ['City palace','Museum','Local market'],
        'mountain': ['Trekking','Local village','Scenic viewpoints'],
        'city': ['City tour','Museum','Nightlife']
    }
    kind = 'city'
    if destination:
        low = destination.lower()
        if 'goa' in low: kind='beach'
        if 'manali' in low or 'darjeeling' in low: kind='mountain'
        if 'jaipur' in low: kind='heritage'
    day_plan = []
    for d in range(1, days+1):
        day_acts = activities.get(kind, activities['city'])
        day_plan.append({'day': d, 'date': (datetime.utcnow()+timedelta(days=d-1)).strftime('%Y-%m-%d'), 'activities': day_acts})
    return day_plan

# --- Mock flight/hotel search (placeholders)

def mock_search_flights(origin, dest, depart):
    # Return sample flight list. Replace with real API (Amadeus, Skyscanner) integration.
    return [{'airline':'AirX', 'price': random.randint(200,800), 'depart': depart, 'from': origin, 'to': dest, 'duration':'3h 20m'} for _ in range(5)]

def mock_search_hotels(destination, checkin, nights):
    return [{'hotel':'Hotel A', 'price_per_night': random.randint(30,200), 'rating': round(random.uniform(3,5),1)} for _ in range(6)]

# --- Nearby places: use a simple static mock or call Google Places / Foursquare when API keys are available

def get_nearby_places(lat, lon, kind='restaurant'):
    # For privacy, we do not call external APIs automatically here. This function returns sample places.
    if not lat or not lon:
        return []
    return [{'name': f'{kind.title()} {i}', 'distance_m': i*100, 'lat': float(lat)+i*0.001, 'lon': float(lon)+i*0.001} for i in range(1,6)]

# --- Chatbot (simple rule-based; replace with LLM call if you add API key)

def chatbot_response(msg, user_id=None):
    m = (msg or '').lower()
    if 'suggest' in m or 'where' in m:
        return 'Try Goa for beaches, Jaipur for heritage, and Manali for mountains. Want a 3-day plan for any?'
    if 'budget' in m:
        return 'Tell me your budget and preferences (e.g., beach, adventure) and I will suggest destinations.'
    return 'I can help with planning, searching flights/hotels, and tracking expenses. Ask me to search flights or create an itinerary.'

# --- Currency conversion using exchangerate.host free API

def convert_currency(amount, from_cur, to_cur):
    try:
        url = f'https://api.exchangerate.host/convert?from={from_cur}&to={to_cur}&amount={amount}'
        res = requests.get(url, timeout=5).json()
        return res.get('result')
    except Exception as e:
        # fallback: return amount unchanged
        return None
