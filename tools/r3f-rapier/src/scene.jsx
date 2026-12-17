// FirstGen letter blocks + cubes falling and stacking. Deterministic: fixed 1/60 s physics step, stepped
// by hand (two steps per 30 fps video frame) from window.__frame(i); the R3F loop never runs on its own
// (frameloop="never"), so every frame is a pure function of the frame index.
import React, { useEffect, useMemo } from "react";
import { createRoot } from "react-dom/client";
import * as THREE from "three";
import { Canvas, useThree } from "@react-three/fiber";
import { Physics, RigidBody, CuboidCollider, useRapier } from "@react-three/rapier";

const W = 1080, H = 1920, FPS = 30, SUBSTEPS = 2;
const PURPLE = "#8913EB", BG = "#0B0912";

// seeded RNG (mulberry32) for the cube rain
function rng(seed) {
  return () => {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function letterTexture(ch) {
  const c = document.createElement("canvas");
  c.width = c.height = 256;
  const g = c.getContext("2d");
  g.fillStyle = PURPLE; g.fillRect(0, 0, 256, 256);
  g.fillStyle = "#ffffff"; g.font = "700 176px Sora"; g.textAlign = "center"; g.textBaseline = "middle";
  g.fillText(ch, 128, 140);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
}

function Letter({ ch, pos, rot = 0 }) {
  const mats = useMemo(() => {
    const side = new THREE.MeshStandardMaterial({ color: "#5b0ca0", roughness: 0.45 });
    const face = new THREE.MeshStandardMaterial({ map: letterTexture(ch), roughness: 0.35 });
    return [side, side, side, side, face, side]; // +z face carries the letter
  }, [ch]);
  return (
    <RigidBody position={pos} rotation={[0, 0, rot]} enabledRotations={[false, false, true]}
      enabledTranslations={[true, true, false]} restitution={0.15} friction={0.9} density={4} colliders="cuboid">
      <mesh castShadow receiveShadow material={mats}><boxGeometry args={[1.5, 1.5, 1.5]} /></mesh>
    </RigidBody>
  );
}

function Cube({ pos, size, color, rot }) {
  return (
    <RigidBody position={pos} rotation={rot} restitution={0.2} friction={0.8} density={0.25} colliders="cuboid">
      <mesh castShadow receiveShadow>
        <boxGeometry args={[size, size, size]} />
        <meshStandardMaterial color={color} roughness={0.4} metalness={0.05} />
      </mesh>
    </RigidBody>
  );
}

function Stepper() {
  const { step } = useRapier();
  const { advance } = useThree();
  useEffect(() => {
    window.__frame = (i) => {
      if (i > 0) for (let s = 0; s < SUBSTEPS; s++) step(1 / (FPS * SUBSTEPS));
      advance(i * 1000 / FPS);
      return true;
    };
    window.__ready = true;
  }, [step, advance]);
  return null;
}

function Scene() {
  const rain = useMemo(() => {
    const r = rng(42), cols = ["#ffffff", PURPLE, "#a855f7", "#2a1d3d", "#d6b4fb"];
    return Array.from({ length: 46 }, (_, i) => ({
      // staggered release: cube i enters the top of frame ~1.2 + 0.16 i seconds in (free fall, g = 20)
      pos: [(r() - 0.5) * 7.2, 14 + 10 * (1.2 + i * 0.16) ** 2, (r() - 0.5) * 2.5],
      size: 0.45 + r() * 0.45, color: cols[i % cols.length], rot: [r() * 3, r() * 3, r() * 3],
    }));
  }, []);
  const first = "FIRST".split(""), gen = "GEN".split("");
  return (
    <>
      <color attach="background" args={[BG]} />
      <fog attach="fog" args={[BG, 24, 46]} />
      <ambientLight intensity={0.55} />
      <directionalLight position={[6, 18, 12]} intensity={2.2} castShadow
        shadow-mapSize={[2048, 2048]} shadow-camera-left={-10} shadow-camera-right={10}
        shadow-camera-top={20} shadow-camera-bottom={-4} />
      <pointLight position={[-5, 6, 6]} intensity={40} color={PURPLE} />
      <Physics paused timeStep={1 / (FPS * SUBSTEPS)} gravity={[0, -20, 0]}>
        <Stepper />
        {/* floor + invisible side walls keep the pile in the 9:16 frame */}
        <RigidBody type="fixed" colliders={false}>
          <CuboidCollider args={[20, 0.5, 20]} position={[0, -0.5, 0]} />
          <CuboidCollider args={[0.5, 30, 20]} position={[-4.6, 30, 0]} />
          <CuboidCollider args={[0.5, 30, 20]} position={[4.6, 30, 0]} />
          <CuboidCollider args={[20, 30, 0.5]} position={[0, 30, -2.2]} />
          <CuboidCollider args={[20, 30, 0.5]} position={[0, 30, 2.2]} />
        </RigidBody>
        <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
          <planeGeometry args={[60, 60]} /><meshStandardMaterial color="#140d22" roughness={0.9} />
        </mesh>
        {first.map((ch, i) => <Letter key={"f" + i} ch={ch} pos={[(i - 2) * 1.62, 9 + i * 1.6, 0]} rot={(i - 2) * 0.12} />)}
        {gen.map((ch, i) => <Letter key={"g" + i} ch={ch} pos={[(i - 1) * 1.62 + 0.4, 20 + i * 1.4, 0]} rot={(1 - i) * 0.15} />)}
        {rain.map((c, i) => <Cube key={"c" + i} {...c} />)}
      </Physics>
    </>
  );
}

function App() {
  return (
    <div style={{ width: W, height: H }}>
      <Canvas frameloop="never" shadows dpr={1} gl={{ preserveDrawingBuffer: true, antialias: true }}
        camera={{ position: [0, 6.2, 19], fov: 42, near: 0.1, far: 100 }}
        onCreated={({ camera }) => camera.lookAt(0, 4.6, 0)}>
        <Scene />
      </Canvas>
    </div>
  );
}

// wait for Sora before any letter texture is drawn
const sora = new FontFace("Sora", "url(./Sora.ttf)", { weight: "100 800" });
sora.load().then((f) => { document.fonts.add(f); createRoot(document.getElementById("root")).render(<App />); });
