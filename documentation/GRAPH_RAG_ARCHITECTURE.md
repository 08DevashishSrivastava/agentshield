# AgentShield GraphRAG Architecture

This document describes the architecture, data flow, Neo4j graph schema, multi-hop analysis rules, correlation scoring formula, hybrid retrieval design, and security controls of `ai-backend/`.

## High-Level Pipeline

```mermaid
flowchart LR
    CLI["AgentShield TS Scanner\n(dist/index.js)"] --> JSON["Redacted JSON Report\n(SecurityReport)"]
    CFG["Config Files\n(mcp.json, settings.json, agents/*.md)"] --> BUILD["Knowledge Graph Builder\n(Stable SHA-256 IDs)"]
    JSON --> BUILD
    BUILD --> NEO["Neo4j 5.26\n(Constraints + Vector Indexes)"]
    BUILD --> NX["NetworkX MultiDiGraph\n(Bounded Traversal)"]
    NX --> MH["Multi-Hop Analyzer\n(7 Detection Types)"]
    MH --> CORR["Correlation Engine\n(Heuristic Graph Score)"]
    CORR --> NEO
    BUILD --> EMB["Sentence Transformers\n(all-MiniLM-L6-v2, CPU)"]
    EMB --> NEO
    NEO --> RET["Hybrid Retrieval\n(Graph + Vector + RRF)"]
    NX --> RET
    RET --> QA["GraphRAG QA\n(Ollama / OpenAI / Fallback)"]
    QA --> API["FastAPI REST API\n(Swagger /docs)"]
```

## Module Structure

| Module | Responsibility |
|---|---|
| `app/config.py` | Environment-driven `Settings` with safe defaults and authorized scan roots |
| `app/security/` | Secret redaction (`redaction.py`), path containment (`paths.py`), prompt-injection neutralization (`sanitization.py`) |
| `app/integration/` | Subprocess runner (`shell=False`) around `node dist/index.js scan --format json` and JSON scan store |
| `app/database/` | Neo4j driver manager, idempotent schema DDL, parameterized batched `MERGE` repository, vector search |
| `app/graph/` | Deterministic entity IDs, read-only config parsers, `KnowledgeGraphBuilder`, `to_networkx()` |
| `app/analysis/` | Bounded `MultiHopAnalyzer` (7 detections) and `VulnerabilityCorrelationEngine` |
| `app/retrieval/` | CPU `EmbeddingService` (`all-MiniLM-L6-v2`) and `HybridRetrievalEngine` with RRF |
| `app/llm/` | Evidence-grounded `GraphRAGQAService` (Ollama, OpenAI-compatible, or deterministic fallback) |
| `app/api/` | FastAPI routes implementing all required endpoints + `/api/v1/pipeline/run` |
| `app/service.py` | Shared orchestration container used by FastAPI, demo script, and benchmark |

## Neo4j Knowledge Graph Schema

### Node Labels (13)

- `Project` — scanned project root (`project_id`)
- `Scan` — individual scan run (`scan_id`, `grade`, `agentshield_score`, severity counts)
- `ConfigFile` — scanned configuration file with `is_active_runtime` and `runtime_confidence`
- `Agent` — agent definition parsed from `agents/*.md` or implicit workspace scope
- `MCPServer` — server entry from `mcp.json` (`transport`, `command`, `url`, `is_high_risk`)
- `Tool` — exposed MCP or permission tool
- `Permission` — `allow` rule with parsed `tool`, `scope`, and `is_wildcard`
- `SecurityPolicy` — `deny`/`ask` rules and recognized AgentShield defenses
- `Resource` — filesystem, database, or external endpoint scope with sensitivity score
- `Package` — npm/git/pypi dependency extracted from MCP server arguments
- `Vulnerability` — deduplicated finding from AgentShield CLI report
- `Evidence` — redacted line/snippet evidence supporting a vulnerability
- `CorrelatedRisk` — synthesized multi-hop/correlated risk with explainable heuristic score

### Relationship Types (11)

- `CONNECTS_TO`, `USES_TOOL`, `HAS_PERMISSION`, `CAN_ACCESS`, `EXPOSES_TOOL`
- `DEPENDS_ON`, `HAS_VULNERABILITY`, `RESTRICTED_BY`, `AFFECTS`, `SUPPORTED_BY`, `COMBINES`

Every node and relationship carries `project_id` and `scan_id`. All read, traversal, and vector queries filter strictly by both properties to enforce project and scan isolation.

### Vector Indexes

384-dim cosine similarity indexes (matching `sentence-transformers/all-MiniLM-L6-v2`):
`vulnerability_embedding_idx`, `correlated_risk_embedding_idx`, `evidence_embedding_idx`, `mcp_server_embedding_idx`, `agent_embedding_idx`.

## Multi-Hop Security Detections

1. **Excessive permission exposure** — Agent linked to unrestricted/wildcard permissions and broad resources.
2. **Shared vulnerable MCP servers** — Vulnerable MCP server reachable by multiple agents.
3. **Shared vulnerable dependencies** — Unpinned or shared npm/git/pypi package across servers.
4. **Security policy conflicts** — `allow` permission overlapping an explicit `deny` rule on the same tool/scope.
5. **Connected configuration weaknesses** — Config file clustering 3+ critical/high findings.
6. **Sensitive resource exposure** — Agent reaching high/critical sensitivity resource within `max_depth`.
7. **Multi-agent shared vulnerability** — Same rule ID affecting 2+ agent definitions.

Each finding distinguishes `confirmed_config_risk` vs `potential_exposure`, includes graph paths, confidence, evidence, and recommended defensive action.

## Heuristic Graph Risk Score

The graph risk score is a **separate, configurable, explainable heuristic** (0–100) — **not** a trained ML prediction. Original AgentShield scores are never modified.

```text
graph_risk_score = (
    w_severity     * severity_component +
    w_sensitivity  * sensitivity_component +
    w_permission   * permission_component +
    w_connectivity * connectivity_component +
    w_scope        * scope_component
) / sum(weights)
```

Default weights: severity `0.35`, sensitivity `0.25`, permission `0.20`, connectivity `0.10`, scope `0.10`.

## Hybrid Retrieval & Reciprocal Rank Fusion (RRF)

1. **Graph Retrieval:** Lexical seed matching on entity attributes + bounded BFS neighborhood expansion (depth ≤ 3) returning paths and evidence.
2. **Vector Retrieval:** Real `sentence-transformers/all-MiniLM-L6-v2` query embedding searched against Neo4j cosine vector indexes (or exact in-process cosine similarity when Neo4j is offline).
3. **Hybrid Retrieval:** Fuses Graph and Vector ranked lists via RRF (`score = sum(1 / (60 + rank)) * (1 + 0.15 * evidence_quality)`), deduplicates by `entity_id`, and returns top-K results.

## Security Controls

- `subprocess.run(..., shell=False)` with validated paths restricted to `ALLOWED_SCAN_ROOTS`.
- Parameterized Cypher queries with allowlisted labels/relationships — zero arbitrary LLM-generated queries.
- Regex + env-key secret redaction applied **before** storage, logging, embedding, and LLM prompts.
- Prompt-injection neutralization and `<untrusted_evidence>` delimiting around retrieved content.
- Never executes discovered scripts, hooks, or MCP servers.
