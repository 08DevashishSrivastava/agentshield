"""FastAPI application entrypoint for AgentShield GraphRAG backend."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from fastapi_backend.api.routes import router
from fastapi_backend.config import Settings, get_settings
from fastapi_backend.service import AppServices


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    logging.basicConfig(
        level=getattr(logging, cfg.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Reload any persisted scan records on disk cleanly (no hardcoded scan IDs)
        services: AppServices = app.state.services
        logger = logging.getLogger(__name__)
        for scan_file in sorted(services.scan_store.scans_dir.glob("*.json"))[:5]:
            try:
                sid = scan_file.stem
                rec = services.scan_store.get(sid)
                if rec is not None and rec.report is not None:
                    services.build_graph(
                        project_id=rec.project_id,
                        scan_id=rec.scan_id,
                        include_config_files=True,
                        index_embeddings=False,
                    )
                    services.run_multi_hop(project_id=rec.project_id, scan_id=rec.scan_id)
                    services.run_correlation(
                        project_id=rec.project_id, scan_id=rec.scan_id, persist_to_neo4j=False
                    )
                    logger.info("Restored persisted scan %s/%s into memory", rec.project_id, rec.scan_id)
            except Exception as exc:
                logger.warning("Could not restore scan %s: %s", scan_file.name, exc)
        yield
        services.neo4j.close()

    app = FastAPI(
        title="AgentShield GraphRAG Backend",
        description=(
            "Security knowledge graph, multi-hop exposure analysis, vulnerability correlation, "
            "hybrid retrieval (Graph + Vector + RRF), and evidence-grounded GraphRAG QA built "
            "on top of the existing AgentShield TypeScript scanner."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:4173",
            "http://127.0.0.1:4173",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )
    app.state.services = AppServices(cfg)
    app.include_router(router)
    return app


app = create_app()
