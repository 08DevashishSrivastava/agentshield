<p align="center">
  <img src="assets/banner.svg" alt="AgentShield — GraphRAG security intelligence" width="100%">
</p>AgentShield — GraphRAG Security Intelligence
Evidence-driven security analysis for AI agents, MCP servers, and their operating configurations.
<p>
  <a href="https://www.typescriptlang.org/"><img alt="TypeScript" src="https://img.shields.io/badge/Core-TypeScript-3178C6?style=flat-square"></a>
  <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/AI%20Backend-Python-3776AB?style=flat-square"></a>
  <a href="https://fastapi.tiangolo.com/"><img alt="FastAPI" src="https://img.shields.io/badge/API-FastAPI-009688?style=flat-square"></a>
  <a href="https://neo4j.com/"><img alt="Neo4j" src="https://img.shields.io/badge/Graph-Neo4j-4581C3?style=flat-square"></a>
  <a href="https://sbert.net/"><img alt="Sentence Transformers" src="https://img.shields.io/badge/Retrieval-Sentence%20Transformers-5D5FEF?style=flat-square"></a>
  <a href="https://www.docker.com/"><img alt="Docker" src="https://img.shields.io/badge/Infra-Docker-2496ED?style=flat-square"></a>
</p>
Overview · Architecture · Features · Quick start · API workflow · Demo · Testing · Security
Overview
AgentShield GraphRAG extends the open-source AgentShield AI agent configuration auditor with a modular Python security-intelligence backend. The original TypeScript scanner identifies configuration weaknesses; the extension connects those findings to agents, permissions, tools, MCP servers, resources, and evidence.

Instead of treating every vulnerability as an isolated alert, the graph layer identifies relationships and potential exposure paths. Hybrid retrieval combines graph context with semantic search to answer security questions using relevant evidence. A configured LLM can generate an explanation; a deterministic evidence-only fallback is explicitly identified when generation is unavailable.
What problem does it solve?
- Individual scanner findings do not always convey their combined impact.
- Security reviewers need traceable relationships between agents, permissions, and affected resources.
- Keyword-only retrieval can miss semantically related findings.
- Security recommendations should be grounded in actual scanner evidence.
This repository is an extension of the upstream AgentShield project, not a claim to have authored its original rule engine.
Architecture
<p align="center">
  <img src="assets/architecture.svg" alt="Architecture: scanner, FastAPI, graph builder, embeddings, analysis, hybrid retrieval, grounded answer" width="100%">
</p>Processing pipeline
1. Scan an authorized AI-agent project with the existing AgentShield CLI.
2. Normalize scanner findings and parse supported configurations.
3. Extract graph entities and supported relationships with source provenance.
4. Build the security knowledge graph; persist it to Neo4j when connected.
5. Detect bounded multi-hop exposure patterns and correlate related vulnerabilities.
6. Embed sanitized descriptions and retrieve relevant graph and vector evidence.
7. Generate a security explanation and defensive recommendations from retrieved evidence.
The graph analysis layer preserves the original AgentShield security score and keeps its own heuristic risk metric separate.
Features
Component	Capability
Scanner integration	Bridge the original TypeScript scanning workflow to the Python backend and import JSON reports.
Neo4j database	Graph connection, schema, entity and relationship persistence, and graph-backed retrieval when configured.
Knowledge graph builder	Extract agents, MCP servers, permissions, packages, resources, vulnerabilities, and evidence from supported inputs.
Multi-hop analysis	Traverse connected security entities to surface potential exposure patterns and supporting paths.
Vulnerability correlation	Group evidence-backed, related findings; retain original scanner findings and a separate graph risk score.
Embedding engine	Represent sanitized security findings for semantic retrieval using a configured embedding model.
Hybrid retrieval	Combine graph traversal and vector search to recover relevant context for a security question.
GraphRAG engine	Return grounded explanations, related vulnerabilities, supporting evidence, and defensive recommendations.
FastAPI orchestration	Expose scan management, graph construction, analysis, retrieval, question answering, and a complete pipeline.
Testing & evaluation	Test scanner integration, graph analysis, retrieval, API behavior and security helpers; provide evaluation scripts.
Graph data model
The model connects typed entities rather than relying solely on a textual vulnerability description.
```mermaid
flowchart LR
    A[AI Agent] -->|CONNECTS_TO| M[MCP Server]
    A -->|HAS_PERMISSION| P[Permission]
    A -->|USES_TOOL| T[Tool]
    M -->|EXPOSES_TOOL| T
    M -->|DEPENDS_ON| K[Package]
    P -->|CAN_ACCESS| R[Resource]
    A -->|RESTRICTED_BY| S[Security Policy]
    V[Vulnerability] -->|SUPPORTED_BY| E[Evidence]
    V -->|AFFECTS| M
    V -->|AFFECTS| R
```
This is an illustrative defensive analysis schema. Each actual relationship should be supported by parsed configuration or scanner evidence; graph adjacency alone is not proof that an exploit occurred.
Technology stack
Layer	Technology
Existing security scanner	TypeScript, Node.js
API and orchestration	Python, FastAPI, Pydantic
Graph layer	Neo4j, Cypher
Semantic retrieval	Sentence Transformers / configured embedding model
Security reasoning	Bounded graph traversal and vulnerability correlation
Generation	Configurable LLM provider (such as Ollama); deterministic fallback
Infrastructure	Docker Compose
Testing	Pytest
Repository structure
agentshield/
├── agentshield-main/         # Upstream TypeScript scanner
├── scanner_integration/      # Scan invocation and scan storage
├── neo4j_database/           # Neo4j connection and graph repository
├── graph_builder/             # Entity and relationship extraction
├── multi_hop_analysis/        # Multi-hop security analysis
├── vulnerability_correlation/ # Connected findings and scoring
├── embedding_engine/          # Semantic embeddings
├── hybrid_retrieval/          # Graph + vector retrieval
├── graphrag_engine/           # Evidence-backed answer generation
├── fastapi_backend/           # REST API, config, schemas, validation
├── tests/                     # Automated tests and fixtures
├── evaluation/                # Retrieval evaluation scripts
├── documentation/             # Extended architecture and run guides
├── assets/                    # README illustrations
├── docker-compose.yml
├── .gitignore
└── README.md
The layout reflects the modular structure shown in the project repository. Generated local data, environment secrets, virtual environments, and caches are not part of the public source distribution.
Quick start
Requirements
- Node.js 20+ (upstream scanner requirements)
- Python 3.12 recommended for the tested development workflow
- Docker Desktop / Docker Engine with Compose
- Git
- Optional: Ollama or another supported, configured LLM provider
A GPU is not required for an initial CPU-oriented development workflow. Model choice and memory consumption depend on local hardware.
1. Clone and build the scanner
git clone https://github.com/08DevashishSrivastava/agentshield.git
cd agentshield
cd agentshield-main
npm ci
npm run build
cd ..
The scanner source and its package lock are expected in the upstream directory. If the checkout layout changes, run the npm commands from the directory containing the scanner's original package.json.
2. Install the Python backend
From the repository root:
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r fastapi_backend/requirements.txt
On Linux/macOS, activate the environment with source .venv/bin/activate.
3. Configure the environment
Review fastapi_backend/.env.example. Create a local environment file in the location expected by fastapi_backend/config.py and the run guide:
if (!(Test-Path fastapi_backend/.env)) {
    Copy-Item fastapi_backend/.env.example fastapi_backend/.env
}
Set the actual configured Neo4j URI, database name, username and password. Select the embedding model and, if needed, a local or supported remote LLM provider. Use the project's existing environment variable names and ensure the backend reads this file. Do not commit real credentials.
4. Start infrastructure
Check the defined Compose services:
docker compose config --services
docker compose up -d
docker compose ps
Test-NetConnection localhost -Port 7687
If Compose starts only the database, run the API locally from the repository root using the project's FastAPI entry point:
python -m uvicorn fastapi_backend.main:app --host 127.0.0.1 --port 8000
If Compose already launches the API, do not start a second server on the same port. Consult the run guide under documentation/ for the precise local deployment configuration.
5. Verify the services
Service	Default local development URL
Swagger UI	http://127.0.0.1:8000/docs
ReDoc	http://127.0.0.1:8000/redoc
OpenAPI schema	http://127.0.0.1:8000/openapi.json
Health	http://127.0.0.1:8000/health
Readiness	http://127.0.0.1:8000/ready
Neo4j Browser	http://localhost:7474
Neo4j Bolt	bolt://localhost:7687
Confirm that Neo4j and the configured model are ready before claiming a persistent, LLM-backed run. A local LLM provider is optional for scanning and retrieval; its availability determines the answer-generation mode.
API workflow
Use Swagger UI to execute the operations. The live OpenAPI schema is the source of truth for exact request fields and paths.
Group	Operations
System	Health, readiness
Scans	Create scan, import report, list scans, latest scan, scan details
Graphs	Build graph, graph summary
Analysis	Multi-hop analysis, vulnerability correlation, list risks
Retrieval	Graph, vector or hybrid search
GraphRAG	Natural-language security query
Pipeline	Run complete analysis workflow
Walkthrough
1. Create a scan of an authorized local project, such as agentshield-main/examples/vulnerable.
2. Copy the actual project_id and generated scan_id from the response. Never use Swagger's placeholder "string" or a display label.
3. Build the graph, then retrieve the graph summary.
4. Run multi-hop analysis, correlation and risk listing.
5. Perform a hybrid retrieval search or ask a GraphRAG question.
6. Alternatively, use Run Pipeline to perform the integrated workflow.
List scans for the recorded demo project:
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/scans?project_id=demo-vulnerable&page=1&page_size=25"
Example questions
- Which agents have excessive permissions?
- Which MCP servers are associated with high-risk findings?
- Which vulnerabilities affect related resources?
- What evidence supports this correlated risk?
- Which defensive configuration changes would reduce the exposure?
Review the returned provider, fallback status, graph paths, affected entities, evidence, recommendations, and limitations. The LLM should never be treated as an authority without supporting evidence.
Recorded demo
<p align="center">
  <img src="assets/demo-results.svg" alt="Captured vulnerable example: 199 findings, 445 graph nodes, 824 relationships, 378 reported embeddings and 33 correlated risks" width="100%">
</p>One API response captured on 28 December 2026 from the intentionally vulnerable example reported:
Metric	Recorded result
Configuration files scanned	7
Original scanner findings	199
Critical / High / Medium / Low / Info	40 / 74 / 58 / 17 / 10
Graph nodes / relationships	445 / 824
Reported embeddings indexed	378
Multi-hop risks	33
Correlated risks	33
Separate graph risk score	77.33 / 100
Original scanner score / grade	0 / 100, F
Pipeline elapsed time	35.18 s
Interpretation: This was a vulnerable fixture, not a scan of an entire laptop. The captured response reported neo4j_persisted: false and a deterministic evidence-only answer because Neo4j and LLM generation were not active in that particular run. Persistence, model availability, and retrieval quality should be verified against a fresh run. These figures are counts and elapsed time, not model accuracy or a security guarantee. The underlying graph vulnerability-node count was 197; the reason for the difference from 199 scanner findings was not independently confirmed.
Testing and evaluation
Run the test suite from the repository root with the project environment activated:
python -m pytest -q
Recorded post-restructure test result:
11 passed in 57.48s
This confirms the executed automated suite passed; it does not prove all external services, deployment scenarios, or security assertions.

The evaluation module is intended to compare graph-only, vector-only, and hybrid retrieval on labelled security questions. Report metrics such as Precision@K, Recall@K, Mean Reciprocal Rank and query latency only from actual reproducible evaluation runs. Keep generated benchmark artifacts local unless sanitized and intentionally published.
End-to-end verification
- [ ] Neo4j is connected and the API reports successful graph persistence.
- [ ] A completed scan remains available after restarting the backend.
- [ ] Actual embeddings are retrievable through a ready vector index.
- [ ] Returned graph paths and risks are supported by stored relationships.
- [ ] Retrieval respects project and scan scope.
- [ ] Configured LLM generation succeeds without fallback when available.
- [ ] Missing evidence and provider failures are reported explicitly.
Security and limitations
- Scan only projects and resources you are authorized to inspect.
- Treat repository text and configuration content as untrusted data.
- Keep API keys, database credentials, environment files, and private scan reports local.
- Avoid exposing an unauthenticated scanning API beyond localhost.
- Do not interpret a potential graph exposure path as a verified exploit.
- Treat graph risk scores as heuristics, not trained predictions or validated CVSS scores.
- Review generated recommendations and test configuration changes before applying them.
- Actual detection and retrieval coverage depends on the supported parsers, graph evidence, model configuration, and quality of the underlying scanner data.
The modular extension is an engineering prototype. It is not a substitute for a full security audit or runtime security enforcement.
Attribution and license
This project extends AgentShield by Affaan Mustafa, an open-source security auditor for AI agent configurations. The upstream project is MIT-licensed. Preserve its original copyright and license notice in the source distribution.

The GraphRAG extension adds the Python API, graph construction, multi-hop analysis, correlation, semantic retrieval, and evidence-backed query workflow. Maintained by Devashish Srivastava.
<p align="center">
  <strong>AgentShield GraphRAG</strong> · Secure configurations. Connected evidence. Explainable analysis.
</p>
