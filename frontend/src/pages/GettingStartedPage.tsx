import { useState } from "react";
import { CodeBlock } from "../components/CodeBlock";

const STEPS = [
  {
    title: "1. Clone Repository",
    ps: "git clone https://github.com/08DevashishSrivastava/agentshield.git\ncd agentshield",
    sh: "git clone https://github.com/08DevashishSrivastava/agentshield.git\ncd agentshield",
  },
  {
    title: "2. Build Original AgentShield Scanner (Node.js 20+)",
    ps: "cd agentshield-main\nnpm install\nnpm run build\ncd ..",
    sh: "cd agentshield-main && npm install && npm run build && cd ..",
  },
  {
    title: "3. Python Dependencies & Environment Variables",
    ps: "python -m pip install -r fastapi_backend/requirements.txt\nCopy-Item fastapi_backend/.env.example fastapi_backend/.env",
    sh: "python3 -m pip install -r fastapi_backend/requirements.txt\ncp fastapi_backend/.env.example fastapi_backend/.env",
  },
  {
    title: "4. Start Neo4j via Docker Compose (Optional)",
    ps: "docker compose up -d neo4j\nTest-NetConnection -ComputerName localhost -Port 7687",
    sh: "docker compose up -d neo4j\nnc -zv localhost 7687",
  },
  {
    title: "5. Optional Local LLM with Ollama (CPU 16 GB RAM)",
    ps: "ollama pull llama3.2:3b\n# In fastapi_backend/.env set:\n# LLM_PROVIDER=ollama\n# OLLAMA_MODEL=llama3.2:3b",
    sh: "ollama pull llama3.2:3b\n# In fastapi_backend/.env set:\n# LLM_PROVIDER=ollama\n# OLLAMA_MODEL=llama3.2:3b",
  },
  {
    title: "6. Start FastAPI Backend",
    ps: "python -m uvicorn fastapi_backend.main:app --host 127.0.0.1 --port 8000",
    sh: "python3 -m uvicorn fastapi_backend.main:app --host 127.0.0.1 --port 8000",
  },
  {
    title: "7. Start 3D React Frontend",
    ps: "cd frontend\nnpm install\nCopy-Item .env.example .env\nnpm run dev",
    sh: "cd frontend && npm install && cp .env.example .env && npm run dev",
  },
  {
    title: "8. Verify API, Demo & Tests",
    ps: "Invoke-RestMethod http://127.0.0.1:8000/ready\npython fastapi_backend/scripts/run_demo.py\npython -m pytest tests -v",
    sh: "curl http://127.0.0.1:8000/ready\npython3 fastapi_backend/scripts/run_demo.py\npython3 -m pytest tests -v",
  },
];

export function GettingStartedPage() {
  const [os, setOs] = useState<"powershell" | "bash">("powershell");

  return (
    <div className="max-w-5xl mx-auto px-6 pt-24 pb-20">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-10">
        <div>
          <div className="text-xs font-mono text-cyan-400 uppercase tracking-widest mb-2">
            Installation Guide
          </div>
          <h1 className="font-display text-4xl font-bold mb-2 bg-gradient-to-r from-emerald-300 via-teal-300 to-lime-300 bg-clip-text text-transparent">Getting Started</h1>
          <p className="text-slate-400 text-sm">
            Exact copy-pasteable commands for Windows PowerShell and Linux/macOS shells.
          </p>
        </div>
        <div className="inline-flex glass rounded-xl p-1 shrink-0">
          <button
            onClick={() => setOs("powershell")}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-medium ${
              os === "powershell" ? "bg-violet-600 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            PowerShell
          </button>
          <button
            onClick={() => setOs("bash")}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-medium ${
              os === "bash" ? "bg-violet-600 text-white" : "text-slate-400 hover:text-white"
            }`}
          >
            Linux / Bash
          </button>
        </div>
      </div>

      <div className="space-y-5">
        {STEPS.map((s) => (
          <div key={s.title} className="glass rounded-2xl p-5 space-y-3">
            <h2 className="font-display font-semibold text-lg">{s.title}</h2>
            <CodeBlock
              code={os === "powershell" ? s.ps : s.sh}
              lang={os === "powershell" ? "powershell" : "bash"}
              title={os === "powershell" ? "Windows PowerShell" : "Linux / macOS"}
            />
          </div>
        ))}
      </div>
    </div>
  );
}
