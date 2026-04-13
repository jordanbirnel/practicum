# Georgia Tech Parking Availability Predictor

An interactive web application that combines a visual parking map with ML-based parking occupancy predictions.

## System Architecture

### Frontend (HTML/CSS/JavaScript)
- **index.html** - Main page with map container and prediction form
- **script.js** - Handles marker interactions, form logic, and API calls
- **style.css** - Styling for map, markers, side panel, and prediction UI
- **parking-map.png** - High-resolution parking map background (288 DPI)

### Backend (Flask)
- **app.py** - Flask REST API server with prediction endpoint
- **parking_model.pkl** - Trained Random Forest model (from Colab)
- **feature_columns.pkl** - Feature column configuration for model input encoding

### Data
- **master_entryexit_intervals_2025_sorted.csv** - Historical parking data

## Setup

### 1. Install Dependencies
```bash
pip install flask flask-cors pandas scikit-learn
```

### 2. Export Model from Colab
In your Colab notebook:
```python
import pickle

# Save your trained RF model
with open('parking_model.pkl', 'wb') as f:
    pickle.dump(model, f)

# Save feature columns (list of all feature names used in training)
with open('feature_columns.pkl', 'wb') as f:
    pickle.dump(model.get_feature_names_out(), f)

# Download both files to your local machine
```

Place both `.pkl` files in this directory.

## Running the Application

### Option 1: Quick Start
```bash
bash start.sh
```
This starts both the Flask backend (port 5000) and HTTP server (port 8000).

### Option 2: Manual Start (Two Terminals)

**Terminal 1 - Flask Backend:**
```bash
python app.py
```
Server runs on `http://localhost:5000`

**Terminal 2 - Web Server:**
```bash
python -m http.server 8000
```
Server runs on `http://localhost:8000`

## Usage

1. Open browser to `http://localhost:8000`
2. **View Map:**
   - Click any parking lot marker to see its location
   - Map is fully locked (no scrolling/zooming)

3. **Make Prediction:**
   - Select a parking lot from dropdown
   - Choose date and time
   - Click "Get Prediction"
   - View availability status and confidence percentages

## API Endpoint

### `/predict` (POST)
**Request:**
```json
{
  "lot": "Area 1",
  "date": "2026-04-12",
  "time": "14:30"
}
```

**Response:**
```json
{
  "lot": "Area 1",
  "date": "2026-04-12",
  "time": "14:30",
  "prediction": 0,
  "probability": {
    "empty": 0.78,
    "occupied": 0.22
  }
}
```

- `prediction`: 0 = parking available, 1 = lot full
- `probability.empty`: Confidence that lot is empty (0-1)
- `probability.occupied`: Confidence that lot is occupied (0-1)

## Model Input Encoding

The backend automatically encodes inputs using one-hot encoding for location codes:

```python
def build_input(data, feature_columns):
    # Extract hour and day of week from date/time
    # One-hot encode the parking lot (location_code_XXX)
    # Align with model's expected feature columns
    # Return properly formatted DataFrame for prediction
```

Required features:
- `hour` - 0-23 (extracted from time)
- `day_of_week` - 0-6 (0=Monday, 6=Sunday)
- `location_code_*` - One-hot encoded lot identifier (all others = 0)
- `event_indicator` - Default 0 (can be modified for special events)
- `expected_guests` - Default 0 (can be modified for event predictions)

## File Structure

```
/home/jobirn/practicum/
├── index.html                          # Main web page
├── script.js                           # Frontend logic
├── style.css                           # Styling
├── app.py                              # Flask backend
├── start.sh                            # Startup script
├── parking-map.png                     # Map background (288 DPI)
├── parking_model.pkl                   # Trained RF model
├── feature_columns.pkl                 # Feature configuration
├── master_entryexit_intervals_2025_sorted.csv  # Historical data
└── README.md                           # This file
```

## Modifying Predictions

The `build_input()` function in `app.py` can be modified to include:
- `event_indicator` - Set to 1 when major events boost parking demand
- `expected_guests` - For event-based estimations
- Additional features from your historical data

## Troubleshooting

**CORS Error?**
- Make sure Flask is running: `python app.py`
- Check that it's running on port 5000

**Model/Feature Files Not Found?**
- Verify `.pkl` files are in the practicum directory
- Check file names match exactly: `parking_model.pkl`, `feature_columns.pkl`

**No Predictions Showing?**
- Open browser DevTools (F12) → Console tab
- Check for errors in the network requests
- Verify Flask is receiving POST requests

**Map Not Loading?**
- Hard refresh: Ctrl+Shift+R (Windows/Linux) or Cmd+Shift+R (Mac)
- Check that parking-map.png exists in the directory

## Next Steps

1. **Integrate Real-time Data:**
   - Modify `build_input()` to accept live occupancy counts
   - Create `/api/occupancy` endpoint for current lot status

2. **Add History Page:**
   - Display occupancy trends over time
   - Show prediction accuracy statistics

3. **Mobile Optimization:**
   - Responsive design for phone/tablet viewing
   - Touch-friendly marker sizes

4. **Advanced Features:**
   - Predict capacity percentage (0-100%) instead of binary
   - Multi-lot recommendations ("Try parking at W10 instead")
   - Real-time updates via WebSocket
