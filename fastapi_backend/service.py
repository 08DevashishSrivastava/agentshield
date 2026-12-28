"""Shared application service orchestrating scanning, graph building, analysis, retrieval, and GraphRAG."""

from __future__ import annotations

import logging
import time
from typing import Dict, List, Optional, Tuple

from multi_hop_analysis import MultiHopAnalyzer
from vulnerability_correlation import VulnerabilityCorrelationEngine
from fastapi_backend.config import Settings
from neo4j_database import GraphRepository, Neo4jClient, Neo4jConnectionError
from graph_builder import BuiltGraph, KnowledgeGraphBuilder
from scanner_integration import AgentShieldScannerRunner, ScanStore
from graphrag_engine import GraphRAGQAService
from embedding_engine import EmbeddingService
from hybrid_retrieval import HybridRetrievalEngine
from fastapi_backend.schemas.models import (
    CorrelatedRisk,
    GraphBuildResponse,
    GraphRAGAnswer,
    GraphSummaryResponse,
    MultiHopFinding,
    PipelineResponse,
    RetrievalMode,
    RetrievalResult,
    ScanRecord,
)

logger = logging.getLogger(__name__)


class AppServices:
    """Dependency container holding all backend services."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.scanner = AgentShieldScannerRunner(settings)
        self.scan_store = ScanStore(settings.data_dir)
        self.neo4j = Neo4jClient(settings)
        self.repository = GraphRepository(self.neo4j)
        self.graph_builder = KnowledgeGraphBuilder()
        self.multi_hop = MultiHopAnalyzer()
        self.correlator = VulnerabilityCorrelationEngine(settings)
        self.embeddings = EmbeddingService(settings)
        self.retrieval = HybridRetrievalEngine(self.embeddings, self.repository)
        self.qa = GraphRAGQAService(settings)
        # In-process caches keyed strictly by (project_id, scan_id)
        self._built_graphs: Dict[Tuple[str, str], BuiltGraph] = {}
        self._multi_hop_cache: Dict[Tuple[str, str], List[MultiHopFinding]] = {}
        self._risks_cache: Dict[Tuple[str, str], List[CorrelatedRisk]] = {}

    def build_graph(
        self,
        *,
        project_id: str,
        scan_id: str,
        include_config_files: bool = True,
        index_embeddings: bool = True,
    ) -> GraphBuildResponse:
        record = self.scan_store.get(scan_id, project_id=project_id)
        if record is None or record.report is None:
            raise KeyError(f"Scan '{scan_id}' not found for project '{project_id}'.")

        built = self.graph_builder.build(
            project_id=project_id,
            scan_id=scan_id,
            report=record.report,
            target_path=record.target_path,
            include_config_files=include_config_files,
        )
        key = (project_id, scan_id)
        self._built_graphs[key] = built

        neo4j_persisted = False
        vector_index_ready = False
        storage_mode = "in_memory_dev"
        warnings = list(built.warnings)
        try:
            if self.settings.neo4j_auto_init_schema:
                self.neo4j.initialize_schema()
            self.repository.save_scan_record(
                scan_id=scan_id,
                project_id=project_id,
                target_path=record.target_path,
                metadata={
                    "timestamp": record.created_at,
                    "grade": record.grade,
                    "agentshield_score": record.agentshield_score,
                    "total_findings": record.total_findings,
                    "files_scanned": record.files_scanned,
                    "exit_code": record.exit_code,
                },
            )
            self.repository.upsert_graph(built.nodes, built.edges)
            neo4j_persisted = True
            storage_mode = "neo4j"
        except Neo4jConnectionError as exc:
            if not self.settings.allow_in_memory_fallback:
                raise
            warnings.append(f"Neo4j unavailable ({exc}); running in explicit in_memory_dev mode.")
            logger.warning("Neo4j unavailable during graph build: %s", exc)

        nx_graph = built.to_networkx()
        emb_count = self.retrieval.register_graph(
            project_id,
            scan_id,
            nx_graph,
            nodes=built.nodes,
            compute_embeddings=index_embeddings,
        )
        embeddings_storage = "none"
        if emb_count > 0:
            if neo4j_persisted:
                vi = self.neo4j.vector_index_status()
                vector_index_ready = bool(vi.get("available"))
                embeddings_storage = "neo4j_vector_index" if vector_index_ready else "in_memory"
            else:
                embeddings_storage = "in_memory"

        record.graph_built = True
        record.embeddings_indexed = emb_count > 0
        self.scan_store.save(record)

        return GraphBuildResponse(
            project_id=project_id,
            scan_id=scan_id,
            nodes_created_or_merged=len(built.nodes),
            edges_created_or_merged=len(built.edges),
            node_counts_by_label=built.node_counts_by_label(),
            edge_counts_by_type=built.edge_counts_by_type(),
            ingestion_stats=built.ingestion_stats,
            embeddings_indexed=emb_count,
            embeddings_storage=embeddings_storage,  # type: ignore[arg-type]
            vector_index_ready=vector_index_ready,
            neo4j_persisted=neo4j_persisted,
            storage_mode=storage_mode,  # type: ignore[arg-type]
            warnings=warnings,
        )

    def get_graph_summary(self, *, project_id: str, scan_id: str) -> GraphSummaryResponse:
        record = self.scan_store.get(scan_id, project_id=project_id)
        if record is None:
            raise KeyError(f"Scan '{scan_id}' not found for project '{project_id}'.")

        try:
            summary = self.repository.get_summary(project_id, scan_id)
            if summary["total_nodes"] > 0:
                return GraphSummaryResponse(
                    project_id=project_id,
                    scan_id=scan_id,
                    agentshield_score=record.agentshield_score,
                    agentshield_grade=record.grade,
                    storage_mode="neo4j",
                    neo4j_persisted=True,
                    **summary,
                )
        except Neo4jConnectionError:
            pass

        built = self._built_graphs.get((project_id, scan_id))
        if built is None:
            raise KeyError(f"Graph for scan '{scan_id}' has not been built yet.")

        active_cfgs = sum(
            1 for n in built.nodes
            if n.label.value == "ConfigFile" and n.properties.get("is_active_runtime") is True
        )
        doc_cfgs = sum(
            1 for n in built.nodes
            if n.label.value == "ConfigFile" and n.properties.get("is_active_runtime") is False
        )
        return GraphSummaryResponse(
            project_id=project_id,
            scan_id=scan_id,
            total_nodes=len(built.nodes),
            total_edges=len(built.edges),
            node_counts_by_label=built.node_counts_by_label(),
            edge_counts_by_type=built.edge_counts_by_type(),
            active_runtime_configs=active_cfgs,
            template_or_doc_configs=doc_cfgs,
            agentshield_score=record.agentshield_score,
            agentshield_grade=record.grade,
            storage_mode="in_memory_dev",
            neo4j_persisted=False,
        )

    def _ensure_nx_graph(self, project_id: str, scan_id: str):
        key = (project_id, scan_id)
        built = self._built_graphs.get(key)
        if built is not None:
            return built.to_networkx()
        nx_g = self.retrieval._get_graph(project_id, scan_id)
        if nx_g is not None:
            return nx_g
        raise KeyError(f"Graph for scan '{scan_id}' (project '{project_id}') is not built.")

    def run_multi_hop(
        self,
        *,
        project_id: str,
        scan_id: str,
        max_depth: int = 4,
        max_results: int = 100,
    ) -> Tuple[List[MultiHopFinding], float, bool]:
        nx_g = self._ensure_nx_graph(project_id, scan_id)
        bounded_depth = min(max_depth, self.settings.max_traversal_depth)
        bounded_results = min(max_results, self.settings.max_analysis_results)
        findings, elapsed_ms, truncated = self.multi_hop.analyze(
            nx_g,
            project_id=project_id,
            scan_id=scan_id,
            max_depth=bounded_depth,
            max_results=bounded_results,
            timeout_seconds=self.settings.analysis_timeout_seconds,
        )
        self._multi_hop_cache[(project_id, scan_id)] = findings
        return findings, elapsed_ms, truncated

    def run_correlation(
        self,
        *,
        project_id: str,
        scan_id: str,
        max_depth: int = 4,
        max_results: int = 100,
        persist_to_neo4j: bool = True,
    ) -> Tuple[List[CorrelatedRisk], float, float, ScanRecord]:
        record = self.scan_store.get(scan_id, project_id=project_id)
        if record is None:
            raise KeyError(f"Scan '{scan_id}' not found for project '{project_id}'.")
        nx_g = self._ensure_nx_graph(project_id, scan_id)
        key = (project_id, scan_id)
        mh = self._multi_hop_cache.get(key)
        if mh is None:
            mh, _, _ = self.run_multi_hop(
                project_id=project_id, scan_id=scan_id, max_depth=max_depth, max_results=max_results
            )
        risks, overall_score, elapsed_ms = self.correlator.correlate(
            nx_g,
            mh,
            project_id=project_id,
            scan_id=scan_id,
            max_results=min(max_results, self.settings.max_analysis_results),
        )
        self._risks_cache[key] = risks

        if persist_to_neo4j and risks:
            try:
                self.repository.persist_correlated_risks(risks)
            except Neo4jConnectionError as exc:
                logger.warning("Could not persist CorrelatedRisk nodes to Neo4j: %s", exc)
        return risks, overall_score, elapsed_ms, record

    def get_risks(self, *, project_id: str, scan_id: str) -> List[CorrelatedRisk]:
        key = (project_id, scan_id)
        if key not in self._risks_cache:
            # Automatically compute if graph exists
            if key in self._built_graphs:
                risks, _, _, _ = self.run_correlation(project_id=project_id, scan_id=scan_id, persist_to_neo4j=False)
                return risks
            return []
        return self._risks_cache[key]

    def search(
        self,
        *,
        project_id: str,
        scan_id: str,
        query: str,
        mode: RetrievalMode = "hybrid",
        top_k: int = 8,
        max_depth: int = 3,
        severity_filter: Optional[List[str]] = None,
        entity_type_filter: Optional[List[str]] = None,
    ) -> Tuple[List[RetrievalResult], float]:
        return self.retrieval.search(
            project_id=project_id,
            scan_id=scan_id,
            query=query,
            mode=mode,
            top_k=top_k,
            max_depth=max_depth,
            severity_filter=severity_filter,
            entity_type_filter=entity_type_filter,
        )

    def answer_question(
        self,
        *,
        project_id: str,
        scan_id: str,
        question: str,
        mode: RetrievalMode = "hybrid",
        top_k: int = 8,
        max_depth: int = 3,
    ) -> GraphRAGAnswer:
        results, _ = self.search(
            project_id=project_id,
            scan_id=scan_id,
            query=question,
            mode=mode,
            top_k=top_k,
            max_depth=max_depth,
        )
        nx_g = None
        try:
            nx_g = self._ensure_nx_graph(project_id, scan_id)
        except KeyError:
            pass
        return self.qa.answer(
            project_id=project_id,
            scan_id=scan_id,
            question=question,
            mode=mode,
            retrieved=results,
            graph=nx_g,
        )

    def run_pipeline(
        self,
        *,
        project_id: str,
        target_path: str,
        question: Optional[str] = None,
        retrieval_mode: RetrievalMode = "hybrid",
        top_k: int = 8,
        max_depth: int = 4,
    ) -> PipelineResponse:
        t0 = time.perf_counter()
        record = self.scanner.run_scan(project_id=project_id, target_path=target_path)
        self.scan_store.save(record)

        graph_res = self.build_graph(
            project_id=project_id,
            scan_id=record.scan_id,
            include_config_files=True,
            index_embeddings=True,
        )
        mh_findings, _, _ = self.run_multi_hop(
            project_id=project_id, scan_id=record.scan_id, max_depth=max_depth
        )
        risks, overall_score, _, record = self.run_correlation(
            project_id=project_id, scan_id=record.scan_id, max_depth=max_depth
        )

        ans: Optional[GraphRAGAnswer] = None
        if question:
            ans = self.answer_question(
                project_id=project_id,
                scan_id=record.scan_id,
                question=question,
                mode=retrieval_mode,
                top_k=top_k,
                max_depth=min(max_depth, 3),
            )

        stage_status = {
            "scanning": "ok",
            "graph_persistence": "neo4j" if graph_res.neo4j_persisted else "in_memory_dev",
            "embedding_indexing": graph_res.embeddings_storage,
            "multi_hop_detection": f"ok ({len(mh_findings)} detected)",
            "correlation": f"ok ({len(risks)} correlated)",
            "llm_generation": (ans.generation_mode if ans else "skipped"),
        }
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        return PipelineResponse(
            scan=self.scan_store.to_summary(record, page=1, page_size=25),
            graph=graph_res,
            multi_hop_count=len(mh_findings),
            correlated_risk_count=len(risks),
            overall_graph_risk_score=overall_score,
            agentshield_score_unchanged=record.agentshield_score,
            agentshield_grade_unchanged=record.grade,
            answer=ans,
            stage_status=stage_status,
            execution_ms=elapsed_ms,
        )
