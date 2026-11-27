# Single-service deploy: frontend + backend
FROM node:20-slim AS frontend
WORKDIR /build
COPY frontend/package*.json frontend/
WORKDIR /build/frontend
RUN npm install --legacy-peer-deps
RUN npm rebuild rollup
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir flask flask-cors requests gunicorn
COPY backend/ /app/backend/
RUN pip install -r /app/backend/requirements.txt 2>/dev/null || true
COPY --from=frontend /build/frontend/dist /app/frontend/dist
ENV SERVE_FRONTEND=1
ENV PORT=5005
ENV PYTHONPATH=/app
EXPOSE 5005
WORKDIR /app/backend/new_backend
CMD ["sh", "-c", "gunicorn -w 2 -b 0.0.0.0:${PORT} wsgi:application"]
