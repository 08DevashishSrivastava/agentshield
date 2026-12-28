"""Neo4j constraints, indexes, and vector index definitions."""

from __future__ import annotations

from typing import List

from fastapi_backend.schemas.models import NodeLabel

# All node labels used in the knowledge graph (strictly allowlisted for Cypher label formatting)
ALLOWED_LABELS: List[str] = [label.value for label in NodeLabel]

VECTOR_INDEX_SPECS = [
    ("vulnerability_embedding_idx", "Vulnerability"),
    ("correlated_risk_embedding_idx", "CorrelatedRisk"),
    ("evidence_embedding_idx", "Evidence"),
    ("mcp_server_embedding_idx", "MCPServer"),
    ("agent_embedding_idx", "Agent"),
]


def build_constraint_statements() -> List[str]:
    stmts: List[str] = []
    for label in ALLOWED_LABELS:
        name = f"uniq_{label.lower()}_entity_id"
        stmts.append(
            f"CREATE CONSTRAINT {name} IF NOT EXISTS "
            f"FOR (n:{label}) REQUIRE n.entity_id IS UNIQUE"
        )
    return stmts


def build_index_statements() -> List[str]:
    stmts: List[str] = []
    for label in ALLOWED_LABELS:
        stmts.append(
            f"CREATE INDEX idx_{label.lower()}_project_scan IF NOT EXISTS "
            f"FOR (n:{label}) ON (n.project_id, n.scan_id)"
        )
    stmts.extend(
        [
            "CREATE INDEX idx_vulnerability_severity IF NOT EXISTS FOR (n:Vulnerability) ON (n.severity)",
            "CREATE INDEX idx_vulnerability_category IF NOT EXISTS FOR (n:Vulnerability) ON (n.category)",
            "CREATE INDEX idx_correlated_risk_severity IF NOT EXISTS FOR (n:CorrelatedRisk) ON (n.severity)",
            "CREATE INDEX idx_config_file_runtime IF NOT EXISTS FOR (n:ConfigFile) ON (n.is_active_runtime)",
        ]
    )
    return stmts


def build_vector_index_statements(dimension: int) -> List[str]:
    dim = int(dimension)
    stmts: List[str] = []
    for index_name, label in VECTOR_INDEX_SPECS:
        stmts.append(
            f"CREATE VECTOR INDEX {index_name} IF NOT EXISTS "
            f"FOR (n:{label}) ON (n.embedding) "
            f"OPTIONS {{indexConfig: {{`vector.dimensions`: {dim}, `vector.similarity_function`: 'cosine'}}}}"
        )
    return stmts
