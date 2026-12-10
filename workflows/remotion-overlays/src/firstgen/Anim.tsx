import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, staticFile } from "remotion";
import { SORA } from "./brand";
import { useClock, useInOut } from "./ui";

// Shorts animations (Landon platform shorts, round 3): every beat moves for its whole duration. Neutral palette — no
// purple. All take `box` (frame fractions) and draw inside it; times are seconds from the layer's start.
type Box = { x: number; y: number; w: number; h: number };
const N = { card: "#18181B", edge: "#27272A", ink: "#FAFAFA", sub: "#A1A1AA", dim: "#52525B", line: "#3F3F46", ok: "#22C55E", bad: "#EF4444",
  paper: "#FFFFFF", pink: "#F4F4F5" };
const cl = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const ease = Easing.bezier(0.22, 1, 0.36, 1);
const p01 = (t: number, a: number, d = 0.3) => interpolate(t, [a, a + d], [0, 1], { ...cl, easing: ease });
const font = (s: number, w = 600, c = N.ink): React.CSSProperties => ({ fontFamily: SORA, fontWeight: w, fontSize: s, color: c, lineHeight: 1.15, letterSpacing: "-0.01em" });

const Frame: React.FC<{ box: Box; bg?: string; children: React.ReactNode; pad?: number }> = ({ box, bg = N.card, children, pad = 0 }) => {
  const { width, height, u } = useClock(); const io = useInOut(0, true);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: box.x * width, top: box.y * height, width: box.w * width, height: box.h * height, borderRadius: 22 * u,
        background: bg, border: `${1 * u}px solid ${N.edge}`, overflow: "hidden", padding: pad, boxSizing: "border-box", ...io }}>{children}</div>
    </AbsoluteFill>
  );
};
const useBox = (box: Box) => { const { width, height } = useClock(); return { W: box.w * width, H: box.h * height }; };

// ── icons (simple strokes) ─────────────────────────────────────────────────────────────────────────────────────────
const ICON: Record<string, string> = {
  wrench: "M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4z",
  faucet: "M4 10h9a3 3 0 0 1 3 3v2M4 7v6M16 18v.01M16 21v.01M8 7V4h4v3",
  roof: "M3 11l9-7 9 7M5 10v10h14V10M10 20v-6h4v6",
  snow: "M12 2v20M4.9 6.5l14.2 11M19.1 6.5L4.9 17.5M9 4l3 2 3-2M9 20l3-2 3 2",
  roller: "M4 4h13v5H4zM17 6.5h3v6h-8.5v3M11.5 15.5v5",
  people: "M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM3 20a6 6 0 0 1 12 0M17 11a2.5 2.5 0 1 0 0-5M21 20a5 5 0 0 0-4-4.9",
  user: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0",
  shield: "M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z",
  megaphone: "M3 11v2a1 1 0 0 0 1 1h2l5 4V6L6 10H4a1 1 0 0 0-1 1zM15 8a5 5 0 0 1 0 8M18 5a9 9 0 0 1 0 14",
  briefcase: "M4 8h16v11H4zM9 8V5h6v3M4 13h16",
  clipboard: "M8 4h8v3H8zM6 6H5v15h14V6h-1M9 12h6M9 16h6",
};
export const Icon: React.FC<{ name: string; size: number; color?: string; sw?: number }> = ({ name, size, color = N.ink, sw = 1.6 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round"><path d={ICON[name]} /></svg>
);
const Tick: React.FC<{ size: number; p: number; color?: string }> = ({ size, p, color = N.ok }) => (
  <svg width={size} height={size} viewBox="0 0 24 24"><circle cx="12" cy="12" r="11" fill={color} opacity={p} />
    <path d="M7 12.5l3.2 3.2L17 9" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" strokeDasharray="16" strokeDashoffset={16 * (1 - p)} /></svg>
);
const Pointer: React.FC<{ x: number; y: number; s: number; down?: boolean }> = ({ x, y, s, down }) => (
  <svg style={{ position: "absolute", left: x, top: y, width: 30 * s, height: 30 * s, transform: `scale(${down ? 0.88 : 1})`, transformOrigin: "0 0",
    filter: "drop-shadow(0 2px 4px rgba(0,0,0,.4))" }} viewBox="0 0 24 24"><path d="M4 2l16 9-7 1.6L9.5 20z" fill="#111" stroke="#fff" strokeWidth="1.4" /></svg>
);
const lerpKeys = (keys: number[][], t: number) => {                       // [[t, a, b, …]] → values at t (eased)
  let k = keys[keys.length - 1].slice(1);
  if (t <= keys[0][0]) return keys[0].slice(1);
  for (let i = 0; i < keys.length - 1; i++) if (t <= keys[i + 1][0]) {
    const a = keys[i], b = keys[i + 1]; const e = Easing.bezier(0.45, 0, 0.25, 1)(Math.min(1, (t - a[0]) / Math.max(1e-3, b[0] - a[0])));
    k = a.slice(1).map((v, j) => v + (b[j + 1] - v) * e); break;
  }
  return k;
};
const Ripples: React.FC<{ t: number; clicks: number[]; at: (c: number) => [number, number]; s: number }> = ({ t, clicks, at, s }) => (
  <>{clicks.map((c, i) => { const r = (t - c) / 0.55; if (r < 0 || r > 1) return null; const [x, y] = at(c);
    return <div key={i} style={{ position: "absolute", left: x - (16 + 40 * r) * s, top: y - (16 + 40 * r) * s, width: (32 + 80 * r) * s, height: (32 + 80 * r) * s,
      borderRadius: 999, border: `${3 * s}px solid rgba(17,17,17,${0.55 * (1 - r)})` }} />; })}</>
);

// ── Site: a generated site, alive (camera, cursor, clicks, chips, counter, badges, marks, stars, toast) ────────────
type SiteProps = { box: Box; src: string; imgW: number; imgH: number; cam: number[][]; cursor?: number[][]; clicks?: number[];
  events?: { at: number; text: string }[]; eventMode?: "fly" | "stack"; counter?: { label: string; from?: number };
  badges?: { x: number; y: number; at: number; flip?: number }[]; marks?: { x: number; y: number; w: number; h: number; at: number; label?: string; pulse?: boolean }[];
  stars?: { x: number; y: number; size: number; at: number }; toast?: { at: number; text: string }; label?: string };
export const Site: React.FC<SiteProps> = ({ box, src, imgW, imgH, cam, cursor, clicks = [], events = [], eventMode = "fly", counter, badges = [], marks = [], stars, toast, label }) => {
  const { t, u } = useClock(); const { W, H } = useBox(box);
  const [cx, cy, z] = lerpKeys(cam, t); const s = (W / imgW) * z; const L = W / 2 - cx * s, T = H / 2 - cy * s;
  const P = (x: number, y: number): [number, number] => [L + x * s, T + y * s];
  const cur = cursor ? lerpKeys(cursor, t) : null;
  const down = clicks.some((c) => t >= c - 0.08 && t < c + 0.1);
  const done = events.filter((e) => t >= e.at).length;
  return (
    <Frame box={box} bg={N.paper}>
      <Img src={staticFile(src)} style={{ position: "absolute", left: L, top: T, width: imgW * s, height: imgH * s, maxWidth: "none" }} />
      {marks.map((m, i) => { const p = p01(t, m.at, 0.35); if (p <= 0) return null; const [x, y] = P(m.x, m.y);
        const pulse = m.pulse ? 1 + 0.05 * Math.sin((t - m.at) * 6) : 1;
        return <div key={i} style={{ position: "absolute", left: x - 8 * u, top: y - 8 * u, width: m.w * s + 16 * u, height: m.h * s + 16 * u, borderRadius: 12 * u,
          border: `${4 * u}px solid #111`, boxShadow: "0 0 0 4px rgba(255,255,255,.7)", opacity: p, transform: `scale(${(0.92 + 0.08 * p) * pulse})` }}>
          {m.label && <div style={{ position: "absolute", left: -4 * u, top: -46 * u, background: "#111", padding: `${4 * u}px ${12 * u}px`, borderRadius: 8 * u,
            ...font(24 * u, 600) }}>{m.label}</div>}</div>; })}
      {badges.map((b, i) => { const p = p01(t, b.at, 0.3); if (p <= 0) return null; const [x, y] = P(b.x, b.y); const f = b.flip !== undefined && t >= b.flip;
        const pf = b.flip !== undefined ? p01(t, b.flip, 0.25) : 0;
        return <div key={i} style={{ position: "absolute", left: x - 34 * u, top: y - 34 * u, width: 68 * u, height: 68 * u, borderRadius: 99,
          background: f ? N.ok : "#111", display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${p * (1 + 0.15 * Math.sin(pf * Math.PI))})`,
          boxShadow: "0 6px 18px rgba(0,0,0,.3)", ...font(40 * u, 700) }}>{f ? "✓" : "?"}</div>; })}
      {stars && (() => { const [x, y] = P(stars.x, stars.y); return <div style={{ position: "absolute", left: x, top: y, display: "flex", gap: 4 * u }}>
        {[0, 1, 2, 3, 4].map((i) => { const p = p01(t, stars.at + i * 0.22, 0.2);
          return <svg key={i} width={stars.size * s} height={stars.size * s} viewBox="0 0 24 24" style={{ transform: `scale(${0.6 + 0.4 * p})` }}>
            <path d="M12 2l3 6.3 6.9 1-5 4.8 1.2 6.9L12 17.8 5.9 21l1.2-6.9-5-4.8 6.9-1z" fill={p > 0.5 ? "#F59E0B" : "#E4E4E7"} /></svg>; })}</div>; })()}
      <Ripples t={t} clicks={clicks} s={u} at={(c) => { const k = lerpKeys(cursor!, c); return P(k[0], k[1]); }} />
      {cur && (() => { const [x, y] = P(cur[0], cur[1]); return <Pointer x={x} y={y} s={u * 1.4} down={down} />; })()}
      {eventMode === "fly" && events.map((e, i) => { const r = (t - e.at) / 0.7; if (r < 0 || r > 1) return null;
        const k = lerpKeys(cursor!, e.at); const [x0, y0] = P(k[0], k[1]); const x1 = W - 170 * u, y1 = 60 * u;
        const e2 = Easing.bezier(0.5, 0, 0.2, 1)(r);
        return <div key={i} style={{ position: "absolute", left: x0 + (x1 - x0) * e2, top: y0 + (y1 - y0) * e2 - 40 * Math.sin(r * Math.PI) * u, background: "#111",
          padding: `${6 * u}px ${14 * u}px`, borderRadius: 99, opacity: 1 - r * 0.6, ...font(24 * u, 600) }}>{e.text}</div>; })}
      {counter && <div style={{ position: "absolute", right: 24 * u, top: 24 * u, background: "#111", borderRadius: 14 * u, padding: `${12 * u}px ${18 * u}px`, textAlign: "right" }}>
        <div style={{ ...font(20 * u, 500, N.sub) }}>{counter.label}</div>
        <div style={{ ...font(46 * u, 700), transform: `scale(${1 + 0.12 * Math.max(0, 1 - (t - (events[done - 1]?.at ?? -9) - 0.7) / 0.25)})`, transformOrigin: "100% 50%" }}>
          {(counter.from ?? 0) + done}</div></div>}
      {eventMode === "stack" && <div style={{ position: "absolute", left: 24 * u, bottom: 24 * u, display: "flex", flexDirection: "column", gap: 10 * u }}>
        {events.map((e, i) => { const p = p01(t, e.at, 0.3); if (p <= 0) return null;
          return <div key={i} style={{ display: "flex", alignItems: "center", gap: 10 * u, background: "#111", padding: `${8 * u}px ${16 * u}px`, borderRadius: 99,
            opacity: p, transform: `translateX(${(1 - p) * -30 * u}px)`, ...font(26 * u, 600) }}><Tick size={26 * u} p={p} />{e.text}</div>; })}</div>}
      {toast && (() => { const p = p01(t, toast.at, 0.3); if (p <= 0) return null;
        return <div style={{ position: "absolute", left: "50%", bottom: 40 * u, transform: `translate(-50%, ${(1 - p) * 30 * u}px)`, opacity: p, background: "#111",
          padding: `${14 * u}px ${24 * u}px`, borderRadius: 99, display: "flex", gap: 12 * u, alignItems: "center", ...font(30 * u, 600) }}><Tick size={32 * u} p={p} />{toast.text}</div>; })()}
      {label && <div style={{ position: "absolute", left: 18 * u, top: 14 * u, background: "rgba(17,17,17,.8)", padding: `${4 * u}px ${10 * u}px`, borderRadius: 6 * u,
        ...font(18 * u, 600, "#E4E4E7"), letterSpacing: "0.1em", textTransform: "uppercase" }}>{label}</div>}
    </Frame>
  );
};

// ── Cursor overlay (frame px): glide + click ripples over a platform screen ────────────────────────────────────────
export const CursorOver: React.FC<{ path: number[][]; clicks?: number[] }> = ({ path, clicks = [] }) => {
  const { t, u } = useClock(); const [x, y] = lerpKeys(path, t);
  return <AbsoluteFill><Ripples t={t} clicks={clicks} s={u} at={(c) => lerpKeys(path, c) as [number, number]} />
    <Pointer x={x} y={y} s={u * 1.5} down={clicks.some((c) => t >= c - 0.08 && t < c + 0.1)} /></AbsoluteFill>;
};

// ── Bubble: a speech bubble — typed text that gets struck and shrinks, or typing dots that never send ─────────────
export const Bubble: React.FC<{ box: Box; who: string; icon?: string; text?: string; strikeAt?: number; shrinkAt?: number; typing?: boolean; side?: "l" | "r" }> = ({
  box, who, icon = "user", text, strikeAt, shrinkAt, typing, side = "l" }) => {
  const { t, u } = useClock();
  const n = text ? Math.round(text.length * p01(t, 0.2, Math.min(1.0, text.length * 0.04))) : 0;
  const k = strikeAt !== undefined ? p01(t, strikeAt, 0.35) : 0;
  const sh = shrinkAt !== undefined ? p01(t, shrinkAt, 0.5) : 0;
  return (
    <Frame box={box}>
      <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", flexDirection: side === "l" ? "row" : "row-reverse",
        gap: 26 * u, padding: 50 * u }}>
        <div style={{ textAlign: "center", transform: `translateY(${Math.sin(t * 2.2) * 4 * u}px)` }}>
          <div style={{ width: 160 * u, height: 160 * u, borderRadius: 99, background: "#27272A", display: "flex", alignItems: "center", justifyContent: "center" }}>
            <Icon name={icon} size={96 * u} color={N.sub} /></div>
          <div style={{ ...font(32 * u, 600, N.sub), marginTop: 12 * u }}>{who}</div>
        </div>
        <div style={{ position: "relative", background: "#FAFAFA", borderRadius: 30 * u, padding: `${30 * u}px ${38 * u}px`, maxWidth: 600 * u,
          transform: `scale(${1 - 0.6 * sh}) translateY(${sh * 40 * u}px)`, opacity: 1 - sh, ...font(66 * u, 600, "#111") }}>
          {typing ? <div style={{ display: "flex", gap: 14 * u, padding: `${10 * u}px ${6 * u}px` }}>{[0, 1, 2].map((i) =>
            <div key={i} style={{ width: 30 * u, height: 30 * u, borderRadius: 99, background: "#A1A1AA",
              transform: `translateY(${-10 * u * Math.max(0, Math.sin((t * 5 - i * 0.7)))}px)`, opacity: 0.5 + 0.5 * Math.max(0, Math.sin(t * 5 - i * 0.7)) }} />)}</div>
            : <span style={{ position: "relative" }}>{text!.slice(0, n)}
              {k > 0 && <span style={{ position: "absolute", left: 0, top: "52%", height: 7 * u, width: `${k * 100}%`, background: N.bad }} />}</span>}
        </div>
      </div>
    </Frame>
  );
};

// ── Checklist: items tick off; a stamp lands last; a progress bar keeps it moving ────────────────────────────────
export const Checklist: React.FC<{ box: Box; items: { t: string; at: number }[]; stamp?: { text: string; at: number } }> = ({ box, items, stamp }) => {
  const { t, u, total } = useClock();
  const done = items.filter((i) => t >= i.at).length;
  const sp = stamp ? p01(t, stamp.at, 0.3) : 0;
  return (
    <Frame box={box} pad={56 * u}>
      <div style={{ height: 8 * u, borderRadius: 9, background: N.line, marginBottom: 34 * u }}>
        <div style={{ height: 8 * u, borderRadius: 9, background: N.ok, width: `${(done / items.length) * 100}%`, transition: "none" }} /></div>
      {items.map((it, i) => { const p = p01(t, it.at, 0.35);
        return <div key={i} style={{ display: "flex", alignItems: "center", gap: 24 * u, marginBottom: 26 * u, opacity: 0.35 + 0.65 * Math.max(p, i <= done ? 1 : 0) }}>
          <div style={{ width: 48 * u, height: 48 * u, borderRadius: 12 * u, border: `${3 * u}px solid ${p > 0 ? N.ok : N.dim}`, display: "flex", alignItems: "center", justifyContent: "center" }}>
            {p > 0 && <Tick size={40 * u} p={p} />}</div>
          <div style={{ ...font(50 * u, 600) }}>{it.t}</div></div>; })}
      {stamp && sp > 0 && <div style={{ position: "absolute", right: 50 * u, bottom: 50 * u, border: `${5 * u}px solid ${N.ok}`, color: N.ok, borderRadius: 14 * u,
        padding: `${10 * u}px ${22 * u}px`, transform: `rotate(-6deg) scale(${1.6 - 0.6 * sp})`, opacity: sp, ...font(40 * u, 700, N.ok) }}>{stamp.text}</div>}
    </Frame>
  );
};

// ── Gauge: the needle swings between two answers and never settles ──────────────────────────────────────────────
export const Gauge: React.FC<{ box: Box; left: string; right: string }> = ({ box, left, right }) => {
  const { t, u } = useClock(); const { W, H } = useBox(box);
  const a = Math.sin(t * 2.6) * 62 * Math.min(1, t / 0.4);                    // degrees from upright
  const R = Math.min(W * 0.36, H * 0.6); const cx = W / 2, cy = H * 0.72;
  return (
    <Frame box={box}>
      <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0 }}>
        <path d={`M ${cx - R} ${cy} A ${R} ${R} 0 0 1 ${cx} ${cy - R}`} stroke={N.ok} strokeWidth={22 * u} fill="none" strokeLinecap="round" opacity={0.85} />
        <path d={`M ${cx} ${cy - R} A ${R} ${R} 0 0 1 ${cx + R} ${cy}`} stroke={N.bad} strokeWidth={22 * u} fill="none" strokeLinecap="round" opacity={0.85} />
        <line x1={cx} y1={cy} x2={cx + Math.sin((a * Math.PI) / 180) * R * 0.82} y2={cy - Math.cos((a * Math.PI) / 180) * R * 0.82} stroke={N.ink} strokeWidth={10 * u} strokeLinecap="round" />
        <circle cx={cx} cy={cy} r={18 * u} fill={N.ink} />
      </svg>
      <div style={{ position: "absolute", left: cx - R - 60 * u, top: cy + 30 * u, ...font(40 * u, 600, a < 0 ? N.ink : N.dim) }}>{left}</div>
      <div style={{ position: "absolute", right: W - cx - R - 60 * u, top: cy + 30 * u, textAlign: "right", ...font(40 * u, 600, a > 0 ? N.ink : N.dim) }}>{right}</div>
    </Frame>
  );
};

// ── Icons: drop in one by one (spring), keep bobbing; optional gather + a big "?" ────────────────────────────────
export const Icons: React.FC<{ box: Box; items: { icon: string; label: string; at: number }[]; gatherAt?: number; focus?: { index: number; at: number } }> = ({ box, items, gatherAt, focus }) => {
  const { t, u } = useClock(); const { W, H } = useBox(box);
  const g0 = gatherAt !== undefined ? p01(t, gatherAt, 0.5) : 0;
  const f = focus ? p01(t, focus.at, 0.45) : 0;                               // one icon steps forward, the rest step back
  const g = g0 * (1 - f);
  const cols = items.length; const slot = (W - 80 * u) / cols;
  return (
    <Frame box={box}>
      {items.map((it, i) => {
        const r = t - it.at; if (r < 0) return null;
        const drop = r < 0.5 ? -Math.cos(r / 0.5 * Math.PI * 1.5) * Math.exp(-r * 6) * 180 * u : 0;
        const x0 = 40 * u + slot * i + slot / 2, x1 = W / 2 + (i - (cols - 1) / 2) * 190 * u;
        const x = x0 + (x1 - x0) * g, y = H * (0.52 + 0.08 * g) + drop + Math.sin(t * 2 + i) * 6 * u;
        const me = focus && i === focus.index;
        const sz = (170 - 40 * g + (me ? 130 * f : -50 * f)) * u;
        const xf = me ? x + (W / 2 - x) * f : x; const yf = me ? y - H * 0.06 * f : y;
        return <div key={i} style={{ position: "absolute", left: xf - sz / 2 - 20 * u, top: yf - sz / 2 - 20 * u, width: sz + 40 * u, textAlign: "center",
          opacity: me ? 1 : 1 - 0.75 * f }}>
          <div style={{ width: sz + 40 * u, height: sz + 40 * u, borderRadius: 30 * u, background: "#27272A", display: "flex", alignItems: "center", justifyContent: "center" }}>
            <Icon name={it.icon} size={sz} /></div>
          <div style={{ ...font((me ? 38 + 16 * f : 38) * u, 600), marginTop: 14 * u, opacity: me ? 1 : 1 - g }}>{it.label}</div></div>;
      })}
      {g > 0 && <div style={{ position: "absolute", left: W / 2 - 60 * u, top: H * 0.06, width: 120 * u, height: 120 * u, borderRadius: 99, background: "#FAFAFA",
        display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${g * (1 + 0.06 * Math.sin(t * 5))})`, ...font(84 * u, 700, "#111") }}>?</div>}
    </Frame>
  );
};

// ── Clock: hands spin backwards ("the last time…") ──────────────────────────────────────────────────────────────
export const Clock: React.FC<{ box: Box }> = ({ box }) => {
  const { t, u } = useClock(); const { W, H } = useBox(box); const R = Math.min(W, H) * 0.34;
  const m = -t * 720, h = -t * 60;
  return (
    <Frame box={box}>
      <svg width={W} height={H} style={{ position: "absolute" }}>
        <circle cx={W / 2} cy={H / 2} r={R} fill="none" stroke={N.ink} strokeWidth={8 * u} />
        {Array.from({ length: 12 }).map((_, i) => { const a = (i / 12) * Math.PI * 2;
          return <line key={i} x1={W / 2 + Math.sin(a) * R * 0.85} y1={H / 2 - Math.cos(a) * R * 0.85} x2={W / 2 + Math.sin(a) * R * 0.95} y2={H / 2 - Math.cos(a) * R * 0.95} stroke={N.sub} strokeWidth={5 * u} />; })}
        <line x1={W / 2} y1={H / 2} x2={W / 2 + Math.sin((h * Math.PI) / 180) * R * 0.5} y2={H / 2 - Math.cos((h * Math.PI) / 180) * R * 0.5} stroke={N.ink} strokeWidth={12 * u} strokeLinecap="round" />
        <line x1={W / 2} y1={H / 2} x2={W / 2 + Math.sin((m * Math.PI) / 180) * R * 0.78} y2={H / 2 - Math.cos((m * Math.PI) / 180) * R * 0.78} stroke={N.ink} strokeWidth={7 * u} strokeLinecap="round" />
        <path d={`M ${W / 2 + R + 30 * u} ${H / 2 - 20 * u} a ${30 * u} ${30 * u} 0 1 0 ${-14 * u} ${50 * u}`} stroke={N.sub} strokeWidth={6 * u} fill="none"
          transform={`rotate(${-t * 120} ${W / 2} ${H / 2})`} />
      </svg>
    </Frame>
  );
};

// ── About: a mock "About us" page; each badge lights, gets struck, falls away ───────────────────────────────────
export const About: React.FC<{ box: Box; items: { text: string; at: number }[] }> = ({ box, items }) => {
  const { t, u } = useClock();
  return (
    <Frame box={box} bg={N.paper} pad={50 * u}>
      <div style={{ ...font(26 * u, 600, "#71717A"), letterSpacing: "0.14em", textTransform: "uppercase" }}>About us</div>
      <div style={{ ...font(68 * u, 700, "#111"), margin: `${10 * u}px 0 ${34 * u}px` }}>Our story</div>
      {items.map((it, i) => { const on = p01(t, it.at, 0.25); const k = p01(t, it.at + 0.45, 0.35); const fall = p01(t, it.at + 1.1, 0.6);
        return <div key={i} style={{ position: "relative", display: "inline-block", marginBottom: 22 * u, marginRight: 18 * u, padding: `${14 * u}px ${24 * u}px`,
          borderRadius: 14 * u, background: on > 0 ? "#111" : "#F4F4F5", transform: `translateY(${fall * 260 * u}px) rotate(${fall * (i % 2 ? 12 : -10)}deg)`,
          opacity: 1 - fall, ...font(46 * u, 600, on > 0 ? "#fff" : "#A1A1AA") }}>{it.text}
          {k > 0 && <div style={{ position: "absolute", left: 14 * u, top: "50%", height: 6 * u, width: `calc(${k * 100}% - ${28 * u}px)`, background: N.bad }} />}</div>; })}
      {[0, 1, 2].map((i) => <div key={i} style={{ height: 16 * u, width: `${88 - i * 14}%`, background: "#F4F4F5", borderRadius: 8, marginTop: 14 * u }} />)}
    </Frame>
  );
};

// ── Path: a long path draws node by node; one node is "your site"; a dot travels it ──────────────────────────────
export const Path: React.FC<{ box: Box; nodes: string[]; at: number[]; mine: number; dotAt?: number }> = ({ box, nodes, at, mine, dotAt }) => {
  const { t, u } = useClock(); const { W, H } = useBox(box);
  const n = nodes.length; const xs = nodes.map((_, i) => 80 * u + (i * (W - 160 * u)) / (n - 1)); const ys = nodes.map((_, i) => H * (0.48 + (i % 2 ? 0.1 : -0.06)));
  const d = (dotAt !== undefined ? Math.max(0, t - dotAt) : -1) * 0.9;
  const seg = Math.min(n - 1, Math.floor(Math.max(0, d))); const fr = d - seg;
  return (
    <Frame box={box}>
      <svg width={W} height={H} style={{ position: "absolute" }}>
        {xs.slice(1).map((x, i) => { const p = p01(t, at[i + 1] - 0.2, 0.35);
          return <line key={i} x1={xs[i]} y1={ys[i]} x2={xs[i] + (x - xs[i]) * p} y2={ys[i] + (ys[i + 1] - ys[i]) * p} stroke={N.dim} strokeWidth={10 * u} strokeDasharray={`${16 * u} ${12 * u}`} />; })}
        {d >= 0 && seg < n - 1 && <circle cx={xs[seg] + (xs[seg + 1] - xs[seg]) * fr} cy={ys[seg] + (ys[seg + 1] - ys[seg]) * fr} r={20 * u} fill={N.ok} />}
      </svg>
      {nodes.map((nm, i) => { const p = p01(t, at[i], 0.3); const me = i === mine;
        return <div key={i} style={{ position: "absolute", left: xs[i] - 110 * u, top: ys[i] - 32 * u, width: 220 * u, textAlign: "center", opacity: p, transform: `scale(${0.7 + 0.3 * p})` }}>
          <div style={{ margin: "0 auto", width: (me ? 64 : 44) * u, height: (me ? 64 : 44) * u, borderRadius: 99, background: me ? "#FAFAFA" : N.dim,
            boxShadow: me ? `0 0 0 ${8 + 4 * Math.sin(t * 4)}px rgba(250,250,250,.18)` : "none" }} />
          <div style={{ ...font((me ? 46 : 36) * u, 600, me ? N.ink : N.sub), marginTop: 16 * u }}>{nm}</div></div>; })}
    </Frame>
  );
};

// ── Search: a query types, results slide in, the cursor clicks one ───────────────────────────────────────────────
export const Search: React.FC<{ box: Box; query: string; results: { name: string; sub: string; mine?: boolean }[]; clickAt?: number; typeFrom?: number }> = ({
  box, query, results, clickAt, typeFrom = 0.1 }) => {
  const { t, u } = useClock(); const { W } = useBox(box);
  const n = Math.round(query.length * p01(t, typeFrom, Math.max(0.4, query.length * 0.045)));
  const shown = typeFrom + query.length * 0.045 + 0.15;
  const mi = results.findIndex((r) => r.mine);
  const ry = (i: number) => 170 * u + i * 120 * u;
  const tx = W * 0.6, ty = ry(mi) + 40 * u;
  const cur = clickAt !== undefined ? lerpKeys([[clickAt - 1.0, W * 0.85, 560 * u], [clickAt - 0.1, tx, ty], [clickAt + 2, tx, ty]], t) : null;
  return (
    <Frame box={box} bg={N.paper}>
      <div style={{ position: "absolute", left: 40 * u, right: 40 * u, top: 40 * u, height: 84 * u, borderRadius: 99, border: `${2 * u}px solid #E4E4E7`, display: "flex",
        alignItems: "center", padding: `0 ${30 * u}px`, boxShadow: "0 4px 14px rgba(0,0,0,.08)", ...font(36 * u, 500, "#111") }}>
        <svg width={36 * u} height={36 * u} viewBox="0 0 24 24" style={{ marginRight: 18 * u }}><circle cx="11" cy="11" r="7" stroke="#71717A" strokeWidth="2.4" fill="none" />
          <path d="M16.5 16.5L21 21" stroke="#71717A" strokeWidth="2.4" strokeLinecap="round" /></svg>
        {query.slice(0, n)}<span style={{ opacity: Math.sin(t * 9) > 0 ? 1 : 0, marginLeft: 2 }}>|</span></div>
      {results.map((r, i) => { const p = p01(t, shown + i * 0.12, 0.3); const hov = clickAt !== undefined && r.mine && t >= clickAt - 0.3;
        return <div key={i} style={{ position: "absolute", left: 40 * u, right: 40 * u, top: ry(i), padding: `${14 * u}px ${20 * u}px`, borderRadius: 16 * u,
          background: hov ? "#F4F4F5" : "transparent", opacity: p, transform: `translateY(${(1 - p) * 20 * u}px)` }}>
          <div style={{ ...font(34 * u, 600, "#1a0dab") }}>{r.name}</div><div style={{ ...font(24 * u, 400, "#4D5156"), marginTop: 6 * u }}>{r.sub}</div></div>; })}
      {cur && <><Ripples t={t} clicks={[clickAt!]} s={u} at={() => [tx, ty]} /><Pointer x={cur[0]} y={cur[1]} s={u * 1.4} down={t >= clickAt! - 0.08 && t < clickAt! + 0.1} /></>}
    </Frame>
  );
};

// ── Quote: the site's quote form fills itself in, then Request is clicked ────────────────────────────────────────
export const Quote: React.FC<{ box: Box; biz: string; fields: [string, string][]; at: number[]; sendAt: number }> = ({ box, biz, fields, at, sendAt }) => {
  const { t, u } = useClock(); const sent = p01(t, sendAt + 0.15, 0.3);
  return (
    <Frame box={box} bg={N.paper} pad={46 * u}>
      <div style={{ ...font(24 * u, 600, "#71717A"), letterSpacing: "0.12em", textTransform: "uppercase" }}>{biz}</div>
      <div style={{ ...font(48 * u, 700, "#111"), margin: `${8 * u}px 0 ${22 * u}px` }}>Get a free quote</div>
      {fields.map(([k, v], i) => { const n = Math.round(v.length * p01(t, at[i], Math.max(0.3, v.length * 0.035)));
        return <div key={i} style={{ marginBottom: 16 * u }}><div style={{ ...font(22 * u, 500, "#71717A") }}>{k}</div>
          <div style={{ border: `${2 * u}px solid ${t >= at[i] && t < (at[i + 1] ?? sendAt) ? "#111" : "#E4E4E7"}`, borderRadius: 12 * u, padding: `${12 * u}px ${16 * u}px`,
            ...font(32 * u, 500, "#111"), minHeight: 40 * u }}>{v.slice(0, n)}</div></div>; })}
      <div style={{ display: "inline-flex", alignItems: "center", gap: 12 * u, marginTop: 10 * u, background: sent > 0 ? N.ok : "#111", borderRadius: 99,
        padding: `${16 * u}px ${32 * u}px`, transform: `scale(${t >= sendAt - 0.05 && t < sendAt + 0.12 ? 0.94 : 1})`, ...font(32 * u, 600) }}>
        {sent > 0 ? <><Tick size={30 * u} p={sent} color="#15803D" />Request sent</> : "Request a quote"}</div>
    </Frame>
  );
};

// ── Thought: a visitor; thought bubbles pop one by one (each "?" or an icon + "?") ───────────────────────────────
export const Thought: React.FC<{ box: Box; bubbles: { at: number; icon?: string; text?: string }[]; formAt?: number }> = ({ box, bubbles, formAt = 0.1 }) => {
  const { t, u } = useClock(); const { W, H } = useBox(box);
  const spots = [[0.6, 0.2], [0.66, 0.5], [0.6, 0.8], [0.85, 0.16]];
  return (
    <Frame box={box}>
      <div style={{ position: "absolute", left: W * 0.08, top: H * 0.3, width: 220 * u, textAlign: "center", transform: `translateY(${Math.sin(t * 2) * 5 * u}px)` }}>
        <div style={{ width: 200 * u, height: 200 * u, borderRadius: 99, background: "#27272A", display: "flex", alignItems: "center", justifyContent: "center" }}>
          <Icon name="user" size={120 * u} color={N.sub} /></div></div>
      {[0, 1, 2].map((i) => { const p = p01(t, formAt + i * 0.15, 0.25);
        return <div key={i} style={{ position: "absolute", left: W * 0.08 + 200 * u + i * 40 * u, top: H * 0.3 - i * 30 * u, width: (14 + i * 8) * u, height: (14 + i * 8) * u,
          borderRadius: 99, background: "#FAFAFA", opacity: p }} />; })}
      {bubbles.map((b, i) => { const p = p01(t, b.at, 0.3); if (p <= 0) return null; const [sx, sy] = spots[i % spots.length];
        return <div key={i} style={{ position: "absolute", left: W * sx - 150 * u, top: H * sy - 60 * u, background: "#FAFAFA", borderRadius: 60 * u,
          padding: `${26 * u}px ${36 * u}px`, display: "flex", alignItems: "center", gap: 16 * u, transform: `scale(${p}) translateY(${Math.sin(t * 2.4 + i) * 6 * u}px)`,
          ...font(50 * u, 700, "#111") }}>{b.icon && <Icon name={b.icon} size={66 * u} color="#111" sw={2} />}{b.text ?? "?"}</div>; })}
    </Frame>
  );
};

// ── Counters: numbers tick up from 0, one after the other, in his own words ──────────────────────────────────────
export const Counters: React.FC<{ box: Box; items: { label: string; to: number; unit: string; at: number; dur?: number; big?: boolean }[] }> = ({ box, items }) => {
  const { t, u } = useClock();
  return (
    <Frame box={box} pad={50 * u}>
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "center", height: "100%", gap: 40 * u }}>
        {items.map((it, i) => { const p = interpolate(t, [it.at, it.at + (it.dur ?? 0.9)], [0, 1], { ...cl, easing: Easing.out(Easing.cubic) });
          const vis = p01(t, it.at - 0.1, 0.25); const v = Math.round(it.to * p);
          return <div key={i} style={{ opacity: vis, transform: `translateX(${(1 - vis) * -30 * u}px)` }}>
            <div style={{ ...font(30 * u, 500, N.sub) }}>{it.label}</div>
            <div style={{ ...font((it.big ? 120 : 96) * u, 700), transform: `scale(${1 + 0.04 * Math.sin(t * 3 + i)})`, transformOrigin: "0 50%" }}>{v} <span style={{ ...font((it.big ? 56 : 48) * u, 600, N.sub) }}>{it.unit}</span></div></div>; })}
      </div>
    </Frame>
  );
};

// ── Shield: a trust shield with a "?" that wobbles ──────────────────────────────────────────────────────────────
export const Shield: React.FC<{ box: Box }> = ({ box }) => {
  const { t, u } = useClock();
  return (
    <Frame box={box}>
      <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <div style={{ position: "relative", transform: `rotate(${Math.sin(t * 6) * 8}deg) scale(${1 + 0.05 * Math.sin(t * 3)})` }}>
          <Icon name="shield" size={380 * u} color={N.ink} sw={1.2} />
          <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", ...font(170 * u, 700) }}>?</div></div></div>
    </Frame>
  );
};
