# AgentShield GraphRAG

This repository extends the existing **AgentShield** TypeScript security scanner (`agentshield-main/`) with a modular **Python GraphRAG backend** organized into top-level module folders at the repository root.

## Repository Structure

| Folder | Description |
|---|---|
| [`agentshield-main/`](agentshield-main/) | Original AgentShield TypeScript CLI scanner, security rules, reports, and HTML dashboard (preserved unmodified) |
| [`scanner_integration/`](scanner_integration/) | Safe subprocess wrapper (`shell=False`) executing `node dist/index.js scan --format json`, report import, secret redaction, and persistent scan store |
| [`neo4j_database/`](neo4j_database/) | Neo4j 5.x connection management, idempotent schema/constraints/vector indexes, parameterized `MERGE` repository, and project/scan isolation |
| [`graph_builder/`](graph_builder/) | Extracts grounded entities (13 node labels) and relationships (11 types) from AgentShield reports and config files with deterministic SHA-256 IDs and deduplication stats |
| [`multi_hop_analysis/`](multi_hop_analysis/) | Bounded multi-hop traversal detecting excessive permissions, shared vulnerable MCP servers, unpinned dependencies, policy conflicts, and sensitive resource exposure |
| [`vulnerability_correlation/`](vulnerability_correlation/) | Correlates connected multi-hop findings into unique `CorrelatedRisk` records with an explainable heuristic graph risk score (preserving original AgentShield scores) |
| [`embedding_engine/`](embedding_engine/) | CPU-optimized `sentence-transformers/all-MiniLM-L6-v2` embedding generator with secret redaction before encoding |
| [`hybrid_retrieval/`](hybrid_retrieval/) | Graph retrieval (real stored relationship types), vector similarity search, and hybrid Reciprocal Rank Fusion (RRF) with filtering and deduplication |
| [`graphrag_engine/`](graphrag_engine/) | Evidence-grounded GraphRAG QA supporting Ollama, optional OpenAI-compatible providers, and explicit deterministic fallback with prompt-injection neutralization |
| [`fastapi_backend/`](fastapi_backend/) | FastAPI app (`main.py`, `service.py`, `config.py`, `api/`, `schemas/`, `security/`), `Dockerfile`, `requirements.txt`, `.env.example`, demo script, fixtures, and scan data |
| [`tests/`](tests/) | Pytest unit, scanner integration, graph/correlation, retrieval/QA, and FastAPI endpoint tests |
| [`evaluation/`](evaluation/) | 26-question labelled security retrieval benchmark comparing Graph, Vector, and Hybrid (RRF) modes |
| [`documentation/`](documentation/) | Setup guide (`RUN.md`) and architecture documentation (`GRAPH_RAG_ARCHITECTURE.md`) |

## Quick Start (Windows PowerShell)

### 1. Start the FastAPI Backend

```powershell
python -m uvicorn fastapi_backend.main:app --host 127.0.0.1 --port 8000
```

- **Swagger UI:** http://127.0.0.1:8000/docs
- **Health:** http://127.0.0.1:8000/health
- **Readiness:** http://127.0.0.1:8000/ready

### 2. Run the End-to-End Demo

```powershell
python fastapi_backend/scripts/run_demo.py
```

### 3. Run Tests & Benchmark

```powershell
# Pytest suite
python -m pytest tests -v

# 26-question retrieval benchmark
python evaluation/run_benchmark.py
```

### 4. Start Neo4j via Docker Compose (Optional)

```powershell
docker compose up -d neo4j
```

For full setup instructions (including Ollama configuration and troubleshooting), see [`documentation/RUN.md`](documentation/RUN.md) and [`documentation/GRAPH_RAG_ARCHITECTURE.md`](documentation/GRAPH_RAG_ARCHITECTURE.md).
