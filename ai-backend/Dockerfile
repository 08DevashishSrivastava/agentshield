FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install Node.js 20 for executing the existing AgentShield TypeScript scanner via subprocess
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    gnupg \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

COPY ai-backend/requirements.txt /app/requirements.txt
RUN pip install --upgrade pip && pip install -r /app/requirements.txt

COPY ai-backend/app /app/app
COPY ai-backend/fixtures /app/fixtures
COPY ai-backend/evaluation /app/evaluation
COPY ai-backend/scripts /app/scripts

# Mount or copy AgentShield built scanner at /agentshield
ENV AGENTSHIELD_ROOT=/agentshield \
    DATA_DIR=/app/data \
    APP_HOST=0.0.0.0 \
    APP_PORT=8000

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
