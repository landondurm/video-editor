import React from "react";
import { AbsoluteFill, Easing, interpolate } from "remotion";
import { C, SORA } from "./brand";
import { useClock, useInOut } from "./ui";

// "Four levels" YouTube set (brent-firstgen-youtube, 2026-12-01): Iman Gadzhi / Hormozi-style full-screen beats on a
// black grid, plus kinetic words over the talking head. FirstGen kit: black / white / Sora, purple ONLY as a thin
// line. Snappy ease-outs, no bounce, no glow. Every time prop is seconds from the layer's start.

const cl = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const snap = Easing.bezier(0.16, 1, 0.3, 1);
const p01 = (t: number, a: number, d = 0.28) => interpolate(t, [a, a + d], [0, 1], { ...cl, easing: snap });
const G = { bg: "#050505", grid: "rgba(255,255,255,0.12)", gridHi: "rgba(255,255,255,0.14)", panel: "#0E0E10", edge: "#2A2A2E",
  dim: "#52525B", sub: "#A1A1AA", ink: "#F4F4F5" };
const font = (s: number, w = 600, c: string = G.ink): React.CSSProperties => ({ fontFamily: SORA, fontWeight: w, fontSize: s, color: c,
  lineHeight: 1.12, letterSpacing: "-0.02em" });
const caps = (s: number, c: string = G.sub): React.CSSProperties => ({ fontFamily: SORA, fontWeight: 600, fontSize: s, color: c,
  letterSpacing: "0.16em", textTransform: "uppercase" });
// pop: fade + scale from 1.08 and a small rise, snappy
const pop = (t: number, at: number, u: number, d = 0.26): React.CSSProperties => {
  if (at <= 0.0) return { opacity: 1 };                  // timed exactly on the cut: already on (no empty grid before it)
  const p = p01(t, at, d);
  return { opacity: p, transform: `translateY(${(1 - p) * 18 * u}px) scale(${1 + (1 - p) * 0.08})` };
};

// ── the black grid ground, slow drift + a slow push so it never reads as a still ────────────────────────────────────
export const GridBg: React.FC<{ children?: React.ReactNode; push?: number }> = ({ children, push = 0.04 }) => {
  const { t, u, width, height, total } = useClock();
  const io = useInOut(0, true);
  const cell = 72 * u, off = (t * 9 * u) % cell;
  const z = 1 + push * Math.min(1, t / Math.max(1, total));
  return (
    <AbsoluteFill style={{ background: G.bg, opacity: io.opacity }}>
      <AbsoluteFill style={{ transform: `scale(${z})` }}>
        <AbsoluteFill style={{ backgroundImage: `linear-gradient(${G.grid} 1px, transparent 1px), linear-gradient(90deg, ${G.grid} 1px, transparent 1px)`,
          backgroundSize: `${cell}px ${cell}px`, backgroundPosition: `${off}px ${off}px` }} />
        <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 45%, rgba(5,5,5,0) 0%, rgba(5,5,5,0.35) 65%, ${G.bg} 100%)` }} />
      </AbsoluteFill>
      <AbsoluteFill style={{ width, height }}>{children}</AbsoluteFill>
    </AbsoluteFill>
  );
};

const Rule: React.FC<{ u: number; w?: number; p?: number; center?: boolean }> = ({ u, w = 72, p = 1, center }) => (
  <div style={{ width: w * u * p, height: 3 * u, background: C.purple, margin: center ? "0 auto" : undefined }} />
);

// ── the 4-step ladder (used by the level title and the recap) ───────────────────────────────────────────────────────
const Ladder: React.FC<{ u: number; t: number; titles: string[]; lit: number; litAt?: number; appear?: number[]; w: number; showTitles?: boolean; all?: number }> = (
  { u, t, titles, lit, litAt = 0, appear = [0, 0.07, 0.14, 0.21], w, showTitles = true, all }) => {
  const stepW = w / titles.length, gap = 14 * u;                 // 4 levels (Brent v1), 4 steps, 3 questions…
  return (
    <div style={{ position: "relative", width: w, height: 330 * u }}>
      {titles.map((title, i) => {
        const h = (110 + i * (titles.length > 1 ? 180 / (titles.length - 1) : 0)) * u;   // 4 steps: 110 → 290 (as before); 3 or 6 fit too
        const a = p01(t, appear[i] ?? 0, 0.32);
        const on = all !== undefined ? t >= all + i * 0.18 : i + 1 === lit && t >= litAt;
        const past = all === undefined && i + 1 < lit;
        const f = all !== undefined ? p01(t, all + i * 0.18, 0.25) : on ? p01(t, litAt, 0.25) : 0;
        return (
          <div key={i} style={{ position: "absolute", left: i * stepW, bottom: 0, width: stepW - gap, height: h * a, overflow: "hidden",
            background: `rgba(244,244,245,${0.04 + 0.96 * f})`, border: `${1.5 * u}px solid ${on || past ? G.ink : G.edge}`, borderRadius: 8 * u,
            boxSizing: "border-box", padding: 18 * u, display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
            <div style={{ ...font(54 * u, 700, f > 0.5 ? C.black : past ? G.ink : G.dim) }}>{i + 1}</div>
            {showTitles && <div style={{ ...font(22 * u, 600, f > 0.5 ? C.black : past ? G.sub : G.dim), letterSpacing: "-0.01em" }}>{title}</div>}
          </div>
        );
      })}
    </div>
  );
};

// ── LEVEL n OF 4 — title card ────────────────────────────────────────────────────────────────────────────────────────
export const GLevel: React.FC<{ n: number; title: string; sub?: string; titles: string[]; eyebrow?: string }> = ({ n, title, sub, titles, eyebrow }) => {
  const { t, u, width } = useClock();
  const a = p01(t, 0.05, 0.3), b = p01(t, 0.22, 0.35), c = p01(t, 0.5, 0.35);
  return (
    <GridBg>
      <AbsoluteFill style={{ padding: `${150 * u}px ${190 * u}px`, flexDirection: "row", alignItems: "center", gap: 120 * u }}>
        <div style={{ flex: 1, minWidth: 0 }}>{/* review c2: a long title pushed the ladder off the frame ("6" cut off) */}
          <div style={{ ...caps(32 * u), opacity: a, marginBottom: 26 * u }}>{eyebrow ?? `Level ${n} of 4`}</div>
          <div style={{ ...font((title.length > 18 ? 88 : title.length > 10 ? 120 : 150) * u, 700), whiteSpace: title.length > 18 ? "normal" : "nowrap", lineHeight: 1.05, opacity: b, transform: `translateY(${(1 - b) * 30 * u}px)`, letterSpacing: "-0.04em" }}>{title}</div>
          <div style={{ marginTop: 34 * u }}><Rule u={u} w={110} p={c} /></div>
          {sub && <div style={{ ...font(42 * u, 400, G.sub), marginTop: 30 * u, opacity: c, maxWidth: 760 * u, lineHeight: 1.3 }}>{sub}</div>}
        </div>
        <div style={{ flex: "none" }}><Ladder u={u} t={t} titles={titles} lit={n} litAt={0.45} w={width * 0.34} showTitles={false} /></div>
      </AbsoluteFill>
    </GridBg>
  );
};

// ── the four levels, built 1-2-3-4 on the words; optional "you are here?" marker; recap mode lights all four ─────────
export const GLadder: React.FC<{ titles: string[]; appear: number[]; hidden?: boolean; all?: number; heading?: string; headingAt?: number }> = (
  { titles, appear, hidden, all, heading, headingAt = 0 }) => {
  const { t, u, width } = useClock();
  const h = p01(t, headingAt, 0.3);
  const shown = hidden ? titles.map(() => "?") : titles;
  return (
    <GridBg>
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column", gap: 70 * u, paddingBottom: 120 * u }}>
        {heading && <div style={{ ...font(64 * u, 700), opacity: h, transform: `translateY(${(1 - h) * 14 * u}px)`, textAlign: "center" }}>{heading}</div>}
        <Ladder u={u} t={t} titles={shown} lit={0} appear={appear} w={width * 0.62} all={all} />
      </AbsoluteFill>
    </GridBg>
  );
};

// ── kinetic words (Hormozi): lines pop on their word. full = on the grid; otherwise a panel at pos ──────────────────
type KLine = { t: string; at: number; size?: number; dim?: boolean; strike?: number; accent?: boolean; w?: number };
export const GWords: React.FC<{ lines: KLine[]; full?: boolean; pos?: { x: number; y: number }; maxW?: number; align?: "left" | "center"; eyebrow?: string }> = (
  { lines, full, pos = { x: 0.56, y: 0.16 }, maxW = 0.38, align = "left", eyebrow }) => {
  const { t, u, width, height } = useClock();
  const io = useInOut(0, true);
  const body = (
    <div style={{ textAlign: align }}>
      {eyebrow && <div style={{ ...caps(28 * u), marginBottom: 20 * u, ...pop(t, full ? 0 : Math.max(0, Math.min(...lines.map((l) => l.at)) - 0.15), u) }}>{eyebrow}</div>}
      {lines.map((l, i) => {
        const s = (l.size ?? (full ? 96 : 64)) * u;
        const st = l.strike !== undefined ? p01(t, l.strike, 0.3) : 0;
        return (
          <div key={i} style={{ position: "relative", display: "block", marginBottom: 10 * u, ...pop(t, l.at, u) }}>
            <span style={{ ...font(s, l.w ?? 700, l.dim || st > 0.5 ? G.dim : G.ink), position: "relative" }}>
              {l.t}
              {l.strike !== undefined && <span style={{ position: "absolute", left: 0, top: "54%", height: 6 * u, width: `${st * 100}%`, background: G.ink }} />}
            </span>
            {l.accent && <div style={{ marginTop: 14 * u, display: "flex", justifyContent: align === "center" ? "center" : "flex-start" }}><Rule u={u} w={96} p={p01(t, l.at + 0.15, 0.3)} /></div>}
          </div>
        );
      })}
    </div>
  );
  if (full) return <GridBg><AbsoluteFill style={{ alignItems: "center", justifyContent: "center", padding: `0 ${200 * u}px ${130 * u}px` }}>{body}</AbsoluteFill></GridBg>;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: pos.x * width, top: pos.y * height, maxWidth: maxW * width, background: "rgba(0,0,0,0.82)",
        opacity: io.opacity * p01(t, Math.max(0, Math.min(...lines.map((l) => l.at)) - 0.15), 0.2),
        borderRadius: 14 * u, padding: `${34 * u}px ${44 * u}px ${30 * u}px`, borderLeft: `${3 * u}px solid ${C.purple}` }}>{body}</div>
    </AbsoluteFill>
  );
};

// ── icons (simple strokes) ───────────────────────────────────────────────────────────────────────────────────────────
const IC: Record<string, string> = {
  phone: "M7 2h10a1 1 0 0 1 1 1v18a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1zM11 18h2",
  ad: "M3 5h18v14H3zM7 15l2.5-6 2.5 6M8 13h3M15 9v6h1.5a2 2 0 0 0 2-2v-2a2 2 0 0 0-2-2z",
  sheet: "M4 3h16v18H4zM4 9h16M4 15h16M10 3v18",
  ledger: "M5 3h14v18H5zM9 7h6M9 11h6M9 15h3",
  star: "M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z",
  floor: "M3 17h18M3 21h18M6 13l3-8h6l3 8z",
  pipe: "M3 8h8v8h10M3 12h4M17 12v8",
  roof: "M3 11l9-7 9 7M5 10v10h14V10",
  gear: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1",
  wrench: "M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4z",
  person: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0",
  check: "M5 12.5l4.5 4.5L19 7.5",
  doc: "M6 2h9l4 4v16H6zM15 2v4h4M9 12h7M9 16h7",
  cal: "M4 5h16v16H4zM4 10h16M9 3v4M15 3v4",
  bolt: "M13 2L4 14h7l-1 8 9-12h-7z",
  eye: "M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
};
const Ico: React.FC<{ n: string; s: number; c?: string; sw?: number }> = ({ n, s, c = G.ink, sw = 1.6 }) => (
  <svg width={s} height={s} viewBox="0 0 24 24" fill="none" stroke={c} strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round"><path d={IC[n]} /></svg>
);

// ── scattered islands (where your data lives). links draw between them; broken = an × at the midpoint; merge = all
//    fly into one connected panel in the centre ───────────────────────────────────────────────────────────────────────
type Node = { label: string; sub?: string; icon: string; x: number; y: number; at: number };
export const GNodes: React.FC<{ nodes: Node[]; links?: { a: number; b: number; at: number; broken?: boolean }[]; merge?: { at: number; title: string };
  center?: { label: string; sub?: string; at: number; icon?: string }; heading?: { t: string; at: number } }> = ({ nodes, links = [], merge, center, heading }) => {
  const { t, u, width, height } = useClock();
  const m = merge ? p01(t, merge.at, 0.7) : 0;
  const cw = 360 * u, ch = 120 * u;
  const panelW = 980 * u, rowH = 92 * u, panelX = width / 2 - panelW / 2, panelY = height * 0.44 - (nodes.length * rowH) / 2;
  const pos = (n: Node, i: number) => {
    const x0 = n.x * width - cw / 2, y0 = n.y * height - ch / 2;
    const x1 = panelX + 20 * u, y1 = panelY + 70 * u + i * rowH;
    return { x: x0 + (x1 - x0) * m, y: y0 + (y1 - y0) * m, w: cw + (panelW - 40 * u - cw) * m, h: ch + (rowH - 12 * u - ch) * m };
  };
  const hp = heading ? p01(t, heading.at, 0.3) : 0;
  return (
    <GridBg>
      {heading && <div style={{ position: "absolute", top: 90 * u, width: "100%", textAlign: "center", ...font(56 * u, 700), opacity: hp * (1 - m) }}>{heading.t}</div>}
      <svg style={{ position: "absolute", inset: 0 }} width={width} height={height}>
        {links.map((l, i) => {
          const A = nodes[l.a], B = nodes[l.b]; const p = p01(t, l.at, 0.45) * (1 - m);
          const ax = A.x * width, ay = A.y * height, bx = B.x * width, by = B.y * height;
          const mx = ax + (bx - ax) * 0.5, my = ay + (by - ay) * 0.5;
          const ex = ax + (bx - ax) * (l.broken ? Math.min(p, 1) * 0.42 : p), ey = ay + (by - ay) * (l.broken ? Math.min(p, 1) * 0.42 : p);
          const fx = bx + (ax - bx) * (l.broken ? Math.min(p, 1) * 0.42 : 0), fy = by + (ay - by) * (l.broken ? Math.min(p, 1) * 0.42 : 0);
          const xo = l.broken ? p01(t, l.at + 0.4, 0.2) * (1 - m) : 0;
          return (
            <g key={i}>
              <line x1={ax} y1={ay} x2={ex} y2={ey} stroke={G.sub} strokeWidth={2 * u} strokeDasharray={`${8 * u} ${8 * u}`} opacity={p > 0 ? 0.8 : 0} />
              {l.broken && <line x1={bx} y1={by} x2={fx} y2={fy} stroke={G.sub} strokeWidth={2 * u} strokeDasharray={`${8 * u} ${8 * u}`} opacity={p > 0 ? 0.8 : 0} />}
              {l.broken && <g opacity={xo} transform={`translate(${mx},${my})`}><path d={`M${-14 * u},${-14 * u}L${14 * u},${14 * u}M${14 * u},${-14 * u}L${-14 * u},${14 * u}`}
                stroke={G.ink} strokeWidth={4 * u} strokeLinecap="round" /></g>}
            </g>
          );
        })}
      </svg>
      {merge && <div style={{ position: "absolute", left: panelX, top: panelY, width: panelW, height: 70 * u + nodes.length * rowH + 10 * u, borderRadius: 16 * u,
        background: G.panel, border: `${1.5 * u}px solid ${G.edge}`, opacity: m, boxSizing: "border-box" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 16 * u, padding: `${20 * u}px ${24 * u}px` }}>
          <div style={{ width: 4 * u, height: 26 * u, background: C.purple }} /><div style={{ ...font(28 * u, 700) }}>{merge.title}</div>
        </div>
      </div>}
      {nodes.map((n, i) => {
        const p = pos(n, i); const a = pop(t, n.at, u);
        return (
          <div key={i} style={{ position: "absolute", left: p.x, top: p.y, width: p.w, height: p.h, borderRadius: 14 * u, background: G.panel,
            border: `${1.5 * u}px solid ${m > 0.5 ? "transparent" : G.edge}`, boxSizing: "border-box", display: "flex", alignItems: "center", gap: 20 * u,
            padding: `0 ${24 * u}px`, ...a }}>
            <Ico n={n.icon} s={44 * u} />
            <div style={{ display: "flex", flexDirection: m > 0.5 ? "row" : "column", gap: m > 0.5 ? 18 * u : 4 * u, alignItems: m > 0.5 ? "baseline" : "flex-start" }}>
              <div style={{ ...font(30 * u, 700) }}>{n.label}</div>
              {n.sub && <div style={{ ...font(27 * u, 500, G.sub) }}>{n.sub}</div>}
            </div>
            {m > 0.5 && <div style={{ marginLeft: "auto", opacity: p01(t, merge!.at + 0.6 + i * 0.12, 0.25) }}><Ico n="check" s={36 * u} sw={2.4} /></div>}
          </div>
        );
      })}
      {center && (() => { const p = pop(t, center.at, u); return (
        <div style={{ position: "absolute", left: width / 2 - 200 * u, top: height * 0.44 - 70 * u, width: 400 * u, height: 140 * u, borderRadius: 16 * u,
          background: C.white, display: "flex", alignItems: "center", justifyContent: "center", gap: 18 * u, ...p }}>
          {center.icon && <Ico n={center.icon} s={48 * u} c={C.black} />}
          <div><div style={{ ...font(40 * u, 700, C.black) }}>{center.label}</div>{center.sub && <div style={{ ...font(22 * u, 500, "#3F3F46") }}>{center.sub}</div>}</div>
        </div>); })()}
    </GridBg>
  );
};

// ── the test: a notepad with numbered blanks, each question lands on its word ───────────────────────────────────────
export const GQuiz: React.FC<{ title: string; titleAt?: number; items: { q: string; at: number; blank?: string }[] }> = ({ title, titleAt = 0, items }) => {
  const { t, u, width } = useClock();
  return (
    <GridBg>
      <AbsoluteFill style={{ alignItems: "center", paddingTop: 110 * u }}>
        <div style={{ ...font(60 * u, 700), ...pop(t, titleAt, u), marginBottom: 50 * u }}>{title}</div>
        <div style={{ width: width * 0.6, display: "flex", flexDirection: "column", gap: 26 * u }}>
          {items.map((it, i) => {
            const a = pop(t, it.at, u); const ln = p01(t, it.at + 0.2, 0.5);
            return (
              <div key={i} style={{ display: "flex", alignItems: "center", gap: 30 * u, background: G.panel, border: `${1.5 * u}px solid ${G.edge}`, borderRadius: 14 * u,
                padding: `${26 * u}px ${34 * u}px`, ...a }}>
                <div style={{ width: 70 * u, height: 70 * u, borderRadius: 999, background: C.white, display: "flex", alignItems: "center", justifyContent: "center",
                  ...font(38 * u, 700, C.black), flex: "none" }}>{i + 1}</div>
                <div style={{ ...font(38 * u, 600), flex: 1 }}>{it.q}</div>
                <div style={{ width: 190 * u, display: "flex", alignItems: "flex-end", gap: 6 * u }}>
                  {it.blank && <span style={{ ...font(38 * u, 600, G.sub) }}>{it.blank}</span>}
                  <div style={{ flex: 1, height: 3 * u, background: G.sub, transform: `scaleX(${ln})`, transformOrigin: "left" }} />
                </div>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </GridBg>
  );
};

// ── separate facts → side by side bars ──────────────────────────────────────────────────────────────────────────────
export const GFacts: React.FC<{ facts: { big: string; small: string; icon: string; at: number }[]; dimAt?: number; tag?: { t: string; at: number } }> = ({ facts, dimAt, tag }) => {
  const { t, u, width, height } = useClock();
  const d = dimAt !== undefined ? p01(t, dimAt, 0.5) : 0;
  const xs = [0.2, 0.5, 0.8], ys = [0.24, 0.44, 0.28];   // raised + tag at 0.76: two-line titles ran into the tag
  return (
    <GridBg>
      {facts.map((f, i) => (
        <div key={i} style={{ position: "absolute", left: xs[i] * width - 220 * u, top: ys[i] * height - 110 * u, width: 440 * u, borderRadius: 16 * u, background: G.panel,
          border: `${1.5 * u}px solid ${G.edge}`, padding: `${30 * u}px ${34 * u}px`, boxSizing: "border-box", ...pop(t, f.at, u), opacity: p01(t, f.at, 0.26) * (1 - 0.65 * d) }}>
          <Ico n={f.icon} s={40 * u} c={G.sub} />
          {/* review c1 (2026-12-17): a long word ("Smartphones") overflowed the card: size to the longest word */}
          <div style={{ ...font(Math.min(64, 372 / (Math.max(...f.big.split(" ").map((w) => w.length)) * 0.62)) * u, 700), marginTop: 18 * u, overflowWrap: "break-word" }}>{f.big}</div>
          <div style={{ ...font(31 * u, 500, G.sub), marginTop: 8 * u }}>{f.small}</div>
        </div>
      ))}
      {tag && <div style={{ position: "absolute", top: height * 0.76, width: "100%", textAlign: "center", ...font(58 * u, 700), ...pop(t, tag.at, u) }}>{tag.t}</div>}
    </GridBg>
  );
};

export const GBars: React.FC<{ title: string; titleAt?: number; bars: { label: string; v: number; at: number; value: string; hi?: boolean }[]; note?: string; foot?: { t: string; at: number } }> = (
  { title, titleAt = 0, bars, note, foot }) => {
  const { t, u, width } = useClock();
  const W = width * 0.56;
  return (
    <GridBg>
      <AbsoluteFill style={{ alignItems: "center", paddingTop: 130 * u }}>
        <div style={{ width: W }}>
          <div style={{ ...caps(28 * u), ...pop(t, titleAt, u) }}>{note}</div>
          <div style={{ ...font(56 * u, 700), marginTop: 14 * u, marginBottom: 56 * u, ...pop(t, titleAt, u) }}>{title}</div>
          {bars.map((b, i) => {
            const g = p01(t, b.at, 0.8);
            return (
              <div key={i} style={{ marginBottom: 40 * u, ...pop(t, b.at, u) }}>
                <div style={{ display: "flex", justifyContent: "space-between", ...font(30 * u, 600, b.hi ? G.ink : G.sub), marginBottom: 12 * u }}>
                  <span>{b.label}</span><span style={{ opacity: p01(t, b.at + 0.5, 0.3) }}>{b.value}</span></div>
                <div style={{ height: 54 * u, borderRadius: 8 * u, background: "rgba(255,255,255,0.05)", overflow: "hidden" }}>
                  <div style={{ height: "100%", width: `${b.v * g * 100}%`, background: b.hi ? G.ink : G.dim, borderRadius: 8 * u }} />
                </div>
              </div>
            );
          })}
          {foot && <div style={{ ...font(44 * u, 700), marginTop: 30 * u, ...pop(t, foot.at, u) }}>{foot.t}</div>}
        </div>
      </AbsoluteFill>
    </GridBg>
  );
};

// ── this month alone → against every month before; seasonal Decembers; highlight one ────────────────────────────────
export const GHistory: React.FC<{ allAt: number; hiAt: number; label0: string; label1: string; hiLabel: string }> = ({ allAt, hiAt, label0, label1, hiLabel }) => {
  const { t, u, width, height } = useClock();
  const n = 36, W = width * 0.7, H = height * 0.4, bw = W / n;
  const val = (i: number) => { const m = i % 12; const base = 0.55 + 0.012 * i + 0.12 * Math.sin((m / 12) * Math.PI * 2 - 1.2); return m === 11 ? base * 0.48 : base; };
  const a = p01(t, allAt, 0.9), h = p01(t, hiAt, 0.3);
  const solo = 1 - a;
  return (
    <GridBg>
      <div style={{ position: "absolute", top: 120 * u, width: "100%", textAlign: "center" }}>
        <div style={{ ...font(56 * u, 700), opacity: solo }}>{label0}</div>
        <div style={{ ...font(56 * u, 700), opacity: a, marginTop: -68 * u }}>{label1}</div>
      </div>
      <div style={{ position: "absolute", left: (width - W) / 2, top: height * 0.28, width: W, height: H }}>
        {Array.from({ length: n }).map((_, i) => {
          const last = i === n - 1; const show = last ? 1 : p01(t, allAt + (i / n) * 0.8, 0.3);
          const v = Math.min(1, val(i) / 1.1);
          const isHi = last;
          return <div key={i} style={{ position: "absolute", left: last ? i * bw * a + (W / 2 - bw * 1.5) * solo : i * bw, bottom: 0, width: last ? bw * 0.7 * a + bw * 3 * solo : bw * 0.7,
            height: H * v * show, background: isHi ? G.ink : `rgba(161,161,170,${0.55})`, borderRadius: 4 * u }} />;
        })}
        <div style={{ position: "absolute", left: 0, right: 0, bottom: -2 * u, height: 2 * u, background: G.edge }} />
        <div style={{ position: "absolute", right: 0, top: -54 * u, ...font(28 * u, 600), opacity: h, transform: `translateY(${(1 - h) * 10 * u}px)` }}>{hiLabel}</div>
        {[0, 1, 2].map((y) => <div key={y} style={{ position: "absolute", left: y * 12 * bw, width: 12 * bw, bottom: -50 * u, textAlign: "center", ...caps(22 * u, G.dim), opacity: a }}>Year {y + 1}</div>)}
        {[11, 23].map((i) => <div key={i} style={{ position: "absolute", left: i * bw - 10 * u, bottom: H * Math.min(1, val(i) / 1.1) + 10 * u, ...caps(19 * u, G.sub), opacity: a * h }}>Dec</div>)}
      </div>
    </GridBg>
  );
};

// ── one spreadsheet, five columns typing in on the words, rows dropping in ────────────────────────────────────────
export const GSheet: React.FC<{ title: string; titleAt?: number; cols: { h: string; at: number }[]; rows: { cells: string[]; at: number }[]; tag?: { t: string; at: number; icon?: string } }> = (
  { title, titleAt = 0, cols, rows, tag }) => {
  const { t, u, width } = useClock();
  const W = width * 0.78, cw = W / cols.length;
  return (
    <GridBg>
      <AbsoluteFill style={{ alignItems: "center", paddingTop: 120 * u }}>
        <div style={{ ...font(54 * u, 700), ...pop(t, titleAt, u), marginBottom: 44 * u }}>{title}</div>
        <div style={{ width: W, borderRadius: 14 * u, background: G.panel, border: `${1.5 * u}px solid ${G.edge}`, overflow: "hidden", ...pop(t, titleAt, u) }}>
          <div style={{ display: "flex", background: "rgba(255,255,255,0.06)", borderBottom: `${1.5 * u}px solid ${G.edge}` }}>
            {cols.map((c, i) => {
              const n = Math.round(c.h.length * p01(t, c.at, 0.45));
              return <div key={i} style={{ width: cw, padding: `${22 * u}px ${20 * u}px`, boxSizing: "border-box", position: "relative", borderRight: i < cols.length - 1 ? `${1 * u}px solid ${G.edge}` : undefined,
                ...font(26 * u, 700, t >= c.at ? G.ink : G.dim), minHeight: 74 * u, background: t >= c.at && t < c.at + 0.6 ? "rgba(137,19,235,0.10)" : undefined }}>{c.h.slice(0, n)}</div>;
            })}
          </div>
          {rows.map((r, j) => (
            <div key={j} style={{ display: "flex", borderBottom: `${1 * u}px solid ${G.edge}`, ...pop(t, r.at, u) }}>
              {r.cells.map((c, i) => <div key={i} style={{ width: cw, padding: `${18 * u}px ${20 * u}px`, boxSizing: "border-box", ...font(24 * u, 500, G.sub) }}>
                {t >= cols[i].at ? c : <div style={{ height: 14 * u, width: `${55 + ((i * 37 + j * 23) % 35)}%`, borderRadius: 7 * u, background: "rgba(255,255,255,0.08)", marginTop: 8 * u }} />}</div>)}
            </div>
          ))}
        </div>
        {tag && <div style={{ marginTop: 44 * u, display: "flex", alignItems: "center", gap: 16 * u, background: C.white, borderRadius: 999, padding: `${14 * u}px ${30 * u}px`, ...pop(t, tag.at, u) }}>
          {tag.icon && <Ico n={tag.icon} s={34 * u} c={C.black} />}<span style={{ ...font(32 * u, 700, C.black) }}>{tag.t}</span></div>}
      </AbsoluteFill>
    </GridBg>
  );
};

// ── 1 → 2 → 3 flow (recommends, approve, acts) ──────────────────────────────────────────────────────────────────────
export const GFlow: React.FC<{ steps: { label: string; who: string; at: number; icon: string }[]; foot?: { t: string; at: number } }> = ({ steps, foot }) => {
  const { t, u, width } = useClock();
  const bw = 400 * u, gap = 110 * u, W = steps.length * bw + (steps.length - 1) * gap;
  return (
    <GridBg>
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", paddingBottom: 120 * u }}>
        <div style={{ position: "relative", width: W, height: 330 * u }}>
          {steps.map((s, i) => {
            const on = p01(t, s.at, 0.25);
            const nextOn = i < steps.length - 1 ? p01(t, steps[i + 1].at - 0.25, 0.3) : 0;
            return (
              <React.Fragment key={i}>
                <div style={{ position: "absolute", left: i * (bw + gap), top: 0, width: bw, height: 330 * u, borderRadius: 18 * u, boxSizing: "border-box",
                  border: `${2 * u}px solid ${on > 0.5 ? G.ink : G.edge}`, background: `rgba(244,244,245,${on})`, padding: 34 * u, display: "flex", flexDirection: "column",
                  justifyContent: "space-between", ...pop(t, Math.min(s.at, 0.1 + i * 0.08), u) }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <div style={{ ...font(64 * u, 700, on > 0.5 ? C.black : G.dim) }}>{i + 1}</div>
                    <Ico n={s.icon} s={52 * u} c={on > 0.5 ? C.black : G.dim} />
                  </div>
                  <div>
                    <div style={{ ...caps(25 * u, on > 0.5 ? "#3F3F46" : G.dim) }}>{s.who}</div>
                    <div style={{ ...font(46 * u, 700, on > 0.5 ? C.black : G.dim), marginTop: 8 * u }}>{s.label}</div>
                  </div>
                </div>
                {i < steps.length - 1 && <div style={{ position: "absolute", left: i * (bw + gap) + bw + 18 * u, top: 165 * u - 2 * u, width: (gap - 36 * u) * nextOn, height: 4 * u, background: G.ink }} />}
              </React.Fragment>
            );
          })}
        </div>
        {foot && <div style={{ ...font(46 * u, 700), marginTop: 70 * u, ...pop(t, foot.at, u) }}>{foot.t}</div>}
      </AbsoluteFill>
    </GridBg>
  );
};

// ── hand it the grunt work: items fly from "You" to "AI"; "Decide" stays ───────────────────────────────────────────
export const GSplit: React.FC<{ items: { t: string; at: number }[]; keep: { t: string; at: number }; leftTitle: string; rightTitle: string }> = ({ items, keep, leftTitle, rightTitle }) => {
  const { t, u, width, height } = useClock();
  const colW = width * 0.3, lx = width * 0.17, rx = width * 0.53, top = height * 0.2;
  return (
    <GridBg>
      {[[lx, leftTitle], [rx, rightTitle]].map(([x, title], i) => (
        <div key={i} style={{ position: "absolute", left: x as number, top, width: colW, height: height * 0.56, borderRadius: 18 * u, border: `${1.5 * u}px solid ${G.edge}`,
          background: G.panel, ...pop(t, 0.05 + i * 0.08, u) }}>
          <div style={{ padding: `${26 * u}px ${32 * u}px`, display: "flex", alignItems: "center", gap: 14 * u }}>
            <div style={{ width: 4 * u, height: 30 * u, background: C.purple }} /><div style={{ ...font(36 * u, 700) }}>{title}</div></div>
        </div>
      ))}
      {items.map((it, i) => {
        const p = p01(t, it.at, 0.55);
        const x = rx + 32 * u, y = top + (110 + i * 96) * u;
        return <div key={i} style={{ position: "absolute", left: x - (rx - lx) * (1 - p), top: y, ...font(40 * u, 600, G.sub), opacity: p01(t, it.at - 0.15, 0.2),
          background: "rgba(255,255,255,0.05)", borderRadius: 10 * u, padding: `${14 * u}px ${24 * u}px`, width: colW - 64 * u, boxSizing: "border-box" }}>{it.t}</div>;
      })}
      <div style={{ position: "absolute", left: lx + 32 * u, top: top + 110 * u, width: colW - 64 * u, boxSizing: "border-box", background: C.white, borderRadius: 10 * u,
        padding: `${18 * u}px ${24 * u}px`, ...font(56 * u, 700, C.black), ...pop(t, keep.at, u) }}>{keep.t}</div>
    </GridBg>
  );
};

// ── big number count-up (the story) ─────────────────────────────────────────────────────────────────────────────────
export const GCounter: React.FC<{ to: number; prefix?: string; suffix?: string; at?: number; dur?: number; label?: string; labelAt?: number; pre?: string }> = (
  { to, prefix = "", suffix = "", at = 0.1, dur = 1.4, label, labelAt = 0.3, pre }) => {
  const { t, u } = useClock();
  const p = interpolate(t, [at, at + dur], [0, 1], { ...cl, easing: Easing.bezier(0.2, 0.7, 0.2, 1) });
  const v = Math.round(to * p).toLocaleString("en-US");
  return (
    <GridBg>
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", paddingBottom: 130 * u }}>
        {pre && <div style={{ ...caps(34 * u), ...pop(t, 0, u), marginBottom: 20 * u }}>{pre}</div>}
        <div style={{ ...font(220 * u, 700), letterSpacing: "-0.05em", fontVariantNumeric: "tabular-nums", ...pop(t, at - 0.1, u) }}>{prefix}{v}{suffix}</div>
        {label && <div style={{ ...font(46 * u, 600, G.sub), marginTop: 20 * u, ...pop(t, labelAt, u) }}>{label}</div>}
      </AbsoluteFill>
    </GridBg>
  );
};

// ── on-screen: "comment below" with 1 2 3 4 chips on the words ──────────────────────────────────────────────────────
export const GComment: React.FC<{ prompt: string; chips: { t: string; at: number }[]; pos?: { x: number; y: number } }> = ({ prompt, chips, pos = { x: 0.56, y: 0.2 } }) => {
  const { t, u, width, height } = useClock();
  const io = useInOut(0, true);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: pos.x * width, top: pos.y * height, width: 0.36 * width, opacity: io.opacity, background: "rgba(0,0,0,0.85)", borderRadius: 16 * u,
        padding: `${30 * u}px ${36 * u}px`, boxSizing: "border-box", borderLeft: `${3 * u}px solid ${C.purple}` }}>
        <div style={{ ...caps(25 * u) }}>Comment below</div>
        <div style={{ ...font(44 * u, 700), marginTop: 12 * u }}>{prompt}</div>
        <div style={{ display: "flex", gap: 18 * u, marginTop: 28 * u }}>
          {chips.map((c, i) => <div key={i} style={{ width: 92 * u, height: 92 * u, borderRadius: 14 * u, background: C.white, display: "flex", alignItems: "center",
            justifyContent: "center", ...font(50 * u, 700, C.black), ...pop(t, c.at, u, 0.2) }}>{c.t}</div>)}
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ── on-screen stamp: "LEVEL 1" pill near the face ─────────────────────────────────────────────────────────────────
export const GStamp: React.FC<{ eyebrow?: string; t: string; pos?: { x: number; y: number } }> = ({ eyebrow, t: label, pos = { x: 0.6, y: 0.22 } }) => {
  const { t, u, width, height } = useClock();
  const io = useInOut(0, true);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: pos.x * width, top: pos.y * height, opacity: io.opacity, ...pop(t, 0, u, 0.22) }}>
        {eyebrow && <div style={{ ...caps(28 * u, C.white), marginBottom: 10 * u, textShadow: "0 2px 12px rgba(0,0,0,0.6)" }}>{eyebrow}</div>}
        <div style={{ background: C.white, borderRadius: 12 * u, padding: `${16 * u}px ${30 * u}px`, ...font(64 * u, 700, C.black), display: "inline-block" }}>{label}</div>
      </div>
    </AbsoluteFill>
  );
};
