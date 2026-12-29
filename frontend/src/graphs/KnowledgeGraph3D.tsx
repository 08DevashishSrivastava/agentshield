import { useRef } from "react";
import { Canvas } from "@react-three/fiber";
import { Html, Line, OrbitControls, Sparkles } from "@react-three/drei";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";

export interface GraphNodeItem {
  id: string;
  label: string;
  name: string;
  color: string;
  position: [number, number, number];
  details?: string;
}

export interface GraphEdgeItem {
  source: string;
  target: string;
  relType: string;
  highlighted?: boolean;
}

const NODE_COLORS: Record<string, string> = {
  Agent: "#22d3ee",
  MCPServer: "#7c3aed",
  Vulnerability: "#ef4444",
  Permission: "#f97316",
  Resource: "#3b82f6",
  Tool: "#a855f7",
  Package: "#eab308",
  SecurityPolicy: "#22c55e",
  ConfigFile: "#94a3b8",
  Evidence: "#ec4899",
  CorrelatedRisk: "#f43f5e",
};

export function colorForLabel(label: string): string {
  return NODE_COLORS[label] || "#a78bfa";
}

interface KnowledgeGraph3DProps {
  nodes: GraphNodeItem[];
  edges: GraphEdgeItem[];
  selectedId: string | null;
  onSelect: (node: GraphNodeItem) => void;
  controlsRef: React.RefObject<OrbitControlsImpl | null>;
}

export function KnowledgeGraph3D({
  nodes,
  edges,
  selectedId,
  onSelect,
  controlsRef,
}: KnowledgeGraph3DProps) {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const hoveredRef = useRef<string | null>(null);

  return (
    <Canvas camera={{ position: [0, 4.5, 11], fov: 50 }} dpr={[1, 2]}>
      <color attach="background" args={["#050712"]} />
      <ambientLight intensity={0.55} />
      <pointLight position={[6, 8, 6]} intensity={2.2} color="#22d3ee" />
      <pointLight position={[-6, -4, -6]} intensity={1.5} color="#7c3aed" />

      {edges.map((e, i) => {
        const s = byId.get(e.source);
        const t = byId.get(e.target);
        if (!s || !t) return null;
        const active =
          e.highlighted || selectedId === e.source || selectedId === e.target;
        return (
          <Line
            key={`${e.source}-${e.target}-${i}`}
            points={[s.position, t.position]}
            color={active ? "#22d3ee" : "#475569"}
            lineWidth={active ? 2.2 : 1}
            transparent
            opacity={active ? 0.95 : 0.35}
          />
        );
      })}

      {nodes.map((node) => {
        const isSelected = selectedId === node.id;
        return (
          <group key={node.id} position={node.position}>
            <mesh
              onClick={(ev) => {
                ev.stopPropagation();
                onSelect(node);
              }}
              onPointerOver={() => {
                hoveredRef.current = node.id;
                document.body.style.cursor = "pointer";
              }}
              onPointerOut={() => {
                hoveredRef.current = null;
                document.body.style.cursor = "default";
              }}
              scale={isSelected ? 1.4 : 1}
            >
              <sphereGeometry args={[node.label === "CorrelatedRisk" ? 0.42 : 0.3, 24, 24]} />
              <meshPhysicalMaterial
                color={node.color}
                emissive={node.color}
                emissiveIntensity={isSelected ? 1.1 : 0.55}
                roughness={0.15}
                metalness={0.3}
              />
            </mesh>
            {isSelected && (
              <Html distanceFactor={10} center style={{ pointerEvents: "none" }}>
                <div className="px-2.5 py-1 rounded-lg bg-slate-950/90 border border-cyan-400/60 text-white text-[11px] font-mono whitespace-nowrap shadow-glow">
                  {node.label}: {node.name}
                </div>
              </Html>
            )}
          </group>
        );
      })}

      <Sparkles count={60} scale={[16, 10, 16]} size={1.5} speed={0.25} color="#7c3aed" opacity={0.4} />
      <OrbitControls ref={controlsRef} enableDamping dampingFactor={0.08} />
    </Canvas>
  );
}
