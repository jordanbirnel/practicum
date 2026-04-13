#!/bin/bash
# Start prediction backend (Flask) on port 5000
echo "Starting Flask prediction backend on port 5000..."
python app.py &
FLASK_PID=$!

# Give Flask a moment to start
sleep 2

# Start the web server on port 8000
echo "Starting web server on port 8000..."
python -m http.server 8000

# Clean up Flask process when exiting
trap "kill $FLASK_PID" EXIT
