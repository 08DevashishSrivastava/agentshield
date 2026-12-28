"""Real retrieval benchmark comparing Graph, Vector, and Hybrid (RRF) on 26 labelled questions."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List

EVAL_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVAL_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fastapi_backend.config import get_settings
from fastapi_backend.schemas.models import RetrievalMode, RetrievalResult
from fastapi_backend.service import AppServices


def is_relevant(result: RetrievalResult, expected_keywords: List[str]) -> bool:
    blob = " ".join(
        [
            result.title,
            result.snippet,
            result.file or "",
            " ".join(result.evidence),
            result.label,
        ]
    ).lower()
    return any(kw.lower() in blob for kw in expected_keywords)


def evaluate_mode(
    services: AppServices,
    project_id: str,
    scan_id: str,
    questions: List[Dict],
    mode: RetrievalMode,
    top_k: int = 5,
) -> Dict:
    precisions: List[float] = []
    recalls: List[float] = []
    rrs: List[float] = []
    latencies: List[float] = []

    for q in questions:
        results, latency_ms = services.search(
            project_id=project_id,
            scan_id=scan_id,
            query=q["query"],
            mode=mode,
            top_k=top_k,
            max_depth=3,
        )
        latencies.append(latency_ms)
        kws = q["expected_keywords"]
        rel_flags = [is_relevant(r, kws) for r in results]
        hits = sum(1 for x in rel_flags if x)
        precisions.append(hits / top_k if top_k else 0.0)
        # Recall@K measured as fraction of expected keyword concepts covered in top-K
        combined = " ".join(
            f"{r.title} {r.snippet} {r.file or ''} {' '.join(r.evidence)} {r.label}"
            for r in results
        ).lower()
        covered = sum(1 for kw in kws if kw.lower() in combined)
        recalls.append(covered / len(kws) if kws else 0.0)
        rr = 0.0
        for rank, flag in enumerate(rel_flags, start=1):
            if flag:
                rr = 1.0 / rank
                break
        rrs.append(rr)

    n = max(1, len(questions))
    return {
        "mode": mode,
        "questions": len(questions),
        "top_k": top_k,
        f"precision_at_{top_k}": round(sum(precisions) / n, 4),
        f"recall_at_{top_k}": round(sum(recalls) / n, 4),
        "mrr": round(sum(rrs) / n, 4),
        "avg_latency_ms": round(sum(latencies) / n, 2),
        "max_latency_ms": round(max(latencies) if latencies else 0.0, 2),
    }


def main() -> None:
    settings = get_settings()
    services = AppServices(settings)
    target = str((Path(settings.agentshield_root) / "examples" / "vulnerable").resolve())
    pipeline = services.run_pipeline(
        project_id="benchmark-vulnerable",
        target_path=target,
        question=None,
        max_depth=4,
    )
    questions = json.loads((EVAL_DIR / "questions.json").read_text(encoding="utf-8"))

    metrics = {}
    for mode in ("graph", "vector", "hybrid"):
        metrics[mode] = evaluate_mode(
            services,
            project_id="benchmark-vulnerable",
            scan_id=pipeline.scan.scan_id,
            questions=questions,
            mode=mode,  # type: ignore[arg-type]
            top_k=5,
        )

    out = {
        "target_path": target,
        "scan_id": pipeline.scan.scan_id,
        "embedding_model": settings.embedding_model,
        "neo4j_persisted": pipeline.graph.neo4j_persisted,
        "total_nodes": pipeline.graph.nodes_created_or_merged,
        "total_edges": pipeline.graph.edges_created_or_merged,
        "embeddings_indexed": pipeline.graph.embeddings_indexed,
        "results": metrics,
    }
    out_path = EVAL_DIR / "benchmark_results.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
