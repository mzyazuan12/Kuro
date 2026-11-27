# Deployment Guide — $0 Hosting for 1000+ Users

Deploy with **user-provided OpenRouter API keys** (no server-side AI cost) and free hosting.

---

## 1. User OpenRouter API Key

All AI requests use each user's key. Users set it in **Settings → OpenRouter API Key**; it is stored in the browser and sent per request. The server never stores it.

- Get a key at [openrouter.ai](https://openrouter.ai)
- Enter it in Settings; all chat, voice, video, and agent features use it

---

## 2. Multiple Concurrent Requests

Loading is **per-conversation**. You can send messages in different conversations at once. Switch conversations and send without waiting for the previous one to finish.

---

## 3. $0 Deployment Options

### A. Render (recommended)

- **Free tier:** 750 hours/month, sleeps after ~15 min (cold start ~30–60s)
- **Render:** [render.com](https://render.com)

**Option 1: Blueprint (single service, easiest)**

1. Push code to GitHub (already done).
2. Go to [render.com](https://render.com) → New → Blueprint.
3. Connect your repo `mzyazuan12/Tutor0`.
4. Render will use `render.yaml` + `Dockerfile` to build and run.
5. In Dashboard → your service → Environment, add:
   - `SUPABASE_URL`
   - `SUPABASE_ANON_KEY`
   - `VITE_SUPABASE_URL` (same as SUPABASE_URL)
   - `VITE_SUPABASE_ANON_KEY` (same as SUPABASE_ANON_KEY)
6. Deploy. Your app will be at `https://tutor0-xxx.onrender.com`.

**Option 2: Manual (separate backend + frontend)**

- **Backend:** Web Service, Build: `pip install flask flask-cors requests gunicorn && pip install -r backend/requirements.txt`, Start: `cd backend/new_backend && gunicorn -w 2 -b 0.0.0.0:$PORT wsgi:application`
- **Frontend:** Static Site, Build: `cd frontend && npm ci && npm run build`, Publish: `frontend/dist` — set `VITE_API_URL` to your backend URL

### B. Railway

- **Free tier:** ~$5 credit/month
- **Railway:** [railway.app](https://railway.app)

Add `Procfile`:
```
web: cd backend/new_backend && gunicorn -w 2 -b 0.0.0.0:$PORT "app:create_app()"
```

### C. Fly.io

- **Free tier:** 3 shared VMs, 160GB outbound
- **Fly.io:** [fly.io](https://fly.io)

Use `fly launch` and a `Dockerfile` or `fly.toml` for the backend.

### D. Split: Vercel (frontend) + Render/Railway (backend)

- **Vercel:** Deploy frontend (free)
- **Backend:** Deploy to Render or Railway
- Set `VITE_API_URL` to the backend base URL in frontend build env

---

## 4. Environment Variables

| Variable | Required | Notes |
|----------|----------|-------|
| `SUPABASE_URL` | Yes | Supabase project URL |
| `SUPABASE_ANON_KEY` | Yes | Supabase anon key |
| `VITE_SUPABASE_URL` | Yes (frontend) | Same as `SUPABASE_URL` |
| `VITE_SUPABASE_ANON_KEY` | Yes (frontend) | Same as `SUPABASE_ANON_KEY` |
| `OPENROUTER_API_KEY` | No | Optional server fallback; users typically use their own key |
| `PORT` | Auto | Provided by host |

---

## 5. Scaling for 1000 Users

- Use gunicorn with multiple workers (e.g. `-w 4`)
- Keep backend stateless; users send their API key per request
- Increase workers/instances on paid plans
- Optional: add per-user rate limiting (see `voice.py` for an example)

---

## 6. Local Run

```bash
# Backend
cd backend/new_backend && python -c "from app import create_app; create_app().run(host='0.0.0.0', port=5005)"

# Frontend
cd frontend && npm install && npm run dev
```
