export type PageId =
  | "home"
  | "architecture"
  | "features"
  | "getting-started"
  | "documentation"
  | "playground"
  | "knowledge-graph"
  | "dashboard"
  | "workflow"
  | "assistant";

export type Severity = "critical" | "high" | "medium" | "low" | "info";
export type RetrievalMode = "graph" | "vector" | "hybrid";

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  timestamp: string;
}

export interface ReadinessResponse {
  ready: boolean;
  storage_mode: "neo4j" | "in_memory_dev";
  neo4j: { connected: boolean; uri?: string; database?: string; error?: string };
  vector_indexes: { available?: boolean; total?: number; online?: number };
  scanner: { available: boolean; entrypoint?: string };
  embedding_model: string;
  llm_provider: string;
  llm_model?: string | null;
  llm_available: boolean;
}

export interface AgentShieldFinding {
  id: string;
  severity: Severity;
  category: string;
  title: string;
  description: string;
  file: string;
  line?: number | null;
  evidence?: string | null;
  runtimeConfidence?: string | null;
  fix?: { description: string; before: string; after: string; auto: boolean } | null;
}

export interface ScanSummary {
  scan_id: string;
  project_id: string;
  target_path: string;
  created_at: string;
  exit_code: number;
  grade: string;
  agentshield_score: number;
  total_findings: number;
  severity_counts: Record<string, number>;
  files_scanned: number;
  defenses_count: number;
  graph_built: boolean;
  embeddings_indexed: boolean;
  findings_page: AgentShieldFinding[];
  page: number;
  page_size: number;
}

export interface ScanListResponse {
  project_id: string;
  total: number;
  storage_mode: "neo4j" | "in_memory_dev";
  items: ScanSummary[];
}

export interface IngestionStats {
  total_input_findings: number;
  unique_vulnerabilities_ingested: number;
  duplicate_findings_merged: number;
  merged_evidence_count: number;
  skipped_findings: number;
}

export interface GraphBuildResponse {
  project_id: string;
  scan_id: string;
  nodes_created_or_merged: number;
  edges_created_or_merged: number;
  node_counts_by_label: Record<string, number>;
  edge_counts_by_type: Record<string, number>;
  ingestion_stats: IngestionStats;
  embeddings_indexed: number;
  embeddings_storage: string;
  vector_index_ready: boolean;
  neo4j_persisted: boolean;
  storage_mode: "neo4j" | "in_memory_dev";
  warnings: string[];
}

export interface GraphSummaryResponse {
  project_id: string;
  scan_id: string;
  total_nodes: number;
  total_edges: number;
  node_counts_by_label: Record<string, number>;
  edge_counts_by_type: Record<string, number>;
  active_runtime_configs: number;
  template_or_doc_configs: number;
  agentshield_score: number;
  agentshield_grade: string;
  storage_mode: "neo4j" | "in_memory_dev";
  neo4j_persisted: boolean;
}

export interface GraphPath {
  nodes: string[];
  relationships: string[];
  node_labels: string[];
  summary: string;
}

export interface MultiHopFinding {
  risk_id: string;
  detection_type: string;
  title: string;
  description: string;
  risk_status: "confirmed_config_risk" | "potential_exposure";
  graph_path: GraphPath;
  related_vulnerabilities: string[];
  affected_agents: string[];
  affected_resources: string[];
  affected_servers: string[];
  severity: Severity;
  confidence: number;
  supporting_evidence: string[];
  recommended_action: string;
}

export interface MultiHopResponse {
  project_id: string;
  scan_id: string;
  max_depth: number;
  findings: MultiHopFinding[];
  total_detected: number;
  execution_ms: number;
  truncated: boolean;
}

export interface CorrelatedRisk {
  risk_id: string;
  project_id: string;
  scan_id: string;
  title: string;
  correlation_type: string;
  description: string;
  severity: Severity;
  confidence: number;
  risk_status: "confirmed_config_risk" | "potential_exposure";
  graph_risk_score: number;
  score_breakdown: {
    heuristic_score: number;
    severity_component: number;
    sensitivity_component: number;
    permission_component: number;
    connectivity_component: number;
    scope_component: number;
    formula_note: string;
  };
  vulnerability_ids: string[];
  affected_agents: string[];
  affected_mcp_servers: string[];
  affected_resources: string[];
  graph_paths: GraphPath[];
  supporting_evidence: string[];
  recommended_action: string;
}

export interface CorrelationResponse {
  project_id: string;
  scan_id: string;
  agentshield_score_unchanged: number;
  agentshield_grade_unchanged: string;
  correlated_risks: CorrelatedRisk[];
  total_correlated_risks: number;
  overall_graph_risk_score: number;
  execution_ms: number;
}

export interface RetrievalResult {
  entity_id: string;
  label: string;
  title: string;
  snippet: string;
  score: number;
  sources: string[];
  severity?: string | null;
  file?: string | null;
  evidence: string[];
  graph_paths: GraphPath[];
  evidence_quality: number;
  metadata: Record<string, unknown>;
}

export interface RetrievalSearchResponse {
  project_id: string;
  scan_id: string;
  query: string;
  mode: RetrievalMode;
  top_k: number;
  latency_ms: number;
  embeddings_storage: string;
  duplicates_removed: number;
  results: RetrievalResult[];
}

export interface AffectedEntity {
  entity_id: string;
  label: string;
  name: string;
  file?: string | null;
  associated_findings?: string[];
  supporting_evidence?: string[];
}

export interface GraphRAGAnswer {
  project_id: string;
  scan_id: string;
  question: string;
  retrieval_mode: RetrievalMode;
  provider_used: string;
  model_name?: string | null;
  generation_mode: "llm" | "deterministic_fallback";
  deterministic_fallback: boolean;
  fallback_reason?: string | null;
  security_explanation: string;
  related_vulnerabilities: Array<Record<string, unknown>>;
  affected_entities: AffectedEntity[];
  graph_paths: GraphPath[];
  supporting_evidence: string[];
  recommendations: string[];
  limitations: string[];
  retrieved_count: number;
  latency_ms: number;
}

export interface PipelineResponse {
  scan: ScanSummary;
  graph: GraphBuildResponse;
  multi_hop_count: number;
  correlated_risk_count: number;
  overall_graph_risk_score: number;
  agentshield_score_unchanged: number;
  agentshield_grade_unchanged: string;
  answer?: GraphRAGAnswer | null;
  stage_status: Record<string, string>;
  execution_ms: number;
}
