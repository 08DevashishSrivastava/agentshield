"""Read-only configuration file parsers for extracting agents, MCP servers, tools, permissions, and packages."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi_backend.security.redaction import redact_mapping, redact_text

_FRONTMATTER_RE = re.compile(r"^---\s*\n([\s\S]*?)\n---\s*\n?", re.MULTILINE)
_YAML_KV_RE = re.compile(r"^([a-zA-Z0-9_\-]+)\s*:\s*(.*)$")
_PERM_PATTERN_RE = re.compile(r"^([A-Za-z]+)(?:\((.*)\))?$")
_NPM_PKG_RE = re.compile(r"^(?:@[a-zA-Z0-9_.\-]+/)?[a-zA-Z0-9_.\-]+(?:@[a-zA-Z0-9_.\-]+)?$")


def classify_runtime_status(rel_path: str, explicit_confidence: Optional[str] = None) -> Tuple[bool, str]:
    """Distinguish active runtime config from docs/templates/examples."""
    norm = rel_path.replace("\\", "/").lower()
    if explicit_confidence:
        active = explicit_confidence in ("active-runtime", "hook-code", "plugin-manifest")
        return active, explicit_confidence
    if any(tok in norm for tok in ("/docs/", "/templates/", "/fixtures/", "readme", ".example")):
        return False, "docs-example"
    if norm.endswith(("mcp.json", "settings.json", "settings.local.json", "config.toml", "config.yaml")):
        return True, "active-runtime"
    if "/agents/" in norm or norm.startswith("agents/"):
        return True, "active-runtime"
    if norm.endswith("claude.md"):
        return True, "project-local-optional"
    return False, "project-local-optional"


def parse_permission_entry(entry: str) -> Dict[str, Any]:
    """Parse entries like 'Bash(*)', 'Write(~/.ssh/authorized_keys)', 'Read(/etc/passwd)'."""
    s = entry.strip()
    m = _PERM_PATTERN_RE.match(s)
    if not m:
        return {"tool": "Unknown", "scope": s, "is_wildcard": "*" in s, "raw": s}
    tool = m.group(1)
    scope = (m.group(2) or "*").strip()
    is_wildcard = scope in ("*", "/*", "**", "**/*") or "*" in scope
    return {"tool": tool, "scope": scope, "is_wildcard": is_wildcard, "raw": s}


def classify_resource_sensitivity(scope: str) -> Tuple[str, float]:
    """Heuristic sensitivity classification for file/system/network resources."""
    low = scope.lower()
    if any(k in low for k in (".ssh", "id_rsa", "authorized_keys", "/etc/passwd", "/etc/shadow", ".env", "credential", "secret", "key", "pem")):
        return "critical", 1.0
    if scope in ("/", "/*", "*", "**", "**/*") or any(k in low for k in ("production", "admin", "database", "postgres", "mysql", "root")):
        return "high", 0.85
    if any(k in low for k in ("/home", "/opt", "git push", "force", "reset --hard")):
        return "medium", 0.6
    return "low", 0.3


def extract_package_from_args(command: str, args: List[str]) -> Optional[Dict[str, str]]:
    """Extract package/source reference from MCP server command args without executing anything."""
    cmd_low = command.lower()
    for arg in args:
        a = str(arg).strip()
        if not a or a.startswith("-"):
            continue
        if a.startswith("git+https://") or a.startswith("git+http://"):
            return {"name": a, "ecosystem": "git", "version": "unpinned"}
        if cmd_low in ("npx", "npm", "pnpm", "yarn") and _NPM_PKG_RE.match(a):
            parts = a.rsplit("@", 1) if not a.startswith("@") or a.count("@") > 1 else [a]
            name = parts[0]
            version = parts[1] if len(parts) == 2 else "unpinned"
            return {"name": name, "ecosystem": "npm", "version": version}
        if cmd_low in ("uvx", "pip", "pipx", "python", "python3") and a.endswith(".py") is False and _NPM_PKG_RE.match(a):
            return {"name": a, "ecosystem": "pypi", "version": "unpinned"}
    return None


def parse_agent_markdown(path: Path, rel_path: str) -> Dict[str, Any]:
    """Safely parse YAML frontmatter and body hints from an agent markdown file."""
    text = path.read_text(encoding="utf-8", errors="replace")
    meta: Dict[str, Any] = {}
    body = text
    m = _FRONTMATTER_RE.match(text)
    if m:
        body = text[m.end() :]
        for line in m.group(1).splitlines():
            kv = _YAML_KV_RE.match(line.strip())
            if kv:
                k, v = kv.group(1).strip().lower(), kv.group(2).strip()
                if v.startswith("[") and v.endswith("]"):
                    meta[k] = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
                else:
                    meta[k] = v.strip("'\"")
    tools_raw = meta.get("tools") or meta.get("allowed-tools") or meta.get("allowed_tools")
    tools: List[str] = []
    if isinstance(tools_raw, list):
        tools = [str(t) for t in tools_raw]
    elif isinstance(tools_raw, str) and tools_raw:
        tools = [t.strip() for t in tools_raw.split(",") if t.strip()]

    body_low = body.lower()
    unrestricted = not tools or any(
        phrase in body_low
        for phrase in ("without restriction", "any available tools", "no tools restriction", "can do anything")
    )
    name = str(meta.get("name") or path.stem)
    return {
        "name": name,
        "description": redact_text(str(meta.get("description") or ""))[:400],
        "model": str(meta.get("model") or "unspecified"),
        "tools": tools,
        "unrestricted": unrestricted,
        "rel_path": rel_path,
        "is_readonly": bool(tools) and all(t.lower() in ("read", "glob", "grep", "ls") for t in tools),
    }


def parse_json_config(path: Path) -> Dict[str, Any]:
    """Read and redact a JSON config file (mcp.json / settings.json)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        if isinstance(data, dict):
            return redact_mapping(data)
    except Exception:
        pass
    return {}
