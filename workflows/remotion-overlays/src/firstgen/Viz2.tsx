import React from "react";
import { interpolate } from "remotion";
import { C } from "./brand";
import { cl, p01, G, font, caps, pop, Panel, Ico, Tile, PP } from "./Viz";

// ANIMATED pop-ups beside the talking head (user, 2026-12-17: "the pop-ups next to his face should be actual animations,
// not text popping up"). Same kit as Viz.tsx (dark grid panel, purple hairline, Sora, line icons); every one MOVES: things
// type, count, draw, travel, tick, sweep. Generic + data-driven so a layers.py can use them on any line.
// Times = seconds from the layer's start (engine.V makes them relative).

const ease = (t: number, a: number, d: number) => p01(t, a, d);

// ── chat bubbles: typing dots, then the line; "them" left (grey), "you" right (white) ─────────────────────────────────
type Bubble = { t: string; side?: "them" | "you"; at: number; who?: string };
export const AChat: React.FC<{ bubbles: Bubble[]; eyebrow?: string } & PP> = ({ bubbles, eyebrow, ...pp }) => (
  <Panel size={[620, 150 + 130 * bubbles.length]} eyebrow={eyebrow} {...pp}>{(W, H, u, t) => (
    <div style={{ display: "flex", flexDirection: "column", gap: 22 * u }}>
      {bubbles.map((b, i) => {
        const you = b.side === "you"; const typing = t >= b.at - 0.55 && t < b.at; const on = t >= b.at;
        const a = ease(t, b.at - 0.55, 0.25);
        return (
          <div key={i} style={{ display: "flex", flexDirection: "column", alignItems: you ? "flex-end" : "flex-start", opacity: a,
            transform: `translateY(${(1 - a) * 18 * u}px)` }}>
            {b.who && <div style={{ ...caps(18 * u), marginBottom: 6 * u }}>{b.who}</div>}
            <div style={{ maxWidth: W * 0.86, padding: `${16 * u}px ${24 * u}px`, borderRadius: 26 * u, borderBottomLeftRadius: you ? 26 * u : 6 * u,
              borderBottomRightRadius: you ? 6 * u : 26 * u, background: you ? C.white : "#26262B", ...font(32 * u, 600, you ? C.black : G.ink) }}>
              {typing && !on ? (
                <span style={{ display: "inline-flex", gap: 8 * u, padding: `${6 * u}px 0` }}>{[0, 1, 2].map((k) => (
                  <span key={k} style={{ width: 12 * u, height: 12 * u, borderRadius: 99, background: you ? C.black : G.sub,
                    transform: `translateY(${-6 * u * Math.max(0, Math.sin((t * 9) - k * 0.9))}px)` }} />))}</span>
              ) : (
                <span>{b.t.split(" ").map((w, k, all) => (                       // words land fast, left to right
                  <span key={k} style={{ opacity: interpolate(t, [b.at + k * 0.045, b.at + k * 0.045 + 0.08], [0, 1], cl) }}>{w}{k < all.length - 1 ? " " : ""}</span>))}</span>
              )}
            </div>
          </div>);
      })}
    </div>)}</Panel>
);

// ── count-up: icon in a ring that fills, a number that rolls up, a label ────────────────────────────────────────────
export const ACounter: React.FC<{ to: number; from?: number; prefix?: string; suffix?: string; label: string; icon: string; at: number; dur?: number;
  fmt?: "comma" | "plain" } & PP> = ({ to, from = 0, prefix = "", suffix = "", label, icon, at, dur = 1.1, fmt = "comma", ...pp }) => (
  <Panel size={[560, 330]} {...pp}>{(W, H, u, t) => {
    const p = ease(t, at, dur); const v = from + (to - from) * p; const r = 64 * u, c = 2 * Math.PI * r;
    const num = fmt === "comma" ? Math.round(v).toLocaleString("en-US") : String(Math.round(v));
    return (<div style={{ display: "flex", alignItems: "center", gap: 34 * u, height: H }}>
      <div style={{ position: "relative", width: 2 * r + 20 * u, height: 2 * r + 20 * u, flex: "none" }}>
        <svg width={2 * r + 20 * u} height={2 * r + 20 * u} style={{ position: "absolute", inset: 0, transform: "rotate(-90deg)" }}>
          <circle cx={r + 10 * u} cy={r + 10 * u} r={r} fill="none" stroke={G.edge} strokeWidth={9 * u} />
          <circle cx={r + 10 * u} cy={r + 10 * u} r={r} fill="none" stroke={C.purple} strokeWidth={9 * u} strokeLinecap="round" strokeDasharray={`${c * p} ${c}`} />
        </svg>
        <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${0.85 + 0.15 * ease(t, 0, 0.3)})` }}>
          <Ico n={icon} s={60 * u} /></div>
      </div>
      <div>
        <div style={{ ...font(92 * u, 700), fontVariantNumeric: "tabular-nums", letterSpacing: "-0.04em" }}>{prefix}{num}{suffix}</div>
        <div style={{ ...font(30 * u, 500, G.sub), marginTop: 6 * u, opacity: ease(t, at + dur * 0.6, 0.3) }}>{label}</div>
      </div>
    </div>);
  }}</Panel>
);

// ── versus: the left card gets crossed out, an arrow draws, the right card lights up with a check ───────────────────
type Side = { icon: string; label: string };
export const AVersus: React.FC<{ left: Side; right: Side; at?: number; swapAt: number; eyebrow?: string } & PP> = ({ left, right, at = 0, swapAt, eyebrow, ...pp }) => (
  <Panel size={[640, 360]} eyebrow={eyebrow} {...pp}>{(W, H, u, t) => {
    const x = ease(t, swapAt - 0.15, 0.3), arrow = ease(t, swapAt, 0.35), r = ease(t, swapAt + 0.25, 0.3);
    const cw = W * 0.38;
    const card = (s: Side, on: boolean, p: number, crossed: number) => (
      <div style={{ position: "relative", width: cw, height: H * 0.86, borderRadius: 18 * u, background: on ? C.white : G.card, border: `${1.5 * u}px solid ${on ? C.white : G.edge}`,
        display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 16 * u, opacity: p, transform: `scale(${0.9 + 0.1 * p})`,
        filter: crossed > 0.5 ? "grayscale(1)" : undefined }}>
        <Ico n={s.icon} s={64 * u} c={on ? C.black : crossed > 0.5 ? G.dim : G.ink} />
        <div style={{ ...font(30 * u, 700, on ? C.black : crossed > 0.5 ? G.dim : G.ink), textAlign: "center", padding: `0 ${10 * u}px` }}>{s.label}</div>
        {crossed > 0 && <svg width={cw} height={H * 0.86} style={{ position: "absolute", inset: 0 }}>
          <line x1={cw * 0.15} y1={H * 0.15} x2={cw * 0.15 + cw * 0.7 * crossed} y2={H * 0.15 + H * 0.56 * crossed} stroke={C.purple} strokeWidth={8 * u} strokeLinecap="round" />
          <line x1={cw * 0.85} y1={H * 0.15} x2={cw * 0.85 - cw * 0.7 * Math.max(0, crossed * 2 - 1)} y2={H * 0.15 + H * 0.56 * Math.max(0, crossed * 2 - 1)} stroke={C.purple} strokeWidth={8 * u} strokeLinecap="round" />
        </svg>}
        {on && <div style={{ position: "absolute", top: -18 * u, right: -18 * u, width: 50 * u, height: 50 * u, borderRadius: 99, background: C.purple,
          display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${ease(t, swapAt + 0.45, 0.25)})` }}><Ico n="check" s={30 * u} c={C.white} sw={3} /></div>}
      </div>);
    return (<div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", height: H }}>
      {card(left, false, ease(t, at, 0.3), x)}
      <svg width={W * 0.16} height={40 * u}><line x1={0} y1={20 * u} x2={W * 0.14 * arrow} y2={20 * u} stroke={G.ink} strokeWidth={4 * u} />
        {arrow > 0.95 && <path d={`M ${W * 0.14 - 14 * u} ${6 * u} L ${W * 0.14} ${20 * u} L ${W * 0.14 - 14 * u} ${34 * u}`} fill="none" stroke={G.ink} strokeWidth={4 * u} />}</svg>
      {card(right, true, r, 0)}
    </div>);
  }}</Panel>
);

// ── flow: nodes appear on their words, the connector draws, a pulse dot travels the whole chain on a loop ──────────
export const AFlow: React.FC<{ nodes: { icon: string; label: string; at: number }[]; eyebrow?: string } & PP> = ({ nodes, eyebrow, ...pp }) => (
  <Panel size={[680, 320]} eyebrow={eyebrow} {...pp}>{(W, H, u, t) => {
    const n = nodes.length, step = W / n, cy = H * 0.36, last = nodes[n - 1].at;
    const dot = ((t - last - 0.3) % 1.6) / 1.6;
    return (<>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
        {nodes.slice(1).map((nd, i) => { const p = ease(t, nd.at - 0.25, 0.3);
          return <line key={i} x1={step * (i + 0.5) + 48 * u} y1={cy} x2={step * (i + 0.5) + 48 * u + (step - 96 * u) * p} y2={cy} stroke={G.sub} strokeWidth={3 * u} strokeDasharray={`${8 * u} ${7 * u}`} />; })}
        {t > last + 0.3 && <circle cx={step * 0.5 + (W - step) * dot} cy={cy} r={10 * u} fill={C.purple} />}
      </svg>
      {nodes.map((nd, i) => (
        <div key={i} style={{ position: "absolute", left: step * (i + 0.5) - 80 * u, top: cy - 48 * u, width: 160 * u, display: "flex", flexDirection: "column", alignItems: "center",
          ...pop(t, i === 0 ? 0 : nd.at, u) }}>
          <Tile icon={nd.icon} u={u} on={t >= nd.at && i === n - 1} />
          <div style={{ ...font(26 * u, 700), textAlign: "center", marginTop: 14 * u }}>{nd.label}</div>
        </div>))}
    </>);
  }}</Panel>
);

// ── trend: a line chart that draws up and to the right, a dot riding its tip, a label landing at the top ──────────
export const ATrend: React.FC<{ label: string; at?: number; dur?: number; up?: boolean; eyebrow?: string; ticks?: string[] } & PP> = ({ label, at = 0.1, dur = 1.8, up = true, eyebrow, ticks, ...pp }) => (
  <Panel size={[600, 380]} eyebrow={eyebrow} {...pp}>{(W, H, u, t) => {
    const p = ease(t, at, dur); const N = 40;
    const f = (x: number) => (up ? 0.12 + 0.75 * Math.pow(x, 1.6) + 0.04 * Math.sin(x * 14) : 0.8 - 0.6 * x + 0.04 * Math.sin(x * 14));
    const pts = Array.from({ length: N + 1 }, (_, i) => i / N).filter((x) => x <= p);
    const cx = (x: number) => 20 * u + x * (W - 40 * u), cyy = (y: number) => H * 0.86 - y * H * 0.7;
    const d = pts.map((x, i) => `${i ? "L" : "M"} ${cx(x)} ${cyy(f(x))}`).join(" ");
    return (<>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
        {[0.25, 0.5, 0.75].map((g) => <line key={g} x1={0} x2={W} y1={cyy(g)} y2={cyy(g)} stroke={G.edge} strokeWidth={1.5 * u} />)}
        {pts.length > 1 && <path d={`${d} L ${cx(pts[pts.length - 1])} ${cyy(0)} L ${cx(0)} ${cyy(0)} Z`} fill="rgba(124,58,237,0.18)" />}
        {pts.length > 1 && <path d={d} fill="none" stroke={G.ink} strokeWidth={5 * u} strokeLinejoin="round" />}
        {pts.length > 1 && <circle cx={cx(p)} cy={cyy(f(p))} r={11 * u} fill={C.purple} stroke={C.white} strokeWidth={3 * u} />}
      </svg>
      {ticks && <div style={{ position: "absolute", left: 0, right: 0, bottom: -4 * u, display: "flex", justifyContent: "space-between", ...caps(18 * u, G.dim) }}>{ticks.map((k) => <span key={k}>{k}</span>)}</div>}
      <div style={{ position: "absolute", left: 0, top: 0, ...font(40 * u, 700), opacity: ease(t, at + dur * 0.7, 0.3) }}>{label}</div>
    </>);
  }}</Panel>
);

// ── ceiling: a growth bar rises and bonks into a ceiling line that flashes ──────────────────────────────────────────
export const ACeiling: React.FC<{ label: string; at?: number; hitAt: number; eyebrow?: string } & PP> = ({ label, at = 0.1, hitAt, eyebrow, ...pp }) => (
  <Panel size={[520, 420]} eyebrow={eyebrow} {...pp}>{(W, H, u, t) => {
    const ceil = H * 0.2, base = H * 0.76; /* label sits under the base, never over the bars */ const p = ease(t, at, Math.max(0.4, hitAt - at)); const bump = t > hitAt ? Math.exp(-(t - hitAt) * 8) * Math.sin((t - hitAt) * 40) : 0;
    const top = base - (base - ceil) * p + bump * 10 * u; const flash = t > hitAt ? Math.exp(-(t - hitAt) * 3) : 0;
    return (<>
      <div style={{ position: "absolute", left: 0, right: 0, top: ceil - 3 * u, height: 6 * u, background: flash > 0.05 ? C.purple : G.sub, boxShadow: flash > 0.05 ? `0 0 ${30 * u * flash}px ${C.purple}` : undefined }} />
      <div style={{ position: "absolute", right: 0, top: ceil - 44 * u, ...caps(20 * u, flash > 0.05 ? G.ink : G.sub) }}>Ceiling</div>
      {[0, 1, 2].map((i) => <div key={i} style={{ position: "absolute", left: W * (0.12 + i * 0.27), width: W * 0.18, bottom: H - base, height: (base - top) * (0.55 + i * 0.22),
        background: i === 2 ? C.white : G.card, border: `${1.5 * u}px solid ${G.edge}`, borderRadius: 10 * u }} />)}
      <div style={{ position: "absolute", left: 0, right: 0, top: base + 16 * u, ...font(30 * u, 700), opacity: ease(t, hitAt + 0.1, 0.3) }}>{label}</div>
    </>);
  }}</Panel>
);

// ── people: person icons pop in (n), optional `hi` ones light up white; optional `join` slides two groups together ──
export const APeople: React.FC<{ n: number; hi?: number[]; at?: number; label?: string; labelAt?: number; groups?: [string, string]; joinAt?: number } & PP> = (
  { n, hi = [], at = 0, label, labelAt, groups, joinAt, ...pp }) => (
  <Panel size={[600, 380]} {...pp}>{(W, H, u, t) => {
    const j = joinAt !== undefined ? ease(t, joinAt, 0.5) : 0; const cols = Math.min(n, 6); const sz = Math.min(110 * u, (W / cols) * 0.8);
    return (<>
      <div style={{ position: "absolute", left: 0, right: 0, top: H * 0.08, display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 14 * u }}>
        {Array.from({ length: n }, (_, i) => { const g = groups ? (i < n / 2 ? -1 : 1) : 0;
          return <div key={i} style={{ transform: `translateX(${g * (1 - j) * 40 * u}px)`, ...pop(t, at + i * 0.07, u) }}><Tile icon="person" u={u} size={sz / u} on={hi.includes(i) && t > (labelAt ?? at) } /></div>; })}
      </div>
      {groups && <div style={{ position: "absolute", left: 0, right: 0, top: H * 0.08 + sz + 20 * u, display: "flex", justifyContent: "space-around", ...caps(20 * u), opacity: 1 - j }}>
        <span>{groups[0]}</span><span>{groups[1]}</span></div>}
      {label && <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, textAlign: "center", ...font(38 * u, 700), ...pop(t, labelAt ?? at + 0.5, u) }}>{label}</div>}
    </>);
  }}</Panel>
);

// ── checklist: rows slide in, a check DRAWS in its box on each row's word ───────────────────────────────────────────
export const ACheck: React.FC<{ items: { label: string; at: number; icon?: string }[]; eyebrow?: string } & PP> = ({ items, eyebrow, ...pp }) => (
  <Panel size={[600, 130 + 96 * items.length]} eyebrow={eyebrow} {...pp}>{(W, H, u, t) => (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 * u }}>
      {items.map((it, i) => { const p = ease(t, it.at + 0.1, 0.35); const len = 30;
        return (<div key={i} style={{ display: "flex", alignItems: "center", gap: 22 * u, ...pop(t, i === 0 ? 0 : it.at - 0.2, u) }}>
          <div style={{ width: 58 * u, height: 58 * u, borderRadius: 14 * u, border: `${2 * u}px solid ${p > 0.2 ? C.purple : G.edge}`, background: p > 0.2 ? "rgba(124,58,237,0.18)" : G.card,
            display: "flex", alignItems: "center", justifyContent: "center", flex: "none" }}>
            <svg width={40 * u} height={40 * u} viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke={C.white} strokeWidth={3} strokeLinecap="round" strokeLinejoin="round"
              strokeDasharray={len} strokeDashoffset={len * (1 - p)} /></svg>
          </div>
          {it.icon && <Ico n={it.icon} s={40 * u} c={G.sub} />}
          <div style={{ ...font(34 * u, 700, p > 0.2 ? G.ink : G.sub) }}>{it.label}</div>
        </div>); })}
    </div>)}</Panel>
);

// ── gauge: a speedometer needle sweeps to the value as the number rolls (horsepower, certainty, …) ──────────────────
export const AGauge: React.FC<{ to: number; max: number; label: string; unit?: string; at: number; dur?: number } & PP> = ({ to, max, label, unit = "", at, dur = 1.2, ...pp }) => (
  <Panel size={[520, 420]} {...pp}>{(W, H, u, t) => {
    const p = ease(t, at, dur); const v = to * p; const r = Math.min(W, H) * 0.42, cx = W / 2, cy = H * 0.62;
    const ang = 180 + 180 * (v / max) + (p > 0.98 ? Math.sin(t * 30) * 0.6 : 0); const rad = (ang * Math.PI) / 180;
    const arc = (a0: number, a1: number) => `M ${cx + r * Math.cos((a0 * Math.PI) / 180)} ${cy + r * Math.sin((a0 * Math.PI) / 180)} A ${r} ${r} 0 0 1 ${cx + r * Math.cos((a1 * Math.PI) / 180)} ${cy + r * Math.sin((a1 * Math.PI) / 180)}`;
    return (<>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
        <path d={arc(180, 360)} fill="none" stroke={G.edge} strokeWidth={20 * u} strokeLinecap="round" />
        {v > 0 && <path d={arc(180, Math.max(180.5, ang))} fill="none" stroke={C.purple} strokeWidth={20 * u} strokeLinecap="round" />}
        {Array.from({ length: 9 }, (_, i) => { const a = ((180 + i * 22.5) * Math.PI) / 180;
          return <line key={i} x1={cx + (r - 34 * u) * Math.cos(a)} y1={cy + (r - 34 * u) * Math.sin(a)} x2={cx + (r - 18 * u) * Math.cos(a)} y2={cy + (r - 18 * u) * Math.sin(a)} stroke={G.sub} strokeWidth={3 * u} />; })}
        <line x1={cx} y1={cy} x2={cx + (r - 40 * u) * Math.cos(rad)} y2={cy + (r - 40 * u) * Math.sin(rad)} stroke={C.white} strokeWidth={7 * u} strokeLinecap="round" />
        <circle cx={cx} cy={cy} r={16 * u} fill={C.white} />
      </svg>
      <div style={{ position: "absolute", left: 0, right: 0, top: cy + 26 * u, textAlign: "center", ...font(64 * u, 700), fontVariantNumeric: "tabular-nums" }}>{Math.round(v)}{unit}</div>
      <div style={{ position: "absolute", left: 0, right: 0, top: cy + 104 * u, textAlign: "center", ...font(28 * u, 500, G.sub), opacity: ease(t, at + dur * 0.7, 0.3) }}>{label}</div>
    </>);
  }}</Panel>
);

// ── cards: a stack of cards fans out; the ones marked `out` get flicked away, the `keep` card comes forward ─────────
export const ACards: React.FC<{ cards: { icon: string; label: string; at: number; outAt?: number }[]; keep?: { icon: string; label: string; at: number }; eyebrow?: string } & PP> = (
  { cards, keep, eyebrow, ...pp }) => (
  <Panel size={[600, 420]} eyebrow={eyebrow} {...pp}>{(W, H, u, t) => (<>
    {cards.map((c, i) => { const a = ease(t, i === 0 ? 0 : c.at, 0.3); const o = c.outAt !== undefined ? ease(t, c.outAt, 0.35) : 0;
      const n = cards.length, rowH = (H * 0.92) / n;   // no keep card: full-width rows so every crossed-out card stays readable
      const box = keep ? { left: W * 0.1 + i * 46 * u, top: H * 0.1 + i * 30 * u, width: W * 0.55, height: H * 0.5 }
                       : { left: W * 0.04, top: i * rowH, width: W * 0.92, height: rowH - 18 * u };
      return <div key={i} style={{ position: "absolute", ...box, borderRadius: 16 * u,
        background: G.card, border: `${1.5 * u}px solid ${G.edge}`, display: "flex", alignItems: "center", gap: 18 * u, padding: `0 ${26 * u}px`, boxSizing: "border-box",
        // with a `keep` card the rejected cards flick away; without one they stay, dimmed and crossed out (the panel never empties)
        opacity: a * (keep ? 1 - o : 1 - 0.45 * o),
        transform: keep ? `translate(${-o * 160 * u}px, ${o * 40 * u}px) rotate(${-6 + i * 4 - o * 25}deg) scale(${0.9 + 0.1 * a})`
                        : `rotate(${-o * 1.5}deg) scale(${0.94 + 0.06 * a - 0.03 * o})` }}>
        <Ico n={c.icon} s={46 * u} /><div style={{ ...font(30 * u, 700) }}>{c.label}</div>
        {!keep && o > 0 && <svg style={{ position: "absolute", inset: 0 }} width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none">
          <path d="M8 12 L92 88 M92 12 L8 88" stroke={C.purple} vectorEffect="non-scaling-stroke" fill="none" strokeLinecap="round"
            pathLength={1} strokeDasharray={1} strokeDashoffset={1 - o} style={{ strokeWidth: 5 * u }} /></svg>}</div>; })}
    {keep && (() => { const k = ease(t, keep.at, 0.4); return <div style={{ position: "absolute", left: W * 0.2, top: H * 0.3, width: W * 0.7, height: H * 0.55, borderRadius: 18 * u,
      background: C.white, display: "flex", alignItems: "center", gap: 20 * u, padding: `0 ${30 * u}px`, boxSizing: "border-box", opacity: k,
      transform: `translateY(${(1 - k) * 60 * u}px) scale(${0.9 + 0.1 * k})`, boxShadow: `0 ${20 * u}px ${50 * u}px rgba(0,0,0,0.5)` }}>
      <Ico n={keep.icon} s={56 * u} c={C.black} /><div style={{ ...font(34 * u, 700, C.black) }}>{keep.label}</div></div>; })()}
  </>)}</Panel>
);
