import random
from geopy.distance import geodesic
from datetime import timedelta, datetime
import requests

# --- Destination recommender (simple rules + random boost)
def recommend_destinations(pref):
    # pref: Preference object from app.py or None. Expects: .interests (str), .budget (int cost value)
    
    # Note: Cost is a mock value used here for filtering based on app.py's mapping:
    # low=500, medium=700, high=1000.
    base_pool = [
        {'name':'Goa','type':'beach','cost':500, 'budget_range':'low', 'description':'Sun, sand, and vibrant nightlife.'},
        {'name':'Jaipur','type':'heritage','cost':500, 'budget_range':'low', 'description':'The Pink City with historical forts and palaces.'},
        {'name':'Thailand','type':'beach','cost':500, 'budget_range':'low', 'description':'Exotic beaches and street food.'},
        {'name':'Bali','type':'beach','cost':500, 'budget_range':'low', 'description':'Beautiful beaches and culture.'},
        
        {'name':'Manali','type':'mountain','cost':700, 'budget_range':'medium', 'description':'Himalayan resort town for adventure sports.'},
        {'name':'Paris','type':'city','cost':700, 'budget_range':'medium', 'description':'Romantic city with Eiffel Tower.'},
        {'name':'Rome','type':'history','cost':700, 'budget_range':'medium', 'description':'Ancient ruins and cultural landmarks.'},
        {'name':'Darjeeling','type':'hill','cost':700, 'budget_range':'medium', 'description':'Tea gardens and scenic mountain views.'},
        
        {'name':'New York','type':'city','cost':1000, 'budget_range':'high', 'description':'Bustling metropolis with skyscrapers.'},
        {'name':'Swiss Alps','type':'adventure','cost':1000, 'budget_range':'high', 'description':'Mountains for skiing and hiking.'},
        {'name':'Tokyo','type':'city','cost':1000, 'budget_range':'high', 'description':'Futuristic metropolis with deep traditions.'},
    ]
    if not pref:
        return random.sample(base_pool, 3)
        
    interests = (pref.interests or '').lower().split(',')
    max_cost = pref.budget if hasattr(pref, 'budget') else 1000 
    
    # 1. Filter by Interests
    filtered_by_interests = []
    if interests and any(i.strip() for i in interests):
        for p in base_pool:
            if any(i.strip() in p['type'] or i.strip() in p['name'].lower() for i in interests if i.strip()):
                filtered_by_interests.append(p)
    
    # 2. If no interest match, use base pool
    if not filtered_by_interests:
        filtered_by_interests = base_pool
    
    # 3. Filter by Budget
    filtered_by_budget = [p for p in filtered_by_interests if p['cost'] <= max_cost]
    
    # Sort by cost (cheaper first) and return top 5
    filtered_by_budget.sort(key=lambda x: x['cost'])
    
    return filtered_by_budget[:5]

# --- Itinerary planner (very simple day-wise split - Updated for 'history')
def plan_itinerary_for(destination, days=3, preferences=None):
    # Returns a list of day-wise activities (mock)
    activities = {
        'beach': ['Relax on beach','Water sports','Sunset dinner'],
        'heritage': ['City palace','Museum','Local market'],
        'mountain': ['Trekking','Local village','Scenic viewpoints'],
        'city': ['City tour','Museum','Nightlife'],
        'history': ['Visit Colosseum/Forum','Explore Ancient Streets','Local Food Tour'] # New kind
    }
    kind = 'city'
    if destination:
        low = destination.lower()
        if 'goa' in low or 'bali' in low or 'thailand' in low: kind='beach'
        if 'manali' in low or 'darjeeling' in low or 'swiss alps' in low: kind='mountain'
        if 'jaipur' in low: kind='heritage'
        if 'rome' in low: kind='history' # Assign 'history'
    
    day_plan = []
    start_date = datetime.utcnow().date() + timedelta(days=1)
    
    for d in range(1, days+1):
        # Rotate activities for variety
        day_acts = random.sample(activities.get(kind, activities['city']), len(activities.get(kind, activities['city'])))
        day_plan.append({'day': d, 'date': (start_date + timedelta(days=d-1)).strftime('%Y-%m-%d'), 'activities': day_acts})
        
    return day_plan

# --- Mock flight/hotel search (placeholders)
def mock_search_flights(origin, dest, depart):
    # Return sample flight list. Replace with real API (Amadeus, Skyscanner) integration.
    return [
        {'airline':'AirX', 'price': random.randint(200,800), 'depart': depart, 'from': origin, 'to': dest, 'duration':'3h 20m'}, 
        {'airline':'FlyBest', 'price': random.randint(200,800), 'depart': depart, 'from': origin, 'to': dest, 'duration':'3h 50m'},
        {'airline':'EcoAir', 'price': random.randint(200,800), 'depart': depart, 'from': origin, 'to': dest, 'duration':'4h 00m'}
    ]

def mock_search_hotels(destination, checkin, nights):
    return [
        {'hotel':'Luxury Stay', 'price_per_night': random.randint(150,300), 'rating': round(random.uniform(4,5),1)}, 
        {'hotel':'Mid-Range Inn', 'price_per_night': random.randint(80,140), 'rating': round(random.uniform(3.5,4.5),1)},
        {'hotel':'Budget Hostels', 'price_per_night': random.randint(30,70), 'rating': round(random.uniform(3,4),1)}
    ]

# --- Nearby places: use a simple static mock or call Google Places / Foursquare when API keys are available
def get_nearby_places(lat, lon, kind='restaurant'):
    # Returns sample places based on coordinates and kind
    if not lat or not lon:
        return []
    return [{'name': f'{kind.title()} {i}', 'distance_m': i*100, 'lat': float(lat)+i*0.001, 'lon': float(lon)+i*0.001} for i in range(1,6)]

# --- Chatbot (simple rule-based; replace with LLM call if you add API key)
def chatbot_response(msg, user_id=None):
    m = (msg or '').lower()
    if 'suggest' in m or 'where' in m:
        return 'Try Goa for beaches, Jaipur for heritage, and Manali for mountains. You can use the "Suggest Destinations" link to get a personalized plan.'
    if 'plan' in m or 'itinerary' in m:
        return 'I can automatically generate a daily itinerary. Go to the "Plan Itinerary" page, select a destination, and enter the number of days.'
    if 'budget' in m or 'expense' in m:
        return 'I can track your expenses and convert foreign currency to USD. Visit the "Budget" page to add and track your spending.'
    if 'flights' in m or 'hotels' in m or 'book' in m:
        return 'I can search for mock flight and hotel deals. Check the "Bookings" page to find deals.'
    return 'I can help with **planning**, searching **flights/hotels**, and tracking **expenses**. Ask me to suggest a destination or create an itinerary.'

# --- Currency conversion using exchangerate.host free API
def convert_currency(amount, from_cur, to_cur='USD'):
    try:
        url = f'https://api.exchangerate.host/convert?from={from_cur}&to={to_cur}&amount={amount}'
        res = requests.get(url, timeout=5).json()
        return res.get('result')
    except Exception as e:
        # fallback: return None
        print(f"Currency conversion failed: {e}")
        return None