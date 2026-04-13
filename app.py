from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS
import joblib
import pickle
import pandas as pd
from datetime import datetime
import os
import sqlite3
import json

app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)  # Enable CORS for all routes

# Load model and feature columns
try:
    # Try loading new model first
    model = joblib.load('parking_model_rf_with_events.pkl')
    print("New model loaded successfully!")
except:
    try:
        # Fallback to old model
        model = joblib.load('parking_model.pkl')
        print("Old model loaded successfully!")
    except Exception as e:
        print(f"Warning: Could not load model: {e}")
        print("Using dummy model for testing.")
        model = None

try:
    with open('feature_columns_rf_with_events.pkl', 'rb') as f:
        feature_columns = pickle.load(f)
    print("New feature columns loaded successfully!")
except:
    try:
        with open('feature_columns.pkl', 'rb') as f:
            feature_columns = pickle.load(f)
        print("Old feature columns loaded successfully!")
    except Exception as e:
        print("Warning: Could not load feature columns")
        feature_columns = None

# Max occupancy per lot
MAX_OCCUPANCY = {
    "Area 1": 1398,
    "E40": 5495,
    "E46": 1731,
    "E48": 348,
    "E52 Lower": 3784,
    "E52 Upper": 3458,
    "E63": 827,
    "E81": 14666,
    "ER53": 2871,
    "ER54": 1789,
    "ER66": 2638,
    "W02": 10039,
    "W10": 8115,
    "W21": 5015,
    "W22": 7247,
    "W23": 9866,
    "WR30": 3125
}

def get_event_for_location(lot, date_str, hour):
    """
    Check if there's an event at the given location, date, and hour
    or within the next 2 hours from the predicted time
    Returns tuple (event_indicator, expected_guests, event_name) or (0, 0, None)
    """
    try:
        conn = sqlite3.connect('events.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Query events for the given date
        cursor.execute('''
            SELECT * FROM events WHERE date = ?
        ''', (date_str,))
        
        events = cursor.fetchall()
        conn.close()
        
        # Check if any event affects this location and time (current hour or within next 2 hours)
        for event in events:
            locations = json.loads(event['locations_json'])
            start_hour = event['start_hour']
            end_hour = event['end_hour']
            
            # Check if location matches and time overlaps with event window
            # Event is relevant if it starts within the next 2 hours (hour to hour+2)
            if lot in locations:
                # Check if event is happening now or starting within next 2 hours
                if start_hour <= hour < end_hour or (hour <= start_hour < hour + 2):
                    return (1, event['expected_guests'], event['event_name'])
        
        return (0, 0, None)
    
    except Exception as e:
        print(f"Error querying events: {e}")
        return (0, 0, None)

# Occupancy bands per lot (new model)
OCCUPANCY_BANDS = {
    'Area 1': [
        {'band': 'Low', 'min': 0.14706039258259246, 'max': 0.922178700639293},
        {'band': 'Medium', 'min': 0.9494788392648333, 'max': 1.9444245389972978},
        {'band': 'High', 'min': 1.9718045980795966, 'max': 4.5611950497438505},
        {'band': 'Very High', 'min': 4.6882646781793875, 'max': 4.967787854532961}
    ],
    'E40': [
        {'band': 'Low', 'min': 0.07181715348760877, 'max': 1.3063228605578125},
        {'band': 'Medium', 'min': 1.33184176426657, 'max': 2.048225320540779},
        {'band': 'High', 'min': 2.0519673433267633, 'max': 7.069150418585632},
        {'band': 'Very High', 'min': 7.8465529400667045, 'max': 8.413671307701298}
    ],
    'E46': [
        {'band': 'Low', 'min': 0.11750135137307313, 'max': 0.5170512767714965},
        {'band': 'Medium', 'min': 0.5326796083460691, 'max': 1.066939246004783},
        {'band': 'High', 'min': 1.1194222417881567, 'max': 3.0246544361359504},
        {'band': 'Very High', 'min': 4.401696852881528, 'max': 4.503475878400427}
    ],
    'E48': [
        {'band': 'Low', 'min': 0.025049741421088543, 'max': 0.1967396524887346},
        {'band': 'Medium', 'min': 0.2195263020792142, 'max': 0.6772386073774804},
        {'band': 'High', 'min': 0.7681992366215503, 'max': 2.4339885144663795},
        {'band': 'Very High', 'min': 2.661450831758334, 'max': 3.8839208119969313}
    ],
    'E52 Lower': [
        {'band': 'Low', 'min': 0.22391927207874351, 'max': 3.4661318535646144},
        {'band': 'Medium', 'min': 3.523526582959024, 'max': 3.927507465816438},
        {'band': 'High', 'min': 4.049546766316048, 'max': 4.187526997685229},
        {'band': 'Very High', 'min': 4.2426277279112785, 'max': 4.375133588309391}
    ],
    'E52 Upper': [
        {'band': 'Low', 'min': 0.21606667057956827, 'max': 2.6962215543465766},
        {'band': 'Medium', 'min': 2.8056413496315686, 'max': 3.2031214882231667},
        {'band': 'High', 'min': 3.2113204728328135, 'max': 4.423047399848002},
        {'band': 'Very High', 'min': 5.237212362635798, 'max': 6.07695926210356}
    ],
    'E63': [
        {'band': 'Low', 'min': 0.03061842688528158, 'max': 0.18234092516350847},
        {'band': 'Medium', 'min': 0.18625465206791283, 'max': 0.40909900722797865},
        {'band': 'High', 'min': 0.5222890463419715, 'max': 1.231009390670376},
        {'band': 'Very High', 'min': 1.9620273292156094, 'max': 2.086270839441246}
    ],
    'E81': [
        {'band': 'Low', 'min': 1.2205585695693282, 'max': 16.506071800054418},
        {'band': 'Medium', 'min': 16.64701288623402, 'max': 22.749768347825036},
        {'band': 'High', 'min': 22.875116002553206, 'max': 25.08135494561825},
        {'band': 'Very High', 'min': 26.23748816923619, 'max': 35.362230740698976}
    ],
    'ER53': [
        {'band': 'Low', 'min': 0.3275898644614159, 'max': 2.670166807036391},
        {'band': 'Medium', 'min': 2.742505756045625, 'max': 3.968924490972198},
        {'band': 'High', 'min': 3.992189970034658, 'max': 4.240965776203831},
        {'band': 'Very High', 'min': 4.43188163681611, 'max': 4.588722865759763}
    ],
    'ER54': [
        {'band': 'Low', 'min': 0.366162053842611, 'max': 2.8399527005491962},
        {'band': 'Medium', 'min': 3.033508284299024, 'max': 4.266035160422018},
        {'band': 'High', 'min': 4.294856014607187, 'max': 4.545223375768458},
        {'band': 'Very High', 'min': 4.62689689301676, 'max': 4.6307290363589555}
    ],
    'ER66': [
        {'band': 'Low', 'min': 0.3607569318988479, 'max': 2.3760349494109705},
        {'band': 'Medium', 'min': 2.3789813231521557, 'max': 2.877142500821156},
        {'band': 'High', 'min': 2.9193122486645957, 'max': 3.9692057011704804},
        {'band': 'Very High', 'min': 3.9769031162476396, 'max': 3.980251548032613}
    ],
    'W02': [
        {'band': 'Low', 'min': 0.12374142905219472, 'max': 3.453581602526435},
        {'band': 'Medium', 'min': 3.5874780977100564, 'max': 9.341937497273626},
        {'band': 'High', 'min': 9.653119187563933, 'max': 28.623817646540427},
        {'band': 'Very High', 'min': 31.672850427715865, 'max': 32.627641098060494}
    ],
    'W10': [
        {'band': 'Low', 'min': 0.21173124396592802, 'max': 2.7596514474354312},
        {'band': 'Medium', 'min': 3.3499412080338997, 'max': 7.5869147699308925},
        {'band': 'High', 'min': 7.6518128729955945, 'max': 11.100407745978284},
        {'band': 'Very High', 'min': 12.39731738892677, 'max': 14.845137775668922}
    ],
    'W21': [
        {'band': 'Low', 'min': 0.08803992383767899, 'max': 1.0658289423268783},
        {'band': 'Medium', 'min': 1.1210219841441933, 'max': 2.0357007953891757},
        {'band': 'High', 'min': 2.6723273051642358, 'max': 5.252131549408826},
        {'band': 'Very High', 'min': 5.665316967737907, 'max': 6.308198613614465}
    ],
    'W22': [
        {'band': 'Low', 'min': 0.28092184493088035, 'max': 1.8709654491652925},
        {'band': 'Medium', 'min': 1.9490976225557666, 'max': 3.913234052482613},
        {'band': 'High', 'min': 4.1480701204872465, 'max': 10.844548723189785},
        {'band': 'Very High', 'min': 11.304490048207738, 'max': 11.359054615431731}
    ],
    'W23': [
        {'band': 'Low', 'min': 0.17665518648002765, 'max': 2.4772739777143564},
        {'band': 'Medium', 'min': 2.499092230659297, 'max': 6.165757028023015},
        {'band': 'High', 'min': 6.987577175047018, 'max': 19.31318431650892},
        {'band': 'Very High', 'min': 22.2570033072384, 'max': 25.44410557234009}
    ],
    'WR30': [
        {'band': 'Low', 'min': 0.3164371361494321, 'max': 2.311490731788224},
        {'band': 'Medium', 'min': 2.7544595168682813, 'max': 3.798166927511475},
        {'band': 'High', 'min': 3.9224599356077787, 'max': 4.2796385850212175},
        {'band': 'Very High', 'min': 4.286152897625326, 'max': 4.643678834480125}
    ]
}

def build_input(data, feature_columns):
    """Encode input data for model prediction"""
    row = {
        "hour": data["hour"],
        "day_of_week": data["day_of_week"],
        "is_weekend": data.get("is_weekend", 0),
        "event_indicator": data.get("event_indicator", 1),
        "expected_guests": data.get("expected_guests", 45000)
    }

    df = pd.DataFrame([row])

    # add all location columns = 0
    for col in feature_columns:
        if col.startswith("location_code_"):
            df[col] = 0

    # set selected lot = 1
    lot_col = f"location_code_{data['lot']}"
    if lot_col in df.columns:
        df[lot_col] = 1

    # align columns
    df = df.reindex(columns=feature_columns, fill_value=0)

    return df

@app.route('/')
def index():
    """Serve index.html at root"""
    return send_file('static/index.html')

@app.route('/parking-map.png')
def parking_map():
    """Serve parking map from root directory"""
    return send_file('parking-map.png', mimetype='image/png')

@app.route('/api/predict', methods=['POST'])
def predict():
    """
    API endpoint for parking occupancy prediction
    Expected JSON:
    {
        "lot": "Area 1",
        "date": "2026-04-12",
        "time": "14:30"
    }
    """
    try:
        print("\n" + "="*60)
        print("📡 PREDICTION REQUEST RECEIVED")
        print("="*60)
        
        # Get and display raw request data
        data = request.json
        print(f"Raw request JSON: {data}")
        print(f"Request headers: {dict(request.headers)}")
        
        lot = data.get('lot')
        date_str = data.get('date')
        time_str = data.get('time')
        
        print(f"\n📍 Lot: {lot}")
        print(f"📅 Date: {date_str}")
        print(f"🕐 Time: {time_str}")
        
        if not all([lot, date_str, time_str]):
            print("❌ ERROR: Missing required fields!")
            return jsonify({'error': 'Missing lot, date, or time'}), 400
        
        if model is None or feature_columns is None:
            print("❌ ERROR: Model not loaded!")
            return jsonify({'error': 'Model not loaded. Please export parking_model.pkl from Colab using joblib.dump()'}), 500
        
        # Parse date and time
        datetime_obj = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
        hour = datetime_obj.hour
        day_of_week = datetime_obj.weekday()  # 0=Monday, 6=Sunday
        is_weekend = 1 if day_of_week >= 5 else 0  # 5=Saturday, 6=Sunday
        
        # Check for events at this location and time
        event_indicator, expected_guests, event_name = get_event_for_location(lot, date_str, hour)
        
        print(f"Parsed hour: {hour} (0-23)")
        print(f"Parsed day_of_week: {day_of_week} (0=Mon, 6=Sun)")
        print(f"Is weekend: {is_weekend}")
        print(f"Time from input: {time_str}")
        if event_name:
            print(f"Event detected: {event_name} (indicator: {event_indicator}, guests: {expected_guests})")

        # Prepare input data with dynamic event info
        input_data = {
            "lot": lot,
            "hour": hour,
            "day_of_week": day_of_week,
            "is_weekend": is_weekend,
            "event_indicator": event_indicator,
            "expected_guests": expected_guests
        }
        
        print(f"\n🔧 Input data keys: {list(input_data.keys())}")
        print(f"🔧 Input data values: {input_data}")

        # Build input dataframe
        df = build_input(input_data, feature_columns)
        print(f"\n📊 DataFrame shape: {df.shape}")
        print(f"📊 All DataFrame columns: {list(df.columns)}")
        print(f"📊 Columns starting with 'hour': {[c for c in df.columns if 'hour' in c.lower()]}")
        print(f"📊 Columns starting with 'day': {[c for c in df.columns if 'day' in c.lower()]}")
        print(f"📊 DataFrame row values:\n{df.iloc[0].to_dict()}")

        # Make prediction
        print("\n🤖 Making prediction...")
        prediction = model.predict(df)[0]
        
        # Calculate occupancy rate and band
        max_capacity = MAX_OCCUPANCY.get(lot, 5000)
        occupancy_rate = prediction / max_capacity
        
        # Determine band based on prediction ranges
        band_info = OCCUPANCY_BANDS.get(lot, [])
        indicator = "Unknown"
        status = "Unable to determine occupancy"
        
        # First, try exact match
        for band_obj in band_info:
            if band_obj['min'] <= prediction <= band_obj['max']:
                indicator = band_obj['band']
                break
        
        # If no exact match, find closest band
        if indicator == "Unknown" and band_info:
            closest_band = None
            closest_distance = float('inf')
            for band_obj in band_info:
                # Distance to band range
                if prediction < band_obj['min']:
                    distance = band_obj['min'] - prediction
                elif prediction > band_obj['max']:
                    distance = prediction - band_obj['max']
                else:
                    distance = 0
                
                if distance < closest_distance:
                    closest_distance = distance
                    closest_band = band_obj
            
            if closest_band:
                indicator = closest_band['band']
        
        # Set status based on indicator
        if indicator == "Low":
            status = "✓ Slow fill - no rush"
        elif indicator == "Medium":
            status = "⟳ Medium Congestion - expect some wait"
        elif indicator == "High":
            status = "⚠ Heavy congestion - consider alternatives"
        elif indicator == "Very High":
            status = "🔴 Very Heavy congestion - consider alternatives"
        
        print(f"Raw prediction: {prediction}")
        print(f"Max capacity: {max_capacity}")
        print(f"Occupancy rate: {occupancy_rate:.2%}")
        print(f"Band: {indicator}")
        print(f"Status: {status}")

        result = {
            'lot': lot,
            'date': date_str,
            'time': time_str,
            'raw_prediction': float(prediction),
            'max_capacity': max_capacity,
            'occupancy_rate': float(occupancy_rate),
            'occupancy_percentage': float(occupancy_rate * 100),
            'indicator': indicator,
            'status': status,
            'event_name': event_name
        }
        
        print(f"\n✨ Response: {result}")
        print("="*60 + "\n")
        
        return jsonify(result)

    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        print(f"Exception type: {type(e).__name__}")
        import traceback
        print(f"Traceback:\n{traceback.format_exc()}")
        print("="*60 + "\n")
        return jsonify({'error': str(e)}), 500

@app.route('/lots', methods=['GET'])
def get_lots():
    """Return list of available parking lots"""
    lots = [
        "Area 1", "E40", "E46", "E48", "E52 Lower", "E52 Upper",
        "E63", "E81", "ER53", "ER54", "ER66", "W02", "W10",
        "W21", "W22", "W23", "WR30"
    ]
    return jsonify({'lots': lots})

@app.route('/events', methods=['GET'])
def get_events():
    """Return all events from database"""
    try:
        conn = sqlite3.connect('events.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM events ORDER BY date, start_hour')
        rows = cursor.fetchall()
        conn.close()
        
        events = []
        for row in rows:
            events.append({
                'id': row['id'],
                'date': row['date'],
                'event_name': row['event_name'],
                'locations': json.loads(row['locations_json']),
                'start_hour': row['start_hour'],
                'end_hour': row['end_hour'],
                'expected_guests': row['expected_guests']
            })
        
        return jsonify({'events': events})
    
    except Exception as e:
        print(f"Error fetching events: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/events', methods=['POST'])
def create_event():
    """Create a new event in the database"""
    try:
        data = request.json
        
        # Validate required fields
        if not all(k in data for k in ['date', 'event_name', 'locations', 'start_hour', 'end_hour', 'expected_guests']):
            return jsonify({'error': 'Missing required fields'}), 400
        
        date = data['date']
        event_name = data['event_name']
        locations = data['locations']  # Should be a list
        start_hour = int(data['start_hour'])
        end_hour = int(data['end_hour'])
        expected_guests = int(data['expected_guests'])
        
        # Validation
        if end_hour <= start_hour:
            return jsonify({'error': 'End hour must be after start hour'}), 400
        
        if expected_guests < 1:
            return jsonify({'error': 'Guest count must be at least 1'}), 400
        
        if not locations or len(locations) == 0:
            return jsonify({'error': 'At least one location must be selected'}), 400
        
        # Convert locations list to JSON
        locations_json = json.dumps(locations)
        
        # Insert into database
        conn = sqlite3.connect('events.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO events (date, event_name, locations_json, start_hour, end_hour, expected_guests, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (date, event_name, locations_json, start_hour, end_hour, expected_guests, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Event created successfully'}), 201
    
    except Exception as e:
        print(f"Error creating event: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/events/<int:event_id>', methods=['DELETE'])
def delete_event(event_id):
    """Delete an event from the database"""
    try:
        conn = sqlite3.connect('events.db')
        cursor = conn.cursor()
        
        # Check if event exists
        cursor.execute('SELECT id FROM events WHERE id = ?', (event_id,))
        if not cursor.fetchone():
            conn.close()
            return jsonify({'error': 'Event not found'}), 404
        
        # Delete the event
        cursor.execute('DELETE FROM events WHERE id = ?', (event_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Event deleted successfully'}), 200
    
    except Exception as e:
        print(f"Error deleting event: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("\n" + "="*60)
    print("PARKING PREDICTION API STARTING")
    print("="*60)
    print("Frontend: http://localhost:5000")
    print("API: http://localhost:5000/api/predict")
    print("="*60 + "\n")
    
    port = int(os.environ.get('PORT', 5000))
    debug_mode = os.environ.get('FLASK_ENV', 'development') == 'development'
    app.run(debug=debug_mode, port=port, host='0.0.0.0')
