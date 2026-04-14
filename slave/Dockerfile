FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    SIGNAGE_DATA_DIR=/data

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
      mpv libmpv2 \
    && rm -rf /var/lib/apt/lists/*

COPY slave/pyproject.toml ./
COPY slave/agent ./agent
RUN pip install --no-cache-dir .

VOLUME ["/data"]
CMD ["python", "-m", "agent.main"]
