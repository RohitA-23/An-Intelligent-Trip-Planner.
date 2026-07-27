// static/js/script.js

// Helper function to create a new chat message element
function createMessageElement(message, isUser) {
    const className = isUser ? 'justify-content-end' : 'justify-content-start';
    const bgColor = isUser ? 'bg-primary' : 'bg-secondary';
    const msgHtml = `
        <div class="d-flex flex-row ${className} mb-2">
            <div class="msg_container p-3 rounded-3 text-white ${bgColor}">
                ${message}
            </div>
        </div>
    `;
    return msgHtml;
}

// Function to send chat message to Flask backend
async function sendMessage() {
    const inputField = document.getElementById('chat-input');
    const chatBody = document.getElementById('chat-body');
    const message = inputField.value.trim();

    if (!message) return;

    // 1. Display user message
    chatBody.innerHTML += createMessageElement(message, true);
    inputField.value = '';
    chatBody.scrollTop = chatBody.scrollHeight; // Scroll to bottom

    try {
        // 2. Send to Flask /chatbot endpoint
        const response = await fetch('/chatbot', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: message })
        });
        const data = await response.json();
        const botResponse = data.response;

        // 3. Display bot response
        chatBody.innerHTML += createMessageElement(botResponse, false);
        chatBody.scrollTop = chatBody.scrollHeight; // Scroll to bottom again

        // 4. Speak response (Voice Assistant feature)
        const utterance = new SpeechSynthesisUtterance(botResponse);
        utterance.rate = 1.1; // Slightly faster speaking rate
        speechSynthesis.speak(utterance);

    } catch (error) {
        console.error('Chatbot error:', error);
        chatBody.innerHTML += createMessageElement('Sorry, the AI service is currently unavailable.', false);
        chatBody.scrollTop = chatBody.scrollHeight;
    }
}

// --- Leaflet Map Globals ---
let map = null;
let userMarker = null;
let placeMarkers = null;

// Function to initialize the map
function initializeMap(lat, lon) {
    if (typeof L === 'undefined') {
        console.error("Leaflet is not loaded.");
        return;
    }
    
    // Remove previous map instance if it exists
    if (map) {
        map.remove();
        map = null;
    }

    // Initialize map
    map = L.map('nearby-map').setView([lat, lon], 13); // Zoom level 13

    // Add OpenStreetMap tiles
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '© OpenStreetMap contributors'
    }).addTo(map);

    // Initialize layer for place markers
    placeMarkers = L.layerGroup().addTo(map);
    
    // Add user marker
    userMarker = L.marker([lat, lon]).addTo(map)
        .bindPopup("<b>You are here!</b>").openPopup();
}

// Function to add markers for nearby places
function addPlaceMarkers(places, userLat, userLon) {
    if (placeMarkers) {
        placeMarkers.clearLayers();
    }
    
    if (!map) return;

    const bounds = L.latLngBounds([userLat, userLon], [userLat, userLon]);

    places.forEach(place => {
        const marker = L.marker([place.lat, place.lon]).addTo(placeMarkers)
            .bindPopup(`<b>${place.name}</b><br>${(place.distance_m / 1000).toFixed(2)} km away`);
        bounds.extend([place.lat, place.lon]);
    });
    
    // Fit map to markers and user location, padding 
    if (places.length > 0) {
        map.fitBounds(bounds, { padding: [50, 50] });
    } else {
        map.setView([userLat, userLon], 13);
    }
}


// Event listener for sending message on Enter key press
document.addEventListener('DOMContentLoaded', function() {
    const inputField = document.getElementById('chat-input');
    if (inputField) {
        inputField.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                sendMessage();
            }
        });
    }

    // --- Voice Recognition for Chatbot (Web Speech API - kept as is) ---
    const voiceBtn = document.getElementById('voice-input-btn');
    if (voiceBtn && (window.SpeechRecognition || window.webkitSpeechRecognition)) {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        const recognition = new SpeechRecognition();
        recognition.continuous = false;
        recognition.lang = 'en-US';
        
        voiceBtn.addEventListener('click', () => {
            recognition.start();
            voiceBtn.innerHTML = '<i class="fas fa-microphone-alt-slash"></i> Listening...';
            voiceBtn.classList.remove('btn-secondary');
            voiceBtn.classList.add('btn-danger');
        });

        recognition.onresult = function(event) {
            const message = event.results[0][0].transcript;
            document.getElementById('chat-input').value = message;
            sendMessage();
        };

        recognition.onspeechend = function() {
            voiceBtn.innerHTML = '<i class="fas fa-microphone"></i>';
            voiceBtn.classList.remove('btn-danger');
            voiceBtn.classList.add('btn-secondary');
        };
        
        recognition.onerror = function(event) {
            console.error('Speech recognition error:', event.error);
            voiceBtn.innerHTML = '<i class="fas fa-microphone"></i>';
            voiceBtn.classList.remove('btn-danger');
            voiceBtn.classList.add('btn-secondary');
        };
    } else if (voiceBtn) {
         // Hide button if browser doesn't support it
        voiceBtn.style.display = 'none';
    }


    // --- GPS for Nearby Page (UPDATED with map logic) ---
    if (window.location.pathname === '/nearby') {
        const statusDiv = document.getElementById('location-status');
        const resultsDiv = document.getElementById('nearby-results');
        const findBtn = document.getElementById('find-nearby-btn');
        const kindSelect = document.getElementById('place-kind');
        
        let userLat = null;
        let userLon = null;

        function displayPlaces(places) {
            resultsDiv.innerHTML = '';
            if (places.length === 0) {
                resultsDiv.innerHTML = '<div class="alert alert-warning text-center">No nearby places found in the mock database.</div>';
                return;
            }
            
            places.forEach(place => {
                const distanceKm = (place.distance_m / 1000).toFixed(2);
                const placeCard = `
                    <div class="attraction-card fade-in" style="animation-delay: ${Math.random() * 0.5}s;">
                        <h4>${place.name}</h4>
                        <p class="text-muted">${distanceKm} km away</p>
                        <p class="rating"><i class="fas fa-map-marker-alt"></i></p>
                    </div>
                `;
                resultsDiv.innerHTML += placeCard;
            });
        }
        
        async function fetchNearbyPlaces() {
            if (!userLat || !userLon) {
                statusDiv.classList.remove('alert-info');
                statusDiv.classList.add('alert-danger');
                statusDiv.innerHTML = 'Location not available. Please allow location access.';
                return;
            }
            
            statusDiv.classList.remove('alert-success', 'alert-danger');
            statusDiv.classList.add('alert-info');
            statusDiv.innerHTML = `Searching for ${kindSelect.value} near (${userLat.toFixed(4)}, ${userLon.toFixed(4)})...`;
            
            try {
                const response = await fetch('/api/nearby', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ lat: userLat, lon: userLon, kind: kindSelect.value })
                });
                
                const data = await response.json();
                
                if (data.status === 'success') {
                    displayPlaces(data.places);
                    addPlaceMarkers(data.places, userLat, userLon); // Add markers to the map
                    
                    statusDiv.classList.remove('alert-info', 'alert-danger');
                    statusDiv.classList.add('alert-success');
                    statusDiv.innerHTML = `Found ${data.places.length} places of interest.`;
                } else {
                    statusDiv.classList.remove('alert-info', 'alert-success');
                    statusDiv.classList.add('alert-danger');
                    statusDiv.innerHTML = `Error: ${data.message}`;
                }
            } catch (error) {
                console.error('API Error:', error);
                statusDiv.classList.remove('alert-info', 'alert-success');
                statusDiv.classList.add('alert-danger');
                statusDiv.innerHTML = 'Failed to connect to the nearby service API.';
            }
        }
        
        // Initial GPS check
        if (navigator.geolocation) {
            navigator.geolocation.getCurrentPosition(position => {
                userLat = position.coords.latitude;
                userLon = position.coords.longitude;
                
                // 1. Initialize map with user location
                initializeMap(userLat, userLon); 
                
                statusDiv.classList.remove('alert-info');
                statusDiv.classList.add('alert-success');
                statusDiv.innerHTML = `Location obtained! Lat: ${userLat.toFixed(4)}, Lon: ${userLon.toFixed(4)}. Searching for nearby places...`;
                findBtn.disabled = false;
                
                // 2. Automatically search once location is found
                fetchNearbyPlaces(); 
                
            }, error => {
                console.error("Geolocation Error:", error);
                statusDiv.classList.remove('alert-info');
                statusDiv.classList.add('alert-danger');
                statusDiv.innerHTML = 'Location access denied or unavailable. Map cannot be initialized.';
                findBtn.disabled = true;
            });
        } else {
            statusDiv.classList.remove('alert-info');
            statusDiv.classList.add('alert-danger');
            statusDiv.innerHTML = 'Geolocation is not supported by your browser. Map features disabled.';
            findBtn.disabled = true;
        }
        
        // Button click event
        findBtn.addEventListener('click', fetchNearbyPlaces);
    }
});