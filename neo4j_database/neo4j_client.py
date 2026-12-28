"""Neo4j driver wrapper with connection pooling, transactions, and health checks."""

from __future__ import annotations

import logging
import threading
from typing import Any, Callable, Dict, List, Optional

from neo4j import Driver, GraphDatabase, ManagedTransaction
from neo4j.exceptions import Neo4jError, ServiceUnavailable, AuthError

from fastapi_backend.config import Settings
from neo4j_database.schema import (
    build_constraint_statements,
    build_index_statements,
    build_vector_index_statements,
)

logger = logging.getLogger(__name__)


class Neo4jConnectionError(RuntimeError):
    """Raised when Neo4j cannot be reached or rejects authentication."""


class Neo4jClient:
    """Thread-safe Neo4j client supporting parameterized Cypher and transactions."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._driver: Optional[Driver] = None
        self._lock = threading.Lock()
        self._schema_initialized = False

    def connect(self) -> Driver:
        with self._lock:
            if self._driver is None:
                self._driver = GraphDatabase.driver(
                    self.settings.neo4j_uri,
                    auth=(self.settings.neo4j_username, self.settings.neo4j_password),
                    connection_timeout=self.settings.neo4j_connection_timeout,
                    max_connection_pool_size=self.settings.neo4j_max_connection_pool_size,
                    max_transaction_retry_time=min(5.0, float(self.settings.neo4j_connection_timeout)),
                )
        return self._driver

    def close(self) -> None:
        with self._lock:
            if self._driver is not None:
                self._driver.close()
                self._driver = None
                self._schema_initialized = False

    def health_check(self) -> Dict[str, Any]:
        try:
            driver = self.connect()
            driver.verify_connectivity()
            with driver.session(database=self.settings.neo4j_database) as session:
                rec = session.run("RETURN 1 AS ok").single()
                ok = bool(rec and rec["ok"] == 1)
            return {
                "connected": ok,
                "uri": self.settings.neo4j_uri,
                "database": self.settings.neo4j_database,
                "schema_initialized": self._schema_initialized,
            }
        except (ServiceUnavailable, AuthError, Neo4jError, OSError) as exc:
            return {
                "connected": False,
                "uri": self.settings.neo4j_uri,
                "database": self.settings.neo4j_database,
                "error": str(exc)[:300],
                "schema_initialized": False,
                "vector_indexes": [],
            }

    def vector_index_status(self) -> Dict[str, Any]:
        """Inspect actual Neo4j vector index readiness."""
        try:
            rows = self.execute_read(
                "SHOW VECTOR INDEXES YIELD name, state, populationPercent "
                "RETURN name, state, populationPercent"
            )
            online = [r for r in rows if r.get("state") == "ONLINE"]
            return {
                "available": len(rows) > 0 and len(online) == len(rows),
                "total": len(rows),
                "online": len(online),
                "indexes": rows,
            }
        except Neo4jConnectionError as exc:
            return {"available": False, "total": 0, "online": 0, "error": str(exc)[:240], "indexes": []}

    def initialize_schema(self) -> Dict[str, int]:
        """Idempotently create constraints, property indexes, and vector indexes."""
        driver = self.connect()
        counts = {"constraints": 0, "indexes": 0, "vector_indexes": 0}
        try:
            with driver.session(database=self.settings.neo4j_database) as session:
                for stmt in build_constraint_statements():
                    session.run(stmt).consume()
                    counts["constraints"] += 1
                for stmt in build_index_statements():
                    session.run(stmt).consume()
                    counts["indexes"] += 1
                for stmt in build_vector_index_statements(self.settings.embedding_dimension):
                    session.run(stmt).consume()
                    counts["vector_indexes"] += 1
            self._schema_initialized = True
            logger.info("Initialized Neo4j schema: %s", counts)
            return counts
        except (ServiceUnavailable, AuthError, Neo4jError, OSError) as exc:
            raise Neo4jConnectionError(f"Failed to initialize Neo4j schema: {exc}") from exc

    def execute_read(
        self, query: str, parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        driver = self.connect()
        params = parameters or {}
        try:
            with driver.session(database=self.settings.neo4j_database) as session:
                return session.execute_read(
                    lambda tx: [dict(record) for record in tx.run(query, params)]
                )
        except (ServiceUnavailable, AuthError, Neo4jError, OSError) as exc:
            raise Neo4jConnectionError(f"Neo4j read query failed: {exc}") from exc

    def execute_write(
        self, query: str, parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        driver = self.connect()
        params = parameters or {}
        try:
            with driver.session(database=self.settings.neo4j_database) as session:
                return session.execute_write(
                    lambda tx: [dict(record) for record in tx.run(query, params)]
                )
        except (ServiceUnavailable, AuthError, Neo4jError, OSError) as exc:
            raise Neo4jConnectionError(f"Neo4j write query failed: {exc}") from exc

    def run_write_transaction(self, fn: Callable[[ManagedTransaction], Any]) -> Any:
        driver = self.connect()
        try:
            with driver.session(database=self.settings.neo4j_database) as session:
                return session.execute_write(fn)
        except (ServiceUnavailable, AuthError, Neo4jError, OSError) as exc:
            raise Neo4jConnectionError(f"Neo4j write transaction failed: {exc}") from exc
