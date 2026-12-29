import { lazy, Suspense, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Navbar } from "./layouts/Navbar";
import { HomePage } from "./pages/HomePage";
import { ArchitecturePage } from "./pages/ArchitecturePage";
import { DocumentationPage } from "./pages/DocumentationPage";
import { GettingStartedPage } from "./pages/GettingStartedPage";
import { ApiPlaygroundPage } from "./pages/ApiPlaygroundPage";
import { WorkflowPage } from "./pages/WorkflowPage";
import { DashboardPage } from "./pages/DashboardPage";
import { KnowledgeGraphPage } from "./pages/KnowledgeGraphPage";
import { AssistantPage } from "./pages/AssistantPage";
import { useBackendHealth, useTheme, useWebGLSupport } from "./hooks/useAppState";
import { PAGE_THEMES } from "./scenes/PageBackdrop3D";
import type { PageId } from "./types/api";

const PageBackdrop3D = lazy(() =>
  import("./scenes/PageBackdrop3D").then((m) => ({ default: m.PageBackdrop3D }))
);

export function App() {
  const [page, setPage] = useState<PageId>("home");
  const [projectId, setProjectId] = useState("demo-vulnerable");
  const [scanId, setScanId] = useState("");
  const { dark, toggle } = useTheme();
  const { readiness, online } = useBackendHealth();
  const webgl = useWebGLSupport();
  const activeTheme = PAGE_THEMES[page] || PAGE_THEMES.home;

  const navigate = (next: PageId) => {
    setPage(next);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <div className="min-h-screen flex flex-col relative">
      {/* Live domain-themed 3D animation backdrop on every inner page */}
      {page !== "home" && webgl && (
        <Suspense fallback={null}>
          <PageBackdrop3D theme={activeTheme} />
        </Suspense>
      )}
      <Navbar
        active={page}
        onNavigate={navigate}
        dark={dark}
        onToggleTheme={toggle}
        online={online}
      />

      <main className="flex-1 relative z-10">
        <AnimatePresence mode="wait">
          <motion.div
            key={page}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.22 }}
          >
            {page === "home" && (
              <HomePage onNavigate={navigate} readiness={readiness} online={online} />
            )}
            {page === "architecture" && <ArchitecturePage />}
            {page === "features" && <DocumentationPage mode="features" />}
            {page === "documentation" && <DocumentationPage mode="documentation" />}
            {page === "getting-started" && <GettingStartedPage />}
            {page === "playground" && <ApiPlaygroundPage />}
            {page === "workflow" && (
              <WorkflowPage
                projectId={projectId}
                setProjectId={setProjectId}
                scanId={scanId}
                setScanId={setScanId}
                onNavigate={navigate}
              />
            )}
            {page === "dashboard" && (
              <DashboardPage
                projectId={projectId}
                scanId={scanId}
                setScanId={setScanId}
                readiness={readiness}
              />
            )}
            {page === "knowledge-graph" && (
              <KnowledgeGraphPage
                projectId={projectId}
                scanId={scanId}
                setScanId={setScanId}
              />
            )}
            {page === "assistant" && (
              <AssistantPage
                projectId={projectId}
                scanId={scanId}
                setScanId={setScanId}
              />
            )}
          </motion.div>
        </AnimatePresence>
      </main>

      <footer className="border-t border-slate-800/70 py-6 px-6 text-xs text-slate-500">
        <div className="max-w-[1440px] mx-auto flex flex-wrap items-center justify-between gap-3">
          <span>AgentShield GraphRAG · Security, Connected.</span>
          <a
            href="https://github.com/08DevashishSrivastava/agentshield"
            target="_blank"
            rel="noreferrer"
            className="text-cyan-400 hover:underline font-mono"
          >
            github.com/08DevashishSrivastava/agentshield
          </a>
        </div>
      </footer>
    </div>
  );
}

export default App;
