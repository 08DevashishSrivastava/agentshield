import { useMemo, useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Float, Line, OrbitControls, Sparkles } from "@react-three/drei";
import * as THREE from "three";

interface OrbitNode {
  pos: [number, number, number];
  color: string;
  label: string;
  kind: "agent" | "mcp" | "vuln" | "perm";
}

const ORBIT_NODES: OrbitNode[] = [
  { pos: [4.2, -0.4, 0.0], color: "#22d3ee", label: "AI Agent", kind: "agent" },
  { pos: [2.9, 0.1, 2.9], color: "#ec4899", label: "Vulnerability", kind: "vuln" },
  { pos: [0.0, -0.3, 4.2], color: "#7c3aed", label: "MCP Server", kind: "mcp" },
  { pos: [-2.9, 0.2, 2.9], color: "#f97316", label: "Permission", kind: "perm" },
  { pos: [-4.2, -0.4, 0.0], color: "#3b82f6", label: "AI Agent", kind: "agent" },
  { pos: [-2.9, 0.15, -2.9], color: "#ef4444", label: "Vulnerability", kind: "vuln" },
  { pos: [0.0, -0.3, -4.2], color: "#22c55e", label: "Policy", kind: "perm" },
  { pos: [2.9, 0.1, -2.9], color: "#a855f7", label: "MCP Server", kind: "mcp" },
];

function ShieldCore() {
  const shieldRef = useRef<THREE.Group>(null);
  const latticeRef = useRef<THREE.Mesh>(null);
  const ringRef = useRef<THREE.Mesh>(null);

  const shieldShape = useMemo(() => {
    const s = new THREE.Shape();
    s.moveTo(0, 1.55);
    s.lineTo(1.25, 0.95);
    s.lineTo(1.1, -0.35);
    s.lineTo(0, -1.55);
    s.lineTo(-1.1, -0.35);
    s.lineTo(-1.25, 0.95);
    s.closePath();
    return s;
  }, []);

  useFrame((state, delta) => {
    const t = state.clock.getElapsedTime();
    if (shieldRef.current) {
      shieldRef.current.rotation.y += delta * 0.35;
      shieldRef.current.position.y = 0.75 + Math.sin(t * 1.4) * 0.12;
    }
    if (latticeRef.current) {
      latticeRef.current.rotation.x += delta * 0.25;
      latticeRef.current.rotation.y -= delta * 0.3;
    }
    if (ringRef.current) {
      ringRef.current.rotation.z -= delta * 0.18;
    }
  });

  return (
    <group>
      {/* Translucent protective dome */}
      <mesh position={[0, -0.8, 0]}>
        <sphereGeometry args={[5.2, 40, 28, 0, Math.PI * 2, 0, Math.PI / 2]} />
        <meshPhysicalMaterial
          color="#7c3aed"
          transparent
          opacity={0.07}
          roughness={0.1}
          metalness={0.2}
          side={THREE.DoubleSide}
          depthWrite={false}
        />
      </mesh>
      <mesh position={[0, -0.8, 0]} rotation={[Math.PI / 2, 0, 0]} ref={ringRef}>
        <torusGeometry args={[5.2, 0.025, 16, 100]} />
        <meshBasicMaterial color="#a855f7" transparent opacity={0.65} />
      </mesh>

      {/* Concentric floor pedestal rings */}
      {[1.5, 2.8, 4.2, 5.4].map((radius, idx) => (
        <mesh key={radius} position={[0, -0.8, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry args={[radius - 0.03, radius + 0.03, 96]} />
          <meshBasicMaterial
            color={idx % 2 === 0 ? "#7c3aed" : "#22d3ee"}
            transparent
            opacity={0.35 - idx * 0.06}
            side={THREE.DoubleSide}
          />
        </mesh>
      ))}

      {/* Central rotating glowing shield + inner neural lattice */}
      <group ref={shieldRef} position={[0, 0.75, 0]}>
        <mesh position={[0, 0, -0.06]}>
          <extrudeGeometry
            args={[shieldShape, { depth: 0.12, bevelEnabled: true, bevelThickness: 0.06, bevelSize: 0.05, bevelSegments: 3 }]}
          />
          <meshPhysicalMaterial
            color="#6d28d9"
            emissive="#7c3aed"
            emissiveIntensity={0.45}
            transparent
            opacity={0.32}
            roughness={0.15}
            metalness={0.5}
          />
        </mesh>
        <mesh ref={latticeRef} position={[0, 0.05, 0]}>
          <icosahedronGeometry args={[0.72, 1]} />
          <meshBasicMaterial color="#22d3ee" wireframe transparent opacity={0.85} />
        </mesh>
        <mesh position={[0, 0.05, 0]}>
          <sphereGeometry args={[0.22, 24, 24]} />
          <meshBasicMaterial color="#ffffff" />
        </mesh>
      </group>
    </group>
  );
}

function DataPulse({
  from,
  to,
  color,
  offset,
}: {
  from: [number, number, number];
  to: [number, number, number];
  color: string;
  offset: number;
}) {
  const ref = useRef<THREE.Mesh>(null);
  useFrame((state) => {
    const t = (state.clock.getElapsedTime() * 0.45 + offset) % 1;
    if (ref.current) {
      ref.current.position.set(
        THREE.MathUtils.lerp(from[0], to[0], t),
        THREE.MathUtils.lerp(from[1], to[1], t),
        THREE.MathUtils.lerp(from[2], to[2], t)
      );
    }
  });
  return (
    <mesh ref={ref}>
      <sphereGeometry args={[0.075, 12, 12]} />
      <meshBasicMaterial color={color} />
    </mesh>
  );
}

function NetworkNodes() {
  const center: [number, number, number] = [0, 0.65, 0];
  return (
    <group>
      {ORBIT_NODES.map((node, i) => {
        const next = ORBIT_NODES[(i + 1) % ORBIT_NODES.length];
        return (
          <group key={`${node.label}-${i}`}>
            {/* Glowing pedestal */}
            <mesh position={[node.pos[0], -0.78, node.pos[2]]}>
              <cylinderGeometry args={[0.45, 0.56, 0.14, 28]} />
              <meshStandardMaterial
                color="#141833"
                emissive={node.color}
                emissiveIntensity={0.4}
                metalness={0.7}
                roughness={0.25}
              />
            </mesh>
            {/* Hovering node sphere */}
            <Float speed={2 + (i % 3) * 0.3} floatIntensity={0.35} rotationIntensity={0.4}>
              <mesh position={node.pos}>
                <icosahedronGeometry args={[0.3, 2]} />
                <meshPhysicalMaterial
                  color={node.color}
                  emissive={node.color}
                  emissiveIntensity={0.75}
                  roughness={0.1}
                  metalness={0.4}
                />
              </mesh>
            </Float>

            {/* Radial beam to shield */}
            <Line
              points={[node.pos, center]}
              color={node.color}
              lineWidth={1.3}
              transparent
              opacity={0.45}
            />
            {/* Perimeter link */}
            <Line
              points={[node.pos, next.pos]}
              color="#6366f1"
              lineWidth={1}
              transparent
              opacity={0.28}
            />
            {/* Moving data particle */}
            <DataPulse from={node.pos} to={center} color={node.color} offset={i * 0.13} />
          </group>
        );
      })}
    </group>
  );
}

export function HeroScene() {
  return (
    <div className="w-full h-full">
      <Canvas
        camera={{ position: [0, 3.8, 9.8], fov: 46 }}
        dpr={[1, 2]}
        gl={{ antialias: true, alpha: true }}
      >
        <color attach="background" args={["#05060f"]} />
        <fog attach="fog" args={["#05060f", 10, 24]} />
        <ambientLight intensity={0.45} />
        <pointLight position={[0, 4, 2]} intensity={2.6} color="#a855f7" />
        <pointLight position={[-6, 3, -3]} intensity={1.8} color="#22d3ee" />
        <pointLight position={[6, 2, 4]} intensity={1.5} color="#ec4899" />

        <ShieldCore />
        <NetworkNodes />
        <Sparkles count={90} scale={[14, 7, 14]} size={2} speed={0.35} color="#a78bfa" opacity={0.6} />

        <OrbitControls
          enablePan={false}
          enableZoom={false}
          autoRotate
          autoRotateSpeed={0.55}
          minPolarAngle={Math.PI / 3.4}
          maxPolarAngle={Math.PI / 2.15}
        />
      </Canvas>
    </div>
  );
}
