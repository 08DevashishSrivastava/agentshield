"""Subprocess wrapper around the existing AgentShield TypeScript CLI scanner."""

from __future__ import annotations

import json
import logging
import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from pydantic import ValidationError

from fastapi_backend.config import Settings
from fastapi_backend.schemas.models import AgentShieldReport, ScanRecord
from fastapi_backend.security.paths import validate_scan_path
from fastapi_backend.security.redaction import redact_secrets

logger = logging.getLogger(__name__)


class AgentShieldScannerError(RuntimeError):
    """Raised when the AgentShield CLI cannot execute or returns invalid output."""


def sanitize_report_dict(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Redact plaintext secrets inside a parsed AgentShield report before storage."""
    sanitized = dict(raw)
    findings = []
    for item in raw.get("findings", []) or []:
        f = dict(item)
        if f.get("evidence"):
            f["evidence"] = redact_secrets(str(f["evidence"]))
        if f.get("description"):
            f["description"] = redact_secrets(str(f["description"]))
        if isinstance(f.get("fix"), dict):
            fix = dict(f["fix"])
            if fix.get("before"):
                fix["before"] = redact_secrets(str(fix["before"]))
            if fix.get("after"):
                fix["after"] = redact_secrets(str(fix["after"]))
            f["fix"] = fix
        findings.append(f)
    sanitized["findings"] = findings
    return sanitized


def parse_report_dict(raw: Dict[str, Any]) -> AgentShieldReport:
    """Validate and redact an AgentShield JSON report."""
    if not isinstance(raw, dict):
        raise AgentShieldScannerError("Report payload must be a JSON object.")
    sanitized = sanitize_report_dict(raw)
    try:
        return AgentShieldReport.model_validate(sanitized)
    except ValidationError as exc:
        raise AgentShieldScannerError(f"Invalid AgentShield JSON report schema: {exc}") from exc


class AgentShieldScannerRunner:
    """Executes the existing AgentShield Node CLI safely without a shell."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def health(self) -> Dict[str, Any]:
        entrypoint = self.settings.scanner_entrypoint()
        return {
            "available": entrypoint.is_file(),
            "entrypoint": str(entrypoint),
            "node_binary": self.settings.node_binary,
        }

    def run_scan(
        self,
        project_id: str,
        target_path: str,
        *,
        timeout_seconds: Optional[int] = None,
    ) -> ScanRecord:
        entrypoint = self.settings.scanner_entrypoint()
        if not entrypoint.is_file():
            raise AgentShieldScannerError(
                f"AgentShield scanner entrypoint not found at '{entrypoint}'. "
                "Run 'npm run build' in agentshield-main first."
            )

        validated_target = validate_scan_path(
            target_path,
            self.settings.resolved_allowed_roots(),
            must_exist=True,
        )
        timeout = timeout_seconds or self.settings.scanner_timeout_seconds
        scan_id = f"scan_{uuid.uuid4().hex[:12]}"

        with tempfile.TemporaryDirectory(prefix="agentshield_") as tmpdir:
            output_file = Path(tmpdir) / "report.json"
            cmd = [
                self.settings.node_binary,
                str(entrypoint),
                "scan",
                "--path",
                str(validated_target),
                "--format",
                "json",
                "--output",
                str(output_file),
            ]
            logger.info("Executing AgentShield scanner for project=%s scan_id=%s", project_id, scan_id)
            try:
                proc = subprocess.run(
                    cmd,
                    shell=False,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=timeout,
                    cwd=str(entrypoint.parent.parent),
                )
            except FileNotFoundError as exc:
                raise AgentShieldScannerError(
                    f"Node.js binary '{self.settings.node_binary}' not found on PATH."
                ) from exc
            except subprocess.TimeoutExpired as exc:
                raise AgentShieldScannerError(
                    f"AgentShield scanner timed out after {timeout}s."
                ) from exc
            except OSError as exc:
                raise AgentShieldScannerError(f"Failed to execute scanner subprocess: {exc}") from exc

            # Exit code 0 = clean; 2 = critical findings reported; 1 = high findings/policy or CLI error.
            # If a valid output file was written, parse it regardless of exit code 1/2.
            if proc.returncode not in (0, 2) and not (proc.returncode == 1 and output_file.is_file() and output_file.stat().st_size > 0):
                stderr_snippet = redact_secrets((proc.stderr or proc.stdout or "").strip()[:600])
                raise AgentShieldScannerError(
                    f"AgentShield scanner failed with exit code {proc.returncode}: {stderr_snippet}"
                )

            raw_text = ""
            if output_file.is_file():
                raw_text = output_file.read_text(encoding="utf-8")
            elif proc.stdout.strip():
                raw_text = proc.stdout.strip()
            else:
                raise AgentShieldScannerError(
                    f"AgentShield scanner exited with code {proc.returncode} but produced no report output."
                )

        try:
            raw_json = json.loads(raw_text.lstrip("\ufeff"))
        except json.JSONDecodeError as exc:
            raise AgentShieldScannerError(f"Scanner produced invalid JSON: {exc}") from exc

        report = parse_report_dict(raw_json)
        return self._build_record(
            scan_id=scan_id,
            project_id=project_id,
            target_path=str(validated_target),
            exit_code=proc.returncode,
            report=report,
        )

    def import_report_file(
        self,
        project_id: str,
        report_path: str,
        source_config_path: Optional[str] = None,
    ) -> ScanRecord:
        validated = validate_scan_path(
            report_path,
            self.settings.resolved_allowed_roots(),
            must_exist=True,
        )
        try:
            text = validated.read_text(encoding="utf-8")
            raw = json.loads(text.lstrip("\ufeff"))
        except (OSError, json.JSONDecodeError) as exc:
            raise AgentShieldScannerError(f"Failed to read or parse report JSON: {exc}") from exc

        target = source_config_path
        if target:
            target = str(
                validate_scan_path(
                    target, self.settings.resolved_allowed_roots(), must_exist=False
                )
            )
        return self.import_report_dict(project_id=project_id, raw_report=raw, source_config_path=target)

    def import_report_dict(
        self,
        project_id: str,
        raw_report: Dict[str, Any],
        source_config_path: Optional[str] = None,
    ) -> ScanRecord:
        report = parse_report_dict(raw_report)
        scan_id = f"scan_{uuid.uuid4().hex[:12]}"
        exit_code = 2 if report.summary.critical > 0 else 0
        target = source_config_path or report.targetPath
        return self._build_record(
            scan_id=scan_id,
            project_id=project_id,
            target_path=target,
            exit_code=exit_code,
            report=report,
        )

    @staticmethod
    def _build_record(
        *,
        scan_id: str,
        project_id: str,
        target_path: str,
        exit_code: int,
        report: AgentShieldReport,
    ) -> ScanRecord:
        severity_counts = {
            "critical": report.summary.critical,
            "high": report.summary.high,
            "medium": report.summary.medium,
            "low": report.summary.low,
            "info": report.summary.info,
        }
        return ScanRecord(
            scan_id=scan_id,
            project_id=project_id,
            target_path=target_path,
            exit_code=exit_code,
            grade=report.score.grade,
            agentshield_score=float(report.score.numericScore),
            total_findings=report.summary.totalFindings,
            severity_counts=severity_counts,
            files_scanned=report.summary.filesScanned,
            defenses_count=len(report.defenses),
            report=report,
        )
