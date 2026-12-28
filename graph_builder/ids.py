"""Deterministic, collision-resistant entity ID generator for idempotent ingestion."""

from __future__ import annotations

import hashlib


def make_entity_id(project_id: str, scan_id: str, kind: str, key: str) -> str:
    """Create a stable entity ID scoped to project and scan."""
    normalized_key = key.strip().lower().replace("\\", "/")
    digest = hashlib.sha256(
        f"{project_id}|{scan_id}|{kind}|{normalized_key}".encode("utf-8")
    ).hexdigest()[:16]
    return f"{kind.lower()}:{digest}"
