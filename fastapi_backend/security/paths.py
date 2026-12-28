"""Path validation to restrict scan targets to authorized directories."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable


class PathValidationError(ValueError):
    """Raised when a scan or import path violates authorized directory policies."""


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def validate_scan_path(raw_path: str, allowed_roots: Iterable[Path], *, must_exist: bool = True) -> Path:
    """Resolve and validate a path is within authorized directories.

    Rejects null bytes, path traversal escaping allowed roots, and symlink escapes.
    """
    if not raw_path or not raw_path.strip():
        raise PathValidationError("Scan path must not be empty.")
    if "\x00" in raw_path:
        raise PathValidationError("Scan path contains invalid null byte.")

    roots = [r.resolve() for r in allowed_roots]
    if not roots:
        raise PathValidationError("No authorized scan roots are configured.")

    candidate = Path(raw_path)
    if not candidate.is_absolute():
        # Attempt to resolve relative to each authorized root if it exists there
        for root in roots:
            joined = (root / candidate).resolve()
            if _is_within(joined, root) and (not must_exist or joined.exists()):
                return joined
        # Fall back to workspace CWD resolution before enforcing containment
        resolved = candidate.resolve()
    else:
        resolved = candidate.resolve()

    if not any(_is_within(resolved, root) for root in roots):
        raise PathValidationError(
            f"Access denied: path '{raw_path}' is outside authorized scan roots."
        )

    if must_exist and not resolved.exists():
        raise PathValidationError(f"Scan path does not exist: '{resolved}'.")

    return resolved
