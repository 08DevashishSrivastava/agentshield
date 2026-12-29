# Running AgentShield GraphRAG Backend

This guide covers setting up and running the Python GraphRAG backend (`ai-backend/`) alongside the existing AgentShield TypeScript scanner (`agentshield-main/`).

## Prerequisites

- **Windows 10/11** with PowerShell 5.1+ (or PowerShell 7+)
- **Node.js 20+** (required for the existing AgentShield TypeScript CLI scanner)
- **Python 3.11 or 3.12** (tested with Python 3.12.10)
- **Docker Desktop** (recommended for Neo4j 5.26 Community)
- **16 GB RAM** (CPU-only embedding inference with `sentence-transformers/all-MiniLM-L6-v2` fits comfortably)
- **Optional:** [Ollama](https://ollama.com/) for local LLM answer synthesis

---

## 1. Node.js & Existing AgentShield Scanner Setup

```powershell
cd agentshield-main
npm install
npm run build
# Verify CLI works:
node dist/index.js scan --path examples/vulnerable --format json --output dashboard/results.json
cd ..
```

---

## 2. Python Backend Setup

```powershell
cd ai-backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

---

## 3. Docker & Neo4j Setup

From the workspace root (containing `docker-compose.yml`):

```powershell
docker compose up -d neo4j
docker compose ps
```

- **Neo4j Browser:** http://localhost:7474
- **Bolt URI:** `bolt://localhost:7687`
- **Default credentials:** `neo4j` / `agentshield_dev_password` (override via `NEO4J_PASSWORD` env var)

To run both Neo4j and the FastAPI backend in Docker:

```powershell
docker compose up --build -d
```

---

## 4. Environment Variables

Configure `ai-backend/.env` (see [ai-backend/.env.example](ai-backend/.env.example)):

| Variable | Default | Description |
|---|---|---|
| `AGENTSHIELD_ROOT` | `../agentshield-main` | Path to built AgentShield repo containing `dist/index.js` |
| `ALLOWED_SCAN_ROOTS` | *(workspace + fixtures + examples)* | Comma-separated authorized scan directories |
| `NEO4J_URI` | `bolt://localhost:7687` | Neo4j Bolt connection URI |
| `NEO4J_USERNAME` | `neo4j` | Neo4j username |
| `NEO4J_PASSWORD` | `agentshield_dev_password` | Neo4j password |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Sentence Transformers model |
| `EMBEDDING_DEVICE` | `cpu` | Inference device (`cpu` or `cuda`) |
| `LLM_PROVIDER` | `none` | `none`, `ollama`, or `openai_compatible` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API base URL |
| `OLLAMA_MODEL` | `llama3.2:3b` | Local Ollama model name |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Optional OpenAI-compatible base URL |
| `OPENAI_API_KEY` | *(empty)* | Optional API key |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model name for OpenAI-compatible provider |

---

## 5. Embedding Model & Optional Ollama Setup

The default embedding model (`sentence-transformers/all-MiniLM-L6-v2`, 384 dims) downloads automatically from Hugging Face on first use (~90 MB) and runs on CPU.

For local LLM answer generation with Ollama:

```powershell
ollama pull llama3.2:3b
# Set in ai-backend/.env:
# LLM_PROVIDER=ollama
# OLLAMA_BASE_URL=http://localhost:11434
# OLLAMA_MODEL=llama3.2:3b
```

When `LLM_PROVIDER=none` (or Ollama is unreachable), the backend returns a clearly labelled **deterministic evidence-only fallback** containing only retrieved findings, entities, graph paths, and snippets.

---

## 6. Start the FastAPI Backend

```powershell
cd ai-backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

- **Swagger UI:** http://localhost:8000/docs (pre-filled with demo IDs `project_id="demo-vulnerable"` and `scan_id="scan_339dacf26313"` when `ai-backend/data/scans/scan_339dacf26313.json` exists)
- **Health check:** http://localhost:8000/health
- **Readiness check:** http://localhost:8000/ready

### Start the 3D Animated React Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

- **Frontend UI:** http://127.0.0.1:5173

---

## 7. One-Command Demo

Runs: AgentShield Scan → JSON Report → Entity Extraction → Knowledge Graph → Neo4j Storage (when running) → Multi-Hop Detection → Vulnerability Correlation → Embedding Generation → Hybrid Retrieval → GraphRAG Answer.

```powershell
python ai-backend/scripts/run_demo.py
```

---

## 8. API Examples (PowerShell)

```powershell
# List scans for a project
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/scans?project_id=demo-vulnerable"

# Get latest scan for a project
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/scans/latest?project_id=demo-vulnerable"

# Run complete end-to-end pipeline
$body = @{
  project_id = "demo-project"
  target_path = "agentshield-main/examples/vulnerable"
  question = "Which MCP servers and agents have excessive permissions?"
  retrieval_mode = "hybrid"
  top_k = 8
  max_depth = 4
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/pipeline/run" -Method Post -ContentType "application/json" -Body $body

# Check Neo4j connectivity from PowerShell
Test-NetConnection -ComputerName localhost -Port 7687
```

---

## 9. Running Tests & Retrieval Benchmark

```powershell
# Run full pytest suite
python -m pytest ai-backend/tests -v

# Run 26-question Graph vs Vector vs Hybrid (RRF) benchmark
python ai-backend/evaluation/run_benchmark.py
```

Benchmark output is written to `ai-backend/evaluation/benchmark_results.json`.

---

## 10. Troubleshooting

- **`ERR_MODULE_NOT_FOUND` from Node:** Run `npm install` inside `agentshield-main/`.
- **`Neo4j unavailable` warning:** Start Neo4j via `docker compose up -d neo4j` and verify `NEO4J_URI` and `NEO4J_PASSWORD`. When Neo4j is offline, analysis and retrieval still operate in-process and report `neo4j_persisted: false`.
- **Path validation `403` error:** Add your target directory to `ALLOWED_SCAN_ROOTS` in `ai-backend/.env`.
- **Embedding download blocked offline:** Ensure internet access once to cache `sentence-transformers/all-MiniLM-L6-v2` in `~/.cache/huggingface` (or set `HF_HOME`).

## 11. Known Limitations

- Heuristic graph risk scores are explainable weighted sums, **not** trained ML predictions.
- AgentShield's original numeric score and grade are intentionally preserved unchanged.
- In offline mode (no Neo4j container running), graph persistence and Neo4j vector indexes cannot be exercised; tests and API calls transparently report `neo4j_persisted: false` and use exact in-process cosine similarity over the real Sentence Transformer vectors.
- When no LLM is configured (`LLM_PROVIDER=none`), answers use the deterministic evidence-only fallback.
