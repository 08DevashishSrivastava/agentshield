"""Parameterized Neo4j repository for idempotent graph storage and isolated queries."""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any, Dict, List, Optional, Sequence, Tuple

from neo4j_database.neo4j_client import Neo4jClient, Neo4jConnectionError
from neo4j_database.schema import VECTOR_INDEX_SPECS
from fastapi_backend.schemas.models import CorrelatedRisk, GraphEdge, GraphNode, NodeLabel, RelationType

logger = logging.getLogger(__name__)

_VALID_LABELS = {label.value for label in NodeLabel}
_VALID_RELS = {rel.value for rel in RelationType}
_VECTOR_INDEX_BY_LABEL = {label: idx_name for idx_name, label in VECTOR_INDEX_SPECS}


def _flatten_props(props: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure Neo4j property values are primitives or homogeneous lists."""
    clean: Dict[str, Any] = {}
    for k, v in props.items():
        if v is None:
            continue
        if isinstance(v, (str, int, float, bool)):
            clean[k] = v
        elif isinstance(v, list):
            if all(isinstance(x, (str, int, float, bool)) for x in v):
                clean[k] = v
            else:
                clean[k] = [str(x) for x in v]
        else:
            clean[k] = str(v)
    return clean


class GraphRepository:
    """Handles idempotent MERGE persistence and project/scan-isolated reads in Neo4j."""

    def __init__(self, client: Neo4jClient) -> None:
        self.client = client

    def upsert_graph(
        self,
        nodes: Sequence[GraphNode],
        edges: Sequence[GraphEdge],
        *,
        batch_size: int = 200,
    ) -> Tuple[int, int]:
        """Idempotently persist nodes and edges using batched parameterized MERGE queries."""
        by_label: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for node in nodes:
            if node.label.value not in _VALID_LABELS:
                continue
            props = _flatten_props(node.properties)
            props.update(
                {
                    "entity_id": node.entity_id,
                    "project_id": node.project_id,
                    "scan_id": node.scan_id,
                    "name": node.name,
                }
            )
            by_label[node.label.value].append({"entity_id": node.entity_id, "props": props})

        by_rel: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for edge in edges:
            if edge.rel_type.value not in _VALID_RELS:
                continue
            props = _flatten_props(edge.properties)
            props.update({"project_id": edge.project_id, "scan_id": edge.scan_id})
            by_rel[edge.rel_type.value].append(
                {
                    "source_id": edge.source_id,
                    "target_id": edge.target_id,
                    "project_id": edge.project_id,
                    "scan_id": edge.scan_id,
                    "props": props,
                }
            )

        def _tx_work(tx: Any) -> Tuple[int, int]:
            n_count = 0
            for label, rows in by_label.items():
                query = (
                    f"UNWIND $rows AS row "
                    f"MERGE (n:{label} {{entity_id: row.entity_id}}) "
                    f"SET n += row.props"
                )
                for i in range(0, len(rows), batch_size):
                    tx.run(query, {"rows": rows[i : i + batch_size]}).consume()
                    n_count += len(rows[i : i + batch_size])

            e_count = 0
            for rel_type, rows in by_rel.items():
                query = (
                    f"UNWIND $rows AS row "
                    f"MATCH (a {{entity_id: row.source_id, project_id: row.project_id, scan_id: row.scan_id}}) "
                    f"MATCH (b {{entity_id: row.target_id, project_id: row.project_id, scan_id: row.scan_id}}) "
                    f"MERGE (a)-[r:{rel_type} {{project_id: row.project_id, scan_id: row.scan_id}}]->(b) "
                    f"SET r += row.props"
                )
                for i in range(0, len(rows), batch_size):
                    tx.run(query, {"rows": rows[i : i + batch_size]}).consume()
                    e_count += len(rows[i : i + batch_size])
            return n_count, e_count

        return self.client.run_write_transaction(_tx_work)

    def upsert_embeddings(
        self,
        items: Sequence[Tuple[str, str, List[float], str]],
        *,
        project_id: str,
        scan_id: str,
        batch_size: int = 100,
    ) -> int:
        """Persist embeddings (entity_id, label, vector, embedding_text) to Neo4j."""
        by_label: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for entity_id, label, vector, text in items:
            if label not in _VALID_LABELS:
                continue
            by_label[label].append(
                {
                    "entity_id": entity_id,
                    "embedding": [float(x) for x in vector],
                    "embedding_text": text[:2000],
                }
            )

        def _tx_work(tx: Any) -> int:
            total = 0
            for label, rows in by_label.items():
                query = (
                    f"UNWIND $rows AS row "
                    f"MATCH (n:{label} {{entity_id: row.entity_id, project_id: $project_id, scan_id: $scan_id}}) "
                    f"SET n.embedding = row.embedding, n.embedding_text = row.embedding_text"
                )
                for i in range(0, len(rows), batch_size):
                    tx.run(
                        query,
                        {"rows": rows[i : i + batch_size], "project_id": project_id, "scan_id": scan_id},
                    ).consume()
                    total += len(rows[i : i + batch_size])
            return total

        return self.client.run_write_transaction(_tx_work)

    def persist_correlated_risks(self, risks: Sequence[CorrelatedRisk]) -> int:
        """Persist CorrelatedRisk nodes and COMBINES / AFFECTS edges."""
        if not risks:
            return 0
        nodes: List[GraphNode] = []
        edges: List[GraphEdge] = []
        for r in risks:
            nodes.append(
                GraphNode(
                    entity_id=r.risk_id,
                    label=NodeLabel.CORRELATED_RISK,
                    project_id=r.project_id,
                    scan_id=r.scan_id,
                    name=r.title,
                    properties={
                        "title": r.title,
                        "correlation_type": r.correlation_type,
                        "description": r.description,
                        "severity": r.severity,
                        "confidence": r.confidence,
                        "risk_status": r.risk_status,
                        "graph_risk_score": r.graph_risk_score,
                        "severity_component": r.score_breakdown.severity_component,
                        "sensitivity_component": r.score_breakdown.sensitivity_component,
                        "permission_component": r.score_breakdown.permission_component,
                        "connectivity_component": r.score_breakdown.connectivity_component,
                        "scope_component": r.score_breakdown.scope_component,
                        "recommended_action": r.recommended_action,
                        "supporting_evidence": r.supporting_evidence[:10],
                    },
                )
            )
            for vid in r.vulnerability_ids:
                edges.append(
                    GraphEdge(
                        source_id=r.risk_id,
                        target_id=vid,
                        rel_type=RelationType.COMBINES,
                        project_id=r.project_id,
                        scan_id=r.scan_id,
                        properties={"reason": r.correlation_type},
                    )
                )
            for aid in r.affected_agents:
                edges.append(
                    GraphEdge(
                        source_id=r.risk_id,
                        target_id=aid,
                        rel_type=RelationType.AFFECTS,
                        project_id=r.project_id,
                        scan_id=r.scan_id,
                        properties={"scope": "agent"},
                    )
                )
            for rid in r.affected_resources:
                edges.append(
                    GraphEdge(
                        source_id=r.risk_id,
                        target_id=rid,
                        rel_type=RelationType.AFFECTS,
                        project_id=r.project_id,
                        scan_id=r.scan_id,
                        properties={"scope": "resource"},
                    )
                )
        n_count, _ = self.upsert_graph(nodes, edges)
        return n_count

    def get_summary(self, project_id: str, scan_id: str) -> Dict[str, Any]:
        node_rows = self.client.execute_read(
            """
            MATCH (n {project_id: $project_id, scan_id: $scan_id})
            RETURN labels(n)[0] AS label, count(n) AS count
            """,
            {"project_id": project_id, "scan_id": scan_id},
        )
        edge_rows = self.client.execute_read(
            """
            MATCH (a {project_id: $project_id, scan_id: $scan_id})-[r]->(b {project_id: $project_id, scan_id: $scan_id})
            WHERE r.project_id = $project_id AND r.scan_id = $scan_id
            RETURN type(r) AS rel_type, count(r) AS count
            """,
            {"project_id": project_id, "scan_id": scan_id},
        )
        cfg_rows = self.client.execute_read(
            """
            MATCH (c:ConfigFile {project_id: $project_id, scan_id: $scan_id})
            RETURN c.is_active_runtime AS active, count(c) AS count
            """,
            {"project_id": project_id, "scan_id": scan_id},
        )
        node_counts = {str(r["label"]): int(r["count"]) for r in node_rows if r.get("label")}
        edge_counts = {str(r["rel_type"]): int(r["count"]) for r in edge_rows if r.get("rel_type")}
        active_cfgs = sum(int(r["count"]) for r in cfg_rows if r.get("active") is True)
        doc_cfgs = sum(int(r["count"]) for r in cfg_rows if r.get("active") is False)
        return {
            "total_nodes": sum(node_counts.values()),
            "total_edges": sum(edge_counts.values()),
            "node_counts_by_label": node_counts,
            "edge_counts_by_type": edge_counts,
            "active_runtime_configs": active_cfgs,
            "template_or_doc_configs": doc_cfgs,
        }

    def vector_search(
        self,
        project_id: str,
        scan_id: str,
        query_vector: List[float],
        top_k: int = 10,
        labels: Optional[Sequence[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Query Neo4j vector indexes with strict project_id & scan_id filtering."""
        target_labels = list(labels) if labels else list(_VECTOR_INDEX_BY_LABEL.keys())
        hits: List[Dict[str, Any]] = []
        fetch_k = max(top_k * 3, 25)
        for label in target_labels:
            index_name = _VECTOR_INDEX_BY_LABEL.get(label)
            if not index_name:
                continue
            rows = self.client.execute_read(
                """
                CALL db.index.vector.queryNodes($index_name, $fetch_k, $vector)
                YIELD node, score
                WHERE node.project_id = $project_id AND node.scan_id = $scan_id
                RETURN node.entity_id AS entity_id,
                       labels(node)[0] AS label,
                       node.name AS name,
                       node.severity AS severity,
                       node.file AS file,
                       node.embedding_text AS embedding_text,
                       properties(node) AS props,
                       score
                ORDER BY score DESC
                LIMIT $top_k
                """,
                {
                    "index_name": index_name,
                    "fetch_k": fetch_k,
                    "vector": [float(x) for x in query_vector],
                    "project_id": project_id,
                    "scan_id": scan_id,
                    "top_k": top_k,
                },
            )
            for row in rows:
                props = dict(row.get("props") or {})
                props.pop("embedding", None)
                row["props"] = props
                hits.append(row)
        hits.sort(key=lambda h: float(h.get("score", 0.0)), reverse=True)
        return hits[:top_k]

    def expand_neighbors(
        self,
        project_id: str,
        scan_id: str,
        seed_ids: Sequence[str],
        max_depth: int = 2,
        limit: int = 40,
    ) -> List[Dict[str, Any]]:
        """Bounded Cypher neighborhood expansion strictly isolated to project_id and scan_id."""
        if not seed_ids:
            return []
        depth = max(1, min(int(max_depth), 4))
        query = (
            f"MATCH p = (start {{project_id: $project_id, scan_id: $scan_id}})"
            f"-[*1..{depth}]-(neighbor {{project_id: $project_id, scan_id: $scan_id}}) "
            f"WHERE start.entity_id IN $seed_ids "
            f"AND ALL(r IN relationships(p) WHERE r.project_id = $project_id AND r.scan_id = $scan_id) "
            f"RETURN [n IN nodes(p) | n.entity_id] AS node_ids, "
            f"[n IN nodes(p) | labels(n)[0]] AS node_labels, "
            f"[r IN relationships(p) | type(r)] AS rel_types, "
            f"neighbor.entity_id AS neighbor_id, "
            f"labels(neighbor)[0] AS neighbor_label, "
            f"neighbor.name AS neighbor_name, "
            f"neighbor.severity AS neighbor_severity, "
            f"neighbor.file AS neighbor_file "
            f"LIMIT $limit"
        )
        return self.client.execute_read(
            query,
            {
                "project_id": project_id,
                "scan_id": scan_id,
                "seed_ids": list(seed_ids),
                "limit": limit,
            },
        )

    def save_scan_record(self, scan_id: str, project_id: str, target_path: str, metadata: Dict[str, Any]) -> None:
        """Persist scan metadata to Neo4j so scans survive backend restarts."""
        props = _flatten_props(metadata)
        props.update(
            {
                "entity_id": f"scan:{scan_id}",
                "scan_id": scan_id,
                "project_id": project_id,
                "name": scan_id,
                "target_path": target_path,
            }
        )
        self.client.execute_write(
            """
            MERGE (p:Project {entity_id: $proj_eid})
            SET p.project_id = $project_id, p.name = $project_id, p.scan_id = $scan_id
            MERGE (s:Scan {entity_id: $scan_eid})
            SET s += $props
            MERGE (p)-[r:SUPPORTED_BY {project_id: $project_id, scan_id: $scan_id}]->(s)
            SET r.source = 'agentshield-cli'
            """,
            {
                "proj_eid": f"project:{project_id}",
                "project_id": project_id,
                "scan_eid": f"scan:{scan_id}",
                "scan_id": scan_id,
                "props": props,
            },
        )

    def list_scans(self, project_id: str) -> List[Dict[str, Any]]:
        """List persisted scans for a project from Neo4j ordered newest first."""
        rows = self.client.execute_read(
            """
            MATCH (s:Scan {project_id: $project_id})
            RETURN properties(s) AS props
            ORDER BY s.timestamp DESC
            """,
            {"project_id": project_id},
        )
        return [dict(r["props"]) for r in rows if r.get("props")]

    def fetch_scan_subgraph(
        self, project_id: str, scan_id: str
    ) -> Tuple[List[GraphNode], List[GraphEdge]]:
        node_rows = self.client.execute_read(
            """
            MATCH (n {project_id: $project_id, scan_id: $scan_id})
            RETURN n.entity_id AS entity_id,
                   labels(n)[0] AS label,
                   n.name AS name,
                   properties(n) AS props
            """,
            {"project_id": project_id, "scan_id": scan_id},
        )
        edge_rows = self.client.execute_read(
            """
            MATCH (a {project_id: $project_id, scan_id: $scan_id})-[r]->(b {project_id: $project_id, scan_id: $scan_id})
            WHERE r.project_id = $project_id AND r.scan_id = $scan_id
            RETURN a.entity_id AS source_id,
                   b.entity_id AS target_id,
                   type(r) AS rel_type,
                   properties(r) AS props
            """,
            {"project_id": project_id, "scan_id": scan_id},
        )
        nodes: List[GraphNode] = []
        for row in node_rows:
            lbl = row.get("label")
            if lbl not in _VALID_LABELS:
                continue
            props = dict(row.get("props") or {})
            props.pop("embedding", None)
            nodes.append(
                GraphNode(
                    entity_id=str(row["entity_id"]),
                    label=NodeLabel(lbl),
                    project_id=project_id,
                    scan_id=scan_id,
                    name=str(row.get("name") or row["entity_id"]),
                    properties=props,
                )
            )
        edges: List[GraphEdge] = []
        for row in edge_rows:
            rtype = row.get("rel_type")
            if rtype not in _VALID_RELS:
                continue
            edges.append(
                GraphEdge(
                    source_id=str(row["source_id"]),
                    target_id=str(row["target_id"]),
                    rel_type=RelationType(rtype),
                    project_id=project_id,
                    scan_id=scan_id,
                    properties=dict(row.get("props") or {}),
                )
            )
        return nodes, edges
