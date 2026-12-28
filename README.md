<div align="center">

# 🛡️ AgentShield — GraphRAG Security Intelligence

### Intelligent Security Analysis for AI Agents, MCP Servers & Agentic AI Systems

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Neo4j](https://img.shields.io/badge/Neo4j-4581C3?style=for-the-badge&logo=neo4j&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-000000?style=for-the-badge)
![GraphRAG](https://img.shields.io/badge/GraphRAG-AI%20Security-7C3AED?style=for-the-badge)

**Scan · Connect · Analyse · Retrieve · Explain**

An intelligent security auditing platform combining rule-based scanning, knowledge graphs, multi-hop vulnerability analysis, semantic retrieval, and Generative AI.

</div>

---

## Overview

AgentShield GraphRAG is an AI-powered security intelligence extension of the open-source AgentShield security auditing tool.

It analyses AI agent configurations, MCP servers, permissions, dependencies, and security vulnerabilities using a combination of traditional security scanning and graph-based retrieval.

The platform transforms isolated vulnerability findings into connected security intelligence, enabling developers to identify related security risks and investigate potential exposure paths using natural language.

---

## Key Features

| Feature | Description |
|---|---|
| Security Scanning | Detect insecure AI agent configurations |
| Secret Detection | Identify exposed credentials and API keys |
| Permission Auditing | Identify excessive agent permissions |
| MCP Security | Analyse MCP server configurations |
| Knowledge Graph | Map agents, vulnerabilities and resources |
| Multi-Hop Analysis | Identify connected security risks |
| Vulnerability Correlation | Group evidence-backed related findings |
| Semantic Embeddings | Represent findings for semantic search |
| Hybrid Retrieval | Combine graph and vector retrieval |
| GraphRAG | Generate evidence-backed security explanations |
| REST API | FastAPI-based backend integration |
| Risk Scoring | Explainable graph-based risk assessment |

---

## System Architecture

```mermaid
flowchart TD
    A[AI Agent Configuration] --> B[AgentShield Scanner]
    B --> C[JSON Security Report]
    C --> D[FastAPI Backend]

    D --> E[Knowledge Graph Builder]
    D --> F[Embedding Engine]

    E --> G[(Neo4j Graph Database)]
    G --> H[Multi-Hop Analysis]
    G --> I[Vulnerability Correlation]

    F --> J[Vector Retrieval]

    H --> K[Graph Retrieval]
    I --> K

    K --> L[Hybrid Retrieval Engine]
    J --> L

    L --> M[GraphRAG Answer Generator]
    M --> N[Security Report and Recommendations]

    style B fill:#3178C6,color:#fff
    style D fill:#009688,color:#fff
    style G fill:#4581C3,color:#fff
    style L fill:#7C3AED,color:#fff
    style M fill:#0F766E,color:#fff
```

---

## Security Knowledge Graph

AgentShield converts configuration data and scanner findings into connected security entities.

```mermaid
graph LR
    A((AI Agent))
    M((MCP Server))
    P((Permission))
    T((Tool))
    R((Resource))
    V((Vulnerability))
    E((Evidence))
    K((Package))
    S((Security Policy))

    A -->|CONNECTS_TO| M
    A -->|HAS_PERMISSION| P
    A -->|USES_TOOL| T
    A -->|RESTRICTED_BY| S

    M -->|DEPENDS_ON| K
    M -->|EXPOSES_TOOL| T

    P -->|CAN_ACCESS| R

    V -->|AFFECTS| M
    V -->|AFFECTS| R
    V -->|SUPPORTED_BY| E

    style A fill:#2563EB,color:#fff
    style V fill:#DC2626,color:#fff
    style M fill:#7C3AED,color:#fff
    style R fill:#EA580C,color:#fff
    style E fill:#16A34A,color:#fff
```

The diagram illustrates the knowledge graph schema. Actual relationships must be supported by configuration data or scanner evidence.

---

## Multi-Hop Vulnerability Analysis

```mermaid
flowchart LR
    A[AI Agent] --> B[MCP Server]
    B --> C[Configuration File]
    C --> D[Vulnerability]

    D --> E[Risk Correlation]
    E --> F[Supporting Evidence]
    F --> G[Security Recommendation]

    style D fill:#DC2626,color:#fff
    style E fill:#D97706,color:#fff
    style G fill:#16A34A,color:#fff
```

Multi-hop analysis identifies potentially related security weaknesses instead of treating every vulnerability as an isolated finding.

---

## Hybrid Retrieval Pipeline

```mermaid
flowchart TD
    A[User Security Question] --> B[Embedding Model]
    A --> C[Graph Query]

    B --> D[Semantic Vector Search]
    C --> E[Graph Traversal]

    D --> F[Result Fusion]
    E --> F

    F --> G[Deduplication and Ranking]
    G --> H[Relevant Security Evidence]
    H --> I[LLM or Deterministic Fallback]
    I --> J[Evidence-Backed Answer]

    style F fill:#7C3AED,color:#fff
    style H fill:#2563EB,color:#fff
    style J fill:#16A34A,color:#fff
```

The retrieval engine combines semantic relevance and connected graph evidence to provide context-aware security answers.

---

## Original AgentShield vs GraphRAG Extension

| Existing Security Scanner | GraphRAG Extension |
|---|---|
| Rule-based vulnerability detection | Relationship-aware security analysis |
| Secret detection | Evidence-linked vulnerability graph |
| Permission auditing | Multi-hop permission analysis |
| MCP security scanning | Connected MCP risk analysis |
| Individual security findings | Correlated vulnerabilities |
| Static security reports | Natural language security queries |
| Existing risk scoring | Additional graph-based risk scoring |
| Remediation suggestions | Context-aware evidence retrieval |
| CLI-based operation | FastAPI REST API |

---

## Recorded Demonstration Results

Results from an intentionally vulnerable example project:

| Metric | Recorded Result |
|---|---:|
| Files Scanned | 7 |
| Total Findings | 199 |
| Critical Findings | 40 |
| High Findings | 74 |
| Medium Findings | 58 |
| Low Findings | 17 |
| Informational Findings | 10 |
| Knowledge Graph Nodes | 445 |
| Graph Relationships | 824 |
| Reported Embeddings | 378 |
| Multi-Hop Risks | 33 |
| Correlated Risks | 33 |
| Graph Risk Score | 77.33/100 |
| Pipeline Execution Time | 35.18 seconds |

### Vulnerability Distribution

```mermaid
pie showData
    title Security Findings by Severity
    "Critical" : 40
    "High" : 74
    "Medium" : 58
    "Low" : 17
    "Informational" : 10
```

### Knowledge Graph Entity Distribution

```mermaid
pie showData
    title Knowledge Graph Entities
    "Vulnerabilities" : 197
    "Evidence" : 166
    "Permissions" : 24
    "Tools" : 17
    "MCP Servers" : 11
    "Resources" : 11
    "Configuration Files" : 7
    "Packages" : 5
    "Agents" : 4
    "Other Entities" : 3
```

These are recorded demonstration results, not model accuracy statistics. The captured run used an in-process graph and deterministic evidence-only generation because Neo4j persistence and LLM generation were unavailable during that run.

---

## Technology Stack

| Component | Technology |
|---|---|
| Core Security Scanner | Node.js, TypeScript |
| AI Backend | Python, FastAPI |
| Graph Database | Neo4j |
| Graph Query Language | Cypher |
| Semantic Embeddings | Sentence Transformers |
| Graph Analysis | Graph traversal algorithms |
| Retrieval | Graph Search + Vector Search |
| Generative AI | Configurable Ollama / LLM provider |
| Validation | Pydantic |
| Infrastructure | Docker Compose |
| Testing | Pytest |

---

## Project Structure

```text
agentshield/
│
├── agentshield-main/
│   └── Original security scanner
│
├── scanner_integration/
├── neo4j_database/
├── graph_builder/
├── multi_hop_analysis/
├── vulnerability_correlation/
├── embedding_engine/
├── hybrid_retrieval/
├── graphrag_engine/
├── fastapi_backend/
├── tests/
├── evaluation/
├── documentation/
│
├── docker-compose.yml
├── pytest.ini
├── .gitignore
└── README.md
```

Each module is separated to support maintainability, testing, and future extensions.

---

## Installation and Setup

### Prerequisites

- Python 3.12 recommended
- Node.js 20+
- Git
- Docker Desktop or Docker Engine
- Neo4j
- Ollama (optional)

### Clone Repository

```bash
git clone https://github.com/08DevashishSrivastava/agentshield.git
cd agentshield
```

### Build TypeScript Scanner

```bash
cd agentshield-main
npm ci
npm run build
cd ..
```

### Install Python Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r fastapi_backend/requirements.txt
```

### Environment Configuration

Review the environment template before creating the local configuration.

```powershell
Copy-Item fastapi_backend/.env.example fastapi_backend/.env
```

Configure Neo4j credentials, embedding model settings, and the optional LLM provider according to the project's run guide.

Never commit real API keys or database credentials.

### Start Docker Services

```bash
docker compose up -d
docker compose ps
```

### Start Python Backend

If the API is not already running through Docker:

```bash
python -m uvicorn fastapi_backend.main:app --host 127.0.0.1 --port 8000
```

See `documentation/` for the current execution instructions.

---

## API Documentation

| Service | URL |
|---|---|
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| OpenAPI | http://localhost:8000/openapi.json |
| Health Check | http://localhost:8000/health |
| Readiness Check | http://localhost:8000/ready |
| Neo4j Browser | http://localhost:7474 |

### API Modules

```mermaid
graph TD
    API[FastAPI Backend]

    API --> S[System APIs]
    API --> SC[Scan APIs]
    API --> G[Graph APIs]
    API --> A[Analysis APIs]
    API --> R[Retrieval APIs]
    API --> GR[GraphRAG APIs]
    API --> P[Pipeline API]

    S --> H[Health and Readiness]
    SC --> CS[Create and Manage Scans]
    G --> KG[Build Knowledge Graph]
    A --> VC[Multi-Hop and Correlation]
    R --> HR[Hybrid Search]
    GR --> QA[Security Questions]
    P --> EP[Complete Analysis Pipeline]
```

Use Swagger for exact endpoint paths, parameters, and request schemas.

---

## Example GraphRAG Queries

```text
Which AI agents have excessive permissions?

Which MCP servers contain critical security risks?

Which vulnerabilities affect the same resource?

Why was this correlated risk generated?

What evidence supports this security finding?

Which permissions should be restricted?
```

The system retrieves relevant security evidence and returns explanations, graph context, related vulnerabilities, and defensive recommendations.

---

## Testing

Run the automated test suite:

```bash
python -m pytest -q
```

### Recorded Test Results

```text
........... [100%]

11 passed in 57.48s
```

The executed test suite covers backend components and security functionality. Live Neo4j persistence and LLM integration require separate end-to-end verification.

---

## Security and Privacy

- Authorized project scanning only
- Secret redaction and environment-based configuration
- Validated scan paths
- Parameterized database queries
- Bounded graph traversal
- Project and scan isolation
- Evidence-backed answer generation
- Explicit deterministic fallback

Generated scan reports, local credentials, caches, and sensitive data should not be committed to GitHub.

---

## Future Enhancements

- Runtime behavioral anomaly detection
- Semantic prompt injection classification
- Real-time AI security gateway
- Continuous vulnerability monitoring
- Graph-based remediation verification
- Context-aware ML risk prediction
- Enterprise security policy integration
- Expanded retrieval benchmarking

---

## Acknowledgments

This project extends the original **[AgentShield](https://github.com/affaan-m/agentshield)** open-source project by Affaan Mustafa.

The GraphRAG extension introduces a modular Python backend, knowledge graph construction, multi-hop analysis, vulnerability correlation, semantic retrieval, and evidence-backed security question answering.

The original project's MIT license and attribution are retained.

---

## Developer

**Devashish Srivastava**

[![GitHub](https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github)](https://github.com/08DevashishSrivastava)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin)](https://www.linkedin.com/in/devashish-srivastava-844423313/)

---

<div align="center">

### AgentShield GraphRAG

**Building intelligent security for the next generation of AI agents.**

</div>
