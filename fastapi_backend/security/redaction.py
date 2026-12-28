"""Secret redaction applied before storage, logging, and embedding."""

from __future__ import annotations

import re
from typing import Any, Mapping, Tuple

# Ordered from most specific to most generic.
_SECRET_PATTERNS: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    ("ANTHROPIC_KEY", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{12,}\b")),
    ("OPENAI_KEY", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{16,}\b")),
    ("GITHUB_TOKEN", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("AWS_ACCESS_KEY", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{6,}\b")),
    ("SLACK_TOKEN", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}\b")),
    ("GOOGLE_API_KEY", re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}\b")),
    ("PRIVATE_KEY", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----")),
    (
        "CONNECTION_STRING_CREDENTIALS",
        re.compile(r"((?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp)://[^:\s/]+:)([^@\s]+)(@)"),
    ),
    (
        "GENERIC_SECRET_ASSIGNMENT",
        re.compile(
            r"(?i)((?:api[_-]?key|auth[_-]?token|access[_-]?token|secret[_-]?key|password|passwd|client[_-]?secret)"
            r"\s*[:=]\s*['\"]?)([A-Za-z0-9_\-/.+=]{10,})(['\"]?)"
        ),
    ),
)

_SENSITIVE_ENV_KEY_RE = re.compile(
    r"(?i)(secret|token|password|passwd|api[_-]?key|private[_-]?key|credential|auth)"
)


def _is_env_placeholder(value: str) -> bool:
    stripped = value.strip()
    return (
        (stripped.startswith("${") and stripped.endswith("}"))
        or (stripped.startswith("$") and re.fullmatch(r"\$[A-Z0-9_]+", stripped) is not None)
        or stripped.startswith("[REDACTED")
    )


def redact_text(text: str) -> str:
    """Replace sensitive credentials and secrets with [REDACTED:<TYPE>] markers."""
    if not text:
        return text
    result = text
    for label, pattern in _SECRET_PATTERNS:
        if label == "CONNECTION_STRING_CREDENTIALS":
            result = pattern.sub(rf"\1[REDACTED:{label}]\3", result)
        elif label == "GENERIC_SECRET_ASSIGNMENT":
            def _replace_assign(match: re.Match[str]) -> str:
                prefix, secret_val, suffix = match.group(1), match.group(2), match.group(3)
                if _is_env_placeholder(secret_val):
                    return match.group(0)
                return f"{prefix}[REDACTED:{label}]{suffix}"

            result = pattern.sub(_replace_assign, result)
        else:
            result = pattern.sub(f"[REDACTED:{label}]", result)
    return result


def redact_secrets(value: Any) -> Any:
    """Recursively redact secrets from strings, lists, and dicts."""
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, list):
        return [redact_secrets(item) for item in value]
    if isinstance(value, tuple):
        return [redact_secrets(item) for item in value]
    if isinstance(value, Mapping):
        return redact_mapping(value)
    return value


def redact_mapping(mapping: Mapping[str, Any]) -> dict[str, Any]:
    """Redact both secret-like values and values stored under sensitive key names."""
    sanitized: dict[str, Any] = {}
    for k, v in mapping.items():
        key_str = str(k)
        if isinstance(v, str) and _SENSITIVE_ENV_KEY_RE.search(key_str) and not _is_env_placeholder(v):
            sanitized[key_str] = "[REDACTED:SENSITIVE_ENV_VALUE]"
        else:
            sanitized[key_str] = redact_secrets(v)
    return sanitized


def contains_secret(text: str) -> bool:
    """Return True if the text matches any known secret pattern."""
    if not text:
        return False
    return redact_text(text) != text
