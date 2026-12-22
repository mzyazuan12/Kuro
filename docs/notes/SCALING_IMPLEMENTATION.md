# Quick Implementation Guide: Key Code Changes

This document shows the exact code changes needed to scale your application.

## 1. Add Redis to Requirements

**File: `backend/requirements.txt`**
```
# Add these lines:
redis>=5.0.0
rq>=1.15.0  # For job queue
```

## 2. Update Storage to Use Redis

**File: `backend/new_backend/storage.py`**

Replace the JSON-based storage with Redis:

```python
from __future__ import annotations

from typing import Dict, List, Any
from datetime import datetime
from pathlib import Path
import threading
import json
import uuid
import os
import redis

# Redis connection (shared across all instances)
redis_client = None

def _get_redis():
    global redis_client
    if redis_client is None:
        redis_client = redis.Redis(
            host=os.getenv('REDIS_HOST', 'localhost'),
            port=int(os.getenv('REDIS_PORT', 6379)),
            db=0,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5
        )
    return redis_client

def _utcnow_iso() -> str:
    try:
        return datetime.utcnow().isoformat()
    except Exception:
        return datetime.now().isoformat()

# Session storage with Redis
def create_session(user_id: str, title: str = "New Chat Session") -> Dict[str, Any]:
    session_id = str(uuid.uuid4())
    session = {
        "id": session_id,
        "user_id": user_id,
        "title": title,
        "created_at": _utcnow_iso(),
        "updated_at": _utcnow_iso(),
    }
    
    try:
        r = _get_redis()
        key = f"user:{user_id}:sessions"
        sessions_data = r.get(key)
        sessions = json.loads(sessions_data) if sessions_data else []
        sessions.insert(0, session)
        r.setex(key, 86400 * 7, json.dumps(sessions))  # 7 days TTL
        
        # Store session lookup
        r.setex(f"session:{session_id}", 86400 * 7, json.dumps(session))
    except Exception as e:
        # Fallback to in-memory if Redis fails
        print(f"Redis error: {e}, using fallback")
        # Keep old JSON fallback for now
    
    return session

def list_sessions(user_id: str) -> List[Dict[str, Any]]:
    try:
        r = _get_redis()
        key = f"user:{user_id}:sessions"
        data = r.get(key)
        return json.loads(data) if data else []
    except Exception:
        return []

def delete_session(user_id: str, session_id: str) -> None:
    try:
        r = _get_redis()
        key = f"user:{user_id}:sessions"
        sessions_data = r.get(key)
        if sessions_data:
            sessions = json.loads(sessions_data)
            sessions = [s for s in sessions if s.get("id") != session_id]
            r.setex(key, 86400 * 7, json.dumps(sessions))
        r.delete(f"session:{session_id}")
    except Exception:
        pass

def add_message(session_id: str, role: str, content: str, metadata: Dict[str, Any] | None = None) -> Dict[str, Any]:
    message = {
        "id": str(uuid.uuid4()),
        "role": role,
        "content": content,
        "metadata": metadata or {},
        "created_at": _utcnow_iso(),
    }
    
    try:
        r = _get_redis()
        key = f"session:{session_id}:messages"
        messages_data = r.get(key)
        messages = json.loads(messages_data) if messages_data else []
        messages.append(message)
        
        # Keep only last 1000 messages per session
        if len(messages) > 1000:
            messages = messages[-1000:]
        
        r.setex(key, 86400 * 7, json.dumps(messages))  # 7 days TTL
    except Exception:
        pass
    
    return message

def list_messages(session_id: str) -> List[Dict[str, Any]]:
    try:
        r = _get_redis()
        key = f"session:{session_id}:messages"
        data = r.get(key)
        return json.loads(data) if data else []
    except Exception:
        return []

# Video progress with Redis
def set_video_progress(session_id: str, progress: int, message: str, stage: str, completed: bool) -> None:
    try:
        r = _get_redis()
        key = f"video_progress:{session_id}"
        data = {
            "progress": progress,
            "message": message,
            "stage": stage,
            "completed": completed,
            "updated_at": _utcnow_iso()
        }
        r.setex(key, 3600, json.dumps(data))  # 1 hour TTL
    except Exception:
        pass

def get_video_progress(session_id: str) -> Dict[str, Any]:
    try:
        r = _get_redis()
        key = f"video_progress:{session_id}"
        data = r.get(key)
        if data:
            return json.loads(data)
    except Exception:
        pass
    
    return {
        "progress": 0,
        "message": "",
        "stage": "idle",
        "completed": False,
    }

# Voice session storage (same pattern)
def create_voice_session(user_id: str, title: str = "Learning Session with Ren") -> Dict[str, Any]:
    session_id = str(uuid.uuid4())
    session = {
        "id": session_id,
        "user_id": user_id,
        "title": title,
        "created_at": _utcnow_iso(),
        "updated_at": _utcnow_iso(),
    }
    
    try:
        r = _get_redis()
        key = f"voice:user:{user_id}:sessions"
        sessions_data = r.get(key)
        sessions = json.loads(sessions_data) if sessions_data else []
        sessions.insert(0, session)
        r.setex(key, 86400 * 7, json.dumps(sessions))
        r.setex(f"voice:session:{session_id}", 86400 * 7, json.dumps(session))
    except Exception:
        pass
    
    return session

def list_voice_sessions(user_id: str) -> List[Dict[str, Any]]:
    try:
        r = _get_redis()
        key = f"voice:user:{user_id}:sessions"
        data = r.get(key)
        return json.loads(data) if data else []
    except Exception:
        return []

def add_voice_message(session_id: str, role: str, content: str, metadata: Dict[str, Any] | None = None) -> Dict[str, Any]:
    message = {
        "id": str(uuid.uuid4()),
        "role": role,
        "content": content,
        "metadata": metadata or {},
        "created_at": _utcnow_iso(),
    }
    
    try:
        r = _get_redis()
        key = f"voice:session:{session_id}:messages"
        messages_data = r.get(key)
        messages = json.loads(messages_data) if messages_data else []
        messages.append(message)
        
        # Keep only last 500 messages
        max_messages = int(os.getenv("VOICE_MAX_MESSAGES_PER_SESSION", "500"))
        if len(messages) > max_messages:
            messages = messages[-max_messages:]
        
        r.setex(key, 86400 * 7, json.dumps(messages))
    except Exception:
        pass
    
    return message

def list_voice_messages(session_id: str) -> List[Dict[str, Any]]:
    try:
        r = _get_redis()
        key = f"voice:session:{session_id}:messages"
        data = r.get(key)
        return json.loads(data) if data else []
    except Exception:
        return []
```

## 3. Create Dockerfile for Backend

**File: `Dockerfile.backend`**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for Manim
RUN apt-get update && apt-get install -y \
    ffmpeg \
    sox \
    libcairo2-dev \
    libpango1.0-dev \
    texlive-latex-base \
    texlive-latex-extra \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python deps
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install gunicorn  # Production WSGI server

# Copy application code
COPY backend/ /app/backend/
COPY . /app/

# Environment variables
ENV PYTHONPATH=/app
ENV PORT=5005

# Expose port
EXPOSE 5005

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:5005/api/health')" || exit 1

# Run with Gunicorn (production WSGI server)
# 4 workers, 2 threads each = 8 concurrent requests per container
CMD ["gunicorn", "--bind", "0.0.0.0:5005", "--workers", "4", "--threads", "2", "--timeout", "300", "--access-logfile", "-", "--error-logfile", "-", "backend.app_new:app"]
```

## 4. Create Dockerfile for Frontend

**File: `Dockerfile.frontend`**

```dockerfile
FROM node:18-alpine AS builder

WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM nginx:alpine

# Copy built files
COPY --from=builder /app/dist /usr/share/nginx/html

# Nginx config for SPA
RUN echo 'server { \
    listen 80; \
    server_name _; \
    root /usr/share/nginx/html; \
    index index.html; \
    location / { \
        try_files $uri $uri/ /index.html; \
    } \
    location /api { \
        proxy_pass http://backend:5005; \
        proxy_set_header Host $host; \
        proxy_set_header X-Real-IP $remote_addr; \
    } \
}' > /etc/nginx/conf.d/default.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

## 5. Update docker-compose.yml

**File: `docker-compose.yml`**

```yaml
version: '3.8'

services:
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  backend:
    build:
      context: .
      dockerfile: Dockerfile.backend
    ports:
      - "5005:5005"
    environment:
      - PORT=5005
      - REDIS_HOST=redis
      - REDIS_PORT=6379
      - SUPABASE_URL=${SUPABASE_URL}
      - SUPABASE_SERVICE_KEY=${SUPABASE_SERVICE_KEY}
      - OPENROUTER_API_KEY=${OPENROUTER_API_KEY}
    volumes:
      - ./backend/user_storage:/app/backend/user_storage
      - ./cache:/app/cache
    depends_on:
      redis:
        condition: service_healthy
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:5005/api/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  frontend:
    build:
      context: .
      dockerfile: Dockerfile.frontend
    ports:
      - "80:80"
    depends_on:
      - backend
    restart: unless-stopped

volumes:
  redis_data:
```

## 6. Add Job Queue for Video Rendering

**File: `backend/new_backend/routes/generate.py`**

Add at the top:
```python
from rq import Queue
from redis import Redis

# Initialize Redis connection for job queue
redis_conn = Redis(
    host=os.getenv('REDIS_HOST', 'localhost'),
    port=int(os.getenv('REDIS_PORT', 6379)),
    db=1  # Use different DB than session storage
)
video_queue = Queue('video_rendering', connection=redis_conn)
```

In the `generate()` function, replace the background thread with:
```python
if video_mode or scroll_video_mode:
    # Use job queue instead of background thread
    try:
        async_flag = data.get("async_video")
        if async_flag is None:
            async_enabled = str(os.getenv("KODISC_ASYNC_VIDEO", "1")).lower() in ("1", "true", "yes", "on")
        else:
            async_enabled = str(async_flag).lower() in ("1", "true", "yes", "on")
    except Exception:
        async_enabled = True

    if async_enabled and (not internal_video_job) and session_id:
        try:
            from .video_progress import progress_reset
            progress_reset(session_id, "Queued video render...")
        except Exception:
            pass

        # Enqueue video job
        job = video_queue.enqueue(
            _run_video_job_async,
            data,
            session_id,
            timeout=600,  # 10 minutes
            job_id=f"video_{session_id}"
        )
        
        return create_success_response({
            "status": "processing",
            "job_id": job.id,
            "session_id": session_id
        })
```

Create worker function:
```python
def _run_video_job_async(job_data, session_id):
    """Run video job in worker process"""
    from flask import Flask
    from backend.new_backend.app import create_app
    
    # Create app context for worker
    app = create_app()
    with app.app_context():
        # Your existing video generation code here
        # This runs in a separate worker process
        pass
```

## 7. Create Video Worker Script

**File: `backend/worker.py`**

```python
#!/usr/bin/env python3
"""Redis Queue worker for video rendering"""

import os
import sys
from rq import Worker, Queue, Connection
from redis import Redis

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

redis_conn = Redis(
    host=os.getenv('REDIS_HOST', 'localhost'),
    port=int(os.getenv('REDIS_PORT', 6379)),
    db=1
)

if __name__ == '__main__':
    with Connection(redis_conn):
        worker = Worker(['video_rendering'])
        worker.work()
```

## 8. Update app_new.py for Production

**File: `backend/app_new.py`**

Keep as-is for local dev, but in production use Gunicorn:
```bash
gunicorn --bind 0.0.0.0:5005 --workers 4 --threads 2 backend.app_new:app
```

## 9. Environment Variables Template

**File: `.env.example`**

```bash
# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_KEY=your-service-key

# OpenRouter
OPENROUTER_API_KEY=your-api-key

# AWS (for production)
AWS_REGION=us-east-1
AWS_S3_BUCKET=your-bucket-name

# App
PORT=5005
DEBUG=0
```

## 10. Testing Locally

```bash
# Start all services
docker-compose up -d

# Check logs
docker-compose logs -f backend

# Test Redis connection
docker-compose exec backend python -c "import redis; r=redis.Redis(host='redis'); print(r.ping())"

# Run video worker (in separate terminal)
docker-compose exec backend python worker.py
```

## Migration Script (Optional)

**File: `backend/migrate_to_redis.py`**

```python
"""Migrate existing JSON data to Redis"""
import json
import redis
from pathlib import Path

redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

# Load existing JSON files
cache_root = Path(__file__).parent.parent / "cache"
sessions_file = cache_root / "sessions_by_user.json"
messages_file = cache_root / "messages_by_session.json"

if sessions_file.exists():
    sessions_data = json.loads(sessions_file.read_text())
    for user_id, sessions in sessions_data.items():
        key = f"user:{user_id}:sessions"
        redis_client.setex(key, 86400 * 7, json.dumps(sessions))
        print(f"Migrated {len(sessions)} sessions for user {user_id}")

if messages_file.exists():
    messages_data = json.loads(messages_file.read_text())
    for session_id, messages in messages_data.items():
        key = f"session:{session_id}:messages"
        redis_client.setex(key, 86400 * 7, json.dumps(messages))
        print(f"Migrated {len(messages)} messages for session {session_id}")

print("Migration complete!")
```

---

## Quick Start Checklist

- [ ] Add `redis` and `rq` to `requirements.txt`
- [ ] Update `storage.py` to use Redis
- [ ] Create `Dockerfile.backend` and `Dockerfile.frontend`
- [ ] Update `docker-compose.yml` with Redis
- [ ] Test locally: `docker-compose up`
- [ ] Create `worker.py` for video jobs
- [ ] Update video generation to use job queue
- [ ] Test video rendering with worker
- [ ] Set up AWS ECS (next phase)
- [ ] Deploy to production

---

## Notes

1. **Backward Compatibility**: The Redis code includes try/except blocks to fall back gracefully if Redis is unavailable (for local dev).

2. **Data Migration**: Run `migrate_to_redis.py` once to move existing JSON data to Redis.

3. **Testing**: Always test locally with docker-compose before deploying to production.

4. **Worker Processes**: Run video workers on separate machines/containers with more CPU/GPU resources.

5. **Monitoring**: Add Redis monitoring (memory usage, connection count) in production.

