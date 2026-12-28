"""Tests for knowledge graph builder, deduplication, multi-hop analysis, correlation, and isolation."""

from __future__ import annotations

from pathlib import Path

from multi_hop_analysis import MultiHopAnalyzer
from vulnerability_correlation import VulnerabilityCorrelationEngine
from fastapi_backend.config import Settings
from graph_builder import KnowledgeGraphBuilder
from scanner_integration import AgentShieldScannerRunner
from fastapi_backend.schemas.models import NodeLabel

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "fastapi_backend"


def test_graph_builder_and_idempotent_ids() -> None:
    settings = Settings(neo4j_auto_init_schema=False)
    runner = AgentShieldScannerRunner(settings)
    target = Path(settings.agentshield_root) / "examples" / "vulnerable"
    record = runner.run_scan(project_id="proj-a", target_path=str(target))
    assert record.report is not None

    builder = KnowledgeGraphBuilder()
    g1 = builder.build(project_id="proj-a", scan_id=record.scan_id, report=record.report, target_path=str(target))
    g2 = builder.build(project_id="proj-a", scan_id=record.scan_id, report=record.report, target_path=str(target))

    assert {n.entity_id for n in g1.nodes} == {n.entity_id for n in g2.nodes}
    assert len(g1.nodes) == len(g2.nodes)
    assert len(g1.edges) == len(g2.edges)

    labels = {n.label for n in g1.nodes}
    for expected in (
        NodeLabel.PROJECT,
        NodeLabel.SCAN,
        NodeLabel.AGENT,
        NodeLabel.MCP_SERVER,
        NodeLabel.PERMISSION,
        NodeLabel.VULNERABILITY,
        NodeLabel.CONFIG_FILE,
        NodeLabel.EVIDENCE,
    ):
        assert expected in labels


def test_multi_hop_and_correlation_detect_policy_conflict_and_preserve_score() -> None:
    settings = Settings(neo4j_auto_init_schema=False)
    runner = AgentShieldScannerRunner(settings)
    target = BACKEND_DIR / "fixtures" / "policy_conflict"
    record = runner.run_scan(project_id="proj-conflict", target_path=str(target))
    assert record.report is not None
    orig_score = record.agentshield_score

    built = KnowledgeGraphBuilder().build(
        project_id="proj-conflict",
        scan_id=record.scan_id,
        report=record.report,
        target_path=str(target),
    )
    nx_g = built.to_networkx()
    mh, _, _ = MultiHopAnalyzer().analyze(nx_g, project_id="proj-conflict", scan_id=record.scan_id)
    det_types = {f.detection_type for f in mh}
    assert "excessive_permission_exposure" in det_types
    assert "security_policy_conflict" in det_types
    assert "shared_vulnerable_mcp_server" in det_types or "sensitive_resource_exposure" in det_types

    risks, overall, _ = VulnerabilityCorrelationEngine(settings).correlate(
        nx_g, mh, project_id="proj-conflict", scan_id=record.scan_id
    )
    assert len(risks) == len(mh)
    assert 0.0 <= overall <= 100.0
    assert record.agentshield_score == orig_score
    assert "Not an ML prediction" in risks[0].score_breakdown.formula_note
