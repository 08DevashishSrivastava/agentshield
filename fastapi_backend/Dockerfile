FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app

# Install Node.js 20 for executing the existing AgentShield TypeScript scanner via subprocess
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    gnupg \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

COPY fastapi_backend/requirements.txt /app/requirements.txt
RUN pip install --upgrade pip && pip install -r /app/requirements.txt

COPY scanner_integration /app/scanner_integration
COPY neo4j_database /app/neo4j_database
COPY graph_builder /app/graph_builder
COPY multi_hop_analysis /app/multi_hop_analysis
COPY vulnerability_correlation /app/vulnerability_correlation
COPY embedding_engine /app/embedding_engine
COPY hybrid_retrieval /app/hybrid_retrieval
COPY graphrag_engine /app/graphrag_engine
COPY fastapi_backend /app/fastapi_backend
COPY evaluation /app/evaluation

ENV AGENTSHIELD_ROOT=/agentshield \
    DATA_DIR=/app/fastapi_backend/data \
    APP_HOST=0.0.0.0 \
    APP_PORT=8000

EXPOSE 8000

CMD ["uvicorn", "fastapi_backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
