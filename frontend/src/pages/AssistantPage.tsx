import { useState } from "react";
import { Loader2, Send, Sparkles } from "lucide-react";
import { agentShieldApi } from "../services/api";
import type { GraphRAGAnswer, RetrievalMode } from "../types/api";

const SUGGESTED = [
  "Which agents have excessive permissions and which MCP servers are risky?",
  "Which hooks expose SSH keys or ANTHROPIC_API_KEY?",
  "Which hardcoded secrets or database credentials were detected?",
  "How can these correlated security risks be reduced?",
];

export function AssistantPage({
  projectId,
  scanId,
  setScanId,
}: {
  projectId: string;
  scanId: string;
  setScanId: (v: string) => void;
}) {
  const [question, setQuestion] = useState(SUGGESTED[0]);
  const [mode, setMode] = useState<RetrievalMode>("hybrid");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [history, setHistory] = useState<GraphRAGAnswer[]>([]);

  const ask = async (qText?: string) => {
    const q = (qText ?? question).trim();
    if (!q) return;
    setLoading(true);
    setError("");
    try {
      let sid = scanId;
      if (!sid) {
        const latest = await agentShieldApi.latestScan(projectId);
        sid = latest.data.scan_id;
        setScanId(sid);
      }
      const res = await agentShieldApi.queryGraphRAG(projectId, sid, q, mode, 6);
      setHistory((prev) => [res.data, ...prev]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to query GraphRAG API.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-6xl mx-auto px-6 pt-24 pb-20 space-y-6">
      <div>
        <div className="text-xs font-mono text-cyan-400 uppercase tracking-widest mb-2">
          Evidence-Grounded AI
        </div>
        <h1 className="font-display text-4xl font-bold mb-2 bg-gradient-to-r from-fuchsia-400 via-purple-300 to-cyan-300 bg-clip-text text-transparent">GraphRAG Assistant</h1>
        <p className="text-slate-400 text-sm">
          Ask natural-language security questions grounded strictly in retrieved graph paths, entities, and redacted evidence.
        </p>
      </div>

      <div className="glass rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap gap-2">
          {SUGGESTED.map((s) => (
            <button
              key={s}
              onClick={() => {
                setQuestion(s);
                void ask(s);
              }}
              className="text-xs px-3 py-1.5 rounded-full bg-slate-800/80 hover:bg-violet-600/30 border border-slate-700 text-slate-200 transition"
            >
              {s}
            </button>
          ))}
        </div>

        <div className="flex flex-col sm:flex-row gap-2">
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") void ask();
            }}
            placeholder="Ask a security question..."
            className="flex-1 px-4 py-3 rounded-xl bg-[#080a17] border border-slate-700 text-sm outline-none focus:border-cyan-400"
          />
          <select
            value={mode}
            onChange={(e) => setMode(e.target.value as RetrievalMode)}
            className="px-3 py-3 rounded-xl bg-[#080a17] border border-slate-700 text-xs font-mono outline-none"
          >
            <option value="hybrid">hybrid (RRF)</option>
            <option value="graph">graph</option>
            <option value="vector">vector</option>
          </select>
          <button
            onClick={() => void ask()}
            disabled={loading}
            className="flex items-center justify-center gap-2 px-5 py-3 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white text-sm font-semibold disabled:opacity-50"
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
            Ask
          </button>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-red-500/15 border border-red-500/40 text-xs font-mono text-red-200">
            {error}
          </div>
        )}
      </div>

      <div className="space-y-5">
        {history.map((ans, idx) => (
          <div key={idx} className="glass-strong rounded-2xl p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2 font-display font-semibold">
                <Sparkles className="w-4 h-4 text-cyan-400" />
                {ans.question}
              </div>
              <div className="flex flex-wrap gap-2 text-[11px] font-mono">
                <span className="px-2 py-0.5 rounded bg-slate-800 text-cyan-300">{ans.retrieval_mode}</span>
                <span className="px-2 py-0.5 rounded bg-violet-950 text-violet-200">{ans.provider_used}</span>
                <span className={`px-2 py-0.5 rounded ${ans.deterministic_fallback ? "bg-amber-500/20 text-amber-300" : "bg-emerald-500/20 text-emerald-300"}`}>
                  {ans.generation_mode}
                </span>
              </div>
            </div>

            <pre className="whitespace-pre-wrap text-sm text-slate-200 leading-relaxed font-sans">
              {ans.security_explanation}
            </pre>

            {ans.affected_entities.length > 0 && (
              <div>
                <div className="text-xs font-mono text-cyan-400 uppercase mb-2">
                  Affected Entities ({ans.affected_entities.length})
                </div>
                <div className="flex flex-wrap gap-2">
                  {ans.affected_entities.map((e) => (
                    <span key={e.entity_id} className="text-xs px-2.5 py-1 rounded-lg bg-slate-800/90 border border-slate-700 font-mono">
                      <span className="text-cyan-300">{e.label}</span>:{e.name}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {ans.graph_paths.length > 0 && (
              <div>
                <div className="text-xs font-mono text-violet-300 uppercase mb-2">
                  Graph Paths ({ans.graph_paths.length})
                </div>
                <div className="space-y-1.5">
                  {ans.graph_paths.map((p, pi) => (
                    <div key={pi} className="text-xs font-mono p-2.5 rounded-lg bg-[#080a17] border border-slate-800 text-slate-300 overflow-x-auto">
                      {p.summary}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {ans.supporting_evidence.length > 0 && (
              <div>
                <div className="text-xs font-mono text-emerald-300 uppercase mb-2">
                  Supporting Evidence ({ans.supporting_evidence.length})
                </div>
                <ul className="space-y-1 text-xs text-slate-300 list-disc pl-5">
                  {ans.supporting_evidence.map((ev, ei) => (
                    <li key={ei} className="font-mono break-all">{ev}</li>
                  ))}
                </ul>
              </div>
            )}

            {ans.limitations.length > 0 && (
              <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs text-amber-200">
                <span className="font-mono font-bold uppercase mr-2">Limitations:</span>
                {ans.limitations.join(" ")}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
