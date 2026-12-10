import React from "react";
import { AbsoluteFill, Easing, interpolate } from "remotion";
import { C, SORA } from "./brand";
import { useClock, useInOut } from "./ui";
import { GridBg } from "./Levels";

// Vertical (1080×1920) set for the "4 levels" shorts (brent-firstgen-youtube, 2026-12-02): a level card over the hook,
// and full-screen black-grid cutaways laid out for portrait. Safe zone: nothing key above y 210 or below y 1620.
// Times are seconds from the layer's start.

const cl = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const snap = Easing.bezier(0.16, 1, 0.3, 1);
const p01 = (t: number, a: number, d = 0.28) => interpolate(t, [a, a + d], [0, 1], { ...cl, easing: snap });
const G = { panel: "#0E0E10", edge: "#2A2A2E", dim: "#52525B", sub: "#A1A1AA", ink: "#F4F4F5" };
const font = (s: number, w = 600, c: string = G.ink): React.CSSProperties => ({ fontFamily: SORA, fontWeight: w, fontSize: s, color: c, lineHeight: 1.12, letterSpacing: "-0.02em" });
const caps = (s: number, c: string = G.sub): React.CSSProperties => ({ fontFamily: SORA, fontWeight: 600, fontSize: s, color: c, letterSpacing: "0.14em", textTransform: "uppercase" });
const pop = (t: number, at: number, u: number, d = 0.26): React.CSSProperties => {
  if (at <= 0.06) return { opacity: 1 };                 // on the cut: already there (round 4: no empty grid / black gap before it)
  const p = p01(t, at, d); return { opacity: p, transform: `translateY(${(1 - p) * 22 * u}px) scale(${1 + (1 - p) * 0.06})` };
};
// a block that fills the frame's middle band: centred vertically, scaled to the largest size that fits (captions sit at y 0.79)
const BAND = { top: 0.07, bottom: 0.77 };
const Fit: React.FC<{ h: number; w?: number; children: React.ReactNode }> = ({ h, w = 920, children }) => {
  const { u, width, height } = useClock();
  const room = (BAND.bottom - BAND.top) * height, k = Math.min(1.35, room / (h * u), (0.9 * width) / (w * u));   // never wider than 90 % of the frame
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", top: BAND.top * height, height: room, bottom: "auto" }}>
      <div style={{ transform: `scale(${k})`, transformOrigin: "center center", display: "flex", flexDirection: "column", alignItems: "center" }}>{children}</div>
    </AbsoluteFill>
  );
};
const IC: Record<string, string> = {
  phone: "M7 2h10a1 1 0 0 1 1 1v18a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1zM11 18h2",
  ad: "M3 5h18v14H3zM7 15l2.5-6 2.5 6M8 13h3M15 9v6h1.5a2 2 0 0 0 2-2v-2a2 2 0 0 0-2-2z",
  sheet: "M4 3h16v18H4zM4 9h16M4 15h16M10 3v18", ledger: "M5 3h14v18H5zM9 7h6M9 11h6M9 15h3",
  star: "M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z", cal: "M4 5h16v16H4zM4 10h16M9 3v4M15 3v4",
  floor: "M3 17h18M3 21h18M6 13l3-8h6l3 8z", pipe: "M3 8h8v8h10M3 12h4M17 12v8", roof: "M3 11l9-7 9 7M5 10v10h14V10",
  gear: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1",
  wrench: "M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4z",
  person: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0", check: "M5 12.5l4.5 4.5L19 7.5", bolt: "M13 2L4 14h7l-1 8 9-12h-7z",
  clock: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3 2", eye: "M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
  search: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM21 21l-5-5", tag: "M3 12V3h9l9 9-9 9zM7.5 7.5h.01", doc: "M6 2h9l4 4v16H6zM15 2v4h4M9 12h7M9 16h7",
  x: "M6 6l12 12M18 6L6 18", dollar: "M12 2v20M17 6H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6",
};
const Ico: React.FC<{ n: string; s: number; c?: string; sw?: number }> = ({ n, s, c = G.ink, sw = 1.6 }) => (
  <svg width={s} height={s} viewBox="0 0 24 24" fill="none" stroke={c} strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round"><path d={IC[n]} /></svg>
);

// ── the level card over the hook (on the talking head, lower third) ──────────────────────────────────────
// y: top of the card (fraction of height). Default sits on his chest, above the captions: in these shorts he sits high in
// the 4K frame (hair ~14 % from the top, no headroom to lower him), so a top card would cover his head.
export const PCard: React.FC<{ eyebrow?: string; title: string; y?: number }> = ({ eyebrow, title, y = 0.545 }) => {
  const { t, u, height } = useClock(); const io = useInOut(0, true);
  return (
    <AbsoluteFill style={{ alignItems: "center" }}>
      <div style={{ position: "absolute", top: y * height, opacity: io.opacity, textAlign: "center", ...pop(t, 0, u) }}>
        <div style={{ display: "inline-block", background: "rgba(0,0,0,0.86)", borderRadius: 18 * u, padding: `${20 * u}px ${36 * u}px ${24 * u}px`, borderBottom: `${3 * u}px solid ${C.purple}` }}>
          {eyebrow && <div style={{ ...caps(28 * u, G.sub) }}>{eyebrow}</div>}
          <div style={{ ...font(72 * u, 700), marginTop: eyebrow ? 8 * u : 0, whiteSpace: "nowrap" }}>{title}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ── a stack of icon cards that land on their words (sources, subs, questions, columns, steps) ────────────────────
type Item = { label: string; sub?: string; icon?: string; n?: string; at: number; hi?: number; dim?: number };
export const PStack: React.FC<{ heading: string; eyebrow?: string; items: Item[]; tag?: { t: string; at: number; icon?: string } }> = ({ heading, eyebrow, items, tag }) => {
  const { t, u } = useClock();
  const H = (eyebrow ? 44 : 0) + 110 + 50 + items.reduce((a, it) => a + (it.sub ? 156 : 124) + 22, -22) + (tag ? 130 : 0);
  return (
    <GridBg>
      <Fit h={H}>
        {eyebrow && <div style={{ ...caps(30 * u), ...pop(t, 0, u) }}>{eyebrow}</div>}
        <div style={{ ...font(84 * u, 700), textAlign: "center", width: 900 * u, marginTop: 10 * u, ...pop(t, 0, u) }}>{heading}</div>
        <div style={{ width: 860 * u, marginTop: 50 * u, display: "flex", flexDirection: "column", gap: 22 * u }}>
          {items.map((it, i) => {
            const hi = it.hi !== undefined ? p01(t, it.hi, 0.25) : 0; const dm = it.dim !== undefined ? p01(t, it.dim, 0.4) : 0;
            const pp = pop(t, it.at, u);
            return (
              <div key={i} style={{ display: "flex", alignItems: "center", gap: 28 * u, borderRadius: 20 * u, padding: `${28 * u}px ${34 * u}px`,
                background: hi > 0.5 ? C.white : G.panel, border: `${1.5 * u}px solid ${hi > 0.5 ? C.white : G.edge}`, ...pp, opacity: (pp.opacity as number) * (1 - 0.6 * dm) }}>
                {it.n && <div style={{ width: 76 * u, height: 76 * u, borderRadius: 999, background: hi > 0.5 ? C.black : C.white, display: "flex", alignItems: "center", justifyContent: "center",
                  ...font(42 * u, 700, hi > 0.5 ? C.white : C.black), flex: "none" }}>{it.n}</div>}
                {it.icon && <Ico n={it.icon} s={66 * u} c={hi > 0.5 ? C.black : G.ink} />}
                <div><div style={{ ...font(56 * u, 700, hi > 0.5 ? C.black : G.ink) }}>{it.label}</div>
                  {it.sub && <div style={{ ...font(34 * u, 500, hi > 0.5 ? "#3F3F46" : G.sub), marginTop: 6 * u }}>{it.sub}</div>}</div>
              </div>);
          })}
        </div>
        {tag && <div style={{ marginTop: 44 * u, display: "flex", alignItems: "center", gap: 18 * u, background: C.white, borderRadius: 999, padding: `${20 * u}px ${40 * u}px`, ...pop(t, tag.at, u) }}>
          {tag.icon && <Ico n={tag.icon} s={46 * u} c={C.black} sw={2} />}<span style={{ ...font(46 * u, 700, C.black) }}>{tag.t}</span></div>}
      </Fit>
    </GridBg>
  );
};

// ── big count-up ───────────────────────────────────────────────────────────────────────────────────────────────
export const PCounter: React.FC<{ to?: number; prefix?: string; text?: string; pre?: string; at?: number; dur?: number; label?: string; labelAt?: number }> = (
  { to = 0, prefix = "", text, pre, at = 0, dur = 1.2, label, labelAt = 0.5 }) => {
  const { t, u } = useClock();
  const v = text ?? prefix + Math.round(to * interpolate(t, [at, at + dur], [0, 1], { ...cl, easing: Easing.bezier(0.2, 0.7, 0.2, 1) })).toLocaleString("en-US");
  const fs = Math.min(190, 960 / Math.max(...v.split("\n").map((l) => l.length)) / 0.56);
  return (
    <GridBg>
      <Fit h={(pre ? 60 : 0) + fs * 1.15 * v.split("\n").length + (label ? 160 : 0)}>
        {pre && <div style={{ ...caps(40 * u), ...pop(t, 0, u) }}>{pre}</div>}
        <div style={{ ...font(fs * u, 700), letterSpacing: "-0.04em", fontVariantNumeric: "tabular-nums", marginTop: 10 * u, textAlign: "center", whiteSpace: "pre-line", ...pop(t, at, u) }}>{v}</div>
        {label && <div style={{ ...font(48 * u, 600, G.sub), marginTop: 26 * u, textAlign: "center", width: 880 * u, ...pop(t, labelAt, u) }}>{label}</div>}
      </Fit>
    </GridBg>
  );
};

// ── two bars side by side (example) ──────────────────────────────────────────────────────────────────────────────
export const PBars: React.FC<{ heading: string; note?: string; bars: { label: string; v: number; value: string; at: number; hi?: boolean }[]; foot?: { t: string; at: number } }> = ({ heading, note, bars, foot }) => {
  const { t, u } = useClock();
  const W = 880 * u, H = 620 * u;
  return (
    <GridBg>
      <Fit h={(note ? 44 : 0) + 110 + 60 + 620 + 120 + (foot ? 110 : 0)}>
        {note && <div style={{ ...caps(30 * u), ...pop(t, 0, u) }}>{note}</div>}
        <div style={{ ...font(84 * u, 700), textAlign: "center", width: W, marginTop: 10 * u, ...pop(t, 0, u) }}>{heading}</div>
        <div style={{ position: "relative", width: W, height: H, marginTop: 60 * u, display: "flex", alignItems: "flex-end", justifyContent: "space-around" }}>
          {bars.map((b, i) => { const g = p01(t, b.at, 0.8); return (
            <div key={i} style={{ display: "flex", flexDirection: "column", alignItems: "center", width: W * 0.36, ...pop(t, b.at, u) }}>
              <div style={{ ...font(72 * u, 700, b.hi ? G.ink : G.sub), marginBottom: 14 * u, opacity: p01(t, b.at + 0.5, 0.3) }}>{b.value}</div>
              <div style={{ width: "100%", height: H * 0.75 * b.v * g, borderRadius: 14 * u, background: b.hi ? G.ink : G.dim }} />
            </div>); })}
        </div>
        <div style={{ width: W, display: "flex", justifyContent: "space-around", marginTop: 18 * u }}>
          {bars.map((b, i) => <div key={i} style={{ width: W * 0.36, textAlign: "center", ...font(40 * u, 600, b.hi ? G.ink : G.sub), ...pop(t, b.at, u) }}>{b.label}</div>)}
        </div>
        {foot && <div style={{ ...font(62 * u, 700), marginTop: 50 * u, ...pop(t, foot.at, u) }}>{foot.t}</div>}
      </Fit>
    </GridBg>
  );
};

// ── this month alone → against every month before (seasonal Decembers) ───────────────────────────────────────────
export const PHistory: React.FC<{ allAt: number; hiAt: number; label0: string; label1: string; hiLabel: string }> = ({ allAt, hiAt, label0, label1, hiLabel }) => {
  const { t, u } = useClock();
  const n = 36, W = 920 * u, H = 640 * u, bw = W / n;
  const val = (i: number) => { const m = i % 12; const b = 0.55 + 0.012 * i + 0.12 * Math.sin((m / 12) * Math.PI * 2 - 1.2); return Math.min(1, (m === 11 ? b * 0.48 : b) / 1.1); };
  const a = p01(t, allAt, 0.9), h = p01(t, hiAt, 0.3), solo = 1 - a;
  const o0 = 1 - p01(t, allAt - 0.2, 0.18), o1 = p01(t, allAt, 0.22);     // round 4: label0 is gone before label1 arrives
  return (
    <GridBg>
      <Fit h={220 + 80 + 640 + 90}>
        <div style={{ position: "relative", width: W, height: 220 * u }}>
          <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center", ...font(84 * u, 700), opacity: o0 }}>{label0}</div>
          <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center", ...font(84 * u, 700), opacity: o1 }}>{label1}</div>
        </div>
        <div style={{ position: "relative", width: W, height: H, marginTop: 80 * u }}>
          {Array.from({ length: n }).map((_, i) => { const last = i === n - 1; const show = last ? 1 : p01(t, allAt + (i / n) * 0.8, 0.3);
            return <div key={i} style={{ position: "absolute", left: last ? i * bw * a + (W / 2 - bw * 2) * solo : i * bw, bottom: 0, width: last ? bw * 0.7 * a + bw * 4 * solo : bw * 0.7,
              height: H * val(i) * show, background: last ? G.ink : "rgba(161,161,170,0.55)", borderRadius: 3 * u }} />; })}
          <div style={{ position: "absolute", right: 0, top: -76 * u, ...font(50 * u, 700), opacity: h }}>{hiLabel}</div>
          {[0, 1, 2].map((y) => <div key={y} style={{ position: "absolute", left: y * 12 * bw, width: 12 * bw, bottom: -60 * u, textAlign: "center", ...caps(26 * u, G.dim), opacity: a }}>Year {y + 1}</div>)}
        </div>
      </Fit>
    </GridBg>
  );
};

// ── short-form captions: 1–3 words a page, big, the page pops in; the KEY word sits in a white highlight (black text) ───
// (FirstGen kit: purple only ever a thin line, so the highlight is white.) words carry their own times; `key` = index.
type PW = { w: string; s: number; e: number };
export const PCaps: React.FC<{ pages: { s: number; e: number; words: PW[]; key?: number }[]; y?: number; size?: number }> = ({ pages, y = 0.7, size = 84 }) => {
  const { t, u, width, height } = useClock();
  const pg = pages.find((p) => t >= p.s && t < p.e);
  if (!pg) return null;
  const k = interpolate(t, [pg.s, pg.s + 0.09], [0.86, 1], { ...cl, easing: snap });
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", top: y * height, left: 0, width, display: "flex", justifyContent: "center", flexWrap: "wrap", gap: `${8 * u}px ${18 * u}px`,
        padding: `0 ${60 * u}px`, boxSizing: "border-box", transform: `scale(${k})`, transformOrigin: "center top" }}>
        {pg.words.map((w, i) => {
          const isKey = i === pg.key;
          return <span key={i} style={{ ...font(size * u, 800, isKey ? C.black : C.white), letterSpacing: "-0.01em", lineHeight: 1.15,
            ...(isKey ? { background: C.white, borderRadius: 12 * u, padding: `${2 * u}px ${16 * u}px` }
                      : { WebkitTextStroke: `${7 * u}px ${C.black}`, paintOrder: "stroke fill", textShadow: `0 ${4 * u}px ${16 * u}px rgba(0,0,0,0.5)` }) }}>{w.w}</span>;
        })}
      </div>
    </AbsoluteFill>
  );
};
