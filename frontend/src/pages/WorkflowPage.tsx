import { useState } from "react";
import { CheckCircle2, Circle, Loader2, Play, XCircle } from "lucide-react";
import { agentShieldApi } from "../services/api";
import type { GraphRAGAnswer, PageId } from "../types/api";

interface StepState {
  id: number;
  title: string;
  status: "pending" | "running" | "done" | "error";
  detail?: string;
}

const INITIAL_STEPS: StepState[] = [
  { id: 1, title: "Check backend readiness", status: "pending" },
  { id: 2, title: "Create or reuse project scan", status: "pending" },
  { id: 3, title: "Build knowledge graph & embeddings", status: "pending" },
  { id: 4, title: "Run multi-hop security analysis", status: "pending" },
  { id: 5, title: "Correlate vulnerabilities", status: "pending" },
  { id: 6, title: "Run hybrid retrieval (RRF)", status: "pending" },
  { id: 7, title: "Generate GraphRAG answer", status: "pending" },
];

export function WorkflowPage({
  projectId,
  setProjectId,
  scanId,
  setScanId,
  onNavigate,
}: {
  projectId: string;
  setProjectId: (v: string) => void;
  scanId: string;
  setScanId: (v: string) => void;
  onNavigate: (page: PageId) => void;
}) {
  const [targetPath, setTargetPath] = useState("agentshield-main/examples/vulnerable");
  const [question, setQuestion] = useState("Which agents have excessive permissions and which MCP servers are risky?");
  const [steps, setSteps] = useState<StepState[]>(INITIAL_STEPS);
  const [running, setRunning] = useState(false);
  const [answer, setAnswer] = useState<GraphRAGAnswer | null>(null);

  const updateStep = (id: number, status: StepState["status"], detail?: string) => {
    setSteps((prev) => prev.map((s) => (s.id === id ? { ...s, status, detail } : s)));
  };

  const runWorkflow = async () => {
    setRunning(true);
    setAnswer(null);
    setSteps(INITIAL_STEPS.map((s) => ({ ...s })));
    try {
      updateStep(1, "running");
      const rdy = await agentShieldApi.ready();
      updateStep(1, "done", `mode=${rdy.data.storage_mode}, scanner=${rdy.data.scanner.available}`);

      updateStep(2, "running");
      const scan = await agentShieldApi.createScan(projectId, targetPath);
      const activeScanId = scan.data.scan_id;
      setScanId(activeScanId);
      updateStep(2, "done", `scan_id=${activeScanId} · ${scan.data.total_findings} findings (Grade ${scan.data.grade})`);

      updateStep(3, "running");
      const graph = await agentShieldApi.buildGraph(projectId, activeScanId, true);
      updateStep(3, "done", `${graph.data.nodes_created_or_merged} nodes · ${graph.data.edges_created_or_merged} edges · ${graph.data.embeddings_indexed} embeddings`);

      updateStep(4, "running");
      const mh = await agentShieldApi.multiHop(projectId, activeScanId, 4);
      updateStep(4, "done", `${mh.data.total_detected} multi-hop detections (${mh.data.execution_ms} ms)`);

      updateStep(5, "running");
      const corr = await agentShieldApi.correlate(projectId, activeScanId, 4);
      updateStep(5, "done", `${corr.data.total_correlated_risks} correlated risks · score ${corr.data.overall_graph_risk_score}/100`);

      updateStep(6, "running");
      const ret = await agentShieldApi.search(projectId, activeScanId, question, "hybrid", 5);
      updateStep(6, "done", `${ret.data.results.length} unique results (${ret.data.latency_ms} ms)`);

      updateStep(7, "running");
      const qa = await agentShieldApi.queryGraphRAG(projectId, activeScanId, question, "hybrid", 5);
      setAnswer(qa.data);
      updateStep(7, "done", `provider=${qa.data.provider_used} · mode=${qa.data.generation_mode}`);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Workflow error";
      setSteps((prev) =>
        prev.map((s) => (s.status === "running" ? { ...s, status: "error", detail: msg } : s))
      );
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-6 pt-24 pb-20 space-y-6">
      <div>
        <div className="text-xs font-mono text-cyan-400 uppercase tracking-widest mb-2">
          End-to-End Orchestration
        </div>
        <h1 className="font-display text-4xl font-bold mb-2 bg-gradient-to-r from-rose-400 via-orange-400 to-amber-300 bg-clip-text text-transparent">Security Analysis Workflow</h1>
        <p className="text-slate-400 text-sm">
          Runs all 7 real backend stages sequentially and automatically shares the generated <code className="font-mono text-cyan-300">scan_id</code> across Dashboard, Knowledge Graph, and GraphRAG Assistant.
        </p>
      </div>

      <div className="glass rounded-2xl p-6 space-y-4">
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="text-xs font-mono text-slate-400 block mb-1">Project ID</label>
            <input
              value={projectId}
              onChange={(e) => setProjectId(e.target.value)}
              className="w-full px-3 py-2 rounded-xl bg-[#080a17] border border-slate-700 text-sm font-mono outline-none focus:border-cyan-400"
            />
          </div>
          <div>
            <label className="text-xs font-mono text-slate-400 block mb-1">Target Config Path</label>
            <input
              value={targetPath}
              onChange={(e) => setTargetPath(e.target.value)}
              className="w-full px-3 py-2 rounded-xl bg-[#080a17] border border-slate-700 text-sm font-mono outline-none focus:border-cyan-400"
            />
          </div>
        </div>
        <div>
          <label className="text-xs font-mono text-slate-400 block mb-1">GraphRAG Security Question</label>
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            className="w-full px-3 py-2 rounded-xl bg-[#080a17] border border-slate-700 text-sm outline-none focus:border-cyan-400"
          />
        </div>
        <div className="flex flex-wrap gap-3 items-center">
          <button
            onClick={runWorkflow}
            disabled={running}
            className="flex items-center gap-2 px-6 py-3 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white text-sm font-semibold shadow-glow disabled:opacity-50"
          >
            {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
            {running ? "Running Pipeline..." : "Run Full 7-Step Workflow"}
          </button>
          {scanId && (
            <span className="font-mono text-xs text-cyan-300">Active scan: {scanId}</span>
          )}
        </div>
      </div>

      <div className="glass rounded-2xl p-5 space-y-3">
        {steps.map((s) => (
          <div key={s.id} className="flex items-start gap-3 p-3 rounded-xl bg-slate-900/40">
            {s.status === "done" && <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />}
            {s.status === "running" && <Loader2 className="w-5 h-5 text-cyan-400 animate-spin shrink-0 mt-0.5" />}
            {s.status === "error" && <XCircle className="w-5 h-5 text-red-400 shrink-0 mt-0.5" />}
            {s.status === "pending" && <Circle className="w-5 h-5 text-slate-600 shrink-0 mt-0.5" />}
            <div className="min-w-0">
              <div className="text-sm font-medium">{s.id}. {s.title}</div>
              {s.detail && <div className="text-xs font-mono text-slate-400 mt-0.5 break-all">{s.detail}</div>}
            </div>
          </div>
        ))}
      </div>

      {answer && (
        <div className="glass-strong rounded-2xl p-6 space-y-4">
          <h2 className="font-display text-xl font-bold text-cyan-300">Workflow Result Summary</h2>
          <pre className="whitespace-pre-wrap text-sm text-slate-200 leading-relaxed font-sans">
            {answer.security_explanation}
          </pre>
          <div className="flex flex-wrap gap-3">
            <button onClick={() => onNavigate("dashboard")} className="px-4 py-2 rounded-lg glass text-xs hover:border-cyan-400">
              Open Live Dashboard
            </button>
            <button onClick={() => onNavigate("knowledge-graph")} className="px-4 py-2 rounded-lg glass text-xs hover:border-violet-400">
              Explore 3D Knowledge Graph
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
