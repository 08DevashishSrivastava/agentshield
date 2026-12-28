"""Integration tests for the real AgentShield TypeScript CLI scanner."""

from __future__ import annotations

from pathlib import Path

import pytest

from fastapi_backend.config import Settings
from scanner_integration import AgentShieldScannerError, AgentShieldScannerRunner

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "fastapi_backend"


def _settings() -> Settings:
    return Settings(neo4j_auto_init_schema=False)


def test_real_scan_vulnerable_example() -> None:
    settings = _settings()
    runner = AgentShieldScannerRunner(settings)
    target = Path(settings.agentshield_root) / "examples" / "vulnerable"
    record = runner.run_scan(project_id="test-vuln", target_path=str(target))
    assert record.exit_code == 2  # critical findings present
    assert record.total_findings > 0
    assert record.grade == "F"
    assert record.report is not None
    # Verify secret redaction was applied
    blob = record.report.model_dump_json()
    assert "FAKE_KEY_FOR_DEMO_PURPOSES_ONLY" not in blob


def test_real_scan_safe_fixture() -> None:
    settings = _settings()
    runner = AgentShieldScannerRunner(settings)
    target = BACKEND_DIR / "fixtures" / "safe"
    record = runner.run_scan(project_id="test-safe", target_path=str(target))
    assert record.exit_code == 0
    assert record.severity_counts["critical"] == 0
    assert record.report is not None


def test_import_invalid_report_raises() -> None:
    runner = AgentShieldScannerRunner(_settings())
    with pytest.raises(AgentShieldScannerError):
        runner.import_report_dict(project_id="bad", raw_report={"not": "a valid report"})
