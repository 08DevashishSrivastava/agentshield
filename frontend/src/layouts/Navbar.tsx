import { useState } from "react";
import { Github, Menu, Moon, Shield, Sun, X } from "lucide-react";
import { PAGE_THEMES } from "../scenes/PageBackdrop3D";
import type { PageId } from "../types/api";

interface NavItem {
  id: PageId;
  label: string;
}

const NAV_ITEMS: NavItem[] = [
  { id: "home", label: "Home" },
  { id: "architecture", label: "Architecture" },
  { id: "features", label: "Features" },
  { id: "getting-started", label: "Getting Started" },
  { id: "documentation", label: "Docs" },
  { id: "playground", label: "API Playground" },
  { id: "knowledge-graph", label: "Knowledge Graph" },
  { id: "dashboard", label: "Dashboard" },
  { id: "workflow", label: "Workflow" },
  { id: "assistant", label: "GraphRAG" },
];

interface NavbarProps {
  active: PageId;
  onNavigate: (page: PageId) => void;
  dark: boolean;
  onToggleTheme: () => void;
  online: boolean;
}

export function Navbar({ active, onNavigate, dark, onToggleTheme, online }: NavbarProps) {
  const [open, setOpen] = useState(false);

  return (
    <header className="fixed top-0 left-0 right-0 z-50 glass border-b border-slate-700/30">
      <div className="max-w-[1440px] mx-auto px-4 lg:px-6 h-16 flex items-center justify-between gap-3">
        <button
          onClick={() => onNavigate("home")}
          className="flex items-center gap-2.5 shrink-0 group"
        >
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-violet-600 via-blue-500 to-cyan-400 flex items-center justify-center shadow-glow">
            <Shield className="w-5 h-5 text-white" />
          </div>
          <div className="text-left leading-tight">
            <div className="font-display font-bold text-sm tracking-tight">
              AgentShield
            </div>
            <div className="text-[10px] font-mono text-cyan-400">GraphRAG 3D</div>
          </div>
        </button>

        <nav className="hidden xl:flex items-center gap-1">
          {NAV_ITEMS.map((item) => {
            const isActive = active === item.id;
            const th = PAGE_THEMES[item.id] || PAGE_THEMES.home;
            return (
              <button
                key={item.id}
                onClick={() => onNavigate(item.id)}
                style={
                  isActive
                    ? {
                        borderColor: `${th.primary}90`,
                        boxShadow: `0 0 18px ${th.primary}45`,
                        background: `linear-gradient(120deg, ${th.primary}38, ${th.secondary}28)`,
                      }
                    : undefined
                }
                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all border ${
                  isActive
                    ? "text-white"
                    : "border-transparent text-slate-300 hover:text-white hover:bg-slate-800/60"
                }`}
              >
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-2 shrink-0">
          <div
            className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-full glass text-[11px] font-mono"
            title={online ? "Backend connected" : "Backend offline"}
          >
            <span
              className={`w-2 h-2 rounded-full ${
                online ? "bg-emerald-400 shadow-[0_0_8px_#22c55e]" : "bg-orange-400"
              }`}
            />
            {online ? "API Live" : "API Offline"}
          </div>

          <button
            onClick={onToggleTheme}
            className="p-2 rounded-lg glass hover:bg-violet-600/20 transition-colors"
            aria-label="Toggle light/dark mode"
          >
            {dark ? <Sun className="w-4 h-4 text-amber-300" /> : <Moon className="w-4 h-4 text-violet-600" />}
          </button>

          <a
            href="https://github.com/08DevashishSrivastava/agentshield"
            target="_blank"
            rel="noreferrer"
            className="p-2 rounded-lg glass hover:bg-violet-600/20 transition-colors"
            aria-label="GitHub Repository"
          >
            <Github className="w-4 h-4" />
          </a>

          <button
            onClick={() => setOpen((o) => !o)}
            className="xl:hidden p-2 rounded-lg glass"
            aria-label="Toggle navigation menu"
          >
            {open ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
          </button>
        </div>
      </div>

      {open && (
        <div className="xl:hidden glass-strong border-t border-slate-700/40 px-4 py-3 grid grid-cols-2 gap-1.5">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              onClick={() => {
                onNavigate(item.id);
                setOpen(false);
              }}
              className={`px-3 py-2 rounded-lg text-left text-xs font-medium ${
                active === item.id
                  ? "bg-violet-600/30 text-white border border-violet-500/40"
                  : "text-slate-300 hover:bg-slate-800/60"
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>
      )}
    </header>
  );
}
