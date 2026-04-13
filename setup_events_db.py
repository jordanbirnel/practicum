#!/usr/bin/env python3
"""
Setup script to initialize the events database with SQLite
"""
import sqlite3
import json

# Events with >= 500 guests
EVENTS_DATA = [
    {
        "date": "2025-10-03",
        "event": "Chris Brown Concert",
        "locations_list": ["E81", "E65", "E49", "E46", "ER66", "E52", "E40", "W23", "W22", "W10", "W02", "W06", "Area 1"],
        "start_hour": 19,
        "end_hour": 23,
        "expected_guests": 45000
    },
    {
        "date": "2025-10-04",
        "event": "October Invite",
        "locations_list": ["W10"],
        "start_hour": 10,
        "end_hour": 13,
        "expected_guests": 600
    },
    {
        "date": "2025-10-05",
        "event": "October Invite",
        "locations_list": ["W10"],
        "start_hour": 8,
        "end_hour": 13,
        "expected_guests": 600
    },
    {
        "date": "2025-10-20",
        "event": "Mock Rock",
        "locations_list": ["W02"],
        "start_hour": 19,
        "end_hour": 21,
        "expected_guests": 500
    },
    {
        "date": "2025-10-22",
        "event": "NPHC Step Show",
        "locations_list": ["W02"],
        "start_hour": 19,
        "end_hour": 22,
        "expected_guests": 500
    }
]

def setup_database():
    """Create and populate the events database"""
    try:
        # Connect to database (creates it if it doesn't exist)
        conn = sqlite3.connect('events.db')
        cursor = conn.cursor()
        
        # Create events table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                event_name TEXT NOT NULL,
                locations_json TEXT NOT NULL,
                start_hour INTEGER NOT NULL,
                end_hour INTEGER NOT NULL,
                expected_guests INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create index for faster lookups
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_events_date 
            ON events(date)
        ''')
        
        # Clear existing data
        cursor.execute('DELETE FROM events')
        
        # Insert events
        for event in EVENTS_DATA:
            locations_json = json.dumps(event['locations_list'])
            cursor.execute('''
                INSERT INTO events 
                (date, event_name, locations_json, start_hour, end_hour, expected_guests)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                event['date'],
                event['event'],
                locations_json,
                event['start_hour'],
                event['end_hour'],
                event['expected_guests']
            ))
        
        conn.commit()
        conn.close()
        
        print("Events database created and populated successfully!")
        print(f"   Total events: {len(EVENTS_DATA)}")
        
    except Exception as e:
        print(f"❌ Error setting up database: {e}")
        raise

if __name__ == '__main__':
    setup_database()
