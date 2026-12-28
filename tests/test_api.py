"""FastAPI endpoint tests covering the complete API surface."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from fastapi_backend.config import Settings
from fastapi_backend.main import create_app


def test_api_end_to_end_flow(tmp_path: Path) -> None:
    settings = Settings(
        neo4j_uri="bolt://127.0.0.1:17687",
        neo4j_connection_timeout=1,
        neo4j_auto_init_schema=False,
        llm_provider="none",
        data_dir=str(tmp_path / "data"),
    )
    app = create_app(settings)
    target = str((Path(settings.agentshield_root) / "examples" / "vulnerable").resolve())

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        ready = client.get("/ready")
        assert ready.status_code == 200
        assert ready.json()["scanner"]["available"] is True

        # 1. Run scan
        r_scan = client.post("/api/v1/scans", json={"project_id": "api-proj", "target_path": target})
        assert r_scan.status_code == 200
        scan_id = r_scan.json()["scan_id"]

        # 2. List & Latest scan endpoints + strict validation
        r_list = client.get("/api/v1/scans", params={"project_id": "api-proj"})
        assert r_list.status_code == 200
        assert r_list.json()["total"] == 1
        r_latest = client.get("/api/v1/scans/latest", params={"project_id": "api-proj"})
        assert r_latest.status_code == 200
        assert r_latest.json()["scan_id"] == scan_id
        # Invalid scan ID format -> HTTP 422
        assert client.get("/api/v1/scans/bad..id", params={"project_id": "api-proj"}).status_code == 422
        # Fetch scan
        assert client.get(f"/api/v1/scans/{scan_id}", params={"project_id": "api-proj"}).status_code == 200
        assert client.get(f"/api/v1/scans/{scan_id}", params={"project_id": "wrong-proj"}).status_code == 404

        # 3. Build graph (skip embeddings here for fast API test; tested in test_retrieval_and_qa)
        r_graph = client.post(
            "/api/v1/graphs/build",
            json={"project_id": "api-proj", "scan_id": scan_id, "index_embeddings": False},
        )
        assert r_graph.status_code == 200
        assert r_graph.json()["nodes_created_or_merged"] > 0

        # 4. Graph summary
        r_sum = client.get(f"/api/v1/graphs/{scan_id}/summary", params={"project_id": "api-proj"})
        assert r_sum.status_code == 200
        assert r_sum.json()["total_edges"] > 0

        # 5. Multi-hop analysis
        r_mh = client.post(
            "/api/v1/analysis/multi-hop",
            json={"project_id": "api-proj", "scan_id": scan_id, "max_depth": 4},
        )
        assert r_mh.status_code == 200
        assert r_mh.json()["total_detected"] > 0

        # 6. Correlation
        r_corr = client.post(
            "/api/v1/analysis/correlate",
            json={"project_id": "api-proj", "scan_id": scan_id, "persist_to_neo4j": False},
        )
        assert r_corr.status_code == 200
        assert r_corr.json()["total_correlated_risks"] > 0

        # 7. Risks list
        r_risks = client.get(f"/api/v1/risks/{scan_id}", params={"project_id": "api-proj"})
        assert r_risks.status_code == 200
        assert r_risks.json()["total"] > 0

        # 8. Graph retrieval search
        r_search = client.post(
            "/api/v1/retrieval/search",
            json={"project_id": "api-proj", "scan_id": scan_id, "query": "mcp shell runner", "mode": "graph", "top_k": 5},
        )
        assert r_search.status_code == 200
        assert len(r_search.json()["results"]) > 0

        # 9. GraphRAG QA
        r_qa = client.post(
            "/api/v1/graphrag/query",
            json={"project_id": "api-proj", "scan_id": scan_id, "question": "Which hooks expose SSH keys?", "mode": "graph"},
        )
        assert r_qa.status_code == 200
        assert r_qa.json()["deterministic_fallback"] is True

        # 10. Invalid path rejected
        r_bad = client.post("/api/v1/scans", json={"project_id": "api-proj", "target_path": "C:/Windows/System32"})
        assert r_bad.status_code == 403
