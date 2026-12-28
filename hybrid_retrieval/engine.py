"""Graph, Vector, and Hybrid (RRF) retrieval engine with project & scan isolation."""

from __future__ import annotations

import logging
import re
import time
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import networkx as nx

from neo4j_database.neo4j_client import Neo4jConnectionError
from neo4j_database.repository import GraphRepository
from embedding_engine.embeddings import EmbeddingService
from fastapi_backend.schemas.models import (
    GraphNode,
    GraphPath,
    NodeLabel,
    RetrievalMode,
    RetrievalResult,
)
from fastapi_backend.security.redaction import redact_text

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[a-zA-Z0-9_\-/\.]{2,}")
_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "have", "has", "which", "what", "why", "how", "can", "who", "where", "when",
    "there", "their", "about", "into", "does", "did", "been", "being", "any",
    "all", "some", "most", "more", "than", "then", "also", "very", "just",
}
_INDEXABLE_LABELS = {
    NodeLabel.VULNERABILITY.value,
    NodeLabel.CORRELATED_RISK.value,
    NodeLabel.MCP_SERVER.value,
    NodeLabel.AGENT.value,
    NodeLabel.EVIDENCE.value,
}


@dataclass
class IndexedDocument:
    entity_id: str
    label: str
    name: str
    text: str
    vector: List[float]
    severity: Optional[str] = None
    file: Optional[str] = None
    evidence: List[str] = None  # type: ignore[assignment]
    metadata: Dict[str, Any] = None  # type: ignore[assignment]


def _tokenize(text: str) -> List[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text) if t.lower() not in _STOPWORDS]


def _node_to_text(node: GraphNode) -> str:
    p = node.properties
    parts = [
        f"type: {node.label.value}",
        f"name: {node.name}",
    ]
    for k in ("severity", "category", "title", "description", "file", "snippet", "remediation", "correlation_type", "recommended_action", "rule_id", "transport", "command"):
        val = p.get(k)
        if val:
            parts.append(f"{k}: {val}")
    return redact_text(" | ".join(parts))[:1500]


def _evidence_quality_score(res: RetrievalResult) -> float:
    score = 0.0
    if res.evidence:
        score += 0.4
    if res.file:
        score += 0.25
    if res.graph_paths:
        score += 0.2
    if res.severity in ("critical", "high"):
        score += 0.15
    return round(min(1.0, score), 3)


class HybridRetrievalEngine:
    """Combines Neo4j/NetworkX graph traversal and Sentence Transformer vector search via RRF."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        repository: Optional[GraphRepository] = None,
    ) -> None:
        self.embeddings = embedding_service
        self.repository = repository
        # Isolated in-memory stores keyed strictly by (project_id, scan_id)
        self._graphs: Dict[Tuple[str, str], nx.MultiDiGraph] = {}
        self._vectors: Dict[Tuple[str, str], List[IndexedDocument]] = {}
        # Short circuit breaker so repeated queries don't stall when Neo4j is offline
        self._neo4j_skip_until: float = 0.0

    def register_graph(
        self,
        project_id: str,
        scan_id: str,
        graph: nx.MultiDiGraph,
        *,
        nodes: Optional[Sequence[GraphNode]] = None,
        compute_embeddings: bool = True,
    ) -> int:
        """Cache graph for fast bounded traversal and optionally index real embeddings."""
        key = (project_id, scan_id)
        self._graphs[key] = graph
        if not compute_embeddings:
            return 0

        target_nodes: List[GraphNode] = []
        if nodes is not None:
            target_nodes = [n for n in nodes if n.label.value in _INDEXABLE_LABELS]
        else:
            for nid, attrs in graph.nodes(data=True):
                lbl = attrs.get("label")
                if lbl in _INDEXABLE_LABELS:
                    target_nodes.append(
                        GraphNode(
                            entity_id=nid,
                            label=NodeLabel(lbl),
                            project_id=project_id,
                            scan_id=scan_id,
                            name=str(attrs.get("name", nid)),
                            properties=dict(attrs),
                        )
                    )

        if not target_nodes:
            self._vectors[key] = []
            return 0

        texts = [_node_to_text(n) for n in target_nodes]
        vectors = self.embeddings.embed_texts(texts)

        docs: List[IndexedDocument] = []
        neo4j_payload: List[Tuple[str, str, List[float], str]] = []
        for node, text, vec in zip(target_nodes, texts, vectors):
            ev_list: List[str] = []
            if node.properties.get("snippet"):
                ev_list.append(str(node.properties["snippet"])[:250])
            elif node.properties.get("file"):
                ev_list.append(f"{node.properties.get('file')}:{node.properties.get('line', 0)}")
            if isinstance(node.properties.get("supporting_evidence"), list):
                ev_list.extend(str(x)[:200] for x in node.properties["supporting_evidence"][:4])
            docs.append(
                IndexedDocument(
                    entity_id=node.entity_id,
                    label=node.label.value,
                    name=node.name,
                    text=text,
                    vector=vec,
                    severity=str(node.properties["severity"]) if node.properties.get("severity") else None,
                    file=str(node.properties["file"]) if node.properties.get("file") else None,
                    evidence=ev_list,
                    metadata={
                        k: v
                        for k, v in node.properties.items()
                        if k not in ("embedding", "embedding_text") and isinstance(v, (str, int, float, bool))
                    },
                )
            )
            neo4j_payload.append((node.entity_id, node.label.value, vec, text))

        self._vectors[key] = docs

        if self.repository is not None and time.monotonic() >= self._neo4j_skip_until:
            try:
                self.repository.upsert_embeddings(
                    neo4j_payload, project_id=project_id, scan_id=scan_id
                )
            except Neo4jConnectionError as exc:
                self._neo4j_skip_until = time.monotonic() + 30.0
                logger.warning("Could not persist embeddings to Neo4j (kept in-process): %s", exc)

        return len(docs)

    def _get_graph(self, project_id: str, scan_id: str) -> Optional[nx.MultiDiGraph]:
        key = (project_id, scan_id)
        if key in self._graphs:
            return self._graphs[key]
        if self.repository is not None:
            try:
                nodes, edges = self.repository.fetch_scan_subgraph(project_id, scan_id)
                if nodes:
                    g = nx.MultiDiGraph()
                    for n in nodes:
                        g.add_node(n.entity_id, label=n.label.value, name=n.name, **n.properties)
                    for e in edges:
                        g.add_edge(e.source_id, e.target_id, key=e.rel_type.value, rel_type=e.rel_type.value, **e.properties)
                    self._graphs[key] = g
                    return g
            except Neo4jConnectionError as exc:
                logger.warning("Neo4j subgraph load failed: %s", exc)
        return None

    def graph_retrieve(
        self,
        project_id: str,
        scan_id: str,
        query: str,
        top_k: int = 8,
        max_depth: int = 2,
    ) -> List[RetrievalResult]:
        graph = self._get_graph(project_id, scan_id)
        if graph is None or graph.number_of_nodes() == 0:
            return []

        tokens = set(_tokenize(query))
        if not tokens:
            return []

        # Score nodes by lexical relevance to query tokens (no arbitrary LLM Cypher)
        scored_seeds: List[Tuple[float, str]] = []
        for nid, attrs in graph.nodes(data=True):
            lbl = str(attrs.get("label", ""))
            if lbl not in _INDEXABLE_LABELS and lbl not in ("Permission", "Resource", "Package", "SecurityPolicy"):
                continue
            blob = " ".join(
                str(attrs.get(k, ""))
                for k in ("name", "title", "description", "category", "file", "rule_id", "correlation_type", "snippet", "label")
            ).lower()
            hits = sum(1 for t in tokens if t in blob)
            if hits == 0:
                continue
            # Prefer specific security entities slightly
            bonus = 0.2 if lbl in ("CorrelatedRisk", "Vulnerability", "MCPServer", "Agent") else 0.0
            scored_seeds.append((hits / max(1, len(tokens)) + bonus, nid))

        scored_seeds.sort(key=lambda x: x[0], reverse=True)
        seed_ids = [nid for _, nid in scored_seeds[: max(top_k, 6)]]
        if not seed_ids:
            return []

        undirected = graph.to_undirected()
        candidates: Dict[str, Tuple[float, List[GraphPath]]] = {}
        seed_score_map = {nid: sc for sc, nid in scored_seeds}

        for sid in seed_ids:
            s_score = seed_score_map.get(sid, 0.2)
            candidates[sid] = (s_score, [])
            lengths = nx.single_source_shortest_path_length(undirected, sid, cutoff=min(max_depth, 3))
            for nbr, dist in lengths.items():
                if nbr == sid or dist == 0:
                    continue
                n_lbl = str(graph.nodes[nbr].get("label", ""))
                if n_lbl not in _INDEXABLE_LABELS:
                    continue
                prop_score = s_score * (0.65 ** dist)
                try:
                    sp = nx.shortest_path(undirected, sid, nbr)
                    real_rels: List[str] = []
                    for i in range(len(sp) - 1):
                        u, v = sp[i], sp[i + 1]
                        out_data = graph.get_edge_data(u, v)
                        if out_data:
                            first_key = next(iter(out_data))
                            real_rels.append(str(out_data[first_key].get("rel_type", first_key)))
                        else:
                            in_data = graph.get_edge_data(v, u)
                            if in_data:
                                first_key = next(iter(in_data))
                                real_rels.append(str(in_data[first_key].get("rel_type", first_key)))
                            else:
                                real_rels.append("RELATES_TO")
                    path = GraphPath(
                        nodes=sp,
                        relationships=real_rels,
                        node_labels=[str(graph.nodes[x].get("label", "")) for x in sp],
                        summary=" -> ".join(
                            f"{str(graph.nodes[sp[i]].get('name', sp[i]))[:32]} -[{real_rels[i]}]->"
                            for i in range(len(real_rels))
                        )
                        + f" {str(graph.nodes[sp[-1]].get('name', sp[-1]))[:32]}",
                    )
                except nx.NetworkXNoPath:
                    path = None
                prev_score, prev_paths = candidates.get(nbr, (0.0, []))
                if path and len(prev_paths) < 2:
                    prev_paths = prev_paths + [path]
                candidates[nbr] = (max(prev_score, prop_score), prev_paths)

        results: List[RetrievalResult] = []
        for nid, (score, paths) in sorted(candidates.items(), key=lambda kv: kv[1][0], reverse=True):
            attrs = graph.nodes[nid]
            lbl = str(attrs.get("label", ""))
            ev: List[str] = []
            if attrs.get("snippet"):
                ev.append(str(attrs["snippet"])[:250])
            for _, nbr, e in graph.out_edges(nid, data=True):
                if e.get("rel_type") == "SUPPORTED_BY" and graph.nodes[nbr].get("label") == "Evidence":
                    sn = str(graph.nodes[nbr].get("snippet", "")).strip()
                    if sn:
                        ev.append(sn[:200])
            if isinstance(attrs.get("supporting_evidence"), list):
                ev.extend(str(x)[:200] for x in attrs["supporting_evidence"][:4])
            res = RetrievalResult(
                entity_id=nid,
                label=lbl,
                title=str(attrs.get("name", nid)),
                snippet=redact_text(str(attrs.get("description") or attrs.get("snippet") or attrs.get("name") or ""))[:450],
                score=round(score, 4),
                sources=["graph"],
                severity=str(attrs["severity"]) if attrs.get("severity") else None,
                file=str(attrs["file"]) if attrs.get("file") else None,
                evidence=list(dict.fromkeys(ev))[:5],
                graph_paths=paths,
                metadata={
                    k: v
                    for k, v in attrs.items()
                    if k not in ("embedding", "embedding_text") and isinstance(v, (str, int, float, bool))
                },
            )
            res.evidence_quality = _evidence_quality_score(res)
            results.append(res)
            if len(results) >= top_k:
                break
        return results

    def vector_retrieve(
        self,
        project_id: str,
        scan_id: str,
        query: str,
        top_k: int = 8,
    ) -> List[RetrievalResult]:
        q_vec = self.embeddings.embed_query(query)

        # Prefer Neo4j vector index when connected and populated
        if self.repository is not None and time.monotonic() >= self._neo4j_skip_until:
            try:
                rows = self.repository.vector_search(project_id, scan_id, q_vec, top_k=top_k)
                if rows:
                    results: List[RetrievalResult] = []
                    for row in rows:
                        props = row.get("props") or {}
                        ev = []
                        if props.get("snippet"):
                            ev.append(str(props["snippet"])[:250])
                        elif row.get("file"):
                            ev.append(f"{row.get('file')}:{props.get('line', 0)}")
                        res = RetrievalResult(
                            entity_id=str(row["entity_id"]),
                            label=str(row.get("label", "")),
                            title=str(row.get("name", row["entity_id"])),
                            snippet=redact_text(str(props.get("description") or row.get("embedding_text") or ""))[:450],
                            score=round(float(row.get("score", 0.0)), 4),
                            sources=["vector:neo4j"],
                            severity=str(row["severity"]) if row.get("severity") else None,
                            file=str(row["file"]) if row.get("file") else None,
                            evidence=ev,
                            metadata={k: v for k, v in props.items() if isinstance(v, (str, int, float, bool))},
                        )
                        res.evidence_quality = _evidence_quality_score(res)
                        results.append(res)
                    return results
            except Neo4jConnectionError as exc:
                self._neo4j_skip_until = time.monotonic() + 30.0
                logger.warning("Neo4j vector search unavailable, using in-process vector index: %s", exc)

        # In-process exact cosine similarity over the real Sentence Transformer vectors
        docs = self._vectors.get((project_id, scan_id), [])
        if not docs:
            # Lazily compute embeddings once if the graph is already registered in memory
            graph = self._get_graph(project_id, scan_id)
            if graph is not None and graph.number_of_nodes() > 0:
                self.register_graph(project_id, scan_id, graph, compute_embeddings=True)
                docs = self._vectors.get((project_id, scan_id), [])
        if not docs:
            return []
        sims = self.embeddings.cosine_similarity_matrix(q_vec, [d.vector for d in docs])
        ranked = sorted(zip(sims, docs), key=lambda x: x[0], reverse=True)[:top_k]
        results = []
        for sim, doc in ranked:
            res = RetrievalResult(
                entity_id=doc.entity_id,
                label=doc.label,
                title=doc.name,
                snippet=doc.text[:450],
                score=round(float(sim), 4),
                sources=["vector:local"],
                severity=doc.severity,
                file=doc.file,
                evidence=list(doc.evidence or []),
                metadata=dict(doc.metadata or {}),
            )
            res.evidence_quality = _evidence_quality_score(res)
            results.append(res)
        return results

    def hybrid_retrieve(
        self,
        project_id: str,
        scan_id: str,
        query: str,
        top_k: int = 8,
        max_depth: int = 2,
        rrf_k: int = 60,
    ) -> List[RetrievalResult]:
        """Reciprocal Rank Fusion (RRF) combining graph and vector retrieval."""
        pool_k = max(top_k * 2, 16)
        graph_hits = self.graph_retrieve(project_id, scan_id, query, top_k=pool_k, max_depth=max_depth)
        vector_hits = self.vector_retrieve(project_id, scan_id, query, top_k=pool_k)

        fused_scores: Dict[str, float] = defaultdict(float)
        merged: Dict[str, RetrievalResult] = {}

        for rank, item in enumerate(graph_hits, start=1):
            fused_scores[item.entity_id] += 1.0 / (rrf_k + rank)
            if item.entity_id not in merged:
                merged[item.entity_id] = item.model_copy(deep=True)
            else:
                existing = merged[item.entity_id]
                existing.sources = list(dict.fromkeys(existing.sources + item.sources))
                existing.graph_paths = list(existing.graph_paths + item.graph_paths)[:3]
                existing.evidence = list(dict.fromkeys(existing.evidence + item.evidence))[:5]

        for rank, item in enumerate(vector_hits, start=1):
            fused_scores[item.entity_id] += 1.0 / (rrf_k + rank)
            if item.entity_id not in merged:
                merged[item.entity_id] = item.model_copy(deep=True)
            else:
                existing = merged[item.entity_id]
                existing.sources = list(dict.fromkeys(existing.sources + item.sources))
                existing.evidence = list(dict.fromkeys(existing.evidence + item.evidence))[:5]

        final: List[RetrievalResult] = []
        for eid, rrf_score in fused_scores.items():
            item = merged[eid]
            item.evidence_quality = _evidence_quality_score(item)
            # Combine RRF relevance with small evidence-quality tie-breaker
            item.score = round(rrf_score * (1.0 + 0.15 * item.evidence_quality), 6)
            final.append(item)

        final.sort(key=lambda x: x.score, reverse=True)
        return final[:top_k]

    def search(
        self,
        project_id: str,
        scan_id: str,
        query: str,
        mode: RetrievalMode = "hybrid",
        top_k: int = 8,
        max_depth: int = 2,
        severity_filter: Optional[Sequence[str]] = None,
        entity_type_filter: Optional[Sequence[str]] = None,
    ) -> Tuple[List[RetrievalResult], float]:
        t0 = time.perf_counter()
        pool_k = top_k * 3 if (severity_filter or entity_type_filter) else top_k
        if mode == "graph":
            results = self.graph_retrieve(project_id, scan_id, query, top_k=pool_k, max_depth=max_depth)
        elif mode == "vector":
            results = self.vector_retrieve(project_id, scan_id, query, top_k=pool_k)
        else:
            results = self.hybrid_retrieve(project_id, scan_id, query, top_k=pool_k, max_depth=max_depth)

        # Apply optional severity / entity filters
        if severity_filter:
            allowed_sev = {s.lower() for s in severity_filter}
            results = [r for r in results if (r.severity or "").lower() in allowed_sev]
        if entity_type_filter:
            allowed_lbl = {l.lower() for l in entity_type_filter}
            results = [r for r in results if r.label.lower() in allowed_lbl]

        # Deduplicate equivalent vulnerabilities by (rule_id, file, line, title)
        deduped: List[RetrievalResult] = []
        seen_fp: set[str] = set()
        for r in results:
            fp = f"{r.label}|{r.metadata.get('rule_id','')}|{r.file or ''}|{r.metadata.get('line',0)}|{r.title.lower()}"
            if fp in seen_fp:
                continue
            seen_fp.add(fp)
            deduped.append(r)
            if len(deduped) >= top_k:
                break

        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        return deduped, latency_ms
