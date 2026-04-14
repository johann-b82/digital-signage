# Multi-stage: build the React UI, then bake into the Python image.
FROM node:20-alpine AS web
WORKDIR /web
COPY web/package.json web/package-lock.json* ./
RUN npm install
COPY web/ ./
RUN npm run build

FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    SIGNAGE_DATA_DIR=/data \
    SIGNAGE_HOST=0.0.0.0 \
    SIGNAGE_PORT=8000

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY master/pyproject.toml ./
COPY master/app ./app
RUN pip install --no-cache-dir .

# Built web UI goes where app.main.py expects it (../web/dist relative to app/).
COPY --from=web /web/dist /web/dist

VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
    CMD curl -fsS http://localhost:8000/api/health || exit 1

CMD ["python", "-m", "app.main"]
