import { lazy, Suspense } from "react";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BookOpen,
  Cpu,
  GitBranch,
  Layers,
  Lock,
  MessageSquareCode,
  Play,
  ShieldCheck,
} from "lucide-react";
import type { PageId, ReadinessResponse } from "../types/api";
import { useWebGLSupport } from "../hooks/useAppState";

const HeroScene = lazy(() =>
  import("../scenes/HeroScene").then((m) => ({ default: m.HeroScene }))
);

interface HomePageProps {
  onNavigate: (page: PageId) => void;
  readiness: ReadinessResponse | null;
  online: boolean;
}

const HIGHLIGHTS = [
  { icon: Layers, title: "13 Node · 11 Edge Schema", desc: "Grounded Neo4j knowledge graph connecting agents, MCP servers, permissions, and vulnerabilities.", color: "text-cyan-400" },
  { icon: GitBranch, title: "7 Multi-Hop Detections", desc: "Detects excessive permissions, shared vulnerable MCPs, policy conflicts, and sensitive resource paths.", color: "text-violet-400" },
  { icon: Cpu, title: "Hybrid Retrieval (RRF)", desc: "Reciprocal Rank Fusion over real graph paths and CPU-friendly MiniLM-L6-v2 384-dim embeddings.", color: "text-blue-400" },
  { icon: MessageSquareCode, title: "Grounded GraphRAG QA", desc: "Ollama or OpenAI-compatible answers with explicit deterministic fallback and entity resolution.", color: "text-emerald-400" },
  { icon: Lock, title: "Zero Secret Leakage", desc: "Automatic redaction, parameterized Cypher, path containment, and prompt-injection neutralization.", color: "text-orange-400" },
  { icon: ShieldCheck, title: "Preserved CLI Scanner", desc: "Runs the real AgentShield TypeScript scanner via safe subprocess without duplicating rules.", color: "text-pink-400" },
];

export function HomePage({ onNavigate, readiness, online }: HomePageProps) {
  const webgl = useWebGLSupport();

  return (
    <div className="relative">
      {/* Full-screen Live 3D Hero */}
      <section className="relative min-h-screen w-full overflow-hidden flex items-center">
        <div className="absolute inset-0 z-0">
          {webgl ? (
            <Suspense
              fallback={
                <img
                  src="/assets/hero-banner.jpg"
                  alt="AgentShield 3D Hero"
                  className="w-full h-full object-cover opacity-80"
                />
              }
            >
              <HeroScene />
            </Suspense>
          ) : (
            <img
              src="/assets/hero-banner.jpg"
              alt="AgentShield 3D Hero Fallback"
              className="w-full h-full object-cover opacity-80"
            />
          )}
          {/* Subtle readability vignette */}
          <div className="absolute inset-0 bg-gradient-to-b from-[#05060f]/60 via-[#05060f]/25 to-[#05060f]" />
        </div>

        <div className="relative z-10 max-w-[1440px] mx-auto px-6 pt-28 pb-20 w-full">
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7 }}
            className="max-w-3xl"
          >
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full glass text-xs font-mono text-cyan-300 mb-6">
              <span
                className={`w-2 h-2 rounded-full ${
                  online ? "bg-emerald-400 animate-pulse" : "bg-orange-400"
                }`}
              />
              {online
                ? `Backend Connected · Mode: ${readiness?.storage_mode ?? "live"}`
                : "Interactive 3D View · Drag to Orbit Shield"}
            </div>

            <h1 className="font-display text-5xl sm:text-7xl font-bold tracking-tight leading-[1.04] gradient-text mb-6">
              Security, Connected.
            </h1>

            <p className="text-base sm:text-lg text-slate-300 leading-relaxed max-w-2xl mb-8">
              Turn isolated AI agent config findings into a live{" "}
              <span className="text-cyan-300 font-medium">3D knowledge graph</span>,{" "}
              <span className="text-violet-300 font-medium">multi-hop attack paths</span>, and{" "}
              <span className="text-emerald-300 font-medium">evidence-grounded GraphRAG answers</span>{" "}
              — powered by the existing AgentShield TypeScript scanner.
            </p>

            <div className="flex flex-wrap gap-3.5">
              <button
                onClick={() => onNavigate("workflow")}
                className="flex items-center gap-2 px-6 py-3.5 rounded-xl bg-gradient-to-r from-violet-600 via-blue-600 to-cyan-500 text-white font-semibold text-sm shadow-glow hover:opacity-95 transition"
              >
                <Play className="w-4 h-4" />
                Start Security Scan
              </button>
              <button
                onClick={() => onNavigate("documentation")}
                className="flex items-center gap-2 px-6 py-3.5 rounded-xl glass-strong text-white font-semibold text-sm hover:border-cyan-400/50 transition"
              >
                <BookOpen className="w-4 h-4 text-cyan-400" />
                Explore Documentation
              </button>
              <button
                onClick={() => onNavigate("playground")}
                className="flex items-center gap-2 px-5 py-3.5 rounded-xl glass text-slate-200 font-medium text-sm hover:text-white transition"
              >
                API Playground
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </motion.div>

          {/* Compact live metrics strip */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.25, duration: 0.6 }}
            className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-14 max-w-3xl"
          >
            {[
              { label: "Retrieval MRR", value: "1.000", sub: "Vector · 26Q benchmark" },
              { label: "Hybrid Precision@5", value: "0.954", sub: "Graph + Vector RRF" },
              { label: "Graph Schema", value: "13 / 11", sub: "Nodes / Edge Types" },
              { label: "Multi-Hop Rules", value: "7", sub: "Bounded Traversal" },
            ].map((m) => (
              <div key={m.label} className="glass rounded-2xl p-4">
                <div className="font-display text-2xl font-bold text-white">{m.value}</div>
                <div className="text-xs font-medium text-cyan-300 mt-0.5">{m.label}</div>
                <div className="text-[11px] text-slate-400">{m.sub}</div>
              </div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* Feature Highlights */}
      <section className="max-w-[1440px] mx-auto px-6 py-20">
        <div className="flex flex-col md:flex-row md:items-end justify-between mb-10 gap-4">
          <div>
            <div className="text-xs font-mono text-cyan-400 uppercase tracking-widest mb-2">
              Platform Capabilities
            </div>
            <h2 className="font-display text-3xl sm:text-4xl font-bold">
              Built for Real AI Agent Security Audits
            </h2>
          </div>
          <button
            onClick={() => onNavigate("architecture")}
            className="text-sm text-cyan-400 hover:text-cyan-300 flex items-center gap-1.5"
          >
            Inspect Interactive Architecture <ArrowRight className="w-4 h-4" />
          </button>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
          {HIGHLIGHTS.map((item, idx) => {
            const Icon = item.icon;
            return (
              <motion.div
                key={item.title}
                initial={{ opacity: 0, y: 18 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: idx * 0.05 }}
                className="glass rounded-2xl p-6 hover:border-violet-500/40 transition group"
              >
                <div className="w-11 h-11 rounded-xl bg-slate-800/80 flex items-center justify-center mb-4 group-hover:scale-105 transition">
                  <Icon className={`w-5 h-5 ${item.color}`} />
                </div>
                <h3 className="font-display font-semibold text-lg mb-2">{item.title}</h3>
                <p className="text-sm text-slate-400 leading-relaxed">{item.desc}</p>
              </motion.div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
