import { useMemo, useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Float, Line, Sparkles } from "@react-three/drei";
import * as THREE from "three";

export type BackdropVariant =
  | "rings"
  | "helix"
  | "cubes"
  | "grid"
  | "waves"
  | "neural";

export interface PageTheme {
  id: string;
  primary: string;
  secondary: string;
  accent: string;
  gradient: string;
  badgeClass: string;
  variant: BackdropVariant;
  glowBg: string;
}

export const PAGE_THEMES: Record<string, PageTheme> = {
  home: {
    id: "home",
    primary: "#7c3aed",
    secondary: "#22d3ee",
    accent: "#ec4899",
    gradient: "from-violet-400 via-cyan-300 to-pink-400",
    badgeClass: "border-violet-500/50 bg-violet-600/25 text-violet-100",
    variant: "rings",
    glowBg: "rgba(124,58,237,0.18)",
  },
  architecture: {
    id: "architecture",
    primary: "#3b82f6",
    secondary: "#06b6d4",
    accent: "#22c55e",
    gradient: "from-blue-400 via-cyan-300 to-emerald-400",
    badgeClass: "border-blue-500/50 bg-blue-600/25 text-blue-100",
    variant: "cubes",
    glowBg: "rgba(59,130,246,0.18)",
  },
  features: {
    id: "features",
    primary: "#ec4899",
    secondary: "#f59e0b",
    accent: "#a855f7",
    gradient: "from-pink-400 via-amber-300 to-violet-400",
    badgeClass: "border-pink-500/50 bg-pink-600/25 text-pink-100",
    variant: "helix",
    glowBg: "rgba(236,72,153,0.18)",
  },
  "getting-started": {
    id: "getting-started",
    primary: "#10b981",
    secondary: "#14b8a6",
    accent: "#84cc16",
    gradient: "from-emerald-300 via-teal-300 to-lime-300",
    badgeClass: "border-emerald-500/50 bg-emerald-600/25 text-emerald-100",
    variant: "waves",
    glowBg: "rgba(16,185,129,0.18)",
  },
  documentation: {
    id: "documentation",
    primary: "#6366f1",
    secondary: "#38bdf8",
    accent: "#a78bfa",
    gradient: "from-indigo-300 via-sky-300 to-violet-300",
    badgeClass: "border-indigo-500/50 bg-indigo-600/25 text-indigo-100",
    variant: "grid",
    glowBg: "rgba(99,102,241,0.18)",
  },
  playground: {
    id: "playground",
    primary: "#f59e0b",
    secondary: "#fb923c",
    accent: "#eab308",
    gradient: "from-amber-300 via-orange-400 to-yellow-300",
    badgeClass: "border-amber-500/50 bg-amber-600/25 text-amber-100",
    variant: "cubes",
    glowBg: "rgba(245,158,11,0.16)",
  },
  workflow: {
    id: "workflow",
    primary: "#f43f5e",
    secondary: "#f97316",
    accent: "#facc15",
    gradient: "from-rose-400 via-orange-400 to-amber-300",
    badgeClass: "border-rose-500/50 bg-rose-600/25 text-rose-100",
    variant: "rings",
    glowBg: "rgba(244,63,94,0.17)",
  },
  dashboard: {
    id: "dashboard",
    primary: "#ef4444",
    secondary: "#f97316",
    accent: "#22c55e",
    gradient: "from-red-400 via-orange-300 to-emerald-400",
    badgeClass: "border-red-500/50 bg-red-600/25 text-red-100",
    variant: "waves",
    glowBg: "rgba(239,68,68,0.16)",
  },
  "knowledge-graph": {
    id: "knowledge-graph",
    primary: "#22d3ee",
    secondary: "#d946ef",
    accent: "#6366f1",
    gradient: "from-cyan-300 via-fuchsia-400 to-indigo-400",
    badgeClass: "border-cyan-500/50 bg-cyan-600/25 text-cyan-100",
    variant: "neural",
    glowBg: "rgba(34,211,238,0.17)",
  },
  assistant: {
    id: "assistant",
    primary: "#d946ef",
    secondary: "#a855f7",
    accent: "#22d3ee",
    gradient: "from-fuchsia-400 via-purple-300 to-cyan-300",
    badgeClass: "border-fuchsia-500/50 bg-fuchsia-600/25 text-fuchsia-100",
    variant: "helix",
    glowBg: "rgba(217,70,239,0.18)",
  },
};

function FloatingRings({ primary, secondary, accent }: { primary: string; secondary: string; accent: string }) {
  const g = useRef<THREE.Group>(null);
  useFrame((_, d) => {
    if (g.current) {
      g.current.rotation.y += d * 0.14;
      g.current.rotation.x += d * 0.06;
    }
  });
  return (
    <group ref={g} position={[3.2, 0.2, -2]}>
      {[2.2, 3.3, 4.4].map((r, i) => (
        <mesh key={r} rotation={[i * 0.9, i * 0.6, 0]}>
          <torusGeometry args={[r, 0.045, 16, 100]} />
          <meshStandardMaterial
            color={[primary, secondary, accent][i]}
            emissive={[primary, secondary, accent][i]}
            emissiveIntensity={0.85}
          />
        </mesh>
      ))}
      <mesh>
        <octahedronGeometry args={[1.1, 1]} />
        <meshBasicMaterial color={secondary} wireframe transparent opacity={0.55} />
      </mesh>
    </group>
  );
}

function FloatingHelix({ primary, secondary, accent }: { primary: string; secondary: string; accent: string }) {
  const g = useRef<THREE.Group>(null);
  const items = useMemo(() => Array.from({ length: 18 }, (_, i) => i), []);
  useFrame((state) => {
    if (g.current) {
      g.current.rotation.y = state.clock.getElapsedTime() * 0.35;
      g.current.position.y = Math.sin(state.clock.getElapsedTime() * 0.6) * 0.25;
    }
  });
  return (
    <group ref={g} position={[3.6, 0, -2]}>
      {items.map((i) => {
        const y = (i - 9) * 0.42;
        const a = i * 0.55;
        return (
          <group key={i} position={[0, y, 0]}>
            <mesh position={[Math.cos(a) * 1.4, 0, Math.sin(a) * 1.4]}>
              <sphereGeometry args={[0.14, 16, 16]} />
              <meshStandardMaterial color={primary} emissive={primary} emissiveIntensity={0.9} />
            </mesh>
            <mesh position={[-Math.cos(a) * 1.4, 0, -Math.sin(a) * 1.4]}>
              <sphereGeometry args={[0.14, 16, 16]} />
              <meshStandardMaterial color={secondary} emissive={secondary} emissiveIntensity={0.9} />
            </mesh>
            <Line
              points={[
                [Math.cos(a) * 1.4, 0, Math.sin(a) * 1.4],
                [-Math.cos(a) * 1.4, 0, -Math.sin(a) * 1.4],
              ]}
              color={accent}
              lineWidth={1}
              transparent
              opacity={0.4}
            />
          </group>
        );
      })}
    </group>
  );
}

function FloatingCubes({ primary, secondary, accent }: { primary: string; secondary: string; accent: string }) {
  const colors = [primary, secondary, accent];
  const coords: Array<[number, number, number]> = [
    [-4.2, 1.8, -3],
    [3.8, 2.0, -2.5],
    [4.6, -1.6, -4],
    [-3.4, -2.0, -3.5],
    [0.8, 2.6, -5],
    [-1.2, -1.8, -4.5],
  ];
  return (
    <group>
      {coords.map((pos, idx) => (
        <Float key={idx} speed={1.5 + idx * 0.25} rotationIntensity={1.2} floatIntensity={0.8}>
          <mesh position={pos}>
            <boxGeometry args={[0.9 + (idx % 3) * 0.25, 0.9 + (idx % 3) * 0.25, 0.9 + (idx % 3) * 0.25]} />
            <meshPhysicalMaterial
              color={colors[idx % 3]}
              emissive={colors[idx % 3]}
              emissiveIntensity={0.5}
              transparent
              opacity={0.28}
              roughness={0.15}
              metalness={0.4}
            />
          </mesh>
        </Float>
      ))}
    </group>
  );
}

function FloatingGrid({ primary, secondary, accent }: { primary: string; secondary: string; accent: string }) {
  const g = useRef<THREE.Group>(null);
  useFrame((state) => {
    if (g.current) {
      g.current.rotation.z = Math.sin(state.clock.getElapsedTime() * 0.15) * 0.08;
      g.current.position.y = -2.2 + Math.sin(state.clock.getElapsedTime() * 0.4) * 0.2;
    }
  });
  return (
    <group ref={g} rotation={[-Math.PI / 2.6, 0, 0]} position={[0, -2.2, -3]}>
      <gridHelper args={[24, 24, primary, secondary]} />
      <Float speed={1.6} floatIntensity={0.7}>
        <mesh position={[3, 2.5, 1.5]}>
          <dodecahedronGeometry args={[1.1, 0]} />
          <meshBasicMaterial color={accent} wireframe transparent opacity={0.55} />
        </mesh>
      </Float>
    </group>
  );
}

function FloatingWaves({ primary, secondary, accent }: { primary: string; secondary: string; accent: string }) {
  const g = useRef<THREE.Group>(null);
  const bars = useMemo(() => Array.from({ length: 14 }, (_, i) => i), []);
  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (!g.current) return;
    g.current.children.forEach((child, idx) => {
      const h = 0.6 + (Math.sin(t * 1.8 + idx * 0.55) * 0.5 + 0.5) * 2.4;
      child.scale.y = h;
    });
  });
  return (
    <group ref={g} position={[0, -2.2, -4.5]} rotation={[0.18, -0.3, 0]}>
      {bars.map((i) => {
        const c = [primary, secondary, accent][i % 3];
        return (
          <mesh key={i} position={[(i - 6.5) * 0.72, 0.5, 0]}>
            <boxGeometry args={[0.38, 1, 0.38]} />
            <meshStandardMaterial color={c} emissive={c} emissiveIntensity={0.65} transparent opacity={0.65} />
          </mesh>
        );
      })}
    </group>
  );
}

function FloatingNeural({ primary, secondary, accent }: { primary: string; secondary: string; accent: string }) {
  const g = useRef<THREE.Group>(null);
  const pts: Array<[number, number, number]> = [
    [-3.5, 1.5, -3],
    [-1.2, 2.4, -4],
    [1.8, 1.9, -2.5],
    [3.8, 0.2, -3.5],
    [1.6, -1.6, -3],
    [-2.0, -1.5, -2.5],
  ];
  useFrame((_, d) => {
    if (g.current) g.current.rotation.y += d * 0.12;
  });
  return (
    <group ref={g}>
      {pts.map((p, i) => {
        const c = [primary, secondary, accent][i % 3];
        const next = pts[(i + 1) % pts.length];
        const skip = pts[(i + 2) % pts.length];
        return (
          <group key={i}>
            <mesh position={p}>
              <icosahedronGeometry args={[0.32, 1]} />
              <meshStandardMaterial color={c} emissive={c} emissiveIntensity={0.85} />
            </mesh>
            <Line points={[p, next]} color={primary} lineWidth={1.2} transparent opacity={0.45} />
            <Line points={[p, skip]} color={secondary} lineWidth={0.9} transparent opacity={0.25} />
          </group>
        );
      })}
    </group>
  );
}

export function PageBackdrop3D({ theme }: { theme: PageTheme }) {
  return (
    <div className="fixed inset-0 z-0 pointer-events-none overflow-hidden">
      {/* Multi-color radial ambiance glow unique to each page */}
      <div
        className="absolute inset-0 transition-all duration-700"
        style={{
          background: `radial-gradient(circle at 80% 18%, ${theme.primary}26 0%, transparent 45%), radial-gradient(circle at 18% 82%, ${theme.secondary}22 0%, transparent 45%), radial-gradient(circle at 50% 50%, ${theme.accent}12 0%, transparent 60%)`,
        }}
      />
      <div className="w-full h-full opacity-55">
        <Canvas camera={{ position: [0, 0, 8], fov: 50 }} dpr={[1, 1.5]} gl={{ alpha: true, antialias: true }}>
          <ambientLight intensity={0.5} />
          <pointLight position={[5, 5, 5]} intensity={2.2} color={theme.primary} />
          <pointLight position={[-5, -4, 3]} intensity={1.8} color={theme.secondary} />
          {theme.variant === "rings" && <FloatingRings primary={theme.primary} secondary={theme.secondary} accent={theme.accent} />}
          {theme.variant === "helix" && <FloatingHelix primary={theme.primary} secondary={theme.secondary} accent={theme.accent} />}
          {theme.variant === "cubes" && <FloatingCubes primary={theme.primary} secondary={theme.secondary} accent={theme.accent} />}
          {theme.variant === "grid" && <FloatingGrid primary={theme.primary} secondary={theme.secondary} accent={theme.accent} />}
          {theme.variant === "waves" && <FloatingWaves primary={theme.primary} secondary={theme.secondary} accent={theme.accent} />}
          {theme.variant === "neural" && <FloatingNeural primary={theme.primary} secondary={theme.secondary} accent={theme.accent} />}
          <Sparkles count={45} scale={[14, 9, 8]} size={1.8} speed={0.3} color={theme.secondary} opacity={0.55} />
        </Canvas>
      </div>
    </div>
  );
}
