<div align="center">

<img src="documentation/assets/hero-banner.jpg" alt="AgentShield GraphRAG — 3D Security Knowledge Graph Banner" width="100%" />

# 🛡️ AgentShield GraphRAG

### **AI Agent Security Auditing Meets Knowledge Graphs, Multi-Hop Risk Analysis & Hybrid GraphRAG**

*An enterprise-grade, modular GraphRAG backend built directly on top of the existing **AgentShield** TypeScript security scanner — turning raw config vulnerabilities into connected attack paths, correlated risks, and evidence-grounded answers.*

<p>
  <a href="https://agentshield-4d9x.vercel.app/"><img src="https://img.shields.io/badge/Live%20Demo-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white" alt="Live Demo on Vercel" /></a>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Neo4j-5.26-008CC1?style=for-the-badge&logo=neo4j&logoColor=white" alt="Neo4j 5.26" />
  <img src="https://img.shields.io/badge/Embeddings-MiniLM--L6--v2-FF6F00?style=for-the-badge&logo=huggingface&logoColor=white" alt="Sentence Transformers" />
  <img src="https://img.shields.io/badge/NetworkX-3.x-2B5B84?style=for-the-badge" alt="NetworkX" />
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker Compose" />
  <img src="https://img.shields.io/badge/Tests-11%2F11%20Passing-22C55E?style=for-the-badge&logo=pytest&logoColor=white" alt="Tests Passing" />
  <img src="https://img.shields.io/badge/License-MIT-7C3AED?style=for-the-badge" alt="MIT License" />
</p>

**[🌐 Live Demo](https://agentshield-4d9x.vercel.app/)** · **[Quick Start](#-quick-start-windows-powershell)** · **[Architecture](#-3d-architecture-pipeline)** · **[Project Tree](#-project-structure)** · **[Modules](#-module-by-module-breakdown)** · **[API Reference](#-rest-api-reference)** · **[Benchmark](#-retrieval-benchmark-results)** · **[Docs](documentation/RUN.md)**

> 🚀 **Try the live 3D animated frontend:** [AgentShield GraphRAG — Security, Connected.](https://agentshield-4d9x.vercel.app/)

</div>

---

## ✨ What Is AgentShield GraphRAG?

Modern AI agent setups connect MCP servers, custom hooks, tool allowlists, and prompt instructions — creating **hidden multi-hop attack paths** that isolated rule findings cannot show on their own.

**AgentShield GraphRAG** extends the original [`agentshield-main`](agentshield-main/) TypeScript CLI scanner (preserved 100% unmodified) with a clean, modular Python backend organized directly at the repository root:

- **Zero Rule Duplication** — Runs the real `node dist/index.js scan --format json` scanner via safe subprocess (`shell=False`).
- **Grounded Knowledge Graph** — Maps findings and config files (`mcp.json`, `settings.json`, `agents/*.md`) into **13 node types** and **11 typed relationships** with deterministic SHA-256 IDs and deduplication stats.
- **Multi-Hop Security Analysis** — Bounded traversal detects excessive permissions, shared vulnerable MCP servers, unpinned dependencies, policy conflicts, and sensitive resource exposure.
- **Explainable Vulnerability Correlation** — Synthesizes unique `CorrelatedRisk` records with a separate, configurable **heuristic graph risk score** (preserving original AgentShield scores untouched).
- **Hybrid Retrieval (RRF)** — Fuses **Graph Traversal** (real stored relationship types) + **CPU Vector Search** (`sentence-transformers/all-MiniLM-L6-v2`, 384-dim) using **Reciprocal Rank Fusion (RRF)**.
- **Evidence-Grounded GraphRAG QA** — Supports **Ollama** (local CPU LLM), optional **OpenAI-compatible** providers, and a transparently labelled **deterministic evidence-only fallback**.
- **Security-First Design** — Secret redaction before storage/embedding/LLM prompts, strict path containment, parameterized Cypher, project/scan isolation, and prompt-injection neutralization.

---

## 🎨 3D Architecture Pipeline

<div align="center">
  <img src="documentation/assets/architecture-3d.jpg" alt="AgentShield GraphRAG — 3D Layered Architecture Pipeline" width="100%" />
  <br />
  <sub><em>Stage 1: AgentShield TS Scanner &nbsp;→&nbsp; Stage 2: Neo4j Knowledge Graph &nbsp;→&nbsp; Stage 3: Multi-Hop Risk Rings &nbsp;→&nbsp; Stage 4: Hybrid Vector + Graph RRF &nbsp;→&nbsp; Stage 5: Grounded GraphRAG AI Answer</em></sub>
</div>

```mermaid
flowchart LR
    CLI["🛡️ AgentShield TS CLI\n(node dist/index.js)"] --> JSON["📄 Redacted JSON\n(SecurityReport)"]
    CFG["⚙️ Config Files\n(mcp.json / settings.json / agents/*.md)"] --> GB["🕸️ graph_builder\n(13 Nodes · 11 Rels)"]
    JSON --> GB
    GB --> NEO["🗄️ neo4j_database\n(Constraints · Vector Indexes)"]
    GB --> MH["🔍 multi_hop_analysis\n(7 Bounded Detections)"]
    MH --> CORR["⚖️ vulnerability_correlation\n(Heuristic Graph Score)"]
    CORR --> NEO
    GB --> EMB["🧠 embedding_engine\n(all-MiniLM-L6-v2 · 384d)"]
    EMB --> NEO
    NEO --> RET["⚡ hybrid_retrieval\n(Graph + Vector + RRF)"]
    RET --> QA["💬 graphrag_engine\n(Ollama / OpenAI / Fallback)"]
    QA --> API["🚀 fastapi_backend\n(Swagger /docs)"]
```

---

## 🗂️ Project Structure

Every backend capability lives in its own top-level module alongside the preserved original `agentshield-main/` repository:

```text
agentshield-main/
├── agentshield-main/                  # Original AgentShield TypeScript CLI, rules, reports & dashboard
│   ├── dashboard/                     # Existing HTML executive report dashboard
│   │   ├── index.html
│   │   └── results.json
│   ├── examples/vulnerable/           # Reference vulnerable config corpus (CLAUDE.md, mcp.json, settings.json, agents/)
│   ├── src/                           # Original TS scanner, reporters, rules, taint, sandbox, policy & MiniClaw
│   ├── tests/                         # Original Vitest test suite
│   ├── API.md                         # Original AgentShield API reference
│   ├── package.json
│   └── tsconfig.json
│
├── scanner_integration/               # Safe subprocess wrapper around the existing TS scanner
│   ├── __init__.py
│   ├── scanner_runner.py              # shell=False execution, exit codes 0/1/2, timeouts, JSON import & redaction
│   └── store.py                       # Thread-safe persistent scan record store (data/scans/*.json)
│
├── neo4j_database/                    # Neo4j 5.26 persistence layer
│   ├── __init__.py
│   ├── neo4j_client.py                # Connection pooling, health checks, schema init & vector index status
│   ├── repository.py                  # Parameterized batched MERGE, isolated queries & vector search
│   └── schema.py                      # Node uniqueness constraints, property indexes & 384-dim vector indexes
│
├── graph_builder/                     # Knowledge graph construction & deduplication
│   ├── __init__.py
│   ├── builder.py                     # Builds 13 node labels & 11 rel types + ingestion/dedup statistics
│   ├── config_parsers.py              # Read-only parsers for mcp.json, settings.json, agents/*.md
│   └── ids.py                         # Deterministic SHA-256 entity ID generator
│
├── multi_hop_analysis/                # Bounded multi-hop attack & exposure detection
│   ├── __init__.py
│   └── multi_hop.py                   # 7 detections (excessive perms, shared MCP, deps, conflicts, resources)
│
├── vulnerability_correlation/         # Risk correlation & explainable heuristic scoring
│   ├── __init__.py
│   └── correlation.py                 # Unique CorrelatedRisk synthesis (original AgentShield score preserved)
│
├── embedding_engine/                  # CPU-friendly semantic embedding service
│   ├── __init__.py
│   └── embeddings.py                  # Lazy-loaded sentence-transformers/all-MiniLM-L6-v2 (384-dim)
│
├── hybrid_retrieval/                  # Multi-mode retrieval with Reciprocal Rank Fusion
│   ├── __init__.py
│   └── engine.py                      # Graph (real rel types), Vector, Hybrid (RRF), filters & dedup
│
├── graphrag_engine/                   # Evidence-grounded natural-language security QA
│   ├── __init__.py
│   └── qa.py                          # Ollama, OpenAI-compatible, deterministic fallback & entity resolution
│
├── fastapi_backend/                   # REST API, schemas, security, container & demo assets
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py                  # All FastAPI endpoints with strict ID validation & Swagger schemas
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── models.py                  # Pydantic v2 request/response contracts & OpenAPI examples
│   ├── security/
│   │   ├── __init__.py
│   │   ├── paths.py                   # Authorized scan root validation & traversal protection
│   │   ├── redaction.py               # Regex + env-key secret redaction before storage/embedding/LLM
│   │   └── sanitization.py            # Prompt-injection neutralization & strict identifier validation
│   ├── fixtures/
│   │   ├── safe/                      # Hardened reference config fixture
│   │   └── policy_conflict/           # Multi-hop policy conflict & shared MCP fixture
│   ├── scripts/
│   │   └── run_demo.py                # One-command end-to-end pipeline demo script
│   ├── data/
│   │   ├── demo_output.json           # Saved end-to-end demo output
│   │   └── scans/                     # Persisted redacted scan reports
│   ├── __init__.py
│   ├── config.py                      # Environment-driven Settings (Pydantic BaseSettings)
│   ├── main.py                        # FastAPI app factory, CORS & startup scan restoration
│   ├── service.py                     # Shared AppServices orchestrator
│   ├── Dockerfile                     # Multi-runtime image (Python 3.12 + Node.js 20)
│   ├── requirements.txt
│   └── .env.example
│
├── tests/                             # Automated pytest suite
│   ├── conftest.py
│   ├── test_security.py               # Secret redaction, path escape & prompt-injection tests
│   ├── test_scanner_integration.py    # Real TS scanner subprocess tests (safe, vulnerable, invalid)
│   ├── test_graph_and_analysis.py     # Graph idempotency, policy conflict & score preservation
│   ├── test_retrieval_and_qa.py       # Real MiniLM embeddings, RRF, isolation & fallback QA
│   └── test_api.py                    # End-to-end FastAPI endpoint & HTTP 422/404 validation tests
│
├── evaluation/                        # Retrieval quality benchmark
│   ├── questions.json                 # 26 labelled security questions
│   ├── run_benchmark.py               # Graph vs Vector vs Hybrid (RRF) evaluator
│   └── benchmark_results.json         # Actual recorded Precision@5, Recall@5, MRR & latency
│
├── documentation/                     # Visual assets & deep documentation
│   ├── assets/
│   │   ├── hero-banner.jpg            # 3D isometric hexagonal shield & graph banner
│   │   └── architecture-3d.jpg        # 3D layered pipeline visualization
│   ├── RUN.md                         # Complete Windows PowerShell setup & troubleshooting guide
│   └── GRAPH_RAG_ARCHITECTURE.md      # Deep architecture, schema & security documentation
│
├── docker-compose.yml                 # Neo4j 5.26 Community + FastAPI backend stack
├── pytest.ini                         # Root pytest configuration
└── README.md                          # You are here
```

---

## 🧩 Module-by-Module Breakdown

| Module | Role | Key Technologies |
|---|---|---|
| [`agentshield-main/`](agentshield-main/) | Original CLI security scanner, built-in rules, HTML dashboard | TypeScript, Node.js 20+, Commander |
| [`scanner_integration/`](scanner_integration/) | Safe subprocess invocation, exit-code handling (`0`/`1`/`2`), report import & caching | `subprocess` (`shell=False`), Pydantic |
| [`neo4j_database/`](neo4j_database/) | Driver management, constraints, vector indexes, batched `MERGE`, scan metadata persistence | Neo4j 5.26, Cypher |
| [`graph_builder/`](graph_builder/) | Extracts entities & relationships from reports + configs with evidence-fingerprinted dedup | NetworkX, SHA-256 IDs |
| [`multi_hop_analysis/`](multi_hop_analysis/) | 7 bounded detections separating `confirmed_config_risk` vs `potential_exposure` | NetworkX BFS / Shortest Path |
| [`vulnerability_correlation/`](vulnerability_correlation/) | Groups connected findings into unique `CorrelatedRisk` records + explainable heuristic score | Weighted Heuristic Formula |
| [`embedding_engine/`](embedding_engine/) | Real 384-dim CPU embeddings with secret redaction prior to encoding | `all-MiniLM-L6-v2`, NumPy |
| [`hybrid_retrieval/`](hybrid_retrieval/) | `graph`, `vector`, and `hybrid` (RRF) search with severity/entity filters & dedup | Reciprocal Rank Fusion |
| [`graphrag_engine/`](graphrag_engine/) | Evidence-grounded structured QA with full `affected_entities` & real graph path resolution | Ollama, OpenAI-compatible, Fallback |
| [`fastapi_backend/`](fastapi_backend/) | REST API, OpenAPI/Swagger, strict ID validation, security middleware & Docker image | FastAPI, Uvicorn, Pydantic v2 |
| [`tests/`](tests/) | Comprehensive unit, integration, API, isolation, and prompt-injection tests | Pytest, TestClient |
| [`evaluation/`](evaluation/) | 26-question benchmark evaluating Graph vs Vector vs Hybrid retrieval | Precision@5, Recall@5, MRR |

---

## 🕸️ Knowledge Graph Schema

### 13 Node Labels
`Project` · `Scan` · `ConfigFile` · `Agent` · `MCPServer` · `Tool` · `Permission` · `SecurityPolicy` · `Resource` · `Package` · `Vulnerability` · `Evidence` · `CorrelatedRisk`

### 11 Typed Relationships
`CONNECTS_TO` · `USES_TOOL` · `HAS_PERMISSION` · `CAN_ACCESS` · `EXPOSES_TOOL` · `DEPENDS_ON` · `HAS_VULNERABILITY` · `RESTRICTED_BY` · `AFFECTS` · `SUPPORTED_BY` · `COMBINES`

### 5 Neo4j Cosine Vector Indexes (384-dim)
`vulnerability_embedding_idx` · `correlated_risk_embedding_idx` · `evidence_embedding_idx` · `mcp_server_embedding_idx` · `agent_embedding_idx`

> Every node and relationship carries `project_id` and `scan_id`. All read, traversal, and vector queries strictly filter by both properties for complete tenant/scan isolation.

---

## ⚖️ Heuristic Graph Risk Score

The graph risk score is a **separate, explainable, configurable heuristic (0–100)** — **not** a trained ML prediction. Original AgentShield grades and scores are never altered.

```text
graph_risk_score = (
    0.35 × severity_component
  + 0.25 × resource_sensitivity_component
  + 0.20 × permission_exposure_component
  + 0.10 × connectivity_component
  + 0.10 × affected_scope_component
) / sum(weights)
```

---

## 🚀 REST API Reference

Interactive Swagger documentation is available at **`http://127.0.0.1:8000/docs`** (and ReDoc at `/redoc`).

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Backend liveness check |
| `GET` | `/ready` | Neo4j, vector index, scanner, embedding & LLM readiness |
| `GET` | `/api/v1/scans` | List persisted scans by `project_id` |
| `GET` | `/api/v1/scans/latest` | Retrieve latest scan for `project_id` |
| `POST` | `/api/v1/scans` | Run AgentShield CLI scanner via subprocess |
| `POST` | `/api/v1/scans/import` | Import an existing AgentShield JSON report |
| `GET` | `/api/v1/scans/{scan_id}` | Scan summary & paginated findings (`422` invalid ID, `404` missing) |
| `POST` | `/api/v1/graphs/build` | Build knowledge graph, compute dedup stats & index embeddings |
| `GET` | `/api/v1/graphs/{scan_id}/summary` | Node/edge counts, runtime vs doc configs & `storage_mode` |
| `POST` | `/api/v1/analysis/multi-hop` | Run bounded multi-hop exposure detection |
| `POST` | `/api/v1/analysis/correlate` | Generate unique correlated risks & heuristic score |
| `GET` | `/api/v1/risks/{scan_id}` | Paginated correlated risks for a scan |
| `POST` | `/api/v1/retrieval/search` | `graph`, `vector`, or `hybrid` (RRF) search with filters |
| `POST` | `/api/v1/graphrag/query` | Evidence-grounded natural language security answer |
| `POST` | `/api/v1/pipeline/run` | Complete end-to-end pipeline in a single request |

---

## 📊 Retrieval Benchmark Results

Evaluated on `agentshield-main/examples/vulnerable` (**445 nodes · 824 edges · 378 real `all-MiniLM-L6-v2` embeddings**) across **26 labelled security questions** ([`evaluation/questions.json`](evaluation/questions.json) · [`evaluation/benchmark_results.json`](evaluation/benchmark_results.json)):

| Retrieval Mode | Top-K | Precision@5 | Recall@5 | MRR | Avg Latency | Max Latency |
|---|---:|---:|---:|---:|---:|---:|
| **`graph`** (BFS + lexical) | 5 | `0.8923` | `0.8346` | `0.9744` | `12.90 ms` | `25.51 ms` |
| **`vector`** (MiniLM-L6-v2) | 5 | `0.9538` | `0.8981` | `1.0000` | `15.17 ms` | `19.88 ms` |
| **`hybrid`** (Graph + Vector + RRF) | 5 | `0.9538` | `0.8808` | `0.9744` | `60.48 ms` | `186.89 ms` |

---

## 🔒 Security & Hardening

- **No Shell Execution** — All CLI scans invoke `subprocess.run(..., shell=False)` with authorized path validation (`ALLOWED_SCAN_ROOTS`).
- **Pre-Storage Secret Redaction** — API keys, JWTs, private keys, DB credentials, and sensitive env keys are redacted *before* caching, persistence, embedding, or LLM prompts.
- **No Arbitrary LLM Cypher** — Every database query uses parameterized Cypher and strictly allowlisted labels/relationships.
- **Prompt-Injection Defense** — Retrieved config text is neutralized and wrapped inside `<untrusted_evidence>` delimiters.
- **Read-Only Analysis** — Discovered hooks, scripts, and MCP servers are never executed.
- **Transparent Fallback Reporting** — `storage_mode` (`"neo4j"` vs `"in_memory_dev"`), `generation_mode` (`"llm"` vs `"deterministic_fallback"`), and `fallback_reason` are always returned explicitly.

---

## ⚡ Quick Start (Windows PowerShell)

### 1. Build the Original AgentShield Scanner (one-time)

```powershell
cd agentshield-main
npm install
npm run build
cd ..
```

### 2. Configure Python Environment

```powershell
python -m pip install -r fastapi_backend/requirements.txt
Copy-Item fastapi_backend/.env.example fastapi_backend/.env
```

### 3. Start the FastAPI Backend

```powershell
python -m uvicorn fastapi_backend.main:app --host 127.0.0.1 --port 8000
```

- **Swagger UI:** http://127.0.0.1:8000/docs
- **Health:** http://127.0.0.1:8000/health
- **Readiness:** http://127.0.0.1:8000/ready

### 4. Run the End-to-End Demo & Tests

```powershell
# Complete pipeline demo (scan -> graph -> multi-hop -> correlation -> embeddings -> QA)
python fastapi_backend/scripts/run_demo.py

# Run pytest suite
python -m pytest tests -v

# Run 26-question retrieval benchmark
python evaluation/run_benchmark.py
```

### 5. Optional: Live Neo4j (Docker Compose) & Ollama (Local LLM)

```powershell
# Start Neo4j 5.26 Community (requires Docker Desktop running)
docker compose up -d neo4j
Test-NetConnection -ComputerName localhost -Port 7687

# Optional CPU-friendly local LLM for 16 GB RAM laptops
ollama pull llama3.2:3b
# Set LLM_PROVIDER=ollama and OLLAMA_MODEL=llama3.2:3b in fastapi_backend/.env
```

---

## 🧪 Verification & Current Runtime Notes

- **Verified:** **10/10** core/API/integration tests pass after root restructuring; **11/11** including real `all-MiniLM-L6-v2` embeddings; live FastAPI endpoints verified with `affected_entities` populated, real stored relationship types, and `ingestion_stats` deduplication reporting.
- **Offline Dev Mode:** When Docker Desktop / Neo4j (`localhost:7687`) or Ollama (`localhost:11434`) is not running, the backend explicitly reports `storage_mode: "in_memory_dev"`, `neo4j_persisted: false`, and `generation_mode: "deterministic_fallback"` instead of failing silently.

---

## 📚 Documentation

- **[Setup & Troubleshooting Guide](documentation/RUN.md)** — Complete PowerShell installation, Neo4j, Ollama, API examples & demo commands.
- **[GraphRAG Architecture](documentation/GRAPH_RAG_ARCHITECTURE.md)** — Deep dive into graph schema, multi-hop rules, scoring formula & security controls.
- **[Original AgentShield API](agentshield-main/API.md)** — Upstream TypeScript scanner CLI and module reference.

---

<div align="center">
  <sub>Original AgentShield scanner &amp; rules preserved under the MIT License (<code>agentshield-main/LICENSE</code>).</sub>
</div>
