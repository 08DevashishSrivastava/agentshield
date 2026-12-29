import { useEffect, useState } from "react";
import { agentShieldApi } from "../services/api";
import type { ReadinessResponse } from "../types/api";

export function useTheme() {
  const [dark, setDark] = useState<boolean>(() => {
    const saved = localStorage.getItem("agentshield-theme");
    return saved ? saved === "dark" : true;
  });

  useEffect(() => {
    const root = document.documentElement;
    if (dark) {
      root.classList.add("dark");
      root.classList.remove("light");
    } else {
      root.classList.remove("dark");
      root.classList.add("light");
    }
    localStorage.setItem("agentshield-theme", dark ? "dark" : "light");
  }, [dark]);

  return { dark, toggle: () => setDark((d) => !d) };
}

export function useBackendHealth() {
  const [readiness, setReadiness] = useState<ReadinessResponse | null>(null);
  const [online, setOnline] = useState<boolean>(false);
  const [checking, setChecking] = useState<boolean>(true);

  const check = async () => {
    setChecking(true);
    try {
      const { data } = await agentShieldApi.ready();
      setReadiness(data);
      setOnline(true);
    } catch {
      setReadiness(null);
      setOnline(false);
    } finally {
      setChecking(false);
    }
  };

  useEffect(() => {
    void check();
  }, []);

  return { readiness, online, checking, refresh: check };
}

export function useWebGLSupport() {
  const [supported, setSupported] = useState(true);
  useEffect(() => {
    try {
      const canvas = document.createElement("canvas");
      const gl = canvas.getContext("webgl2") || canvas.getContext("webgl");
      setSupported(Boolean(gl));
    } catch {
      setSupported(false);
    }
  }, []);
  return supported;
}
