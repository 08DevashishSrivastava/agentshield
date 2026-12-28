"""Application configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List, Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = BACKEND_DIR.parent


def _default_agentshield_root() -> str:
    """Locate the existing TypeScript AgentShield repo containing dist/index.js."""
    candidates = [
        WORKSPACE_ROOT / "agentshield-main",
        WORKSPACE_ROOT,
        Path("/agentshield"),
    ]
    for candidate in candidates:
        if (candidate / "dist" / "index.js").is_file():
            return str(candidate.resolve())
    return str((WORKSPACE_ROOT / "agentshield-main").resolve())


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Server
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "INFO"
    request_timeout_seconds: int = Field(default=60, ge=5, le=300)

    # Scanner integration
    agentshield_root: str = Field(default_factory=_default_agentshield_root)
    node_binary: str = "node"
    scanner_timeout_seconds: int = Field(default=60, ge=5, le=300)
    allowed_scan_roots: str = ""

    # Neo4j
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_username: str = "neo4j"
    neo4j_password: str = "agentshield_dev_password"
    neo4j_database: str = "neo4j"
    neo4j_connection_timeout: int = Field(default=10, ge=1, le=60)
    neo4j_max_connection_pool_size: int = Field(default=20, ge=1, le=100)
    neo4j_max_retries: int = Field(default=2, ge=0, le=5)
    neo4j_auto_init_schema: bool = True
    # Explicit dev-only fallback when Neo4j is unreachable. API responses always label storage_mode.
    allow_in_memory_fallback: bool = True

    # Embeddings
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_device: str = "cpu"
    embedding_dimension: int = 384
    embedding_batch_size: int = Field(default=32, ge=1, le=256)

    # Graph analysis limits
    max_traversal_depth: int = Field(default=4, ge=1, le=6)
    max_analysis_results: int = Field(default=100, ge=1, le=500)
    analysis_timeout_seconds: float = Field(default=15.0, ge=1.0, le=120.0)

    # LLM
    llm_provider: Literal["none", "ollama", "openai_compatible"] = "none"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"
    ollama_timeout_seconds: int = Field(default=45, ge=5, le=180)

    openai_base_url: str = "https://api.openai.com/v1"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_timeout_seconds: int = Field(default=45, ge=5, le=180)

    # Storage
    data_dir: str = str(BACKEND_DIR / "data")

    # Configurable heuristic risk-scoring weights (documented, non-ML)
    weight_severity: float = 0.35
    weight_sensitivity: float = 0.25
    weight_permission: float = 0.20
    weight_connectivity: float = 0.10
    weight_scope: float = 0.10

    def resolved_allowed_roots(self) -> List[Path]:
        if self.allowed_scan_roots.strip():
            return [
                Path(p.strip()).resolve()
                for p in self.allowed_scan_roots.split(",")
                if p.strip()
            ]
        defaults = [
            WORKSPACE_ROOT.resolve(),
            (BACKEND_DIR / "fixtures").resolve(),
            (Path(self.agentshield_root).resolve() / "examples").resolve(),
        ]
        # Deduplicate while preserving order
        seen = set()
        roots: List[Path] = []
        for root in defaults:
            if root not in seen:
                seen.add(root)
                roots.append(root)
        return roots

    def scanner_entrypoint(self) -> Path:
        return Path(self.agentshield_root).resolve() / "dist" / "index.js"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
