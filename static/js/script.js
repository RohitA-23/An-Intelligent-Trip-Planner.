// static/js/script.js
document.addEventListener('DOMContentLoaded', function() {
    // Chatbot functionality
    if (window.location.pathname === '/dashboard') {
        // Simple chatbot UI (add HTML for chat in dashboard if needed)
        // For voice assistant: Use Web Speech API
        const recognition = new (window.SpeechRecognition || window.webkitSpeechRecognition)();
        recognition.onresult = function(event) {
            const message = event.results[0][0].transcript;
            fetch('/chatbot', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message })
            })
            .then(res => res.json())
            .then(data => {
                // Speak response
                const utterance = new SpeechSynthesisUtterance(data.response);
                speechSynthesis.speak(utterance);
            });
        };
        // Start recognition on button click (add button in HTML)
    }

    // GPS for nearby
    if (window.location.pathname === '/nearby') {
        if (navigator.geolocation) {
            navigator.geolocation.getCurrentPosition(position => {
                console.log(position.coords.latitude, position.coords.longitude);
                // In real: Call API with coords to get real nearby
            });
        }
    }
});