FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY app.py .
COPY setup_events_db.py .
COPY static/ static/
COPY parking-map.png .
COPY *.pkl .
COPY *.csv .

# Initialize database
RUN python setup_events_db.py

# Expose port
EXPOSE 8080

# Run gunicorn
CMD ["gunicorn", "--workers", "1", "--threads", "8", "--worker-class", "gthread", "--bind", "0.0.0.0:8080", "app:app"]
