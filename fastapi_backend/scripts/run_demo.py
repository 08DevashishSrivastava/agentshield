"""One-command end-to-end demo running the full AgentShield GraphRAG pipeline."""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fastapi_backend.config import get_settings
from fastapi_backend.service import AppServices


def main() -> None:
    settings = get_settings()
    services = AppServices(settings)
    target = str((Path(settings.agentshield_root) / "examples" / "vulnerable").resolve())
    question = "Which MCP servers and agents have excessive permissions or critical security risks?"

    print("=== AgentShield GraphRAG End-to-End Pipeline Demo ===")
    print(f"Target path : {target}")
    print(f"Neo4j URI   : {settings.neo4j_uri}")
    print(f"Embeddings  : {settings.embedding_model} ({settings.embedding_device})")
    print(f"LLM provider: {settings.llm_provider}")
    print()

    result = services.run_pipeline(
        project_id="demo-vulnerable",
        target_path=target,
        question=question,
        retrieval_mode="hybrid",
        top_k=8,
        max_depth=4,
    )

    print(f"[1] Scan ID                 : {result.scan.scan_id}")
    print(f"    Exit code               : {result.scan.exit_code}")
    print(f"    AgentShield Score/Grade : {result.agentshield_score_unchanged}/100 ({result.agentshield_grade_unchanged}) [UNCHANGED]")
    print(f"    Findings / Files        : {result.scan.total_findings} findings across {result.scan.files_scanned} files")
    print(f"[2] Knowledge Graph         : {result.graph.nodes_created_or_merged} nodes, {result.graph.edges_created_or_merged} edges")
    print(f"    Neo4j persisted         : {result.graph.neo4j_persisted}")
    print(f"    Embeddings indexed      : {result.graph.embeddings_indexed}")
    print(f"    Node counts             : {json.dumps(result.graph.node_counts_by_label)}")
    print(f"[3] Multi-Hop Detections    : {result.multi_hop_count}")
    print(f"[4] Correlated Risks        : {result.correlated_risk_count} (Overall heuristic graph risk: {result.overall_graph_risk_score}/100)")
    if result.answer:
        print(f"[5] GraphRAG Answer ({result.answer.provider_used}, fallback={result.answer.deterministic_fallback}):")
        print(result.answer.security_explanation)
        print(f"    Retrieved count         : {result.answer.retrieved_count}")
        print(f"    Supporting evidence     : {len(result.answer.supporting_evidence)} items")
        print(f"    Recommendations         : {len(result.answer.recommendations)} items")
    print(f"\nTotal pipeline execution time: {result.execution_ms} ms")

    out_path = BACKEND_DIR / "data" / "demo_output.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    print(f"Saved full JSON output to: {out_path}")


if __name__ == "__main__":
    main()
