import { useEffect, useState } from "react";
import { Check, Copy } from "lucide-react";
import { codeToHtml } from "shiki";

interface CodeBlockProps {
  code: string;
  lang?: string;
  title?: string;
}

export function CodeBlock({ code, lang = "bash", title }: CodeBlockProps) {
  const [html, setHtml] = useState<string>("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    let active = true;
    codeToHtml(code, {
      lang: lang === "powershell" ? "powershell" : lang,
      theme: "tokyo-night",
    })
      .then((out) => {
        if (active) setHtml(out);
      })
      .catch(() => {
        if (active) setHtml("");
      });
    return () => {
      active = false;
    };
  }, [code, lang]);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1600);
  };

  return (
    <div className="rounded-xl overflow-hidden border border-slate-700/60 bg-[#0b0e1f]">
      <div className="flex items-center justify-between px-4 py-2 border-b border-slate-800/80 bg-[#080a17]">
        <span className="font-mono text-xs text-slate-400">
          {title || lang.toUpperCase()}
        </span>
        <button
          onClick={handleCopy}
          className="flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-md bg-slate-800/80 hover:bg-violet-600/30 text-slate-200 transition-colors"
        >
          {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      {html ? (
        <div
          className="p-4 overflow-x-auto text-xs font-mono leading-relaxed [&>pre]:!bg-transparent [&>pre]:!m-0"
          dangerouslySetInnerHTML={{ __html: html }}
        />
      ) : (
        <pre className="p-4 overflow-x-auto text-xs font-mono text-slate-200 leading-relaxed">
          <code>{code}</code>
        </pre>
      )}
    </div>
  );
}
