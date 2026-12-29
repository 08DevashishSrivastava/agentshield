import { useEffect, useState } from "react";
import { Bar, BarChart, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { RefreshCw, Search } from "lucide-react";
import { agentShieldApi } from "../services/api";
import type { AgentShieldFinding, GraphSummaryResponse, ReadinessResponse, ScanSummary } from "../types/api";

const SEV_COLORS: Record<string, string> = {
  critical: "#ef4444",
  high: "#f97316",
  medium: "#eab308",
  low: "#3b82f6",
  info: "#64748b",
};

export function DashboardPage({
  projectId,
  scanId,
  setScanId,
  readiness,
}: {
  projectId: string;
  scanId: string;
  setScanId: (v: string) => void;
  readiness: ReadinessResponse | null;
}) {
  const [scan, setScan] = useState<ScanSummary | null>(null);
  const [summary, setSummary] = useState<GraphSummaryResponse | null>(null);
  const [riskCount, setRiskCount] = useState<number>(0);
  const [avgRisk, setAvgRisk] = useState<number>(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [sevFilter, setSevFilter] = useState<string>("all");
  const [searchTerm, setSearchTerm] = useState("");

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      let sid = scanId;
      if (!sid) {
        const latest = await agentShieldApi.latestScan(projectId);
        sid = latest.data.scan_id;
        setScanId(sid);
      }
      const [sRes, gRes, rRes] = await Promise.all([
        agentShieldApi.getScan(sid, projectId, 200),
        agentShieldApi.graphSummary(sid, projectId).catch(() => null),
        agentShieldApi.risks(sid, projectId, 100).catch(() => null),
      ]);
      setScan(sRes.data);
      setSummary(gRes?.data ?? null);
      if (rRes?.data) {
        setRiskCount(rRes.data.total);
        const top = rRes.data.items.slice(0, 10);
        setAvgRisk(
          top.length
            ? Math.round((top.reduce((a, b) => a + b.graph_risk_score, 0) / top.length) * 100) / 100
            : 0
        );
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load dashboard data. Ensure backend is running.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, [projectId, scanId]);

  const sevData = scan
    ? Object.entries(scan.severity_counts).map(([name, value]) => ({ name, value }))
    : [];
  const labelData = summary
    ? Object.entries(summary.node_counts_by_label).map(([name, value]) => ({ name, value }))
    : [];

  const filteredFindings: AgentShieldFinding[] = (scan?.findings_page ?? []).filter((f) => {
    const matchSev = sevFilter === "all" || f.severity === sevFilter;
    const matchQ =
      !searchTerm ||
      f.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
      f.file.toLowerCase().includes(searchTerm.toLowerCase()) ||
      f.id.toLowerCase().includes(searchTerm.toLowerCase());
    return matchSev && matchQ;
  });

  return (
    <div className="max-w-[1440px] mx-auto px-6 pt-24 pb-20 space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="text-xs font-mono text-cyan-400 uppercase tracking-widest mb-2">
            Live Security Telemetry
          </div>
          <h1 className="font-display text-4xl font-bold bg-gradient-to-r from-red-400 via-orange-300 to-emerald-400 bg-clip-text text-transparent">Security Dashboard</h1>
        </div>
        <button
          onClick={loadData}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 rounded-xl glass hover:border-cyan-400 text-xs font-medium"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh Live Data
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-orange-500/15 border border-orange-500/40 text-xs text-orange-200 font-mono">
          {error}
        </div>
      )}

      {/* KPI Strip */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        {[
          { label: "AgentShield Score", value: scan ? `${scan.agentshield_score}/100` : "—", sub: scan ? `Grade ${scan.grade}` : "No scan", color: "text-red-400" },
          { label: "Total Findings", value: scan?.total_findings ?? "—", sub: scan ? `${scan.files_scanned} files` : "", color: "text-orange-400" },
          { label: "Graph Nodes", value: summary?.total_nodes ?? "—", sub: summary ? `${summary.total_edges} edges` : "", color: "text-cyan-400" },
          { label: "Correlated Risks", value: riskCount || "—", sub: avgRisk ? `Heuristic ${avgRisk}` : "", color: "text-violet-400" },
          { label: "Neo4j Status", value: readiness?.neo4j.connected ? "Online" : "Dev Mode", sub: readiness?.storage_mode ?? "offline", color: readiness?.neo4j.connected ? "text-emerald-400" : "text-amber-400" },
          { label: "LLM Provider", value: readiness?.llm_provider ?? "—", sub: readiness?.llm_available ? "Ready" : "Fallback", color: "text-blue-400" },
        ].map((k) => (
          <div key={k.label} className="glass rounded-2xl p-4">
            <div className="text-[11px] font-mono text-slate-400">{k.label}</div>
            <div className={`font-display text-2xl font-bold mt-1 ${k.color}`}>{k.value}</div>
            <div className="text-[11px] text-slate-500 mt-0.5">{k.sub}</div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid lg:grid-cols-2 gap-5">
        <div className="glass rounded-2xl p-5">
          <h2 className="font-display font-semibold mb-4">Severity Distribution</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={sevData} dataKey="value" nameKey="name" innerRadius={55} outerRadius={90} paddingAngle={3}>
                  {sevData.map((entry) => (
                    <Cell key={entry.name} fill={SEV_COLORS[entry.name] || "#7c3aed"} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ background: "#0b0e1f", border: "1px solid #334155", borderRadius: 10 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass rounded-2xl p-5">
          <h2 className="font-display font-semibold mb-4">Knowledge Graph Node Labels</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={labelData}>
                <XAxis dataKey="name" tick={{ fill: "#94a3b8", fontSize: 10 }} angle={-25} textAnchor="end" height={55} />
                <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#0b0e1f", border: "1px solid #334155", borderRadius: 10 }} />
                <Bar dataKey="value" fill="#7c3aed" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Findings Table */}
      <div className="glass rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-display font-semibold">Findings Explorer ({filteredFindings.length})</h2>
          <div className="flex flex-wrap gap-2">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
              <input
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search findings..."
                className="pl-8 pr-3 py-1.5 rounded-lg bg-[#080a17] border border-slate-700 text-xs outline-none focus:border-cyan-400"
              />
            </div>
            <select
              value={sevFilter}
              onChange={(e) => setSevFilter(e.target.value)}
              className="px-3 py-1.5 rounded-lg bg-[#080a17] border border-slate-700 text-xs outline-none"
            >
              <option value="all">All Severities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
              <option value="info">Info</option>
            </select>
          </div>
        </div>
        <div className="overflow-x-auto max-h-96">
          <table className="w-full text-left text-xs">
            <thead className="text-slate-400 border-b border-slate-800 sticky top-0 bg-[#0b0e1f]">
              <tr>
                <th className="py-2.5 px-3">Severity</th>
                <th className="py-2.5 px-3">Title</th>
                <th className="py-2.5 px-3">Category</th>
                <th className="py-2.5 px-3">File</th>
              </tr>
            </thead>
            <tbody>
              {filteredFindings.map((f, idx) => (
                <tr key={`${f.id}-${idx}`} className="border-b border-slate-800/50 hover:bg-slate-800/30">
                  <td className="py-2 px-3">
                    <span
                      className="px-2 py-0.5 rounded font-mono text-[10px] uppercase font-bold"
                      style={{
                        backgroundColor: `${SEV_COLORS[f.severity]}22`,
                        color: SEV_COLORS[f.severity],
                      }}
                    >
                      {f.severity}
                    </span>
                  </td>
                  <td className="py-2 px-3 text-slate-200">{f.title}</td>
                  <td className="py-2 px-3 font-mono text-slate-400">{f.category}</td>
                  <td className="py-2 px-3 font-mono text-cyan-300">{f.file}{f.line ? `:${f.line}` : ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
