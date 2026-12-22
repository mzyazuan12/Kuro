# Scaling Guide: From 1 to 10,000 Users

## Executive Summary

Your application is an **educational AI platform** with:
- **Backend**: Flask (Python) with video generation, chat, voice, TTS
- **Frontend**: React + Vite (TypeScript)
- **Database**: Supabase (PostgreSQL)
- **Storage**: Local files + JSON cache files
- **Heavy Operations**: CPU-intensive Manim video rendering

**Current Architecture Issues for Scaling:**
1. ❌ In-memory JSON session storage (not distributed)
2. ❌ Local file storage (not shared across servers)
3. ❌ No horizontal scaling capability
4. ❌ No job queue for video rendering
5. ❌ No caching layer
6. ❌ Single Flask instance (not production-ready)

---

## Part 1: Understanding Your Current Architecture

### Current Stack
```
┌─────────────┐
│   React     │  Frontend (Vite dev server)
│   Frontend  │
└──────┬──────┘
       │ HTTP/API
       ▼
┌─────────────┐
│   Flask     │  Backend (Port 5005)
│   Backend   │  - Chat API
│             │  - Video Generation (Manim)
│             │  - Voice/TTS
└──────┬──────┘
       │
       ├──► Supabase (PostgreSQL) - Chat sessions, messages
       ├──► Local JSON files - Session cache (cache/)
       └──► Local filesystem - User storage (user_storage/)
```

### Critical Bottlenecks

1. **Video Rendering** (Biggest Issue)
   - Manim rendering is CPU/GPU intensive
   - Takes 2-10 minutes per video
   - Currently runs in background threads (blocks Flask workers)
   - **Impact**: One video render can consume 100% CPU for minutes

2. **Session Storage**
   - `cache/sessions_by_user.json` - In-memory dict backed by JSON
   - `cache/messages_by_session.json` - Same issue
   - **Impact**: Not shared across multiple servers, data loss on restart

3. **File Storage**
   - `user_storage/` - Local filesystem
   - **Impact**: Files not accessible if user hits different server instance

4. **No Load Balancing**
   - Single Flask instance
   - **Impact**: All traffic hits one server

---

## Part 2: Scaling Strategy

### Phase 1: Containerization (Required First Step)

**Why**: You need to package your app so it can run anywhere consistently.

#### Option A: Docker + Docker Compose (Easiest Start)

**Dockerfile for Backend:**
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

# Copy application code
COPY backend/ /app/backend/
COPY . /app/

# Environment variables
ENV PYTHONPATH=/app
ENV PORT=5005

# Expose port
EXPOSE 5005

# Run with Gunicorn (production WSGI server)
CMD ["gunicorn", "--bind", "0.0.0.0:5005", "--workers", "4", "--threads", "2", "--timeout", "300", "backend.app_new:app"]
```

**Dockerfile for Frontend:**
```dockerfile
FROM node:18-alpine AS builder

WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

**docker-compose.yml:**
```yaml
version: '3.8'

services:
  backend:
    build:
      context: .
      dockerfile: Dockerfile.backend
    ports:
      - "5005:5005"
    environment:
      - PORT=5005
      - SUPABASE_URL=${SUPABASE_URL}
      - SUPABASE_SERVICE_KEY=${SUPABASE_SERVICE_KEY}
      - OPENROUTER_API_KEY=${OPENROUTER_API_KEY}
    volumes:
      - ./backend/user_storage:/app/backend/user_storage
      - ./cache:/app/cache
    restart: unless-stopped

  frontend:
    build:
      context: .
      dockerfile: Dockerfile.frontend
    ports:
      - "80:80"
    depends_on:
      - backend
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped

volumes:
  redis_data:
```

#### Option B: AWS ECS (Elastic Container Service) - Recommended for 10K Users

**Why ECS over Kubernetes?**
- ✅ Easier to manage (no Kubernetes complexity)
- ✅ Auto-scaling built-in
- ✅ AWS integration (S3, RDS, etc.)
- ✅ Good for 10K users (Kubernetes is overkill)

**Why NOT Kubernetes?**
- ❌ Complex setup and maintenance
- ❌ Overkill for 10K users
- ❌ Requires Kubernetes expertise
- ❌ Higher operational overhead

**ECS Setup:**
1. Push Docker images to **ECR** (Elastic Container Registry)
2. Create ECS Task Definition
3. Create ECS Service with auto-scaling
4. Use **Application Load Balancer (ALB)** for routing

---

## Part 3: Infrastructure Components

### 1. Redis: What It Is and Why You Need It

**What is Redis?**
- In-memory data store (like a super-fast database)
- Stores key-value pairs
- Much faster than database queries

**Why You Need It:**

**A. Session Storage** (Critical)
```python
# Current (BAD - not scalable):
sessions_by_user: Dict[str, List] = _load_json(_SESSIONS_FILE, {})

# With Redis (GOOD - shared across servers):
import redis
r = redis.Redis(host='localhost', port=6379, db=0)
sessions = r.get(f"user:{user_id}:sessions")  # Fast, shared
```

**B. Caching API Responses**
```python
# Cache expensive LLM responses
cache_key = f"llm_response:{hash(prompt)}"
cached = r.get(cache_key)
if cached:
    return json.loads(cached)
# ... generate response ...
r.setex(cache_key, 3600, json.dumps(response))  # Cache for 1 hour
```

**C. Rate Limiting**
```python
# Prevent abuse
key = f"rate_limit:{user_id}"
count = r.incr(key)
if count == 1:
    r.expire(key, 60)  # 1 minute window
if count > 100:  # Max 100 requests/minute
    return error("Rate limit exceeded")
```

**D. Job Queue** (For Video Rendering)
```python
# Instead of background threads, use Redis queue
import rq  # Redis Queue library

# Enqueue video job
job = video_queue.enqueue(render_video, video_data, timeout=600)
return {"job_id": job.id, "status": "queued"}

# Worker process picks up jobs
# Can run on separate machines with more CPU/GPU
```

**Redis Setup:**
```bash
# Local development
docker run -d -p 6379:6379 redis:7-alpine

# Production (AWS ElastiCache)
# - Managed Redis service
# - Automatic backups
# - High availability
```

### 2. Replace JSON Session Storage with Redis

**Current Code** (`backend/new_backend/storage.py`):
```python
# BAD: In-memory dict + JSON file
sessions_by_user: Dict[str, List[Dict[str, Any]]] = _load_json(_SESSIONS_FILE, {})
```

**New Code** (Redis-backed):
```python
import redis
import json

redis_client = redis.Redis(
    host=os.getenv('REDIS_HOST', 'localhost'),
    port=int(os.getenv('REDIS_PORT', 6379)),
    db=0,
    decode_responses=True
)

def create_session(user_id: str, title: str = "New Chat Session") -> Dict[str, Any]:
    session_id = str(uuid.uuid4())
    session = {
        "id": session_id,
        "user_id": user_id,
        "title": title,
        "created_at": _utcnow_iso(),
        "updated_at": _utcnow_iso(),
    }
    
    # Store in Redis (shared across all servers)
    key = f"user:{user_id}:sessions"
    sessions = json.loads(redis_client.get(key) or "[]")
    sessions.insert(0, session)
    redis_client.setex(key, 86400 * 7, json.dumps(sessions))  # 7 days TTL
    
    # Also store session lookup
    redis_client.setex(f"session:{session_id}", 86400 * 7, json.dumps(session))
    
    return session

def list_sessions(user_id: str) -> List[Dict[str, Any]]:
    key = f"user:{user_id}:sessions"
    data = redis_client.get(key)
    return json.loads(data) if data else []
```

### 3. Move File Storage to S3 (AWS) or Supabase Storage

**Current**: Local `user_storage/` directory

**Problem**: Files not accessible across multiple servers

**Solution**: Use **Supabase Storage** (you already use Supabase) or **AWS S3**

**Supabase Storage** (Easiest - you already have it):
```python
from supabase import create_client

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Upload file
with open(file_path, 'rb') as f:
    supabase.storage.from_("user-files").upload(
        f"user_{user_id}/{filename}",
        f.read(),
        file_options={"content-type": "video/mp4"}
    )

# Get public URL
url = supabase.storage.from_("user-files").get_public_url(f"user_{user_id}/{filename}")
```

**AWS S3** (More scalable, but more setup):
```python
import boto3

s3 = boto3.client('s3', region_name='us-east-1')

# Upload
s3.upload_file(file_path, 'my-bucket', f"user_{user_id}/{filename}")

# Get URL
url = s3.generate_presigned_url('get_object', 
    Params={'Bucket': 'my-bucket', 'Key': f"user_{user_id}/{filename}"},
    ExpiresIn=3600)
```

### 4. Job Queue for Video Rendering

**Current Problem**: Video rendering blocks Flask workers

**Solution**: Use **Redis Queue (RQ)** or **Celery**

**Redis Queue (Simpler)**:
```python
# backend/new_backend/routes/generate.py

from rq import Queue
from redis import Redis

redis_conn = Redis(host='localhost', port=6379)
video_queue = Queue('video_rendering', connection=redis_conn)

@generate_bp.post("/generate")
def generate():
    # ... existing code ...
    
    if video_mode:
        # Enqueue job instead of background thread
        job = video_queue.enqueue(
            render_video_async,
            video_data,
            session_id,
            timeout=600  # 10 minutes
        )
        
        return create_success_response({
            "job_id": job.id,
            "status": "queued"
        })
```

**Worker Process** (runs separately):
```python
# worker.py
from rq import Worker, Queue, Connection
from redis import Redis

redis_conn = Redis()
video_queue = Queue('video_rendering', connection=redis_conn)

if __name__ == '__main__':
    with Connection(redis_conn):
        worker = Worker([video_queue])
        worker.work()
```

**Run workers on separate machines** with more CPU/GPU:
```bash
# On video rendering server (more powerful)
python worker.py
```

### 5. Load Balancer + Multiple Backend Instances

**Architecture:**
```
                    ┌──────────────┐
                    │   CloudFlare │  CDN + DDoS Protection
                    │   or AWS ALB  │
                    └──────┬───────┘
                           │
            ┌──────────────┼──────────────┐
            │              │              │
            ▼              ▼              ▼
      ┌─────────┐   ┌─────────┐   ┌─────────┐
      │ Backend │   │ Backend │   │ Backend │
      │  App 1  │   │  App 2  │   │  App 3  │
      └────┬────┘   └────┬────┘   └────┬────┘
           │             │             │
           └─────────────┼─────────────┘
                         │
            ┌────────────┼────────────┐
            ▼            ▼            ▼
        ┌────────┐  ┌────────┐  ┌────────┐
        │ Redis  │  │Supabase│  │  S3    │
        │        │  │   DB   │  │Storage │
        └────────┘  └────────┘  └────────┘
```

**AWS Application Load Balancer (ALB) Setup:**
1. Create Target Group with health checks
2. Register ECS tasks to target group
3. ALB routes traffic to healthy instances
4. Auto-scaling adds/removes instances based on CPU/memory

---

## Part 4: Hosting Options

### Option 1: AWS ECS + Fargate (Recommended for 10K Users)

**Why Fargate?**
- ✅ No server management (serverless containers)
- ✅ Auto-scaling
- ✅ Pay only for what you use
- ✅ Easy to set up

**Architecture:**
```
┌─────────────────────────────────────────┐
│         AWS CloudFront (CDN)            │  Frontend static files
└─────────────────────────────────────────┘
                    │
┌─────────────────────────────────────────┐
│    Application Load Balancer (ALB)      │  Routes to backend
└─────────────────────────────────────────┘
                    │
    ┌───────────────┼───────────────┐
    │               │               │
┌─────────┐   ┌─────────┐   ┌─────────┐
│ ECS     │   │ ECS      │   │ ECS     │
│ Task 1  │   │ Task 2   │   │ Task 3  │  Auto-scales 1-10 instances
│(Flask)  │   │(Flask)   │   │(Flask)  │
└─────────┘   └─────────┘   └─────────┘
    │               │               │
    └───────────────┼───────────────┘
                    │
    ┌───────────────┼───────────────┐
    ▼               ▼               ▼
┌─────────┐   ┌─────────┐   ┌─────────┐
│ElastiCache│ │Supabase │   │   S3    │
│  Redis    │ │  (RDS)  │   │ Storage │
└─────────┘   └─────────┘   └─────────┘

┌─────────────────────────────────────────┐
│      EC2 Instance (Video Workers)      │  Separate for video rendering
│      (GPU instances for Manim)         │  Can scale independently
└─────────────────────────────────────────┘
```

**Cost Estimate (10K users, ~1000 concurrent):**
- ECS Fargate: ~$200-400/month (4-8 tasks)
- ALB: ~$20/month
- ElastiCache (Redis): ~$50/month
- S3 Storage: ~$20/month
- CloudFront: ~$10/month
- **Total: ~$300-500/month**

### Option 2: AWS EC2 (Traditional Servers)

**When to Use:**
- You want full control
- You have DevOps expertise
- You need specific configurations

**Setup:**
1. Launch EC2 instances (t3.medium or larger)
2. Install Docker
3. Run docker-compose
4. Use AWS Auto Scaling Group
5. Use ALB for load balancing

**Cost: ~$150-300/month** (but more management overhead)

### Option 3: Railway / Render / Fly.io (Easiest Start)

**Why Consider:**
- ✅ Zero DevOps (they handle everything)
- ✅ Auto-deploy from Git
- ✅ Built-in scaling
- ✅ Good for MVP → 1K users

**Limitations:**
- ❌ Less control
- ❌ Can get expensive at scale
- ❌ May not handle 10K users well

**Best For:** Getting started quickly, then migrate to AWS later

---

## Part 5: Implementation Roadmap

### Phase 1: Foundation (Week 1-2)
1. ✅ **Containerize Application**
   - Create Dockerfiles
   - Test locally with docker-compose
   - Add Redis container

2. ✅ **Replace JSON Storage with Redis**
   - Update `storage.py` to use Redis
   - Migrate existing data
   - Test session persistence

3. ✅ **Move Files to Supabase Storage**
   - Update file upload/download code
   - Migrate existing files
   - Update video serving endpoints

### Phase 2: Production Setup (Week 3-4)
4. ✅ **Set Up AWS Infrastructure**
   - Create ECR repository
   - Push Docker images
   - Set up ECS cluster + service
   - Configure ALB

5. ✅ **Add Redis (ElastiCache)**
   - Create ElastiCache Redis cluster
   - Update connection strings
   - Test failover

6. ✅ **Deploy Frontend to CloudFront/S3**
   - Build frontend
   - Upload to S3
   - Configure CloudFront
   - Set up custom domain

### Phase 3: Scaling (Week 5-6)
7. ✅ **Implement Job Queue**
   - Add RQ for video rendering
   - Create worker processes
   - Set up separate EC2 for workers (GPU instances)

8. ✅ **Add Caching**
   - Cache LLM responses in Redis
   - Cache database queries
   - Add cache headers

9. ✅ **Auto-Scaling Configuration**
   - Set up ECS auto-scaling policies
   - Configure based on CPU/memory
   - Test under load

### Phase 4: Optimization (Week 7-8)
10. ✅ **Monitoring & Logging**
    - CloudWatch for metrics
    - Set up alerts
    - Log aggregation

11. ✅ **Performance Tuning**
    - Database query optimization
    - Connection pooling
    - CDN caching rules

12. ✅ **Load Testing**
    - Simulate 10K users
    - Identify bottlenecks
    - Optimize further

---

## Part 6: Code Changes Required

### 1. Update `backend/new_backend/storage.py`

**Add Redis support:**
```python
import redis
import json
import os

redis_client = redis.Redis(
    host=os.getenv('REDIS_HOST', 'localhost'),
    port=int(os.getenv('REDIS_PORT', 6379)),
    db=0,
    decode_responses=True
)

def create_session(user_id: str, title: str = "New Chat Session") -> Dict[str, Any]:
    session_id = str(uuid.uuid4())
    session = {
        "id": session_id,
        "user_id": user_id,
        "title": title,
        "created_at": _utcnow_iso(),
        "updated_at": _utcnow_iso(),
    }
    
    # Store in Redis
    key = f"user:{user_id}:sessions"
    sessions_data = redis_client.get(key)
    sessions = json.loads(sessions_data) if sessions_data else []
    sessions.insert(0, session)
    redis_client.setex(key, 86400 * 7, json.dumps(sessions))  # 7 days
    
    # Store session lookup
    redis_client.setex(f"session:{session_id}", 86400 * 7, json.dumps(session))
    
    return session
```

### 2. Update `backend/app_new.py` for Production

**Use Gunicorn instead of Flask dev server:**
```python
# For production, use Gunicorn:
# gunicorn --bind 0.0.0.0:5005 --workers 4 --threads 2 backend.app_new:app

# Keep app_new.py for local dev
if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5005"))
    debug = os.environ.get("DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug, use_reloader=False)
```

### 3. Add Environment Variables

**`.env.production`:**
```bash
REDIS_HOST=your-elasticache-endpoint.cache.amazonaws.com
REDIS_PORT=6379
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_KEY=your-key
OPENROUTER_API_KEY=your-key
AWS_S3_BUCKET=your-bucket-name
AWS_REGION=us-east-1
```

---

## Part 7: Monitoring & Scaling Metrics

### Key Metrics to Track

1. **Response Time**
   - API latency (p50, p95, p99)
   - Target: <200ms for chat, <2s for video queue

2. **Error Rate**
   - 4xx/5xx errors
   - Target: <0.1%

3. **Resource Usage**
   - CPU: Auto-scale at 70%
   - Memory: Auto-scale at 80%
   - Redis memory: Monitor and alert

4. **Queue Depth**
   - Video rendering queue length
   - Alert if >100 jobs waiting

5. **Database Connections**
   - Supabase connection pool usage
   - Target: <80% of max

### Auto-Scaling Rules (ECS)

```json
{
  "minCapacity": 2,
  "maxCapacity": 10,
  "targetTrackingScalingPolicies": [
    {
      "targetValue": 70.0,
      "predefinedMetricSpecification": {
        "predefinedMetricType": "ECSServiceAverageCPUUtilization"
      }
    }
  ]
}
```

---

## Part 8: Cost Optimization

### For 10K Users (Estimated)

**AWS Costs:**
- ECS Fargate: $200-400/month (4-8 tasks)
- ALB: $20/month
- ElastiCache (Redis): $50/month
- S3 + CloudFront: $30/month
- EC2 Video Workers: $100-200/month (spot instances)
- **Total: ~$400-700/month**

### Cost Savings Tips

1. **Use Spot Instances** for video workers (60-90% savings)
2. **Reserved Instances** for always-on services (30-40% savings)
3. **S3 Lifecycle Policies** - Move old files to Glacier
4. **CloudFront Caching** - Cache static assets aggressively
5. **Database Query Optimization** - Reduce Supabase compute time

---

## Part 9: Security Considerations

1. **Environment Variables**
   - Never commit secrets
   - Use AWS Secrets Manager or Parameter Store

2. **HTTPS Everywhere**
   - ALB with SSL certificate (AWS Certificate Manager)

3. **Rate Limiting**
   - Implement in Redis (see Part 3)

4. **CORS Configuration**
   - Restrict to your domain in production

5. **Database Security**
   - Use Supabase RLS (Row Level Security)
   - Connection pooling limits

---

## Summary: What You Need to Do

### Immediate Actions (This Week)

1. **Add Redis** to docker-compose.yml
2. **Update storage.py** to use Redis instead of JSON
3. **Create Dockerfiles** for backend and frontend
4. **Test locally** with docker-compose

### Next Steps (This Month)

5. **Set up AWS account** and create ECS cluster
6. **Move file storage** to Supabase Storage or S3
7. **Implement job queue** for video rendering
8. **Deploy to production** with load balancer

### Scaling to 10K Users

9. **Auto-scaling configuration** (2-10 instances)
10. **Separate video workers** on GPU instances
11. **Monitoring and alerts** (CloudWatch)
12. **Load testing** and optimization

---

## Quick Reference: Technology Stack

| Component | Current | Recommended for 10K Users |
|-----------|----------|-------------------------|
| **Backend Server** | Flask dev server | Gunicorn + ECS Fargate |
| **Session Storage** | JSON files | Redis (ElastiCache) |
| **File Storage** | Local filesystem | Supabase Storage or S3 |
| **Job Queue** | Background threads | Redis Queue (RQ) or Celery |
| **Load Balancing** | None | AWS ALB |
| **Frontend Hosting** | Vite dev server | CloudFront + S3 |
| **Database** | Supabase ✅ | Supabase ✅ (keep) |
| **Caching** | None | Redis |
| **Video Workers** | Same server | Separate EC2 (GPU) |

---

## Questions Answered

**Q: How do I accommodate different amounts of users on the same server?**
**A:** Use auto-scaling. Start with 2 instances, scale to 10 based on CPU/memory. Each instance handles ~1000 concurrent users.

**Q: How do I host this app?**
**A:** AWS ECS Fargate (easiest) or EC2 (more control). Use Application Load Balancer to route traffic.

**Q: What do I wrap it in?**
**A:** Docker containers. Package backend and frontend separately.

**Q: Kubernetes or EC2 containers?**
**A:** **ECS (not Kubernetes)** for 10K users. Kubernetes is overkill and adds complexity.

**Q: How do I use Redis?**
**A:** 
- Session storage (replace JSON files)
- Caching API responses
- Job queue for video rendering
- Rate limiting

Use **AWS ElastiCache** (managed Redis) in production.

---

## Next Steps

1. Read this guide thoroughly
2. Start with Phase 1 (containerization + Redis)
3. Test locally with docker-compose
4. Then move to AWS ECS
5. Iterate and optimize

**Need help?** Start with Docker setup, then Redis migration, then AWS deployment.

