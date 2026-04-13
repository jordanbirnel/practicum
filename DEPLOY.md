# Deploying to Render (Docker)

## Quick Start

### Local Testing with Docker

```bash
# Build Docker image
docker build -t georgia-tech-parking .

# Run container
docker run -p 8080:8080 georgia-tech-parking

# Or use docker-compose
docker-compose up
```

Visit `http://localhost:8080`

### Deploy to Render

1. **Push to GitHub**
   ```bash
   git add .
   git commit -m "Add Docker configuration"
   git push origin main
   ```

2. **Connect to Render**
   - Go to [render.com](https://render.com)
   - Click "New +"
   - Select "Web Service"
   - Connect your GitHub repository
   - Render auto-detects `render.yaml` and `Dockerfile`

3. **Deployment Settings**
   - Region: Ohio (configurable in render.yaml)
   - Plan: Free tier available
   - Build time: ~2-3 minutes

## Why Docker?

- ✅ Model file (118MB) included in Docker image
- ✅ Consistent environment (Python 3.10)
- ✅ No git size limits
- ✅ Production-grade server (gunicorn)
- ✅ Easy local development with docker-compose

## What's Included

- **Dockerfile** - Full Docker build config
- **.dockerignore** - Optimal Docker build context
- **docker-compose.yml** - Local dev environment
- **render.yaml** - Render deployment blueprint
- **requirements.txt** - Python dependencies

## Database

- SQLite database (`events.db`) created automatically on container startup
- For production persistence, mount as volume or upgrade to Render's PostgreSQL

## Local Development

```bash
# With docker-compose (recommended)
docker-compose up

# With docker directly
docker build -t parking-app .
docker run -p 8080:8080 -v $(pwd)/events.db:/app/events.db parking-app
```

## Troubleshooting

**"Dockerfile not found"** on Render
- Ensure Dockerfile is in repo root
- Push changes: `git push`

**Port issues**
- Local ports: 8080 (Docker) or 5000 (native)
- Render automatically assigns PORT env var

**Model not found**
- Model files must be in repo (git-ignored but included in Docker)
- Docker build copies all `.pkl` and `.csv` files

**Database errors**
- `events.db` created at runtime
- Check container logs on Render dashboard

