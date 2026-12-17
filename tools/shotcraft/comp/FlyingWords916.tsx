// video-shotcraft recipe "flying-words" (demos/typography/flying-words/FlyingWords.tsx, Apache-2.0),
// re-staged for 9:16 (1080x1920) with FirstGen copy and colours. Same engine as upstream: hand-computed
// perspective s = P/(P - z), golden-angle word layout, dust streaks sized by screen speed, tunnel rings,
// lifecycle opacity [0,1,0.5,0.2,0], directional text-shadow trails, a static foreground lockup.
// Changes vs upstream: canvas/centre, portrait spread (x narrower, y taller), FirstGen look + words + Sora,
// 300 frames (10 s) with 3 whole cycles so it still loops seamlessly.
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { Stage, alpha, type Look } from './fixtures/Look';
import { SORA } from './sora';

export const FLYING_WORDS_916_DURATION = 300;

const L: Look = {
  name: 'aurora', dark: true, bg: ['#130b22', '#0B0912', '#07050c'], light: '#8913EB',
  surface: '#151024', surface2: '#1e1733', line: 'rgba(200,170,255,0.13)',
  ink: '#ffffff', ink2: '#c9b8e6', ink3: '#6a5f86', accent: '#a855f7', accent2: '#8913EB', onAccent: '#0b0616', shadow: '#030108',
};
const W = 1080, H = 1920, CX = 540, CY = 960;
const CYCLES = 3;

const WORDS = ['Booked jobs', 'Leads', 'Calls', 'Reviews', 'Follow-up', 'Ads', 'Replies', 'Quotes',
  'Speed to lead', 'Missed calls', 'Pipeline', 'Revenue', 'Texts', 'Estimates', 'HVAC', 'Plumbing',
  'Roofing', 'Show rate', 'Trust', 'Referrals', 'Close rate', 'Growth'];
const N = WORDS.length;
const ACCENT = new Set([0, 8, 11, 20]);
const LIGHT_IDX = new Set([1, 5, 10, 14, 17, 21]);
const INKS = ['#ffffff', '#d9cdf0', '#9b8cb8'];

const P = 4400, Z0 = -7000, Z1 = 3200;
const rand = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

const ITEMS = WORDS.map((w, i) => {
  const a = i * 2.39996 + rand(i * 7 + 1) * 0.8;
  const r = 300 + rand(i * 13 + 2) * 520;
  const accent = ACCENT.has(i);
  return {
    text: w, accent, light: LIGHT_IDX.has(i), size: 60 + rand(i + 3) * 50,
    color: accent ? '#c084fc' : INKS[Math.floor(rand(i + 5) * 3)],
    x: Math.cos(a) * r * 0.62, y: Math.sin(a) * r * 1.25, rz: (rand(i + 21) - 0.5) * 12, ph: i / N,
  };
});
const DUST = Array.from({ length: 64 }, (_, i) => {
  const a = i * 2.39996 + rand(i * 5 + 77) * 1.2;
  const r = 180 + rand(i * 3 + 91) * 1400;
  return { x: Math.cos(a) * r * 0.6, y: Math.sin(a) * r * 1.2, ph: rand(i * 9 + 13), w: 1 + rand(i + 50) * 1.6 };
});
const RINGS = Array.from({ length: 10 }, (_, k) => ({ ph: k / 10 }));

const OP = [0, 1, 0.5, 0.2, 0], OT = [0, 0.25, 0.6, 0.85, 1];
const curve = (u: number) => {
  for (let k = 0; k < 4; k++) if (u <= OT[k + 1]) return OP[k] + ((OP[k + 1] - OP[k]) * (u - OT[k])) / (OT[k + 1] - OT[k]);
  return 0;
};
const project = (x: number, y: number, u: number, roll: number, drift = true) => {
  const z = Z0 + (Z1 - Z0) * u;
  const d = drift ? 0.5 + u * 1.35 : 1;
  const s = P / (P - z);
  const c = Math.cos(roll), sn = Math.sin(roll);
  const rx = x * c - y * sn, ry = x * sn + y * c;
  return { sx: CX + rx * d * s, sy: CY + ry * d * s, s };
};

export const FlyingWords916: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / FLYING_WORDS_916_DURATION;
  const roll = (2.5 * Math.PI / 180) * Math.sin(t * Math.PI * 2);
  const du = CYCLES / FLYING_WORDS_916_DURATION;
  const glowB = 0.82 + 0.14 * Math.sin(t * Math.PI * 2 * CYCLES);

  return (
    <AbsoluteFill style={{ backgroundColor: '#0B0912' }}>
      <Stage look={L} keyLight={{ x: 0.5, y: 0.5 }} fill={null} intensity={0.5} vignette={0.7} grain={0.06}>
        <div style={{
          position: 'absolute', left: CX - 420, top: CY - 620, width: 840, height: 1240, borderRadius: '50%', opacity: glowB,
          background: `radial-gradient(ellipse 50% 50% at 50% 50%, ${alpha(L.light, 0.45)} 0%, ${alpha(L.light, 0.12)} 38%, ${alpha(L.light, 0)} 70%)`,
        }} />
      </Stage>

      <svg width={W} height={H} style={{ position: 'absolute', inset: 0 }}>
        {RINGS.map((rg, k) => {
          const u = (t * CYCLES + rg.ph) % 1;
          const p = project(0, 0, u, roll, false);
          const ry = 1250 * p.s;
          const op = Math.min(1, u / 0.3) * (1 - Math.min(1, Math.max(0, (u - 0.55) / 0.3)));
          if (op <= 0.01) return null;
          return (
            <ellipse key={`r${k}`} cx={CX} cy={CY} rx={ry * 0.58} ry={ry} fill="none"
              stroke={L.accent} strokeOpacity={op * 0.18} strokeWidth={1 + p.s * 0.8}
              transform={`rotate(${(roll * 180) / Math.PI} ${CX} ${CY})`} />
          );
        })}
        {DUST.map((d, i) => {
          const u = (t * CYCLES + d.ph) % 1;
          const a = project(d.x, d.y, Math.max(0, u - du * 2.6), roll);
          const b = project(d.x, d.y, u, roll);
          const op = curve(u) * 0.75;
          if (op <= 0.01) return null;
          return <line key={`d${i}`} x1={a.sx} y1={a.sy} x2={b.sx} y2={b.sy} stroke="#e4d4ff" strokeOpacity={op}
            strokeWidth={d.w * Math.min(2.4, b.s)} strokeLinecap="round" />;
        })}
      </svg>

      {ITEMS.map((it, i) => {
        const u = (t * CYCLES + it.ph) % 1;
        const p = project(it.x, it.y, u, roll);
        const q = project(it.x, it.y, Math.max(0, u - du), roll);
        const vx = p.sx - q.sx, vy = p.sy - q.sy;
        const k = ((p.sx - CX) / 470) ** 2 + ((p.sy - CY) / 260) ** 2; // foreground lockup zone
        const occl = k < 1 ? 0.2 + 0.8 * k * k : 1;
        const op = curve(u) * occl;
        if (op <= 0.005) return null;
        const fog = u < 0.22 ? (1 - u / 0.22) * 2.2 : 0;
        const near = u > 0.86 ? (u - 0.86) * 60 : 0;
        const blur = fog + near;
        const sp = Math.hypot(vx, vy);
        const trail = sp > 6 ? [1, 2, 3, 4, 5, 6].map((j) => {
          const kk = (j / 6) * 0.9 / p.s;
          return `${(-vx * kk).toFixed(1)}px ${(-vy * kk).toFixed(1)}px ${(j * 0.8).toFixed(1)}px ${alpha(it.color, 0.2 - j * 0.026)}`;
        }).join(', ') : '';
        const glowS = it.accent ? `0 0 18px ${alpha(L.light, 0.7)}, 0 0 48px ${alpha(L.light, 0.4)}` : '';
        return (
          <div key={i} style={{
            position: 'absolute', left: p.sx, top: p.sy, whiteSpace: 'nowrap', lineHeight: 1,
            transform: `translate(-50%,-50%) scale(${p.s.toFixed(4)}) rotate(${it.rz + (roll * 180) / Math.PI}deg)`,
            fontFamily: SORA, fontWeight: it.light ? 300 : 700, fontSize: it.size,
            letterSpacing: it.light ? '0' : '-0.03em', color: it.color, opacity: op,
            textShadow: [glowS, trail].filter(Boolean).join(', ') || undefined,
            filter: blur > 0.05 ? `blur(${(blur / Math.max(0.6, p.s)).toFixed(2)}px)` : undefined,
          }}>{it.text}</div>
        );
      })}

      <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
        <div style={{
          position: 'absolute', left: CX - 500, top: CY - 300, width: 1000, height: 600, borderRadius: '50%',
          background: `radial-gradient(ellipse 50% 50% at 50% 50%, ${alpha('#05030a', 0.75)} 0%, ${alpha('#05030a', 0.4)} 45%, ${alpha('#05030a', 0)} 72%)`,
        }} />
        <div style={{ position: 'relative', textAlign: 'center', fontFamily: SORA }}>
          <div style={{ fontSize: 34, fontWeight: 600, letterSpacing: '0.32em', color: '#c084fc', marginBottom: 28 }}>FIRSTGEN</div>
          <div style={{ fontSize: 104, fontWeight: 700, letterSpacing: '-0.045em', lineHeight: 1.02, color: L.ink,
            textShadow: `0 4px 40px ${alpha('#000', 0.6)}` }}>More calls.<br />More jobs.</div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
