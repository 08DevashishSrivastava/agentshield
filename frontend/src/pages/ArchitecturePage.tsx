import { useState } from "react";
import { motion } from "framer-motion";
import { ArrowRight, CheckCircle2 } from "lucide-react";
import { MODULE_DOCS, type ModuleDoc } from "../documentation/modulesData";
import { CodeBlock } from "../components/CodeBlock";

const PIPELINE_ORDER = [
  "original-scanner",
  "fastapi-backend",
  "graph-builder",
  "neo4j-database",
  "multi-hop",
  "correlation",
  "embedding-engine",
  "hybrid-retrieval",
  "graphrag-engine",
];

export function ArchitecturePage() {
  const ordered = PIPELINE_ORDER.map(
    (id) => MODULE_DOCS.find((m) => m.id === id)!
  ).filter(Boolean);
  const [selected, setSelected] = useState<ModuleDoc>(ordered[2]);

  return (
    <div className="max-w-[1440px] mx-auto px-6 pt-24 pb-20">
      <div className="mb-10">
        <div className="text-xs font-mono text-cyan-400 uppercase tracking-widest mb-2">
          Interactive Pipeline
        </div>
        <h1 className="font-display text-4xl font-bold mb-3 bg-gradient-to-r from-blue-400 via-cyan-300 to-emerald-400 bg-clip-text text-transparent">
          System Architecture
        </h1>
        <p className="text-slate-400 max-w-2xl">
          Click any module in the animated pipeline to inspect its exact purpose,
          inputs, outputs, source files, API endpoints, and execution command.
        </p>
      </div>

      {/* 3D Visual Overview */}
      <div className="glass rounded-2xl overflow-hidden mb-10 border border-violet-500/25">
        <img
          src="/assets/architecture-3d.jpg"
          alt="3D Layered Architecture Pipeline"
          className="w-full max-h-[380px] object-cover"
        />
      </div>

      {/* Animated clickable flow nodes */}
      <div className="flex flex-wrap items-center gap-2 mb-8">
        {ordered.map((mod, idx) => {
          const active = selected.id === mod.id;
          return (
            <div key={mod.id} className="flex items-center gap-2">
              <motion.button
                whileHover={{ y: -3, scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => setSelected(mod)}
                className={`px-4 py-3 rounded-xl text-left transition border ${
                  active
                    ? "glass-strong border-cyan-400/70 shadow-glow-cyan"
                    : "glass border-slate-700/40 hover:border-violet-500/50"
                }`}
              >
                <div className="flex items-center gap-2">
                  <span
                    className="w-2.5 h-2.5 rounded-full"
                    style={{ backgroundColor: mod.color, boxShadow: `0 0 10px ${mod.color}` }}
                  />
                  <span className="font-display font-semibold text-sm">{mod.title}</span>
                </div>
                <div className="text-[11px] font-mono text-slate-400 mt-1">{mod.folder}</div>
              </motion.button>
              {idx < ordered.length - 1 && (
                <motion.div
                  animate={{ x: [0, 4, 0], opacity: [0.4, 1, 0.4] }}
                  transition={{ repeat: Infinity, duration: 1.8, delay: idx * 0.15 }}
                >
                  <ArrowRight className="w-4 h-4 text-cyan-400 hidden sm:block" />
                </motion.div>
              )}
            </div>
          );
        })}
      </div>

      {/* Selected Module Detail Panel */}
      <motion.div
        key={selected.id}
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className="glass-strong rounded-2xl p-6 lg:p-8 grid lg:grid-cols-2 gap-6"
      >
        <div className="space-y-4">
          <div className="flex items-center gap-3">
            <span
              className="w-3.5 h-3.5 rounded-full"
              style={{ backgroundColor: selected.color }}
            />
            <h2 className="font-display text-2xl font-bold">{selected.title}</h2>
            <span className="font-mono text-xs px-2.5 py-1 rounded-full bg-slate-800 text-cyan-300">
              {selected.folder}
            </span>
          </div>
          <p className="text-slate-300 text-sm leading-relaxed">{selected.shortDesc}</p>
          <div>
            <h3 className="text-xs font-mono text-cyan-400 uppercase mb-1">Working Process</h3>
            <p className="text-sm text-slate-400 leading-relaxed">{selected.howItWorks}</p>
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            <div className="glass rounded-xl p-3.5">
              <div className="text-[11px] font-mono text-violet-300 uppercase mb-1">Inputs</div>
              <div className="text-xs text-slate-300">{selected.inputs}</div>
            </div>
            <div className="glass rounded-xl p-3.5">
              <div className="text-[11px] font-mono text-emerald-300 uppercase mb-1">Outputs</div>
              <div className="text-xs text-slate-300">{selected.outputs}</div>
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <div>
            <h3 className="text-xs font-mono text-cyan-400 uppercase mb-2">Source Files</h3>
            <div className="flex flex-wrap gap-1.5">
              {selected.files.map((f) => (
                <span key={f} className="font-mono text-[11px] px-2.5 py-1 rounded-lg bg-slate-800/80 text-slate-200">
                  {f}
                </span>
              ))}
            </div>
          </div>
          <div>
            <h3 className="text-xs font-mono text-cyan-400 uppercase mb-2">API Endpoints</h3>
            <div className="space-y-1">
              {selected.endpoints.map((ep) => (
                <div key={ep} className="flex items-center gap-2 text-xs font-mono text-slate-300">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                  {ep}
                </div>
              ))}
            </div>
          </div>
          <CodeBlock code={selected.command} lang="bash" title="Execution Command" />
        </div>
      </motion.div>
    </div>
  );
}
