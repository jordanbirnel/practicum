// Parking lot coordinates as percentages of map width/height - calibrated from actual PDF
const parkingLots = [
    { name: "Area 1", x: 57.9, y: 82.4 },
    { name: "E40", x: 52.0, y: 53.9 },
    { name: "E46", x: 54.3, y: 82.2 },
    { name: "E48", x: 61.6, y: 79.2 },
    { name: "E52 Lower", x: 59.6, y: 66.6 },
    { name: "E52 Upper", x: 58.4, y: 62.9 },
    { name: "E63", x: 66.0, y: 41.6 },
    { name: "E81", x: 72.4, y: 60.3 },
    { name: "ER53", x: 67.2, y: 84.7 },
    { name: "ER54", x: 67.3, y: 91.1 },
    { name: "ER66", x: 55.6, y: 30.6 },
    { name: "W02", x: 39.5, y: 67.5 },
    { name: "W10", x: 30.1, y: 58.1 },
    { name: "W21", x: 41.5, y: 57.1 },
    { name: "W22", x: 39.5, y: 44.8 },
    { name: "W23", x: 45.7, y: 42.5 },
    { name: "WR30", x: 23.8, y: 44.2 }
];

// Fetch and display events on page load
document.addEventListener('DOMContentLoaded', () => {
    fetchAndDisplayEvents();
});

// Fetch events from server
async function fetchAndDisplayEvents() {
    try {
        const response = await fetch('/events');
        if (!response.ok) throw new Error('Failed to fetch events');
        
        const data = await response.json();
        displayEventsTable(data.events);
    } catch (error) {
        console.error('Error fetching events:', error);
        document.getElementById('events-tbody').innerHTML = 
            '<tr><td colspan="5" style="text-align: center; color: red;">Error loading events</td></tr>';
    }
}

// Display events in table
function displayEventsTable(events) {
    const tbody = document.getElementById('events-tbody');
    
    if (events.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" style="text-align: center;">No events scheduled</td></tr>';
        return;
    }
    
    tbody.innerHTML = events.map(event => {
        // Format lots as 3 per line
        const lotsPerLine = 3;
        const lots = event.locations;
        let lotsFormatted = '';
        for (let i = 0; i < lots.length; i += lotsPerLine) {
            if (i > 0) lotsFormatted += '<br>';
            lotsFormatted += lots.slice(i, i + lotsPerLine).join(', ');
        }
        
        return `
        <tr data-event-id="${event.id}" class="event-row">
            <td>${event.date}</td>
            <td>${event.event_name}</td>
            <td>${event.start_hour}:00 - ${event.end_hour}:00</td>
            <td style="white-space: normal; word-break: break-word;">${lotsFormatted}</td>
            <td>${event.expected_guests.toLocaleString()}</td>
        </tr>
    `;
    }).join('');
    
    // Attach right-click listeners to event rows
    document.querySelectorAll('.event-row').forEach(row => {
        row.addEventListener('contextmenu', (e) => showContextMenu(e, row));
    });
}

// Context menu for deleting events
function showContextMenu(e, row) {
    e.preventDefault();
    
    // Remove any existing context menu
    const existingMenu = document.getElementById('event-context-menu');
    if (existingMenu) existingMenu.remove();
    
    const eventId = row.getAttribute('data-event-id');
    const eventName = row.cells[1].textContent;
    
    // Create context menu
    const menu = document.createElement('div');
    menu.id = 'event-context-menu';
    menu.className = 'context-menu';
    menu.style.left = e.clientX + 'px';
    menu.style.top = e.clientY + 'px';
    menu.innerHTML = `
        <div class="context-menu-item delete-item" onclick="deleteEvent(${eventId}, '${eventName}')">
            Delete Event
        </div>
    `;
    
    document.body.appendChild(menu);
    
    // Close menu on click outside
    document.addEventListener('click', closeContextMenu, { once: true });
}

function closeContextMenu() {
    const menu = document.getElementById('event-context-menu');
    if (menu) menu.remove();
}

async function deleteEvent(eventId, eventName) {
    closeContextMenu();
    
    if (!confirm(`Delete event: ${eventName}?`)) return;
    
    try {
        const response = await fetch(`/api/events/${eventId}`, {
            method: 'DELETE'
        });
        
        if (!response.ok) {
            const data = await response.json();
            alert(`Error: ${data.error || 'Failed to delete event'}`);
            return;
        }
        
        // Refresh events table
        fetchAndDisplayEvents();
    } catch (error) {
        console.error('Error deleting event:', error);
        alert('Failed to delete event');
    }
}

const overlay = document.getElementById('parking-overlay');
const popup = document.getElementById('popup');
const popupTitle = document.getElementById('popup-title');
const closeBtn = document.getElementById('close-popup');

// Variables to track current lot for prediction
let currentLot = null;

// Create markers for each parking lot
parkingLots.forEach(lot => {
    const marker = document.createElement('div');
    marker.className = 'parking-marker';
    marker.style.left = lot.x + '%';
    marker.style.top = lot.y + '%';
    marker.style.transform = 'translate(-50%, -50%)';
    
    const circle = document.createElement('div');
    circle.className = 'marker-circle';
    circle.textContent = lot.name.substring(0, 6);
    
    marker.appendChild(circle);
    overlay.appendChild(marker);
    
    // Click handler - show prediction form
    marker.addEventListener('click', () => {
        currentLot = lot.name;
        popupTitle.textContent = lot.name;
        
        // Show form section
        document.getElementById('prediction-form-section').style.display = 'flex';
        document.getElementById('prediction-result').classList.add('hidden');
        
        // Set default date and time
        setDefaultDateTime();
        
        popup.classList.remove('hidden');
        popup.classList.add('visible');
    });
});

// Close popup
closeBtn.addEventListener('click', () => {
    popup.classList.add('hidden');
    popup.classList.remove('visible');
    currentLot = null;
});

popup.addEventListener('click', (e) => {
    if (e.target === popup) {
        popup.classList.add('hidden');
        popup.classList.remove('visible');
        currentLot = null;
    }
});

// ============ Prediction Logic ============
const dateInput = document.getElementById('date-input');
const timeInput = document.getElementById('time-input');
const predictBtn = document.getElementById('predict-btn');
const backToFormBtn = document.getElementById('back-to-form-btn');
const predictionResult = document.getElementById('prediction-result');
const predictionFormSection = document.getElementById('prediction-form-section');

// Set default date and time to current
function setDefaultDateTime() {
    const now = new Date();
    
    // Set date to today
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const day = String(now.getDate()).padStart(2, '0');
    dateInput.value = `${year}-${month}-${day}`;
    
    // Set time to current time
    const hours = String(now.getHours()).padStart(2, '0');
    const minutes = String(now.getMinutes()).padStart(2, '0');
    timeInput.value = `${hours}:${minutes}`;
}

// Make prediction request
async function makePrediction() {
    const lot = currentLot;
    const date = dateInput.value;
    const time = timeInput.value;
    
    if (!lot || !date || !time) {
        alert('Please fill in all fields');
        return;
    }
    
    try {
        predictBtn.disabled = true;
        predictBtn.textContent = 'Loading...';
        
        const response = await fetch('/api/predict', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                lot: lot,
                date: date,
                time: time
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Prediction failed');
        }
        
        const result = await response.json();
        displayPredictionResult(result);
        
    } catch (error) {
        alert('Error: ' + error.message);
        console.error('Prediction error:', error);
    } finally {
        predictBtn.disabled = false;
        predictBtn.textContent = 'Get Prediction';
    }
}

// Display prediction result
function displayPredictionResult(result) {
    document.getElementById('result-datetime').textContent = `${result.date} ${result.time}`;
    
    // Display occupancy status with indicator
    const statusBadge = document.getElementById('result-status');
    
    // Map indicator to color class
    const colorMap = {
        'Low': 'low',
        'Medium': 'medium',
        'High': 'high',
        'Very High': 'very-high'
    };
    
    const color = colorMap[result.indicator] || 'unknown';
    
    statusBadge.textContent = `${result.status}`;
    statusBadge.className = `status-badge ${color}`;
    
    // Display occupancy level only
    document.getElementById('result-occupied').textContent = result.indicator;
    
    // Show result section
    predictionFormSection.style.display = 'none';
    predictionResult.classList.remove('hidden');
}

// Go back to form
function backToForm() {
    predictionFormSection.style.display = 'flex';
    predictionResult.classList.add('hidden');
}

// Event listeners
predictBtn.addEventListener('click', makePrediction);
backToFormBtn.addEventListener('click', backToForm);
timeInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') makePrediction();
});

// ============ Add Event Modal Logic ============
const addEventBtn = document.getElementById('add-event-btn');
const addEventModal = document.getElementById('add-event-modal');
const eventForm = document.getElementById('event-form');
const closeAddEventBtn = document.getElementById('close-add-event-btn');
const startHourSelect = document.getElementById('start-hour');
const endHourSelect = document.getElementById('end-hour');
const locationCheckboxes = document.getElementById('location-checkboxes');
const submitEventBtn = document.getElementById('submit-event-btn');

// Open add event modal
addEventBtn.addEventListener('click', () => {
    addEventModal.classList.add('visible');
    populateLocationCheckboxes();
    populateHourSelects();
});

// Close add event modal
closeAddEventBtn.addEventListener('click', () => {
    addEventModal.classList.remove('visible');
    eventForm.reset();
});

addEventModal.addEventListener('click', (e) => {
    if (e.target === addEventModal) {
        addEventModal.classList.remove('visible');
        eventForm.reset();
    }
});

// Populate location checkboxes from available lots
function populateLocationCheckboxes() {
    locationCheckboxes.innerHTML = '';
    parkingLots.forEach(lot => {
        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.id = `lot-${lot.name}`;
        checkbox.value = lot.name;
        
        const label = document.createElement('label');
        label.htmlFor = `lot-${lot.name}`;
        label.textContent = lot.name;
        
        const div = document.createElement('div');
        div.className = 'checkbox-item';
        div.appendChild(checkbox);
        div.appendChild(label);
        
        locationCheckboxes.appendChild(div);
    });
}

// Populate hour select options (0-23)
function populateHourSelects() {
    // Populate start hour
    startHourSelect.innerHTML = '';
    for (let i = 0; i < 24; i++) {
        const option = document.createElement('option');
        option.value = i;
        option.textContent = `${i}:00`;
        startHourSelect.appendChild(option);
    }
    startHourSelect.value = '9'; // Default to 9 AM
    
    // Populate end hour
    endHourSelect.innerHTML = '';
    for (let i = 0; i < 24; i++) {
        const option = document.createElement('option');
        option.value = i;
        option.textContent = `${i}:00`;
        endHourSelect.appendChild(option);
    }
    endHourSelect.value = '17'; // Default to 5 PM
}

// Update end hour options when start hour changes
startHourSelect.addEventListener('change', () => {
    const startHour = parseInt(startHourSelect.value);
    const currentEnd = parseInt(endHourSelect.value);
    
    endHourSelect.innerHTML = '';
    for (let i = startHour + 1; i < 24; i++) {
        const option = document.createElement('option');
        option.value = i;
        option.textContent = `${i}:00`;
        endHourSelect.appendChild(option);
    }
    
    // Set end hour if current isn't valid
    if (currentEnd <= startHour) {
        endHourSelect.value = startHour + 1;
    } else {
        endHourSelect.value = currentEnd;
    }
});

// Submit event form
submitEventBtn.addEventListener('click', async () => {
    const eventDate = document.getElementById('event-date').value;
    const eventName = document.getElementById('event-name').value;
    const startHour = parseInt(startHourSelect.value);
    const endHour = parseInt(endHourSelect.value);
    const guestCount = parseInt(document.getElementById('guest-count').value);
    
    // Get selected locations
    const selectedLocations = Array.from(locationCheckboxes.querySelectorAll('input[type="checkbox"]:checked'))
        .map(checkbox => checkbox.value);
    
    // Validation
    if (!eventDate || !eventName || selectedLocations.length === 0 || !guestCount) {
        alert('Please fill in all fields and select at least one location');
        return;
    }
    
    if (endHour <= startHour) {
        alert('End hour must be after start hour');
        return;
    }
    
    if (guestCount < 1) {
        alert('Guest count must be at least 1');
        return;
    }
    
    try {
        submitEventBtn.disabled = true;
        submitEventBtn.textContent = 'Adding...';
        
        const response = await fetch('/api/events', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                date: eventDate,
                event_name: eventName,
                locations: selectedLocations,
                start_hour: startHour,
                end_hour: endHour,
                expected_guests: guestCount
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to add event');
        }
        
        // Refresh events table and close modal
        await fetchAndDisplayEvents();
        addEventModal.classList.remove('visible');
        eventForm.reset();
        alert('Event added successfully!');
        
    } catch (error) {
        alert('Error: ' + error.message);
        console.error('Event creation error:', error);
    } finally {
        submitEventBtn.disabled = false;
        submitEventBtn.textContent = 'Add Event';
    }
});