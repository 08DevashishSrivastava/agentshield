"""Persistent JSON file store for scan records and metadata."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Dict, List, Optional

from fastapi_backend.schemas.models import ScanRecord, ScanSummaryResponse
from fastapi_backend.security.sanitization import sanitize_identifier


class ScanStore:
    """Thread-safe scan record store backed by data/scans/{scan_id}.json."""

    def __init__(self, data_dir: str | Path) -> None:
        self.scans_dir = Path(data_dir).resolve() / "scans"
        self.scans_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._cache: Dict[str, ScanRecord] = {}

    def _path_for(self, scan_id: str) -> Path:
        safe_id = sanitize_identifier(scan_id)
        return self.scans_dir / f"{safe_id}.json"

    def save(self, record: ScanRecord) -> ScanRecord:
        with self._lock:
            self._cache[record.scan_id] = record
            self._path_for(record.scan_id).write_text(
                record.model_dump_json(indent=2),
                encoding="utf-8",
            )
        return record

    def get(self, scan_id: str, project_id: Optional[str] = None) -> Optional[ScanRecord]:
        with self._lock:
            record = self._cache.get(scan_id)
            if record is None:
                path = self._path_for(scan_id)
                if path.is_file():
                    record = ScanRecord.model_validate(json.loads(path.read_text(encoding="utf-8")))
                    self._cache[scan_id] = record
        if record is None:
            return None
        if project_id is not None and record.project_id != project_id:
            return None
        return record

    def list_by_project(self, project_id: str) -> List[ScanRecord]:
        results: List[ScanRecord] = []
        for path in self.scans_dir.glob("*.json"):
            try:
                rec = ScanRecord.model_validate(json.loads(path.read_text(encoding="utf-8")))
                if rec.project_id == project_id:
                    results.append(rec)
            except Exception:
                continue
        results.sort(key=lambda r: r.created_at, reverse=True)
        return results

    def to_summary(self, record: ScanRecord, page: int = 1, page_size: int = 50) -> ScanSummaryResponse:
        findings = record.report.findings if record.report else []
        start = max(0, (page - 1) * page_size)
        end = start + page_size
        return ScanSummaryResponse(
            scan_id=record.scan_id,
            project_id=record.project_id,
            target_path=record.target_path,
            created_at=record.created_at,
            exit_code=record.exit_code,
            grade=record.grade,
            agentshield_score=record.agentshield_score,
            total_findings=record.total_findings,
            severity_counts=record.severity_counts,
            files_scanned=record.files_scanned,
            defenses_count=record.defenses_count,
            graph_built=record.graph_built,
            embeddings_indexed=record.embeddings_indexed,
            findings_page=list(findings[start:end]),
            page=page,
            page_size=page_size,
        )
