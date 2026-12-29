import { useState } from "react";
import { Check, Copy, Download, Play } from "lucide-react";
import { API_BASE_URL, apiRequest, ApiError } from "../services/api";
import { CodeBlock } from "../components/CodeBlock";

interface EndpointSpec {
  group: string;
  label: string;
  method: "GET" | "POST";
  path: string;
  defaultBody?: string;
}

const ENDPOINTS: EndpointSpec[] = [
  { group: "System", label: "Health", method: "GET", path: "/health" },
  { group: "System", label: "Readiness", method: "GET", path: "/ready" },
  { group: "Scans", label: "List Scans", method: "GET", path: "/api/v1/scans?project_id=demo-vulnerable" },
  { group: "Scans", label: "Latest Scan", method: "GET", path: "/api/v1/scans/latest?project_id=demo-vulnerable" },
  {
    group: "Scans",
    label: "Create Scan",
    method: "POST",
    path: "/api/v1/scans",
    defaultBody: JSON.stringify({ project_id: "demo-vulnerable", target_path: "agentshield-main/examples/vulnerable" }, null, 2),
  },
  {
    group: "Scans",
    label: "Import Scan",
    method: "POST",
    path: "/api/v1/scans/import",
    defaultBody: JSON.stringify({ project_id: "demo-vulnerable", report_path: "agentshield-main/dashboard/results.json", source_config_path: "agentshield-main/examples/vulnerable" }, null, 2),
  },
  { group: "Scans", label: "Get Scan", method: "GET", path: "/api/v1/scans/scan_9c4574b8257d?project_id=demo-vulnerable" },
  {
    group: "Graphs",
    label: "Build Graph",
    method: "POST",
    path: "/api/v1/graphs/build",
    defaultBody: JSON.stringify({ project_id: "demo-vulnerable", scan_id: "scan_9c4574b8257d", include_config_files: true, index_embeddings: true }, null, 2),
  },
  { group: "Graphs", label: "Graph Summary", method: "GET", path: "/api/v1/graphs/scan_9c4574b8257d/summary?project_id=demo-vulnerable" },
  {
    group: "Analysis",
    label: "Multi-Hop",
    method: "POST",
    path: "/api/v1/analysis/multi-hop",
    defaultBody: JSON.stringify({ project_id: "demo-vulnerable", scan_id: "scan_9c4574b8257d", max_depth: 4, max_results: 50 }, null, 2),
  },
  {
    group: "Analysis",
    label: "Correlate",
    method: "POST",
    path: "/api/v1/analysis/correlate",
    defaultBody: JSON.stringify({ project_id: "demo-vulnerable", scan_id: "scan_9c4574b8257d", max_depth: 4, persist_to_neo4j: false }, null, 2),
  },
  { group: "Analysis", label: "List Risks", method: "GET", path: "/api/v1/risks/scan_9c4574b8257d?project_id=demo-vulnerable" },
  {
    group: "Retrieval",
    label: "Hybrid Search",
    method: "POST",
    path: "/api/v1/retrieval/search",
    defaultBody: JSON.stringify({ project_id: "demo-vulnerable", scan_id: "scan_9c4574b8257d", query: "Which MCP servers expose critical risks?", mode: "hybrid", top_k: 5 }, null, 2),
  },
  {
    group: "GraphRAG",
    label: "Query Assistant",
    method: "POST",
    path: "/api/v1/graphrag/query",
    defaultBody: JSON.stringify({ project_id: "demo-vulnerable", scan_id: "scan_9c4574b8257d", question: "Which agents have excessive permissions and which MCP servers are risky?", mode: "hybrid", top_k: 5 }, null, 2),
  },
  {
    group: "Pipeline",
    label: "Run Pipeline",
    method: "POST",
    path: "/api/v1/pipeline/run",
    defaultBody: JSON.stringify({ project_id: "demo-vulnerable", target_path: "agentshield-main/examples/vulnerable", question: "Summarize top risks", retrieval_mode: "hybrid", top_k: 5, max_depth: 4 }, null, 2),
  },
];

export function ApiPlaygroundPage() {
  const [selected, setSelected] = useState<EndpointSpec>(ENDPOINTS[1]);
  const [pathInput, setPathInput] = useState(ENDPOINTS[1].path);
  const [bodyInput, setBodyInput] = useState(ENDPOINTS[1].defaultBody || "");
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState<number | null>(null);
  const [elapsed, setElapsed] = useState<number | null>(null);
  const [responseText, setResponseText] = useState<string>("");
  const [errorMsg, setErrorMsg] = useState<string>("");
  const [snippetLang, setSnippetLang] = useState<"curl" | "powershell" | "python" | "javascript">("curl");
  const [copied, setCopied] = useState(false);

  const pickEndpoint = (ep: EndpointSpec) => {
    setSelected(ep);
    setPathInput(ep.path);
    setBodyInput(ep.defaultBody || "");
    setErrorMsg("");
  };

  const execute = async () => {
    setLoading(true);
    setErrorMsg("");
    try {
      let parsedBody: unknown = undefined;
      if (selected.method === "POST" && bodyInput.trim()) {
        parsedBody = JSON.parse(bodyInput);
      }
      const res = await apiRequest(pathInput, { method: selected.method, body: parsedBody });
      setStatus(res.status);
      setElapsed(res.elapsedMs);
      setResponseText(JSON.stringify(res.data, null, 2));
    } catch (err) {
      if (err instanceof ApiError) {
        setStatus(err.status);
        setElapsed(err.elapsedMs);
        setErrorMsg(err.message);
        setResponseText(err.body ? JSON.stringify(err.body, null, 2) : "");
      } else {
        setErrorMsg(err instanceof Error ? err.message : "Invalid JSON or request error");
      }
    } finally {
      setLoading(false);
    }
  };

  const fullUrl = `${API_BASE_URL}${pathInput}`;
  const snippets = {
    curl:
      selected.method === "GET"
        ? `curl -X GET "${fullUrl}"`
        : `curl -X POST "${fullUrl}" -H "Content-Type: application/json" -d '${bodyInput.replace(/\n/g, " ")}'`,
    powershell:
      selected.method === "GET"
        ? `Invoke-RestMethod -Uri "${fullUrl}" -Method Get`
        : `$body = @'\n${bodyInput}\n'@\nInvoke-RestMethod -Uri "${fullUrl}" -Method Post -ContentType "application/json" -Body $body`,
    python:
      selected.method === "GET"
        ? `import httpx\nprint(httpx.get("${fullUrl}").json())`
        : `import httpx\npayload = ${bodyInput || "{}"}\nprint(httpx.post("${fullUrl}", json=payload).json())`,
    javascript:
      selected.method === "GET"
        ? `const res = await fetch("${fullUrl}");\nconsole.log(await res.json());`
        : `const res = await fetch("${fullUrl}", {\n  method: "POST",\n  headers: { "Content-Type": "application/json" },\n  body: JSON.stringify(${bodyInput || "{}"}),\n});\nconsole.log(await res.json());`,
  };

  const downloadResponse = () => {
    const blob = new Blob([responseText], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${selected.label.toLowerCase().replace(/\s+/g, "_")}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="max-w-[1440px] mx-auto px-6 pt-24 pb-20">
      <div className="mb-8">
        <div className="text-xs font-mono text-cyan-400 uppercase tracking-widest mb-2">
          Live OpenAPI Console
        </div>
        <h1 className="font-display text-4xl font-bold mb-2 bg-gradient-to-r from-amber-300 via-orange-400 to-yellow-300 bg-clip-text text-transparent">API Playground</h1>
        <p className="text-slate-400 text-sm">
          Execute every FastAPI endpoint directly against <code className="text-cyan-300 font-mono">{API_BASE_URL}</code>.
        </p>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        <aside className="lg:col-span-3 glass rounded-2xl p-3 space-y-1 max-h-[75vh] overflow-y-auto">
          {ENDPOINTS.map((ep) => {
            const active = selected.label === ep.label;
            return (
              <button
                key={ep.label}
                onClick={() => pickEndpoint(ep)}
                className={`w-full text-left px-3 py-2 rounded-xl text-xs flex items-center gap-2 transition ${
                  active ? "bg-violet-600/25 border border-violet-500/40 text-white" : "hover:bg-slate-800/60 text-slate-300"
                }`}
              >
                <span
                  className={`font-mono text-[10px] px-1.5 py-0.5 rounded font-semibold ${
                    ep.method === "GET" ? "bg-emerald-500/20 text-emerald-300" : "bg-blue-500/20 text-blue-300"
                  }`}
                >
                  {ep.method}
                </span>
                <span className="truncate">{ep.label}</span>
              </button>
            );
          })}
        </aside>

        <div className="lg:col-span-9 space-y-5">
          <div className="glass rounded-2xl p-5 space-y-4">
            <div className="flex flex-col sm:flex-row gap-2">
              <span className="font-mono text-xs px-3 py-2.5 rounded-xl bg-slate-800 text-cyan-300 font-bold shrink-0 text-center">
                {selected.method}
              </span>
              <input
                value={pathInput}
                onChange={(e) => setPathInput(e.target.value)}
                className="flex-1 px-3 py-2.5 rounded-xl bg-[#080a17] border border-slate-700/70 font-mono text-xs outline-none focus:border-cyan-400"
              />
              <button
                onClick={execute}
                disabled={loading}
                className="flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white text-xs font-semibold hover:opacity-95 disabled:opacity-50"
              >
                <Play className="w-3.5 h-3.5" />
                {loading ? "Running..." : "Execute"}
              </button>
            </div>

            {selected.method === "POST" && (
              <div>
                <div className="text-[11px] font-mono text-slate-400 mb-1.5">Request JSON Body</div>
                <textarea
                  value={bodyInput}
                  onChange={(e) => setBodyInput(e.target.value)}
                  rows={7}
                  className="w-full p-3 rounded-xl bg-[#080a17] border border-slate-700/70 font-mono text-xs text-slate-100 outline-none focus:border-cyan-400"
                />
              </div>
            )}

            {errorMsg && (
              <div className="p-3 rounded-xl bg-red-500/15 border border-red-500/40 text-xs text-red-200 font-mono">
                {errorMsg}
              </div>
            )}

            {responseText && (
              <div className="space-y-2">
                <div className="flex items-center justify-between text-xs font-mono">
                  <div className="flex items-center gap-3">
                    <span className={status && status < 400 ? "text-emerald-400" : "text-red-400"}>
                      HTTP {status}
                    </span>
                    {elapsed !== null && <span className="text-slate-400">{elapsed} ms</span>}
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={async () => {
                        await navigator.clipboard.writeText(responseText);
                        setCopied(true);
                        setTimeout(() => setCopied(false), 1500);
                      }}
                      className="flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-violet-600/30 text-slate-200"
                    >
                      {copied ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                      Copy
                    </button>
                    <button
                      onClick={downloadResponse}
                      className="flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-cyan-600/30 text-slate-200"
                    >
                      <Download className="w-3 h-3" />
                      Download
                    </button>
                  </div>
                </div>
                <pre className="p-4 rounded-xl bg-[#080a17] border border-slate-800 max-h-96 overflow-auto text-xs font-mono text-slate-200">
                  {responseText}
                </pre>
              </div>
            )}
          </div>

          <div className="glass rounded-2xl p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-xs font-mono text-cyan-400 uppercase">Code Examples</div>
              <div className="flex gap-1">
                {(["curl", "powershell", "python", "javascript"] as const).map((lang) => (
                  <button
                    key={lang}
                    onClick={() => setSnippetLang(lang)}
                    className={`px-2.5 py-1 rounded-lg text-[11px] font-mono ${
                      snippetLang === lang ? "bg-violet-600 text-white" : "bg-slate-800/80 text-slate-400 hover:text-white"
                    }`}
                  >
                    {lang}
                  </button>
                ))}
              </div>
            </div>
            <CodeBlock
              code={snippets[snippetLang]}
              lang={snippetLang === "curl" ? "bash" : snippetLang}
              title={snippetLang.toUpperCase()}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
