# InterviewLens Deployment Guide

## Overview

Complete deployment guide for InterviewLens covering Docker, production setup, and configuration.

## Table of Contents

1. [Quick Start with Docker](#quick-start-with-docker)
2. [Environment Configuration](#environment-configuration)
3. [Production Deployment](#production-deployment)
4. [Troubleshooting](#troubleshooting)
5. [Performance Optimization](#performance-optimization)
6. [Security Best Practices](#security-best-practices)

## Quick Start with Docker

### Prerequisites

- Docker 20.10+
- Docker Compose 2.0+
- 8GB RAM minimum (16GB recommended)
- 20GB disk space
- Ollama installed locally

### Installation Steps

1. **Clone the Repository**
   ```bash
   git clone https://github.com/your-org/InterviewLens.git
   cd InterviewLens
   ```

2. **Set Up Environment Variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Install Ollama**
   ```bash
   # Mac/Linux
   curl -fsSL https://ollama.com/install.sh | sh
   
   # Windows: Download from https://ollama.com/download
   
   # Pull the model
   ollama pull llama2
   ```

4. **Start Ollama**
   ```bash
   # In a separate terminal
   ollama serve
   ```

5. **Build and Start Services**
   ```bash
   docker-compose up --build
   ```

6. **Access the Application**
   - Frontend: http://localhost:5173
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Verifying Installation

```bash
# Check container status
docker-compose ps

# Check backend health
curl http://localhost:8000/health

# Check Ollama
curl http://localhost:11434/api/tags

# View logs
docker-compose logs -f backend
```

## Environment Configuration

### .env File Structure

```env
# Database
DATABASE_URL=postgresql://user:password@postgres:5432/interviewlens
POSTGRES_DB=interviewlens
POSTGRES_USER=interviewlens_user
POSTGRES_PASSWORD=strong-password-here

# JWT Authentication
SECRET_KEY=your-secret-key-use-openssl-rand-hex-32
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# AI Models
WHISPER_MODEL=base
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=llama2

# File Upload
UPLOAD_DIR=/app/videos
MAX_UPLOAD_SIZE=104857600

# CORS
CORS_ORIGINS=http://localhost:5173

# Environment
ENVIRONMENT=production
DEBUG=false
```

### Generating Secure Keys

```bash
# Generate SECRET_KEY
openssl rand -hex 32

# Generate secure password
openssl rand -base64 32
```

### Model Selection

**Whisper Models:**
- `tiny`: Fastest, lowest quality (39M params)
- `base`: Good balance (74M params) ✅ **Recommended**
- `small`: Better quality (244M params)
- `medium`: High quality (769M params)
- `large`: Best quality (1550M params)

**Ollama Models:**
- `llama2`: Balanced, 7B params ✅ **Recommended**
- `mistral`: Fast, good quality
- `llama3`: Improved reasoning, 8B params
- `mixtral`: High quality, requires 26GB RAM

## Production Deployment

### Docker Production Configuration

Create `docker-compose.prod.yml`:

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    restart: always
    environment:
      POSTGRES_DB: ${POSTGRES_DB}
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - interviewlens_network
    # Don't expose port externally in production

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile.prod
    restart: always
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - SECRET_KEY=${SECRET_KEY}
      - ENVIRONMENT=production
      - DEBUG=false
    ports:
      - "8000:8000"
    volumes:
      - video_uploads:/app/videos
      - whisper_cache:/root/.cache/whisper
    depends_on:
      - postgres
    networks:
      - interviewlens_network

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.prod
    restart: always
    ports:
      - "80:80"
    depends_on:
      - backend
    networks:
      - interviewlens_network

  nginx:
    image: nginx:alpine
    restart: always
    ports:
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - frontend
      - backend
    networks:
      - interviewlens_network

volumes:
  postgres_data:
  video_uploads:
  whisper_cache:

networks:
  interviewlens_network:
    driver: bridge
```

### Production Dockerfile (Backend)

`backend/Dockerfile.prod`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    libpq-dev \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy and install requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download spaCy model
RUN python -m spacy download en_core_web_sm

# Copy application
COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["gunicorn", "app.main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]
```

### Production Dockerfile (Frontend)

`frontend/Dockerfile.prod`:

```dockerfile
# Build stage
FROM node:20-alpine AS builder

WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
RUN npm run build

# Production stage
FROM nginx:alpine

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
```

### Nginx Configuration

`nginx.conf`:

```nginx
server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;

    # Frontend
    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;
    }

    # Backend API
    location /api/ {
        proxy_pass http://backend:8000/api/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        client_max_body_size 100M;
    }

    # WebSocket
    location /api/ws {
        proxy_pass http://backend:8000/api/ws;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";
        proxy_set_header Host $host;
    }
}
```

### SSL Certificate Setup

```bash
# Using Let's Encrypt with Certbot
sudo certbot certonly --nginx -d your-domain.com

# Or generate self-signed certificate for testing
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout ssl/key.pem -out ssl/cert.pem
```

### Deploy to Production

```bash
# Build and start
docker-compose -f docker-compose.prod.yml up -d --build

# Check status
docker-compose -f docker-compose.prod.yml ps

# View logs
docker-compose -f docker-compose.prod.yml logs -f

# Stop services
docker-compose -f docker-compose.prod.yml down
```

## Troubleshooting

### Common Issues

#### 1. Ollama Connection Failed

**Error:** `Ollama connection failed`

**Solutions:**
```bash
# Check Ollama is running
curl http://localhost:11434/api/tags

# Restart Ollama
ollama serve

# Update OLLAMA_BASE_URL in .env
# Docker Mac/Windows: http://host.docker.internal:11434
# Docker Linux: http://172.17.0.1:11434
```

#### 2. Database Connection Error

**Error:** `could not connect to server`

**Solutions:**
```bash
# Check PostgreSQL is running
docker-compose ps postgres

# Check logs
docker-compose logs postgres

# Restart database
docker-compose restart postgres

# Verify connection string
echo $DATABASE_URL
```

#### 3. Whisper Model Download Stuck

**Error:** Downloads hang or fail

**Solutions:**
```bash
# Pre-download models
docker-compose run backend python -c "import whisper; whisper.load_model('base')"

# Or download manually
mkdir -p ~/.cache/whisper
cd ~/.cache/whisper
wget https://openaipublic.azureedge.net/main/whisper/models/base.pt
```

#### 4. Frontend Not Loading

**Error:** White screen or connection refused

**Solutions:**
```bash
# Check frontend is running
docker-compose logs frontend

# Rebuild frontend
docker-compose up -d --build frontend

# Check VITE_API_BASE_URL
docker-compose exec frontend env | grep VITE
```

#### 5. Video Upload Fails

**Error:** `413 Payload Too Large` or upload timeout

**Solutions:**
```bash
# Increase max upload size
# In .env:
MAX_UPLOAD_SIZE=209715200  # 200MB

# Increase nginx client_max_body_size
# In nginx.conf:
client_max_body_size 200M;

# Restart services
docker-compose restart
```

### Debugging Commands

```bash
# Enter backend container
docker-compose exec backend /bin/bash

# Check Python packages
docker-compose exec backend pip list

# Test database connection
docker-compose exec backend python -c "from app.core.database import engine; engine.connect()"

# View real-time logs
docker-compose logs -f --tail=100

# Check resource usage
docker stats

# Reset everything
docker-compose down -v
docker-compose up --build
```

## Performance Optimization

### Hardware Requirements

**Minimum:**
- CPU: 4 cores
- RAM: 8GB
- Disk: 20GB SSD
- Network: 10 Mbps

**Recommended:**
- CPU: 8+ cores
- RAM: 16GB+
- Disk: 50GB SSD
- GPU: Optional (NVIDIA with CUDA for Whisper)

### Database Optimization

```sql
-- Add indexes for performance
CREATE INDEX idx_submissions_user_id ON video_submissions(user_id);
CREATE INDEX idx_submissions_status ON video_submissions(status);
CREATE INDEX idx_assessments_submission_id ON assessment_reports(submission_id);
CREATE INDEX idx_assessments_generated_at ON assessment_reports(generated_at DESC);
```

### Application Tuning

**Backend Workers:**
```bash
# In production, use multiple workers
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker
```

**Database Connection Pool:**
```python
# In app/core/database.py
engine = create_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=0,
    pool_pre_ping=True
)
```

### Caching Strategy

```python
# Add Redis for caching
# docker-compose.yml
redis:
  image: redis:alpine
  ports:
    - "6379:6379"

# Cache question lists
@cache(expire=3600)
def get_questions():
    # ...
```

## Security Best Practices

### 1. Environment Variables

```bash
# Never commit .env files
echo ".env" >> .gitignore

# Use secrets management in production
# Docker Swarm secrets or Kubernetes secrets
```

### 2. Database Security

```bash
# Use strong passwords
POSTGRES_PASSWORD=$(openssl rand -base64 32)

# Don't expose PostgreSQL port in production
# Remove from docker-compose.yml:
# ports:
#   - "5432:5432"
```

### 3. JWT Configuration

```bash
# Strong secret key
SECRET_KEY=$(openssl rand -hex 32)

# Short token expiration
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Use HTTPS only in production
```

### 4. File Upload Security

```python
# Validate file types
ALLOWED_EXTENSIONS = {'.mp4', '.webm', '.mov'}

# Scan uploaded files (optional)
# Use ClamAV or similar

# Limit file size
MAX_UPLOAD_SIZE=104857600  # 100MB
```

### 5. Rate Limiting

```python
# Install slowapi
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/auth/login")
@limiter.limit("5/minute")
def login():
    # ...
```

### 6. CORS Configuration

```python
# Restrict CORS in production
CORS_ORIGINS = [
    "https://your-domain.com",
    "https://www.your-domain.com"
]
```

## Monitoring

### Health Checks

```bash
# Backend health
curl http://localhost:8000/health

# Database health
docker-compose exec postgres pg_isready

# Disk space
df -h

# Memory usage
free -m
```

### Logging

```python
# Configure structured logging
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)
```

### Metrics

```bash
# Install Prometheus + Grafana
docker-compose -f docker-compose.monitoring.yml up -d

# View metrics
http://localhost:9090  # Prometheus
http://localhost:3000  # Grafana
```

## Backup and Recovery

### Database Backup

```bash
# Backup
docker-compose exec postgres pg_dump -U interviewlens_user interviewlens > backup.sql

# Restore
docker-compose exec -T postgres psql -U interviewlens_user interviewlens < backup.sql
```

### Video Backup

```bash
# Backup videos
docker run --rm -v interviewlens_video_uploads:/data -v $(pwd):/backup alpine tar czf /backup/videos_backup.tar.gz /data

# Restore
docker run --rm -v interviewlens_video_uploads:/data -v $(pwd):/backup alpine tar xzf /backup/videos_backup.tar.gz -C /
```

## Scaling

### Horizontal Scaling

```yaml
# docker-compose.yml
backend:
  deploy:
    replicas: 3
  # Add load balancer
```

### Database Scaling

```bash
# Use read replicas
# Configure PostgreSQL streaming replication
```

## Support

For issues and questions:
- GitHub Issues: https://github.com/your-org/InterviewLens/issues
- Documentation: https://docs.your-domain.com
- Email: support@your-domain.com
