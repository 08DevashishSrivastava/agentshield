import type {
  CorrelationResponse,
  GraphBuildResponse,
  GraphRAGAnswer,
  GraphSummaryResponse,
  HealthResponse,
  MultiHopResponse,
  PipelineResponse,
  ReadinessResponse,
  RetrievalMode,
  RetrievalSearchResponse,
  ScanListResponse,
  ScanSummary,
} from "../types/api";

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
).replace(/\/+$/, "");

export class ApiError extends Error {
  status: number;
  body: unknown;
  elapsedMs: number;
  constructor(message: string, status: number, body: unknown, elapsedMs: number) {
    super(message);
    this.status = status;
    this.body = body;
    this.elapsedMs = elapsedMs;
  }
}

export async function apiRequest<T>(
  path: string,
  options: { method?: string; body?: unknown; timeoutMs?: number } = {}
): Promise<{ data: T; status: number; elapsedMs: number }> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), options.timeoutMs ?? 90000);
  const start = performance.now();
  try {
    const res = await fetch(`${API_BASE_URL}${path}`, {
      method: options.method ?? "GET",
      headers: options.body !== undefined ? { "Content-Type": "application/json" } : undefined,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: controller.signal,
    });
    const elapsedMs = Math.round(performance.now() - start);
    const text = await res.text();
    let parsed: unknown = text;
    try {
      parsed = text ? JSON.parse(text) : null;
    } catch {
      parsed = text;
    }
    if (!res.ok) {
      const detail =
        typeof parsed === "object" && parsed && "detail" in parsed
          ? String((parsed as { detail: unknown }).detail)
          : `HTTP ${res.status}`;
      throw new ApiError(detail, res.status, parsed, elapsedMs);
    }
    return { data: parsed as T, status: res.status, elapsedMs };
  } catch (err) {
    if (err instanceof ApiError) throw err;
    const elapsedMs = Math.round(performance.now() - start);
    throw new ApiError(
      err instanceof Error ? err.message : "Network error connecting to backend",
      0,
      null,
      elapsedMs
    );
  } finally {
    clearTimeout(timeout);
  }
}

export const agentShieldApi = {
  health: () => apiRequest<HealthResponse>("/health"),
  ready: () => apiRequest<ReadinessResponse>("/ready"),
  openApi: () => apiRequest<Record<string, unknown>>("/openapi.json"),
  listScans: (projectId: string) =>
    apiRequest<ScanListResponse>(`/api/v1/scans?project_id=${encodeURIComponent(projectId)}`),
  latestScan: (projectId: string) =>
    apiRequest<ScanSummary>(`/api/v1/scans/latest?project_id=${encodeURIComponent(projectId)}`),
  getScan: (scanId: string, projectId: string, pageSize = 200) =>
    apiRequest<ScanSummary>(
      `/api/v1/scans/${encodeURIComponent(scanId)}?project_id=${encodeURIComponent(projectId)}&page=1&page_size=${pageSize}`
    ),
  createScan: (projectId: string, targetPath: string) =>
    apiRequest<ScanSummary>("/api/v1/scans", {
      method: "POST",
      body: { project_id: projectId, target_path: targetPath },
    }),
  buildGraph: (projectId: string, scanId: string, indexEmbeddings = true) =>
    apiRequest<GraphBuildResponse>("/api/v1/graphs/build", {
      method: "POST",
      body: {
        project_id: projectId,
        scan_id: scanId,
        include_config_files: true,
        index_embeddings: indexEmbeddings,
      },
    }),
  graphSummary: (scanId: string, projectId: string) =>
    apiRequest<GraphSummaryResponse>(
      `/api/v1/graphs/${encodeURIComponent(scanId)}/summary?project_id=${encodeURIComponent(projectId)}`
    ),
  multiHop: (projectId: string, scanId: string, maxDepth = 4) =>
    apiRequest<MultiHopResponse>("/api/v1/analysis/multi-hop", {
      method: "POST",
      body: { project_id: projectId, scan_id: scanId, max_depth: maxDepth, max_results: 100 },
    }),
  correlate: (projectId: string, scanId: string, maxDepth = 4) =>
    apiRequest<CorrelationResponse>("/api/v1/analysis/correlate", {
      method: "POST",
      body: {
        project_id: projectId,
        scan_id: scanId,
        max_depth: maxDepth,
        max_results: 100,
        persist_to_neo4j: false,
      },
    }),
  risks: (scanId: string, projectId: string, pageSize = 100) =>
    apiRequest<{ project_id: string; scan_id: string; total: number; items: CorrelationResponse["correlated_risks"] }>(
      `/api/v1/risks/${encodeURIComponent(scanId)}?project_id=${encodeURIComponent(projectId)}&page=1&page_size=${pageSize}`
    ),
  search: (projectId: string, scanId: string, query: string, mode: RetrievalMode = "hybrid", topK = 8) =>
    apiRequest<RetrievalSearchResponse>("/api/v1/retrieval/search", {
      method: "POST",
      body: { project_id: projectId, scan_id: scanId, query, mode, top_k: topK, max_depth: 3 },
    }),
  queryGraphRAG: (projectId: string, scanId: string, question: string, mode: RetrievalMode = "hybrid", topK = 8) =>
    apiRequest<GraphRAGAnswer>("/api/v1/graphrag/query", {
      method: "POST",
      body: { project_id: projectId, scan_id: scanId, question, mode, top_k: topK, max_depth: 3 },
    }),
  runPipeline: (projectId: string, targetPath: string, question: string, mode: RetrievalMode = "hybrid") =>
    apiRequest<PipelineResponse>("/api/v1/pipeline/run", {
      method: "POST",
      body: {
        project_id: projectId,
        target_path: targetPath,
        question,
        retrieval_mode: mode,
        top_k: 6,
        max_depth: 4,
      },
    }),
};
