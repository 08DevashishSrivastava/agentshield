import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { Maximize2, Minimize2, RefreshCw, RotateCcw, Search } from "lucide-react";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import { agentShieldApi } from "../services/api";
import { colorForLabel, type GraphEdgeItem, type GraphNodeItem } from "../graphs/KnowledgeGraph3D";
import { useWebGLSupport } from "../hooks/useAppState";

const KnowledgeGraph3D = lazy(() =>
  import("../graphs/KnowledgeGraph3D").then((m) => ({ default: m.KnowledgeGraph3D }))
);

function layoutFromPaths(
  risks: Array<{ risk_id: string; title: string; severity: string; graph_paths: Array<{ nodes: string[]; node_labels: string[]; relationships: string[] }> }>
): { nodes: GraphNodeItem[]; edges: GraphEdgeItem[] } {
  const nodeMap = new Map<string, GraphNodeItem>();
  const edges: GraphEdgeItem[] = [];

  risks.slice(0, 16).forEach((r, ri) => {
    const angle = (ri / Math.max(1, Math.min(16, risks.length))) * Math.PI * 2;
    const radius = 3.2 + (ri % 3) * 1.4;
    if (!nodeMap.has(r.risk_id)) {
      nodeMap.set(r.risk_id, {
        id: r.risk_id,
        label: "CorrelatedRisk",
        name: r.title.slice(0, 44),
        color: colorForLabel("CorrelatedRisk"),
        position: [Math.cos(angle) * radius, Math.sin(ri * 0.9) * 1.5, Math.sin(angle) * radius],
        details: `Severity: ${r.severity}`,
      });
    }
    r.graph_paths.forEach((p) => {
      p.nodes.forEach((nid, idx) => {
        if (!nodeMap.has(nid)) {
          const lbl = p.node_labels[idx] || "Resource";
          const a2 = angle + (idx + 1) * 0.42;
          const r2 = radius + (idx + 1) * 1.15;
          nodeMap.set(nid, {
            id: nid,
            label: lbl,
            name: nid.length > 26 ? `${lbl}:${nid.slice(-8)}` : nid,
            color: colorForLabel(lbl),
            position: [Math.cos(a2) * r2, (idx - 1) * 0.85, Math.sin(a2) * r2],
          });
        }
        if (idx === 0) {
          edges.push({ source: r.risk_id, target: nid, relType: "COMBINES" });
        }
        if (idx < p.nodes.length - 1) {
          edges.push({
            source: nid,
            target: p.nodes[idx + 1],
            relType: p.relationships[idx] || "RELATES_TO",
          });
        }
      });
    });
  });

  return { nodes: Array.from(nodeMap.values()), edges };
}

export function KnowledgeGraphPage({
  projectId,
  scanId,
  setScanId,
}: {
  projectId: string;
  scanId: string;
  setScanId: (v: string) => void;
}) {
  const webgl = useWebGLSupport();
  const controlsRef = useRef<OrbitControlsImpl | null>(null);
  const [nodes, setNodes] = useState<GraphNodeItem[]>([]);
  const [edges, setEdges] = useState<GraphEdgeItem[]>([]);
  const [selected, setSelected] = useState<GraphNodeItem | null>(null);
  const [search, setSearch] = useState("");
  const [labelFilter, setLabelFilter] = useState("all");
  const [fullscreen, setFullscreen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [statusNote, setStatusNote] = useState("");

  const loadGraph = async () => {
    setLoading(true);
    setStatusNote("");
    try {
      let sid = scanId;
      if (!sid) {
        const latest = await agentShieldApi.latestScan(projectId);
        sid = latest.data.scan_id;
        setScanId(sid);
      }
      const res = await agentShieldApi.risks(sid, projectId, 30);
      const built = layoutFromPaths(res.data.items);
      setNodes(built.nodes);
      setEdges(built.edges);
      setStatusNote(`Live backend graph paths loaded (${built.nodes.length} nodes · ${built.edges.length} edges) from scan ${sid}`);
    } catch (err) {
      setStatusNote(err instanceof Error ? err.message : "Backend unreachable — start FastAPI to render live graph paths.");
      setNodes([]);
      setEdges([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadGraph();
  }, [projectId, scanId]);

  const visibleNodes = nodes.filter((n) => {
    const okLabel = labelFilter === "all" || n.label === labelFilter;
    const okSearch = !search || n.name.toLowerCase().includes(search.toLowerCase()) || n.label.toLowerCase().includes(search.toLowerCase());
    return okLabel && okSearch;
  });
  const visibleIds = new Set(visibleNodes.map((n) => n.id));
  const visibleEdges = edges.filter((e) => visibleIds.has(e.source) && visibleIds.has(e.target));
  const labels = Array.from(new Set(nodes.map((n) => n.label)));

  return (
    <div className={fullscreen ? "fixed inset-0 z-[60] bg-[#05060f] p-4 flex flex-col" : "max-w-[1440px] mx-auto px-6 pt-24 pb-20 space-y-5"}>
      <div className="flex flex-wrap items-center justify-between gap-3 mb-2">
        <div>
          <div className="text-xs font-mono text-cyan-400 uppercase tracking-widest">Interactive WebGL Graph</div>
          <h1 className="font-display text-3xl font-bold bg-gradient-to-r from-cyan-300 via-fuchsia-400 to-indigo-400 bg-clip-text text-transparent">3D Knowledge Graph Explorer</h1>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search nodes..."
              className="pl-8 pr-3 py-1.5 rounded-lg bg-[#080a17] border border-slate-700 text-xs outline-none focus:border-cyan-400"
            />
          </div>
          <select
            value={labelFilter}
            onChange={(e) => setLabelFilter(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-[#080a17] border border-slate-700 text-xs outline-none"
          >
            <option value="all">All Labels</option>
            {labels.map((l) => (
              <option key={l} value={l}>{l}</option>
            ))}
          </select>
          <button onClick={() => controlsRef.current?.reset()} className="p-2 rounded-lg glass hover:border-cyan-400" title="Reset camera">
            <RotateCcw className="w-4 h-4" />
          </button>
          <button onClick={() => setFullscreen((f) => !f)} className="p-2 rounded-lg glass hover:border-cyan-400" title="Toggle fullscreen">
            {fullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
          </button>
          <button onClick={loadGraph} disabled={loading} className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg glass hover:border-cyan-400 text-xs">
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
            Reload
          </button>
        </div>
      </div>

      {statusNote && (
        <div className="text-xs font-mono text-cyan-300">{statusNote}</div>
      )}

      <div className={`grid lg:grid-cols-12 gap-4 ${fullscreen ? "flex-1 min-h-0" : "h-[600px]"}`}>
        <div className="lg:col-span-9 rounded-2xl overflow-hidden glass border border-violet-500/25 relative h-full min-h-[380px]">
          {webgl && visibleNodes.length > 0 ? (
            <Suspense fallback={<div className="flex items-center justify-center h-full text-xs font-mono text-slate-400">Loading 3D WebGL scene...</div>}>
              <KnowledgeGraph3D
                nodes={visibleNodes}
                edges={visibleEdges}
                selectedId={selected?.id ?? null}
                onSelect={setSelected}
                controlsRef={controlsRef}
              />
            </Suspense>
          ) : (
            <div className="flex flex-col items-center justify-center h-full p-6 text-center text-sm text-slate-400">
              {loading ? "Loading live backend graph..." : "No live graph nodes loaded. Run a scan in Workflow or start the FastAPI backend."}
            </div>
          )}
        </div>

        <aside className="lg:col-span-3 glass rounded-2xl p-4 overflow-y-auto space-y-4">
          <h2 className="font-display font-semibold text-sm">Node Inspector</h2>
          {selected ? (
            <div className="space-y-2 text-xs">
              <div className="inline-block px-2 py-0.5 rounded font-mono text-[10px] font-bold" style={{ backgroundColor: `${selected.color}28`, color: selected.color }}>
                {selected.label}
              </div>
              <div className="font-medium text-white break-words">{selected.name}</div>
              <div className="font-mono text-[10px] text-slate-400 break-all">{selected.id}</div>
              {selected.details && <div className="text-slate-300">{selected.details}</div>}
            </div>
          ) : (
            <p className="text-xs text-slate-400">Click any 3D node to inspect its label, ID, and connected relationships.</p>
          )}
          <div className="pt-3 border-t border-slate-800 space-y-1.5">
            <div className="text-[11px] font-mono text-slate-400 uppercase">Legend</div>
            {labels.map((l) => (
              <div key={l} className="flex items-center gap-2 text-xs text-slate-300">
                <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: colorForLabel(l) }} />
                {l}
              </div>
            ))}
          </div>
        </aside>
      </div>
    </div>
  );
}
