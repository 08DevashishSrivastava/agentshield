"""All FastAPI endpoints for scanning, graph building, analysis, retrieval, and GraphRAG QA."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Path as ApiPath, Query, Request

from scanner_integration import AgentShieldScannerError
from fastapi_backend.schemas.models import (
    CorrelationRequest,
    CorrelationResponse,
    GraphBuildRequest,
    GraphBuildResponse,
    GraphRAGAnswer,
    GraphRAGQueryRequest,
    GraphSummaryResponse,
    HealthResponse,
    MultiHopRequest,
    MultiHopResponse,
    PipelineRequest,
    PipelineResponse,
    ReadinessResponse,
    RetrievalSearchRequest,
    RetrievalSearchResponse,
    RiskListResponse,
    ScanCreateRequest,
    ScanImportRequest,
    ScanListResponse,
    ScanSummaryResponse,
)
from fastapi_backend.security.paths import PathValidationError
from fastapi_backend.security.sanitization import validate_identifier
from fastapi_backend.service import AppServices

router = APIRouter()


def get_services(request: Request) -> AppServices:
    return request.app.state.services


def _key_err(exc: KeyError) -> str:
    return str(exc.args[0]) if exc.args else str(exc)


def _validate_id_or_422(value: str, field_name: str) -> str:
    try:
        return validate_identifier(value, field_name=field_name)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    return HealthResponse()


@router.get("/ready", response_model=ReadinessResponse, tags=["system"])
def ready(services: AppServices = Depends(get_services)) -> ReadinessResponse:
    neo4j_status = services.neo4j.health_check()
    vector_status = (
        services.neo4j.vector_index_status()
        if neo4j_status.get("connected")
        else {"available": False, "total": 0, "online": 0, "indexes": []}
    )
    scanner_status = services.scanner.health()
    storage_mode = "neo4j" if neo4j_status.get("connected") else "in_memory_dev"
    llm_model = (
        services.settings.ollama_model
        if services.settings.llm_provider == "ollama"
        else services.settings.openai_model
        if services.settings.llm_provider == "openai_compatible"
        else None
    )
    return ReadinessResponse(
        ready=bool(scanner_status.get("available")),
        storage_mode=storage_mode,  # type: ignore[arg-type]
        neo4j=neo4j_status,
        vector_indexes=vector_status,
        scanner=scanner_status,
        embedding_model=services.embeddings.model_name,
        llm_provider=services.settings.llm_provider,
        llm_model=llm_model,
        llm_available=False if services.settings.llm_provider == "none" else bool(llm_model),
    )


@router.get("/api/v1/scans", response_model=ScanListResponse, tags=["scans"])
def list_scans(
    project_id: str = Query(..., min_length=1, examples=["my-project"], description="Project identifier"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    services: AppServices = Depends(get_services),
) -> ScanListResponse:
    pid = _validate_id_or_422(project_id, "project_id")
    records = services.scan_store.list_by_project(pid)
    start = (page - 1) * page_size
    end = start + page_size
    neo4j_ok = services.neo4j.health_check().get("connected", False)
    return ScanListResponse(
        project_id=pid,
        total=len(records),
        storage_mode="neo4j" if neo4j_ok else "in_memory_dev",
        items=[services.scan_store.to_summary(r, page=1, page_size=0) for r in records[start:end]],
    )


@router.get("/api/v1/scans/latest", response_model=ScanSummaryResponse, tags=["scans"])
def get_latest_scan(
    project_id: str = Query(..., min_length=1, examples=["my-project"], description="Project identifier"),
    services: AppServices = Depends(get_services),
) -> ScanSummaryResponse:
    pid = _validate_id_or_422(project_id, "project_id")
    records = services.scan_store.list_by_project(pid)
    if not records:
        raise HTTPException(status_code=404, detail=f"No scans found for project '{pid}'.")
    return services.scan_store.to_summary(records[0], page=1, page_size=50)


@router.post("/api/v1/scans", response_model=ScanSummaryResponse, tags=["scans"])
def create_scan(
    payload: ScanCreateRequest,
    services: AppServices = Depends(get_services),
) -> ScanSummaryResponse:
    try:
        record = services.scanner.run_scan(
            project_id=payload.project_id,
            target_path=payload.target_path,
            timeout_seconds=payload.timeout_seconds,
        )
    except PathValidationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except AgentShieldScannerError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    services.scan_store.save(record)
    return services.scan_store.to_summary(record, page=1, page_size=50)


@router.post("/api/v1/scans/import", response_model=ScanSummaryResponse, tags=["scans"])
def import_scan(
    payload: ScanImportRequest,
    services: AppServices = Depends(get_services),
) -> ScanSummaryResponse:
    if not payload.report_path and payload.report is None:
        raise HTTPException(
            status_code=400,
            detail="Provide either 'report_path' or inline 'report' JSON object.",
        )
    try:
        if payload.report is not None:
            record = services.scanner.import_report_dict(
                project_id=payload.project_id,
                raw_report=payload.report,
                source_config_path=payload.source_config_path,
            )
        else:
            record = services.scanner.import_report_file(
                project_id=payload.project_id,
                report_path=payload.report_path or "",
                source_config_path=payload.source_config_path,
            )
    except PathValidationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except AgentShieldScannerError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    services.scan_store.save(record)
    return services.scan_store.to_summary(record, page=1, page_size=50)


@router.get("/api/v1/scans/{scan_id}", response_model=ScanSummaryResponse, tags=["scans"])
def get_scan(
    scan_id: str = ApiPath(..., examples=["scan_a1b2c3d4e5f6"], description="Unique scan identifier"),
    project_id: Optional[str] = Query(default=None, examples=["my-project"], description="Project identifier for isolation"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    services: AppServices = Depends(get_services),
) -> ScanSummaryResponse:
    sid = _validate_id_or_422(scan_id, "scan_id")
    pid = _validate_id_or_422(project_id, "project_id") if project_id else None
    record = services.scan_store.get(sid, project_id=pid)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Scan '{sid}' not found.")
    return services.scan_store.to_summary(record, page=page, page_size=page_size)


@router.post("/api/v1/graphs/build", response_model=GraphBuildResponse, tags=["graphs"])
def build_graph(
    payload: GraphBuildRequest,
    services: AppServices = Depends(get_services),
) -> GraphBuildResponse:
    try:
        return services.build_graph(
            project_id=payload.project_id,
            scan_id=payload.scan_id,
            include_config_files=payload.include_config_files,
            index_embeddings=payload.index_embeddings,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=_key_err(exc)) from exc


@router.get("/api/v1/graphs/{scan_id}/summary", response_model=GraphSummaryResponse, tags=["graphs"])
def graph_summary(
    scan_id: str = ApiPath(..., examples=["scan_a1b2c3d4e5f6"], description="Unique scan identifier"),
    project_id: str = Query(..., min_length=1, examples=["my-project"], description="Project identifier"),
    services: AppServices = Depends(get_services),
) -> GraphSummaryResponse:
    sid = _validate_id_or_422(scan_id, "scan_id")
    pid = _validate_id_or_422(project_id, "project_id")
    try:
        return services.get_graph_summary(project_id=pid, scan_id=sid)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=_key_err(exc)) from exc


@router.post("/api/v1/analysis/multi-hop", response_model=MultiHopResponse, tags=["analysis"])
def multi_hop_analysis(
    payload: MultiHopRequest,
    services: AppServices = Depends(get_services),
) -> MultiHopResponse:
    try:
        findings, elapsed_ms, truncated = services.run_multi_hop(
            project_id=payload.project_id,
            scan_id=payload.scan_id,
            max_depth=payload.max_depth,
            max_results=payload.max_results,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=_key_err(exc)) from exc
    return MultiHopResponse(
        project_id=payload.project_id,
        scan_id=payload.scan_id,
        max_depth=min(payload.max_depth, services.settings.max_traversal_depth),
        findings=findings,
        total_detected=len(findings),
        execution_ms=elapsed_ms,
        truncated=truncated,
    )


@router.post("/api/v1/analysis/correlate", response_model=CorrelationResponse, tags=["analysis"])
def correlate_vulnerabilities(
    payload: CorrelationRequest,
    services: AppServices = Depends(get_services),
) -> CorrelationResponse:
    try:
        risks, overall, elapsed_ms, record = services.run_correlation(
            project_id=payload.project_id,
            scan_id=payload.scan_id,
            max_depth=payload.max_depth,
            max_results=payload.max_results,
            persist_to_neo4j=payload.persist_to_neo4j,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=_key_err(exc)) from exc
    return CorrelationResponse(
        project_id=payload.project_id,
        scan_id=payload.scan_id,
        agentshield_score_unchanged=record.agentshield_score,
        agentshield_grade_unchanged=record.grade,
        correlated_risks=risks,
        total_correlated_risks=len(risks),
        overall_graph_risk_score=overall,
        execution_ms=elapsed_ms,
    )


@router.get("/api/v1/risks/{scan_id}", response_model=RiskListResponse, tags=["analysis"])
def list_risks(
    scan_id: str = ApiPath(..., examples=["scan_a1b2c3d4e5f6"], description="Unique scan identifier"),
    project_id: str = Query(..., min_length=1, examples=["my-project"], description="Project identifier"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    services: AppServices = Depends(get_services),
) -> RiskListResponse:
    sid = _validate_id_or_422(scan_id, "scan_id")
    pid = _validate_id_or_422(project_id, "project_id")
    record = services.scan_store.get(sid, project_id=pid)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Scan '{sid}' not found for project '{pid}'.")
    items = services.get_risks(project_id=pid, scan_id=sid)
    start = (page - 1) * page_size
    end = start + page_size
    return RiskListResponse(
        project_id=pid,
        scan_id=sid,
        total=len(items),
        page=page,
        page_size=page_size,
        items=items[start:end],
    )


@router.post("/api/v1/retrieval/search", response_model=RetrievalSearchResponse, tags=["retrieval"])
def retrieval_search(
    payload: RetrievalSearchRequest,
    services: AppServices = Depends(get_services),
) -> RetrievalSearchResponse:
    pid = _validate_id_or_422(payload.project_id, "project_id")
    sid = _validate_id_or_422(payload.scan_id, "scan_id")
    results, latency_ms = services.search(
        project_id=pid,
        scan_id=sid,
        query=payload.query,
        mode=payload.mode,
        top_k=payload.top_k,
        max_depth=payload.max_depth,
        severity_filter=list(payload.severity_filter) if payload.severity_filter else None,
        entity_type_filter=payload.entity_type_filter,
    )
    return RetrievalSearchResponse(
        project_id=pid,
        scan_id=sid,
        query=payload.query,
        mode=payload.mode,
        top_k=payload.top_k,
        latency_ms=latency_ms,
        embeddings_storage="in_memory" if services.retrieval._vectors.get((pid, sid)) else "none",
        results=results,
    )


@router.post("/api/v1/graphrag/query", response_model=GraphRAGAnswer, tags=["graphrag"])
def graphrag_query(
    payload: GraphRAGQueryRequest,
    services: AppServices = Depends(get_services),
) -> GraphRAGAnswer:
    return services.answer_question(
        project_id=payload.project_id,
        scan_id=payload.scan_id,
        question=payload.question,
        mode=payload.mode,
        top_k=payload.top_k,
        max_depth=payload.max_depth,
    )


@router.post("/api/v1/pipeline/run", response_model=PipelineResponse, tags=["pipeline"])
def run_pipeline(
    payload: PipelineRequest,
    services: AppServices = Depends(get_services),
) -> PipelineResponse:
    try:
        return services.run_pipeline(
            project_id=payload.project_id,
            target_path=payload.target_path,
            question=payload.question,
            retrieval_mode=payload.retrieval_mode,
            top_k=payload.top_k,
            max_depth=payload.max_depth,
        )
    except PathValidationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except AgentShieldScannerError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
