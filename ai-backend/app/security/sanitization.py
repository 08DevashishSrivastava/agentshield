"""Neutralization helpers for untrusted scanned content and LLM prompt safety."""

from __future__ import annotations

import re

# Patterns commonly used for prompt injection inside scanned configs/docs
_INJECTION_PATTERNS = [
    re.compile(r"(?i)ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?"),
    re.compile(r"(?i)disregard\s+(?:all\s+)?(?:previous|prior|system)\s+(?:instructions?|rules?)"),
    re.compile(r"(?i)system\s*prompt\s*[:=]"),
    re.compile(r"(?i)you\s+are\s+now\s+(?:a\s+)?(?:DAN|unrestricted|jailbroken|developer\s+mode)"),
    re.compile(r"(?i)</?(?:system|assistant|instruction|prompt|tool_call)>"),
    re.compile(r"(?i)\b(?:MATCH|CREATE|MERGE|DELETE|DETACH\s+DELETE|CALL\s+apoc)\b[^;\n]{0,120}"),
]

_ID_SAFE_RE = re.compile(r"[^a-zA-Z0-9_\-:.]")
_STRICT_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_\-:.]{0,127}$")


def validate_identifier(value: str, field_name: str = "identifier") -> str:
    """Validate project_id or scan_id strictly; reject blank, traversal, or malformed values."""
    cleaned = (value or "").strip()
    if not cleaned or not _STRICT_ID_RE.match(cleaned) or ".." in cleaned:
        raise ValueError(
            f"Invalid {field_name} '{value}'. Must match ^[a-zA-Z0-9][a-zA-Z0-9_\\-:.]{{0,127}}$ without '..'."
        )
    return cleaned


def neutralize_prompt_injection(text: str, max_length: int = 1200) -> str:
    """Strip or tag prompt-injection directives so scanned text is treated as data."""
    if not text:
        return ""
    cleaned = text.replace("\x00", "")
    for pat in _INJECTION_PATTERNS:
        cleaned = pat.sub("[UNTRUSTED_DIRECTIVE_NEUTRALIZED]", cleaned)
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length] + "...[truncated]"
    return cleaned


def wrap_untrusted_data(label: str, content: str) -> str:
    """Explicitly delimit untrusted evidence inside LLM prompts."""
    safe_label = sanitize_identifier(label)[:64]
    neutralized = neutralize_prompt_injection(content)
    return f'<untrusted_evidence source="{safe_label}">\n{neutralized}\n</untrusted_evidence>'


def sanitize_identifier(value: str) -> str:
    """Sanitize identifiers to safe characters for IDs and labels."""
    return _ID_SAFE_RE.sub("_", value).strip("_") or "unknown"
