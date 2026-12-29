import { useState } from "react";
import { Search } from "lucide-react";
import { MODULE_DOCS } from "../documentation/modulesData";
import { CodeBlock } from "../components/CodeBlock";

export function DocumentationPage({ mode = "documentation" }: { mode?: "features" | "documentation" }) {
  const [selectedId, setSelectedId] = useState(MODULE_DOCS[0].id);
  const [query, setQuery] = useState("");

  const filtered = MODULE_DOCS.filter(
    (m) =>
      m.title.toLowerCase().includes(query.toLowerCase()) ||
      m.folder.toLowerCase().includes(query.toLowerCase()) ||
      m.shortDesc.toLowerCase().includes(query.toLowerCase())
  );
  const doc = MODULE_DOCS.find((m) => m.id === selectedId) || MODULE_DOCS[0];

  return (
    <div className="max-w-[1440px] mx-auto px-6 pt-24 pb-20">
      <div className="mb-8">
        <div className="text-xs font-mono text-cyan-400 uppercase tracking-widest mb-2">
          {mode === "features" ? "Feature Reference" : "Technical Documentation"}
        </div>
        <h1
          className={`font-display text-4xl font-bold mb-2 bg-clip-text text-transparent bg-gradient-to-r ${
            mode === "features"
              ? "from-pink-400 via-amber-300 to-violet-400"
              : "from-indigo-300 via-sky-300 to-violet-300"
          }`}
        >
          {mode === "features" ? "Module Capabilities & Guides" : "AgentShield GraphRAG Docs"}
        </h1>
        <p className="text-slate-400 text-sm">
          Grounded directly in the actual Python and TypeScript source files of this repository.
        </p>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        <aside className="lg:col-span-3 space-y-3">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter modules..."
              className="w-full pl-9 pr-3 py-2 rounded-xl glass text-sm outline-none focus:border-cyan-400/60"
            />
          </div>
          <div className="glass rounded-2xl p-2 space-y-1">
            {filtered.map((m) => (
              <button
                key={m.id}
                onClick={() => setSelectedId(m.id)}
                className={`w-full text-left px-3 py-2.5 rounded-xl text-xs transition flex items-center gap-2 ${
                  doc.id === m.id
                    ? "bg-violet-600/25 text-white border border-violet-500/40"
                    : "text-slate-300 hover:bg-slate-800/60"
                }`}
              >
                <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: m.color }} />
                <div>
                  <div className="font-medium">{m.title}</div>
                  <div className="font-mono text-[10px] text-slate-400">{m.folder}</div>
                </div>
              </button>
            ))}
          </div>
        </aside>

        <article className="lg:col-span-9 glass rounded-2xl p-6 lg:p-8 space-y-6">
          <div className="flex flex-wrap items-center gap-3">
            <span className="w-3.5 h-3.5 rounded-full" style={{ backgroundColor: doc.color }} />
            <h2 className="font-display text-3xl font-bold">{doc.title}</h2>
            <span className="font-mono text-xs px-2.5 py-1 rounded-full bg-slate-800 text-cyan-300">
              {doc.folder}
            </span>
          </div>

          <section>
            <h3 className="text-xs font-mono text-cyan-400 uppercase mb-1.5">What It Does</h3>
            <p className="text-sm text-slate-300 leading-relaxed">{doc.shortDesc}</p>
          </section>

          <section>
            <h3 className="text-xs font-mono text-cyan-400 uppercase mb-1.5">How It Works</h3>
            <p className="text-sm text-slate-400 leading-relaxed">{doc.howItWorks}</p>
          </section>

          <section>
            <h3 className="text-xs font-mono text-cyan-400 uppercase mb-1.5">How To Use It</h3>
            <p className="text-sm text-slate-400 leading-relaxed">{doc.howToUse}</p>
          </section>

          <section>
            <h3 className="text-xs font-mono text-cyan-400 uppercase mb-2">Actual Functions &amp; Classes</h3>
            <div className="flex flex-wrap gap-2">
              {doc.functions.map((fn) => (
                <code key={fn} className="text-xs px-2.5 py-1 rounded-lg bg-violet-950/60 border border-violet-500/30 text-violet-200 font-mono">
                  {fn}
                </code>
              ))}
            </div>
          </section>

          <section className="space-y-3">
            <h3 className="text-xs font-mono text-cyan-400 uppercase">Execution Command</h3>
            <CodeBlock code={doc.command} lang="bash" title="Run / Verify" />
          </section>

          {doc.exampleRequest && (
            <section className="space-y-2">
              <h3 className="text-xs font-mono text-cyan-400 uppercase">Example Request</h3>
              <CodeBlock code={doc.exampleRequest} lang="json" title="JSON Request" />
            </section>
          )}

          {doc.exampleResponse && (
            <section className="space-y-2">
              <h3 className="text-xs font-mono text-cyan-400 uppercase">Example Response</h3>
              <CodeBlock code={doc.exampleResponse} lang="json" title="JSON Response" />
            </section>
          )}

          <section className="rounded-xl p-4 bg-orange-500/10 border border-orange-500/30">
            <h3 className="text-xs font-mono text-orange-300 uppercase mb-1">Troubleshooting</h3>
            <p className="text-xs text-slate-300 leading-relaxed">{doc.troubleshooting}</p>
          </section>
        </article>
      </div>
    </div>
  );
}
