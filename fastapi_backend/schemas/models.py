"""Pydantic models matching actual AgentShield JSON reports and GraphRAG API."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


Severity = Literal["critical", "high", "medium", "low", "info"]
RetrievalMode = Literal["graph", "vector", "hybrid"]
RuntimeConfidence = Literal[
    "active-runtime",
    "project-local-optional",
    "template-example",
    "docs-example",
    "plugin-cache",
    "plugin-manifest",
    "hook-code",
]


class NodeLabel(str, Enum):
    PROJECT = "Project"
    SCAN = "Scan"
    AGENT = "Agent"
    MCP_SERVER = "MCPServer"
    TOOL = "Tool"
    PERMISSION = "Permission"
    VULNERABILITY = "Vulnerability"
    RESOURCE = "Resource"
    PACKAGE = "Package"
    SECURITY_POLICY = "SecurityPolicy"
    CONFIG_FILE = "ConfigFile"
    EVIDENCE = "Evidence"
    CORRELATED_RISK = "CorrelatedRisk"


class RelationType(str, Enum):
    CONNECTS_TO = "CONNECTS_TO"
    USES_TOOL = "USES_TOOL"
    HAS_PERMISSION = "HAS_PERMISSION"
    CAN_ACCESS = "CAN_ACCESS"
    EXPOSES_TOOL = "EXPOSES_TOOL"
    DEPENDS_ON = "DEPENDS_ON"
    HAS_VULNERABILITY = "HAS_VULNERABILITY"
    RESTRICTED_BY = "RESTRICTED_BY"
    AFFECTS = "AFFECTS"
    SUPPORTED_BY = "SUPPORTED_BY"
    COMBINES = "COMBINES"


# ── AgentShield Scanner Report Contract (exact match to src/types.ts) ──


class AgentShieldFix(BaseModel):
    description: str = ""
    before: str = ""
    after: str = ""
    auto: bool = False


class AgentShieldFinding(BaseModel):
    id: str
    severity: Severity
    category: str
    title: str
    description: str
    file: str
    runtimeConfidence: Optional[str] = None
    line: Optional[int] = None
    evidence: Optional[str] = None
    fix: Optional[AgentShieldFix] = None


class AgentShieldScore(BaseModel):
    grade: str = "F"
    numericScore: float = 0.0
    breakdown: Dict[str, float] = Field(default_factory=dict)


class AgentShieldSummary(BaseModel):
    totalFindings: int = 0
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    info: int = 0
    filesScanned: int = 0
    autoFixable: int = 0
    defenses: int = 0


class AgentShieldDefense(BaseModel):
    id: str
    title: str
    file: str
    detail: str
    harness: Optional[str] = "generic"


class AgentShieldReport(BaseModel):
    timestamp: str
    targetPath: str
    findings: List[AgentShieldFinding] = Field(default_factory=list)
    score: AgentShieldScore
    summary: AgentShieldSummary
    defenses: List[AgentShieldDefense] = Field(default_factory=list)
    harnessAdapters: Optional[Dict[str, Any]] = None
    skillHealth: Optional[Dict[str, Any]] = None


# ── Graph Primitives ───────────────────────────────────────────────────


class GraphNode(BaseModel):
    entity_id: str
    label: NodeLabel
    project_id: str
    scan_id: str
    name: str
    properties: Dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    source_id: str
    target_id: str
    rel_type: RelationType
    project_id: str
    scan_id: str
    properties: Dict[str, Any] = Field(default_factory=dict)


class GraphPath(BaseModel):
    nodes: List[str]
    relationships: List[str]
    node_labels: List[str] = Field(default_factory=list)
    summary: str = ""


# ── Health & Readiness ─────────────────────────────────────────────────


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "agentshield-graphrag-backend"
    version: str = "1.0.0"
    timestamp: str = Field(default_factory=utc_now_iso)


class ScanListResponse(BaseModel):
    project_id: str
    total: int
    storage_mode: Literal["neo4j", "in_memory_dev"] = "in_memory_dev"
    items: List[ScanSummaryResponse] = Field(default_factory=list)


class ReadinessResponse(BaseModel):
    ready: bool
    storage_mode: Literal["neo4j", "in_memory_dev"]
    neo4j: Dict[str, Any]
    vector_indexes: Dict[str, Any] = Field(default_factory=dict)
    scanner: Dict[str, Any]
    embedding_model: str
    llm_provider: str
    llm_model: Optional[str] = None
    llm_available: bool = False


# ── Scan APIs ──────────────────────────────────────────────────────────


class ScanCreateRequest(BaseModel):
    model_config = {
        "json_schema_extra": {
            "example": {
                "project_id": "demo-vulnerable",
                "target_path": "agentshield-main/examples/vulnerable",
                "timeout_seconds": 60,
            }
        }
    }
    project_id: str = Field(..., min_length=1, max_length=128)
    target_path: str = Field(..., min_length=1, max_length=512)
    timeout_seconds: Optional[int] = Field(default=None, ge=5, le=300)

    @field_validator("project_id")
    @classmethod
    def _strip_project_id(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("project_id must not be blank")
        return s


class ScanImportRequest(BaseModel):
    model_config = {
        "json_schema_extra": {
            "example": {
                "project_id": "demo-vulnerable",
                "report_path": "agentshield-main/dashboard/results.json",
                "source_config_path": "agentshield-main/examples/vulnerable",
            }
        }
    }
    project_id: str = Field(..., min_length=1, max_length=128)
    report_path: Optional[str] = Field(default=None, max_length=512)
    report: Optional[Dict[str, Any]] = None
    source_config_path: Optional[str] = Field(default=None, max_length=512)


class ScanRecord(BaseModel):
    scan_id: str
    project_id: str
    target_path: str
    created_at: str = Field(default_factory=utc_now_iso)
    exit_code: int = 0
    grade: str = "F"
    agentshield_score: float = 0.0
    total_findings: int = 0
    severity_counts: Dict[str, int] = Field(default_factory=dict)
    files_scanned: int = 0
    defenses_count: int = 0
    graph_built: bool = False
    embeddings_indexed: bool = False
    report: Optional[AgentShieldReport] = None


class ScanSummaryResponse(BaseModel):
    scan_id: str
    project_id: str
    target_path: str
    created_at: str
    exit_code: int
    grade: str
    agentshield_score: float
    total_findings: int
    severity_counts: Dict[str, int]
    files_scanned: int
    defenses_count: int
    graph_built: bool
    embeddings_indexed: bool
    findings_page: List[AgentShieldFinding] = Field(default_factory=list)
    page: int = 1
    page_size: int = 50


# ── Graph Build & Summary ──────────────────────────────────────────────


class GraphBuildRequest(BaseModel):
    model_config = {
        "json_schema_extra": {
            "example": {
                "project_id": "my-project",
                "scan_id": "scan_a1b2c3d4e5f6",
                "include_config_files": True,
                "index_embeddings": True,
            }
        }
    }
    project_id: str = Field(..., min_length=1, max_length=128)
    scan_id: str = Field(..., min_length=1, max_length=128)
    include_config_files: bool = True
    index_embeddings: bool = True


class IngestionStats(BaseModel):
    total_input_findings: int = 0
    unique_vulnerabilities_ingested: int = 0
    duplicate_findings_merged: int = 0
    merged_evidence_count: int = 0
    skipped_findings: int = 0


class GraphBuildResponse(BaseModel):
    project_id: str
    scan_id: str
    nodes_created_or_merged: int
    edges_created_or_merged: int
    node_counts_by_label: Dict[str, int]
    edge_counts_by_type: Dict[str, int]
    ingestion_stats: IngestionStats = Field(default_factory=IngestionStats)
    embeddings_indexed: int = 0
    embeddings_storage: Literal["neo4j_vector_index", "in_memory", "none"] = "none"
    vector_index_ready: bool = False
    neo4j_persisted: bool = False
    storage_mode: Literal["neo4j", "in_memory_dev"] = "in_memory_dev"
    warnings: List[str] = Field(default_factory=list)


class GraphSummaryResponse(BaseModel):
    project_id: str
    scan_id: str
    total_nodes: int
    total_edges: int
    node_counts_by_label: Dict[str, int]
    edge_counts_by_type: Dict[str, int]
    active_runtime_configs: int
    template_or_doc_configs: int
    agentshield_score: float
    agentshield_grade: str
    storage_mode: Literal["neo4j", "in_memory_dev"] = "in_memory_dev"
    neo4j_persisted: bool = False


# ── Multi-Hop Analysis & Correlation ───────────────────────────────────


class MultiHopFinding(BaseModel):
    risk_id: str
    detection_type: str
    title: str
    description: str
    risk_status: Literal["confirmed_config_risk", "potential_exposure"]
    graph_path: GraphPath
    related_vulnerabilities: List[str] = Field(default_factory=list)
    affected_agents: List[str] = Field(default_factory=list)
    affected_resources: List[str] = Field(default_factory=list)
    affected_servers: List[str] = Field(default_factory=list)
    severity: Severity
    confidence: float = Field(ge=0.0, le=1.0)
    supporting_evidence: List[str] = Field(default_factory=list)
    recommended_action: str


class MultiHopRequest(BaseModel):
    model_config = {
        "json_schema_extra": {
            "example": {
                "project_id": "my-project",
                "scan_id": "scan_a1b2c3d4e5f6",
                "max_depth": 4,
                "max_results": 100,
            }
        }
    }
    project_id: str
    scan_id: str
    max_depth: int = Field(default=4, ge=1, le=6)
    max_results: int = Field(default=100, ge=1, le=500)


class MultiHopResponse(BaseModel):
    project_id: str
    scan_id: str
    max_depth: int
    findings: List[MultiHopFinding]
    total_detected: int
    execution_ms: float
    truncated: bool = False


class GraphScoreBreakdown(BaseModel):
    """Explainable heuristic score components (NOT a trained ML prediction)."""

    heuristic_score: float = Field(ge=0.0, le=100.0)
    severity_component: float
    sensitivity_component: float
    permission_component: float
    connectivity_component: float
    scope_component: float
    formula_note: str = (
        "Explainable heuristic score (weighted sum of severity, resource sensitivity, "
        "permission exposure, graph connectivity, and affected scope). Not an ML prediction."
    )


class CorrelatedRisk(BaseModel):
    risk_id: str
    project_id: str
    scan_id: str
    title: str
    correlation_type: str
    description: str
    severity: Severity
    confidence: float = Field(ge=0.0, le=1.0)
    risk_status: Literal["confirmed_config_risk", "potential_exposure"]
    graph_risk_score: float = Field(ge=0.0, le=100.0)
    score_breakdown: GraphScoreBreakdown
    vulnerability_ids: List[str] = Field(default_factory=list)
    affected_agents: List[str] = Field(default_factory=list)
    affected_mcp_servers: List[str] = Field(default_factory=list)
    affected_resources: List[str] = Field(default_factory=list)
    shared_packages: List[str] = Field(default_factory=list)
    shared_permissions: List[str] = Field(default_factory=list)
    graph_paths: List[GraphPath] = Field(default_factory=list)
    supporting_evidence: List[str] = Field(default_factory=list)
    recommended_action: str


class CorrelationRequest(BaseModel):
    model_config = {
        "json_schema_extra": {
            "example": {
                "project_id": "my-project",
                "scan_id": "scan_a1b2c3d4e5f6",
                "max_depth": 4,
                "max_results": 100,
                "persist_to_neo4j": True,
            }
        }
    }
    project_id: str
    scan_id: str
    max_depth: int = Field(default=4, ge=1, le=6)
    max_results: int = Field(default=100, ge=1, le=500)
    persist_to_neo4j: bool = True


class CorrelationResponse(BaseModel):
    project_id: str
    scan_id: str
    agentshield_score_unchanged: float
    agentshield_grade_unchanged: str
    correlated_risks: List[CorrelatedRisk]
    total_correlated_risks: int
    overall_graph_risk_score: float
    execution_ms: float


class RiskListResponse(BaseModel):
    project_id: str
    scan_id: str
    total: int
    page: int
    page_size: int
    items: List[CorrelatedRisk]


# ── Retrieval & GraphRAG QA ────────────────────────────────────────────


class RetrievalSearchRequest(BaseModel):
    model_config = {
        "json_schema_extra": {
            "example": {
                "project_id": "my-project",
                "scan_id": "scan_a1b2c3d4e5f6",
                "query": "Which MCP servers and hooks expose critical risks?",
                "mode": "hybrid",
                "top_k": 5,
                "max_depth": 3,
                "severity_filter": None,
                "entity_type_filter": None,
            }
        }
    }
    project_id: str
    scan_id: str
    query: str = Field(..., min_length=2, max_length=1000)
    mode: RetrievalMode = "hybrid"
    top_k: int = Field(default=8, ge=1, le=50)
    max_depth: int = Field(default=3, ge=1, le=5)
    severity_filter: Optional[List[Severity]] = None
    entity_type_filter: Optional[List[str]] = None


class RetrievalResult(BaseModel):
    entity_id: str
    label: str
    title: str
    snippet: str
    score: float
    sources: List[str] = Field(default_factory=list)
    severity: Optional[str] = None
    file: Optional[str] = None
    evidence: List[str] = Field(default_factory=list)
    graph_paths: List[GraphPath] = Field(default_factory=list)
    evidence_quality: float = 0.0
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RetrievalSearchResponse(BaseModel):
    project_id: str
    scan_id: str
    query: str
    mode: RetrievalMode
    top_k: int
    latency_ms: float
    embeddings_storage: Literal["neo4j_vector_index", "in_memory", "none"] = "none"
    duplicates_removed: int = 0
    results: List[RetrievalResult]


class GraphRAGQueryRequest(BaseModel):
    model_config = {
        "json_schema_extra": {
            "example": {
                "project_id": "my-project",
                "scan_id": "scan_a1b2c3d4e5f6",
                "question": "Which agents have excessive permissions and which MCP servers are risky?",
                "mode": "hybrid",
                "top_k": 5,
                "max_depth": 3,
            }
        }
    }
    project_id: str
    scan_id: str
    question: str = Field(..., min_length=3, max_length=1000)
    mode: RetrievalMode = "hybrid"
    top_k: int = Field(default=8, ge=1, le=25)
    max_depth: int = Field(default=3, ge=1, le=5)


class GraphRAGAnswer(BaseModel):
    project_id: str
    scan_id: str
    question: str
    retrieval_mode: RetrievalMode
    provider_used: str
    model_name: Optional[str] = None
    generation_mode: Literal["llm", "deterministic_fallback"] = "deterministic_fallback"
    deterministic_fallback: bool
    fallback_reason: Optional[str] = None
    security_explanation: str
    related_vulnerabilities: List[Dict[str, Any]] = Field(default_factory=list)
    affected_entities: List[Dict[str, Any]] = Field(default_factory=list)
    graph_paths: List[GraphPath] = Field(default_factory=list)
    supporting_evidence: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)
    retrieved_count: int = 0
    latency_ms: float = 0.0


# ── End-to-End Pipeline ────────────────────────────────────────────────


class PipelineRequest(BaseModel):
    model_config = {
        "json_schema_extra": {
            "example": {
                "project_id": "demo-vulnerable",
                "target_path": "agentshield-main/examples/vulnerable",
                "question": "Which MCP servers and agents have excessive permissions or critical risks?",
                "retrieval_mode": "hybrid",
                "top_k": 5,
                "max_depth": 4,
            }
        }
    }
    project_id: str = Field(..., min_length=1, max_length=128)
    target_path: str = Field(..., min_length=1, max_length=512)
    question: Optional[str] = Field(default=None, max_length=1000)
    retrieval_mode: RetrievalMode = "hybrid"
    top_k: int = Field(default=8, ge=1, le=25)
    max_depth: int = Field(default=4, ge=1, le=6)


class PipelineResponse(BaseModel):
    scan: ScanSummaryResponse
    graph: GraphBuildResponse
    multi_hop_count: int
    correlated_risk_count: int
    overall_graph_risk_score: float
    agentshield_score_unchanged: float
    agentshield_grade_unchanged: str
    answer: Optional[GraphRAGAnswer] = None
    stage_status: Dict[str, str] = Field(default_factory=dict)
    execution_ms: float
