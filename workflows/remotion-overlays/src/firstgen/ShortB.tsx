import React from "react";
import { AbsoluteFill, Easing, interpolate } from "remotion";
import { SORA } from "./brand";
import { useClock, useInOut } from "./ui";
import { Icon } from "./Anim";

// Vertical shorts, round 5 (Landon): the rest of the zone visuals. Same rules as Short.tsx — built for the padded zone
// above Landon, centred, sized to use it; every animation finishes early and holds. Dashboard panels are REBUILT from
// the real panel's labels (OCR of the screen recording) because the 720p recording is unreadable at phone size and
// there is no mobile dashboard capture; numbers on them are the demo account's (tagged).
type Zone = { x: number; y: number; w: number; h: number };
const N = { ink: "#FAFAFA", sub: "#A1A1AA", dim: "#52525B", line: "#3F3F46", tile: "#1C1C1F", ok: "#22C55E", bad: "#EF4444", amber: "#F59E0B",
  pInk: "#18181B", pSub: "#71717A", pLine: "#E4E4E7", pBg: "#FFFFFF", pSoft: "#F4F4F5" };
const cl = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const ease = Easing.bezier(0.22, 1, 0.36, 1);
const p01 = (t: number, a: number, d = 0.3) => interpolate(t, [a, a + d], [0, 1], { ...cl, easing: ease });
const f = (s: number, w = 600, c = N.ink): React.CSSProperties => ({ fontFamily: SORA, fontWeight: w, fontSize: s, color: c, lineHeight: 1.15, letterSpacing: "-0.012em" });
const Z: React.FC<{ zone: Zone; children: (W: number, H: number, u: number, t: number) => React.ReactNode }> = ({ zone, children }) => {
  const { width, height, u, t } = useClock(); const io = useInOut(0, true);
  return <AbsoluteFill><div style={{ position: "absolute", left: zone.x * width, top: zone.y * height, width: zone.w * width, height: zone.h * height, ...io }}>
    {children(zone.w * width, zone.h * height, u, t)}</div></AbsoluteFill>;
};
const Tick: React.FC<{ size: number; p: number; color?: string }> = ({ size, p, color = N.ok }) => (
  <svg width={size} height={size} viewBox="0 0 24 24"><circle cx="12" cy="12" r="11" fill={color} opacity={p} />
    <path d="M7 12.5l3.2 3.2L17 9" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" strokeDasharray="16" strokeDashoffset={16 * (1 - p)} /></svg>
);
const Tap: React.FC<{ x: number; y: number; t: number; at: number; u: number }> = ({ x, y, t, at, u }) => {
  const r = (t - at) / 0.6; if (r < -0.3 || r > 1) return null;
  return <><div style={{ position: "absolute", left: x - 30 * u, top: y - 30 * u, width: 60 * u, height: 60 * u, borderRadius: 99, background: "rgba(17,17,17,.25)",
    opacity: r < 0 ? 1 + r * 3 : 1 - r }} />{r >= 0 && <div style={{ position: "absolute", left: x - (30 + 50 * r) * u, top: y - (30 + 50 * r) * u, width: (60 + 100 * r) * u,
    height: (60 + 100 * r) * u, borderRadius: 999, border: `${4 * u}px solid rgba(17,17,17,${0.45 * (1 - r)})` }} />}</>;
};
const Demo: React.FC<{ u: number }> = ({ u }) => <div style={{ position: "absolute", right: 22 * u, top: 18 * u, background: N.pSoft, borderRadius: 8 * u,
  padding: `${4 * u}px ${10 * u}px`, ...f(18 * u, 600, N.pSub), letterSpacing: "0.1em", textTransform: "uppercase" }}>Demo account</div>;
const Card: React.FC<{ W: number; H: number; u: number; children: React.ReactNode; demo?: boolean; pad?: number }> = ({ W, H, u, children, demo, pad = 46 }) => (
  <div style={{ position: "absolute", left: 0, top: 0, width: W, height: H, borderRadius: 26 * u, background: N.pBg, padding: pad * u, boxSizing: "border-box",
    display: "flex", flexDirection: "column", justifyContent: "center" }}>{demo && <Demo u={u} />}{children}</div>
);
const Toggle: React.FC<{ on: number; u: number }> = ({ on, u }) => (
  <div style={{ width: 84 * u, height: 46 * u, borderRadius: 99, background: on > 0.5 ? N.ok : "#D4D4D8", position: "relative", flex: "none" }}>
    <div style={{ position: "absolute", top: 5 * u, left: (5 + 38 * on) * u, width: 36 * u, height: 36 * u, borderRadius: 99, background: "#fff", boxShadow: "0 1px 3px rgba(0,0,0,.3)" }} /></div>
);

// ── funnel: "Where people give up on your quote form" — each step's count ticks up as he says it; drops tagged ──
export const ZFunnel: React.FC<{ zone: Zone; steps: { label: string; n: number; at: number; drop?: number }[]; max: number; flagAt?: number }> = ({ zone, steps, max, flagAt }) => (
  <Z zone={zone}>{(W, H, u, t) => (
    <Card W={W} H={H} u={u} demo pad={40}>
      <div style={{ ...f(34 * u, 700, N.pInk), marginBottom: 22 * u }}>Where people give up on your quote form</div>
      {steps.map((s, i) => { const p = p01(t, s.at, 0.6); const v = Math.round(s.n * p); const big = flagAt !== undefined && s.drop !== undefined && s.drop >= 30 && t >= flagAt;
        return <div key={i} style={{ display: "flex", alignItems: "center", gap: 18 * u, marginBottom: 14 * u, opacity: t >= s.at - 0.05 ? 1 : 0.25 }}>
          <div style={{ width: 300 * u, ...f(28 * u, 500, N.pInk) }}>{s.label}</div>
          <div style={{ flex: 1, height: 26 * u, borderRadius: 99, background: N.pSoft }}>
            <div style={{ height: 26 * u, borderRadius: 99, width: `${(s.n / max) * 100 * p}%`, background: big ? "#EC4899" : i === steps.length - 1 ? N.ok : "#60A5FA" }} /></div>
          <div style={{ width: 70 * u, textAlign: "right", ...f(30 * u, 700, N.pInk) }}>{v}</div>
          <div style={{ width: 150 * u, ...f(24 * u, 600, big ? "#DB2777" : N.pSub), opacity: s.drop !== undefined ? p : 0 }}>{s.drop !== undefined ? `${s.drop} left${big ? " here" : ""}` : ""}</div>
        </div>; })}
    </Card>)}</Z>
);

// ── suggestions: the Home card "Suggested for you", one row highlighted, its button tapped ──────────────────────
export const ZSuggest: React.FC<{ zone: Zone; rows: { title: string; sub: string; btn: string }[]; hi?: number; tapAt?: number }> = ({ zone, rows, hi = 0, tapAt }) => (
  <Z zone={zone}>{(W, H, u, t) => { const k = rows.length === 1 ? 1.45 : 1;          // final round: one suggestion, button BELOW its text (never on top)
    return <Card W={W} H={H} u={u} demo pad={40}>
      <div style={{ ...f(34 * u * Math.min(k, 1.2), 700, N.pInk), marginBottom: 6 * u }}>Suggested for you</div>
      <div style={{ ...f(22 * u * Math.min(k, 1.2), 500, N.pSub), marginBottom: 22 * u }}>From your own numbers</div>
      {rows.map((r, i) => { const p = p01(t, 0.1 + i * 0.15, 0.35); const on = i === hi; const pressed = tapAt !== undefined && on && t >= tapAt - 0.05 && t < tapAt + 0.15;
        return <div key={i} style={{ padding: `${20 * u}px ${24 * u}px`, borderRadius: 18 * u, marginBottom: 12 * u, background: on ? N.pSoft : "transparent",
          opacity: p * (on || tapAt === undefined || t < tapAt ? 1 : 0.5) }}>
          <div style={{ ...f(28 * u * k, 650, N.pInk), lineHeight: 1.2 }}>{r.title}</div>
          <div style={{ ...f(21 * u * k, 400, N.pSub), marginTop: 8 * u, lineHeight: 1.35 }}>{r.sub}</div>
          <div style={{ position: "relative", display: "inline-block", marginTop: 18 * u, transform: `scale(${pressed ? 0.93 : 1})`, transformOrigin: "left center",
            background: on ? N.pInk : "#fff", border: `${2 * u}px solid ${on ? N.pInk : N.pLine}`, borderRadius: 12 * u, padding: `${12 * u * k}px ${20 * u * k}px`,
            ...f(22 * u * k, 600, on ? "#fff" : N.pInk) }}>{r.btn}
            {on && tapAt !== undefined && <div style={{ position: "absolute", left: "70%", top: "50%" }}><Tap x={0} y={0} t={t} at={tapAt} u={u} /></div>}</div>
        </div>; })}
    </Card>; }}</Z>
);

// ── chat: his question, then the assistant's answer types in ─────────────────────────────────────────────────────
export const ZChat: React.FC<{ zone: Zone; q: string; a: string; qAt?: number; aAt: number }> = ({ zone, q, a, qAt = 0.1, aAt }) => (
  <Z zone={zone}>{(W, H, u, t) => { const qp = p01(t, qAt, 0.35); const typing = t >= aAt - 0.7 && t < aAt; const n = Math.round(a.length * p01(t, aAt, Math.min(1.4, a.length * 0.018)));
    return <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", justifyContent: "center", gap: 26 * u }}>
      <div style={{ alignSelf: "flex-end", maxWidth: W * 0.78, background: N.ink, borderRadius: 34 * u, padding: `${24 * u}px ${32 * u}px`, opacity: qp,
        transform: `translateY(${(1 - qp) * 20 * u}px)`, ...f(40 * u, 600, "#111") }}>{q}</div>
      <div style={{ display: "flex", gap: 18 * u, alignItems: "flex-start" }}>
        <div style={{ width: 76 * u, height: 76 * u, borderRadius: 99, background: N.tile, border: `${2 * u}px solid ${N.line}`, flex: "none", display: "flex", alignItems: "center",
          justifyContent: "center", ...f(36 * u, 700) }}>✦</div>
        <div style={{ maxWidth: W * 0.8, background: N.tile, border: `${2 * u}px solid ${N.line}`, borderRadius: 34 * u, padding: `${24 * u}px ${32 * u}px`, minHeight: 60 * u, ...f(38 * u, 500) }}>
          {typing ? <span style={{ letterSpacing: "0.2em" }}>{"•••".slice(0, 1 + Math.floor((t * 6) % 3))}</span> : t >= aAt ? a.slice(0, n) : ""}</div></div>
    </div>; }}</Z>
);

// ── editor: the change drafts itself — the long form loses a field — then "Draft ready · Publish" ─────────────
export const ZEditor: React.FC<{ zone: Zone; request: string; fields: string[]; cut: number[]; at: number; readyAt: number }> = ({ zone, request, fields, cut, at, readyAt }) => (
  <Z zone={zone}>{(W, H, u, t) => { const r = p01(t, readyAt, 0.35);
    return <Card W={W} H={H} u={u} pad={40}>
      <div style={{ display: "flex", alignItems: "center", gap: 14 * u, marginBottom: 20 * u }}>
        <div style={{ ...f(22 * u, 600, N.pSub), letterSpacing: "0.12em", textTransform: "uppercase" }}>Your editor</div>
        <div style={{ flex: 1 }} /><div style={{ background: N.pSoft, borderRadius: 99, padding: `${8 * u}px ${18 * u}px`, ...f(24 * u, 600, N.pInk) }}>{request}</div></div>
      {fields.map((fl, i) => { const gone = cut.includes(i) ? p01(t, at + cut.indexOf(i) * 0.35, 0.45) : 0;
        return <div key={i} style={{ height: (62 * (1 - gone) + 0.001) * u, marginBottom: 12 * (1 - gone) * u, overflow: "hidden", opacity: 1 - gone }}>
          <div style={{ border: `${2 * u}px solid ${N.pLine}`, borderRadius: 12 * u, padding: `${12 * u}px ${18 * u}px`, ...f(28 * u, 500, N.pSub), position: "relative" }}>{fl}
            {gone > 0 && <div style={{ position: "absolute", left: 14 * u, right: 14 * u, top: "50%", height: 4 * u, background: N.bad }} />}</div></div>; })}
      <div style={{ display: "flex", alignItems: "center", gap: 14 * u, marginTop: 14 * u, opacity: r }}>
        <Tick size={40 * u} p={r} /><div style={{ ...f(30 * u, 600, N.pInk) }}>Draft ready</div><div style={{ flex: 1 }} />
        <div style={{ background: N.pInk, borderRadius: 12 * u, padding: `${12 * u}px ${24 * u}px`, ...f(28 * u, 600, "#fff") }}>Publish</div></div>
    </Card>; }}</Z>
);

// ── bubble: someone's line — typed and struck through, or typing dots that never send ──────────────────────────
export const ZBubble: React.FC<{ zone: Zone; who: string; text?: string; strikeAt?: number; typing?: boolean; after?: { lines: string[]; at: number } }> = ({ zone, who, text, strikeAt, typing, after }) => (
  <Z zone={zone}>{(W, H, u, t) => { const av = Math.min(H * 0.46, 280 * u); const n = text ? Math.round(text.length * p01(t, 0.15, Math.min(0.8, text.length * 0.035))) : 0;
    const k = strikeAt !== undefined ? p01(t, strikeAt, 0.4) : 0; const af = after ? p01(t, after.at, 0.4) : 0;
    if (af > 0) {                                                       // the struck opinion gives way to what matters
      return <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", textAlign: "center" }}>
        <div style={{ position: "relative", ...f(46 * u, 600, N.dim), marginBottom: 36 * u, opacity: 1 - 0.4 * af }}>"{text}"<span style={{ position: "absolute", left: 0, top: "55%", height: 6 * u, width: "100%", background: N.bad }} /></div>
        {after!.lines.map((l, i) => { const p = p01(t, after!.at + i * 0.12, 0.4); return <div key={i} style={{ ...f(84 * u, 700), opacity: p, transform: `translateY(${(1 - p) * 20 * u}px)` }}>{l}</div>; })}
      </div>;
    }
    return <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", gap: 34 * u }}>
      <div style={{ textAlign: "center", flex: "none" }}><div style={{ width: av, height: av, borderRadius: 999, background: N.tile, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <Icon name="user" size={av * 0.6} color={N.sub} sw={1.4} /></div><div style={{ ...f(34 * u, 600, N.sub), marginTop: 12 * u }}>{who}</div></div>
      <div style={{ position: "relative", flex: 1, background: N.ink, borderRadius: 60 * u, padding: `${44 * u}px ${50 * u}px`, ...f(70 * u, 700, "#111"), opacity: p01(t, 0, 0.3) }}>
        {typing ? <div style={{ display: "flex", gap: 22 * u, height: 84 * u, alignItems: "center" }}>{[0, 1, 2].map((i) =>
          <div key={i} style={{ width: 36 * u, height: 36 * u, borderRadius: 99, background: "#A1A1AA", transform: `translateY(${-14 * u * Math.max(0, Math.sin(t * 5 - i * 0.7))}px)` }} />)}</div>
          : <span style={{ position: "relative" }}>{text!.slice(0, n)}{k > 0 && <span style={{ position: "absolute", left: 0, top: "55%", height: 10 * u, width: `${k * 100}%`, background: N.bad }} />}</span>}
      </div></div>; }}</Z>
);

// ── track: a visitor's phone on the left; each action he names lands in a "tracked" log on the right ─────────
export const ZTrack: React.FC<{ zone: Zone; rows: { icon: string; text: string; at: number }[]; savedAt?: number; who?: string }> = ({ zone, rows, savedAt, who = "Visitor #1287" }) => (
  <Z zone={zone}>{(W, H, u, t) => { const pw = H * 0.5; const sv = savedAt !== undefined ? p01(t, savedAt, 0.35) : 0;
    const last = rows.filter((r) => t >= r.at).length;
    return <>
      <div style={{ position: "absolute", left: 0, top: 0, width: pw, height: H, borderRadius: 50 * u, background: "#0A0A0A", border: `${3 * u}px solid #3F3F46`, overflow: "hidden" }}>
        <div style={{ position: "absolute", left: 12 * u, right: 12 * u, top: 12 * u, bottom: 12 * u, borderRadius: 40 * u, background: "#fff", overflow: "hidden" }}>
          {Array.from({ length: 9 }).map((_, i) => <div key={i} style={{ position: "absolute", left: 22 * u, right: 22 * u, top: (40 + i * 70 - 120 * Math.min(1, last / rows.length)) * u,
            height: (i % 3 === 0 ? 46 : 22) * u, borderRadius: 8 * u, background: i % 3 === 0 ? "#E4E4E7" : N.pSoft }} />)}
          {rows.map((r, i) => <Tap key={i} x={pw * (0.35 + 0.2 * (i % 2))} y={H * (0.3 + 0.15 * i)} t={t} at={r.at} u={u} />)}
        </div></div>
      <div style={{ position: "absolute", left: pw + 36 * u, right: 0, top: 0, bottom: 0, borderRadius: 26 * u, background: N.tile, border: `${2 * u}px solid ${N.line}`, padding: 34 * u,
        boxSizing: "border-box" }}>
        <div style={{ ...f(24 * u, 600, N.sub), letterSpacing: "0.12em", textTransform: "uppercase", marginBottom: 18 * u }}>Tracked</div>
        {rows.map((r, i) => { const p = p01(t, r.at, 0.35); if (p <= 0) return null;
          return <div key={i} style={{ display: "flex", alignItems: "center", gap: 16 * u, marginBottom: 18 * u, opacity: p, transform: `translateX(${(1 - p) * 40 * u}px)` }}>
            <Tick size={40 * u} p={p} /><div style={{ ...f(36 * u, 600) }}>{r.text}</div></div>; })}
        {sv > 0 && <div style={{ position: "absolute", left: 34 * u, right: 34 * u, bottom: 30 * u, border: `${3 * u}px solid ${N.ok}`, borderRadius: 16 * u, padding: `${14 * u}px ${20 * u}px`,
          transform: `scale(${1.25 - 0.25 * sv})`, opacity: sv, ...f(32 * u, 700, N.ok) }}>Saved to {who}</div>}
      </div></>; }}</Z>
);

// ── gauge: the needle swings between two answers, then settles in the middle (no answer yet) ─────────────────
export const ZGauge: React.FC<{ zone: Zone; left: string; right: string; settle?: number }> = ({ zone, left, right, settle = 1.3 }) => (
  <Z zone={zone}>{(W, H, u, t) => { const k = Math.max(0, 1 - t / settle); const a = Math.sin(t * 7) * 70 * k;
    const R = Math.min(W * 0.4, H * 0.7); const cx = W / 2, cy = H * 0.78;
    return <><svg width={W} height={H} style={{ position: "absolute" }}>
      <path d={`M ${cx - R} ${cy} A ${R} ${R} 0 0 1 ${cx} ${cy - R}`} stroke={N.ok} strokeWidth={30 * u} fill="none" strokeLinecap="round" />
      <path d={`M ${cx} ${cy - R} A ${R} ${R} 0 0 1 ${cx + R} ${cy}`} stroke={N.bad} strokeWidth={30 * u} fill="none" strokeLinecap="round" />
      <line x1={cx} y1={cy} x2={cx + Math.sin((a * Math.PI) / 180) * R * 0.8} y2={cy - Math.cos((a * Math.PI) / 180) * R * 0.8} stroke={N.ink} strokeWidth={14 * u} strokeLinecap="round" />
      <circle cx={cx} cy={cy} r={24 * u} fill={N.ink} /></svg>
      <div style={{ position: "absolute", left: cx - R - 40 * u, top: cy + 30 * u, ...f(48 * u, 700) }}>{left}</div>
      <div style={{ position: "absolute", right: W - cx - R - 40 * u, top: cy + 30 * u, ...f(48 * u, 700), textAlign: "right" }}>{right}</div>
      <div style={{ position: "absolute", left: cx - 50 * u, top: cy - R * 0.55, width: 100 * u, textAlign: "center", ...f(90 * u, 700, N.sub), opacity: p01(t, settle, 0.3) }}>?</div></>; }}</Z>
);

// ── checklist: big rows that tick off one by one ────────────────────────────────────────────────────────────────
export const ZChecklist: React.FC<{ zone: Zone; title?: string; items: { t: string; at: number }[] }> = ({ zone, title, items }) => (
  <Z zone={zone}>{(W, H, u, t) => (
    <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", justifyContent: "center", padding: `0 ${30 * u}px` }}>
      {title && <div style={{ ...f(30 * u, 600, N.sub), letterSpacing: "0.1em", textTransform: "uppercase", marginBottom: 30 * u, opacity: p01(t, 0, 0.3) }}>{title}</div>}
      {items.map((it, i) => { const p = p01(t, it.at, 0.35);
        return <div key={i} style={{ display: "flex", alignItems: "center", gap: 30 * u, marginBottom: 34 * u, opacity: 0.3 + 0.7 * p }}>
          <div style={{ width: 84 * u, height: 84 * u, borderRadius: 22 * u, border: `${5 * u}px solid ${p > 0 ? N.ok : N.dim}`, display: "flex", alignItems: "center", justifyContent: "center", flex: "none" }}>
            {p > 0 && <Tick size={70 * u} p={p} />}</div>
          <div style={{ ...f(66 * u, 700) }}>{it.t}</div></div>; })}
    </div>)}</Z>
);

// ── code: structured data types in; keys light up as he names them ───────────────────────────────────────────
export const ZCode: React.FC<{ zone: Zone; title: string; lines: string[]; hi?: { key: string; at: number }[] }> = ({ zone, title, lines, hi = [] }) => (
  <Z zone={zone}>{(W, H, u, t) => (
    <div style={{ position: "absolute", inset: 0, borderRadius: 26 * u, background: "#0F0F12", border: `${2 * u}px solid ${N.line}`, padding: `${36 * u}px ${44 * u}px`, boxSizing: "border-box" }}>
      <div style={{ ...f(24 * u, 600, N.sub), letterSpacing: "0.1em", textTransform: "uppercase", marginBottom: 20 * u }}>{title}</div>
      <div style={{ fontFamily: "Menlo, ui-monospace, monospace", fontSize: 38 * u, lineHeight: 1.5, color: N.ink, whiteSpace: "pre" }}>
        {lines.map((l, i) => { const st = 0.15 + i * 0.12; const n = Math.round(l.length * p01(t, st, 0.25)); const h = hi.find((x) => l.includes(x.key));
          const on = h && t >= h.at; return <div key={i} style={{ background: on ? "rgba(250,250,250,.12)" : "transparent", borderRadius: 8 * u, color: on ? "#fff" : "#D4D4D8" }}>{l.slice(0, n) || " "}</div>; })}
      </div></div>)}</Z>
);

// ── match: your site vs your Google listing — rows tick "match" as he names them ───────────────────────────────
export const ZMatch: React.FC<{ zone: Zone; rows: { k: string; v: string; at: number }[] }> = ({ zone, rows }) => (
  <Z zone={zone}>{(W, H, u, t) => (
    <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", justifyContent: "center", gap: 18 * u }}>
      <div style={{ display: "flex", ...f(28 * u, 600, N.sub), letterSpacing: "0.08em", textTransform: "uppercase" }}>
        <div style={{ width: "40%" }}>Your site</div><div style={{ width: "20%" }} /><div style={{ width: "40%", textAlign: "right" }}>Google listing</div></div>
      {rows.map((r, i) => { const p = p01(t, r.at, 0.4);
        return <div key={i} style={{ display: "flex", alignItems: "center", background: N.tile, borderRadius: 20 * u, padding: `${18 * u}px ${24 * u}px`, opacity: 0.35 + 0.65 * p }}>
          <div style={{ width: "40%", ...f(34 * u, 600) }}><div style={{ ...f(20 * u, 500, N.sub) }}>{r.k}</div>{r.v}</div>
          <div style={{ width: "20%", display: "flex", justifyContent: "center" }}><Tick size={56 * u} p={p} /></div>
          <div style={{ width: "40%", textAlign: "right", ...f(34 * u, 600) }}><div style={{ ...f(20 * u, 500, N.sub) }}>{r.k}</div>{r.v}</div></div>; })}
    </div>)}</Z>
);

// ── sitemap: the page tree draws itself, then a ✓ "published" ─────────────────────────────────────────────────
export const ZSitemap: React.FC<{ zone: Zone; root: string; kids: string[]; leaves: string[]; leafOf: number; doneAt?: number }> = ({ zone, root, kids, leaves, leafOf, doneAt }) => (
  <Z zone={zone}>{(W, H, u, t) => { const box = (x: number, y: number, w: number, s: string, at: number, k: string) => { const p = p01(t, at, 0.3);
      return <div key={k} style={{ position: "absolute", left: x - w / 2, top: y - 32 * u, width: w, height: 64 * u, borderRadius: 16 * u, background: N.tile, border: `${2 * u}px solid ${N.line}`,
        display: "flex", alignItems: "center", justifyContent: "center", opacity: p, transform: `scale(${0.8 + 0.2 * p})`, ...f(28 * u, 600) }}>{s}</div>; };
    const ry = H * 0.12, ky = H * 0.45, ly = H * 0.8; const kx = kids.map((_, i) => W * ((i + 0.5) / kids.length)); const lx = leaves.map((_, i) => W * ((i + 0.5) / leaves.length));
    const d = doneAt !== undefined ? p01(t, doneAt, 0.35) : 0;
    return <>
      <svg width={W} height={H} style={{ position: "absolute" }}>
        {kx.map((x, i) => <line key={i} x1={W / 2} y1={ry + 32 * u} x2={W / 2 + (x - W / 2) * p01(t, 0.35, 0.4)} y2={ry + 32 * u + (ky - 32 * u - ry - 32 * u) * p01(t, 0.35, 0.4)} stroke={N.line} strokeWidth={4 * u} />)}
        {lx.map((x, i) => <line key={i} x1={kx[leafOf]} y1={ky + 32 * u} x2={kx[leafOf] + (x - kx[leafOf]) * p01(t, 0.9, 0.4)} y2={ky + 32 * u + (ly - 64 * u - ky) * p01(t, 0.9, 0.4)} stroke={N.line} strokeWidth={4 * u} />)}
      </svg>
      {box(W / 2, ry, 300 * u, root, 0.1, "r")}
      {kids.map((k, i) => box(kx[i], ky, (W / kids.length) - 24 * u, k, 0.45 + i * 0.1, "k" + i))}
      {leaves.map((k, i) => box(lx[i], ly, (W / leaves.length) - 24 * u, k, 1.0 + i * 0.1, "l" + i))}
      {d > 0 && <div style={{ position: "absolute", right: 0, top: 0, display: "flex", alignItems: "center", gap: 12 * u, opacity: d, ...f(30 * u, 600, N.ok) }}><Tick size={44 * u} p={d} />Published</div>}
    </>; }}</Z>
);

// ── meter: AI credits — the count, a bar; spends tick it down; a refill tops it up ────────────────────────────
export const ZMeter: React.FC<{ zone: Zone; of: number; spends?: { at: number; label: string; n: number }[]; refillAt?: number; countFrom?: number; countFor?: number }> = ({
  zone, of, spends = [], refillAt, countFrom, countFor = 1.0 }) => (
  <Z zone={zone}>{(W, H, u, t) => {
    let v = countFrom !== undefined ? Math.round(of * p01(t, countFrom, countFor)) : of;
    const spent = spends.filter((s) => t >= s.at).reduce((a, s) => a + s.n, 0); v -= spent;
    const rf = refillAt !== undefined ? p01(t, refillAt, 0.8) : 0; if (rf > 0) v = Math.round(v + (of - v) * rf);
    return <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", justifyContent: "center", gap: 24 * u, padding: `0 ${20 * u}px` }}>
      <div style={{ ...f(30 * u, 600, N.sub), letterSpacing: "0.1em", textTransform: "uppercase" }}>AI credits this month</div>
      <div style={{ ...f(170 * u, 700) }}>{v.toLocaleString("en-US")}<span style={{ ...f(60 * u, 600, N.sub) }}> / {of.toLocaleString("en-US")}</span></div>
      <div style={{ height: 34 * u, borderRadius: 99, background: N.tile }}><div style={{ height: 34 * u, borderRadius: 99, width: `${(v / of) * 100}%`, background: N.ink }} /></div>
      <div style={{ display: "flex", gap: 16 * u, flexWrap: "wrap", minHeight: 70 * u }}>
        {spends.map((s, i) => { const p = p01(t, s.at, 0.3); return p > 0 ? <div key={i} style={{ background: N.tile, border: `${2 * u}px solid ${N.line}`, borderRadius: 99,
          padding: `${12 * u}px ${22 * u}px`, opacity: p, ...f(30 * u, 600) }}>{s.label} · −{s.n}</div> : null; })}
        {rf > 0 && <div style={{ background: N.ok, borderRadius: 99, padding: `${12 * u}px ${22 * u}px`, opacity: rf, ...f(30 * u, 700, "#05210F") }}>↻ Resets every month</div>}
      </div></div>; }}</Z>
);

// ── buy: the "Buy more" options (real prices), one picked and bought ────────────────────────────────────────────
export const ZBuy: React.FC<{ zone: Zone; opts: { price: string; credits: string; bonus?: string }[]; pick: number; pickAt: number; buyAt: number }> = ({ zone, opts, pick, pickAt, buyAt }) => (
  <Z zone={zone}>{(W, H, u, t) => { const pk = t >= pickAt; const bought = p01(t, buyAt + 0.15, 0.3);
    return <Card W={W} H={H} u={u} pad={40}>
      <div style={{ ...f(34 * u, 700, N.pInk), marginBottom: 18 * u }}>Buy more AI credits</div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 * u, marginBottom: 20 * u }}>
        {opts.map((o, i) => { const on = pk && i === pick; return <div key={i} style={{ border: `${3 * u}px solid ${on ? N.pInk : N.pLine}`, borderRadius: 18 * u, padding: `${16 * u}px ${20 * u}px`,
          background: on ? N.pSoft : "#fff", transform: `scale(${on ? 1 + 0.03 * p01(t, pickAt, 0.2) : 1})` }}>
          <div style={{ display: "flex", justifyContent: "space-between" }}><span style={{ ...f(40 * u, 700, N.pInk) }}>{o.price}</span>{o.bonus && <span style={{ ...f(24 * u, 600, "#16A34A") }}>{o.bonus}</span>}</div>
          <div style={{ ...f(26 * u, 500, N.pSub), marginTop: 4 * u }}>{o.credits}</div></div>; })}
      </div>
      <div style={{ position: "relative", background: bought > 0 ? N.ok : N.pInk, borderRadius: 16 * u, padding: `${18 * u}px`, textAlign: "center", ...f(32 * u, 600, "#fff"),
        transform: `scale(${t >= buyAt - 0.05 && t < buyAt + 0.12 ? 0.96 : 1})` }}>{bought > 0 ? "3,000 credits added" : `Buy ${opts[pick].credits} for ${opts[pick].price}`}
        <div style={{ position: "absolute", left: "50%", top: "50%" }}><Tap x={0} y={0} t={t} at={buyAt} u={u} /></div></div>
    </Card>; }}</Z>
);

// ── counters: numbers tick up as he says them ───────────────────────────────────────────────────────────────────
export const ZCounters: React.FC<{ zone: Zone; items: { label: string; to: number; unit: string; at: number; pre?: string }[] }> = ({ zone, items }) => (
  <Z zone={zone}>{(W, H, u, t) => (
    <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", justifyContent: "center", gap: 40 * u, padding: `0 ${30 * u}px` }}>
      {items.map((it, i) => { const p = interpolate(t, [it.at, it.at + 0.7], [0, 1], { ...cl, easing: Easing.out(Easing.cubic) }); const vis = p01(t, it.at - 0.1, 0.25);
        return <div key={i} style={{ opacity: vis }}><div style={{ ...f(36 * u, 500, N.sub) }}>{it.label}</div>
          <div style={{ ...f(130 * u, 700) }}>{it.pre ?? ""}{Math.round(it.to * p).toLocaleString("en-US")}<span style={{ ...f(56 * u, 600, N.sub) }}> {it.unit}</span></div></div>; })}
    </div>)}</Z>
);

// ── shield: trust, with a question; wobbles, then settles ─────────────────────────────────────────────────────
export const ZShield: React.FC<{ zone: Zone }> = ({ zone }) => (
  <Z zone={zone}>{(W, H, u, t) => { const k = Math.max(0, 1 - t / 1.0);
    return <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center" }}>
      <div style={{ position: "relative", transform: `rotate(${Math.sin(t * 9) * 10 * k}deg)` }}><Icon name="shield" size={H * 0.9} color={N.ink} sw={1.1} />
        <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", ...f(H * 0.4, 700) }}>?</div></div></div>; }}</Z>
);

// ── Google: the "G" pops in (spring overshoot), its label follows (final round: replaces the star highlight) ────
export const ZGoogle: React.FC<{ zone: Zone; at?: number; label?: string }> = ({ zone, at = 0.15, label = "Google" }) => (
  <Z zone={zone}>{(W, H, u, t) => { const x = Math.max(0, t - at); const sc = x <= 0 ? 0 : 1 - Math.exp(-x * 7) * Math.cos(x * 13);   // spring
    const lp = p01(t, at + 0.45, 0.35); const g = H * 0.5;
    return <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 34 * u }}>
      <div style={{ width: g * 1.45, height: g * 1.45, borderRadius: 99, background: "#fff", display: "flex", alignItems: "center", justifyContent: "center",
        transform: `scale(${sc})`, boxShadow: "0 12px 40px rgba(0,0,0,.35)" }}>
        <svg width={g} height={g} viewBox="0 0 48 48">
          <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z" />
          <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z" />
          <path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z" />
          <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z" /></svg></div>
      <div style={{ ...f(56 * u, 700), opacity: lp, transform: `translateY(${(1 - lp) * 14 * u}px)` }}>{label}</div></div>; }}</Z>
);

// ── texts: a phone with messages arriving ───────────────────────────────────────────────────────────────────────
export const ZSms: React.FC<{ zone: Zone; from: string; msgs: { at: number; text: string; me?: boolean }[]; muteAt?: number }> = ({ zone, from, msgs, muteAt }) => (
  <Z zone={zone}>{(W, H, u, t) => { const pw = H * 0.62; const m = muteAt !== undefined ? p01(t, muteAt, 0.3) : 0;
    return <div style={{ position: "absolute", left: (W - pw) / 2, top: 0, width: pw, height: H, borderRadius: 60 * u, background: "#0A0A0A", border: `${3 * u}px solid #3F3F46` }}>
      <div style={{ position: "absolute", left: 13 * u, right: 13 * u, top: 13 * u, bottom: 13 * u, borderRadius: 48 * u, background: "#fff", overflow: "hidden", padding: `${60 * u}px ${20 * u}px`, boxSizing: "border-box" }}>
        <div style={{ textAlign: "center", ...f(26 * u, 600, N.pInk), marginBottom: 20 * u }}>{from}</div>
        {msgs.map((g, i) => { const p = p01(t, g.at, 0.3); if (p <= 0) return null;
          return <div key={i} style={{ display: "flex", justifyContent: g.me ? "flex-end" : "flex-start", marginBottom: 14 * u }}>
            <div style={{ maxWidth: "82%", background: g.me ? "#2563EB" : "#E9E9EB", color: g.me ? "#fff" : "#111", borderRadius: 26 * u, padding: `${14 * u}px ${20 * u}px`,
              opacity: p, transform: `translateY(${(1 - p) * 16 * u}px)`, ...f(27 * u, 500, g.me ? "#fff" : "#111") }}>{g.text}</div></div>; })}
        {m > 0 && <div style={{ position: "absolute", left: 20 * u, right: 20 * u, bottom: 30 * u, background: N.pSoft, borderRadius: 18 * u, padding: `${14 * u}px`, textAlign: "center", opacity: m, ...f(26 * u, 600, N.pSub) }}>Muted</div>}
      </div></div>; }}</Z>
);

// ── toggles: a notifications settings card (real labels); a toggle flips on cue ───────────────────────────────
export const ZToggles: React.FC<{ zone: Zone; title?: string; sub?: string; rows: { title: string; sub: string; on: boolean; flipAt?: number; hi?: number }[] }> = ({ zone, title = "Notifications", sub, rows }) => (
  <Z zone={zone}>{(W, H, u, t) => (
    <Card W={W} H={H} u={u} pad={40}>
      <div style={{ ...f(34 * u, 700, N.pInk), marginBottom: sub ? 4 * u : 16 * u }}>{title}</div>
      {sub && <div style={{ ...f(22 * u, 400, N.pSub), marginBottom: 16 * u }}>{sub}</div>}
      {rows.map((r, i) => { const fl = r.flipAt !== undefined ? p01(t, r.flipAt, 0.25) : 0; const on = r.on ? 1 - fl : fl; const hi = r.hi !== undefined && t >= r.hi;
        return <div key={i} style={{ position: "relative", display: "flex", alignItems: "center", gap: 20 * u, padding: `${16 * u}px ${18 * u}px`, borderRadius: 16 * u, marginBottom: 10 * u,
          background: hi ? N.pSoft : "transparent", opacity: p01(t, 0.1 + i * 0.12, 0.3) }}>
          <div style={{ flex: 1 }}><div style={{ ...f(30 * u, 650, N.pInk) }}>{r.title}</div><div style={{ ...f(21 * u, 400, N.pSub), marginTop: 4 * u }}>{r.sub}</div></div>
          <Toggle on={on} u={u} />{r.flipAt !== undefined && <div style={{ position: "absolute", right: 60 * u, top: "50%" }}><Tap x={0} y={0} t={t} at={r.flipAt - 0.05} u={u} /></div>}</div>; })}
    </Card>)}</Z>
);

// ── badge: "registered business" vs spam — the spam side gets crossed out ──────────────────────────────────────
export const ZBadge: React.FC<{ zone: Zone; good: string; bad: string; at: number; xAt: number }> = ({ zone, good, bad, at, xAt }) => (
  <Z zone={zone}>{(W, H, u, t) => { const g = p01(t, at, 0.35); const x = p01(t, xAt, 0.35);
    const tile = (txt: string, icon: string, ok: boolean, p: number) => <div style={{ flex: 1, height: H * 0.86, borderRadius: 26 * u, background: N.tile, border: `${3 * u}px solid ${ok ? N.ok : N.line}`,
      display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 20 * u, opacity: p, position: "relative" }}>
      <div style={{ ...f(110 * u, 700, ok ? N.ok : N.sub) }}>{icon}</div><div style={{ ...f(40 * u, 700, ok ? N.ink : N.sub), textAlign: "center", padding: `0 ${20 * u}px` }}>{txt}</div>
      {!ok && x > 0 && <svg width="100%" height="100%" style={{ position: "absolute", inset: 0 }}><line x1="10%" y1="10%" x2={`${10 + 80 * x}%`} y2={`${10 + 80 * x}%`} stroke={N.bad} strokeWidth={12 * u} strokeLinecap="round" /></svg>}</div>;
    return <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", gap: 30 * u }}>{tile(good, "✓", true, g)}{tile(bad, "✉✉✉", false, Math.max(g, 0.001))}</div>; }}</Z>
);

// ── invite: the Team card (real labels): email types in, role shows, Invite tapped, the email flies off ────────
export const ZInvite: React.FC<{ zone: Zone; email: string; typeAt: number; roleAt: number; tapAt: number; sentAt: number; biz: string }> = ({ zone, email, typeAt, roleAt, tapAt, sentAt, biz }) => (
  <Z zone={zone}>{(W, H, u, t) => { const n = Math.round(email.length * p01(t, typeAt, Math.max(0.5, email.length * 0.04))); const r = p01(t, roleAt, 0.3); const s = p01(t, sentAt, 0.6);
    return <Card W={W} H={H} u={u} pad={40}>
      <div style={{ ...f(34 * u, 700, N.pInk) }}>Invite someone</div>
      <div style={{ ...f(22 * u, 400, N.pSub), margin: `${6 * u}px 0 ${22 * u}px` }}>Enter their email and pick what they can do. They get a link to set up their sign-in.</div>
      <div style={{ ...f(22 * u, 500, N.pSub), marginBottom: 6 * u }}>Email address</div>
      <div style={{ border: `${3 * u}px solid ${t >= typeAt && t < roleAt ? N.pInk : N.pLine}`, borderRadius: 14 * u, padding: `${14 * u}px ${20 * u}px`, ...f(34 * u, 500, N.pInk), minHeight: 48 * u }}>{email.slice(0, n)}</div>
      <div style={{ ...f(22 * u, 500, N.pSub), margin: `${18 * u}px 0 ${6 * u}px` }}>Role</div>
      <div style={{ border: `${3 * u}px solid ${N.pLine}`, borderRadius: 14 * u, padding: `${14 * u}px ${20 * u}px`, ...f(30 * u, 500, N.pInk), background: r > 0 ? N.pSoft : "#fff" }}>Teammate • sees everything, updates leads</div>
      <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 20 * u, position: "relative" }}>
        <div style={{ background: s > 0 ? N.ok : N.pInk, borderRadius: 14 * u, padding: `${16 * u}px ${34 * u}px`, ...f(32 * u, 600, "#fff"), transform: `scale(${t >= tapAt - 0.05 && t < tapAt + 0.12 ? 0.94 : 1})` }}>
          {s > 0 ? "Invite sent" : "Invite"}</div>
        <div style={{ position: "absolute", right: 70 * u, top: 30 * u }}><Tap x={0} y={0} t={t} at={tapAt} u={u} /></div>
        {s > 0 && s < 1 && <div style={{ position: "absolute", right: 40 * u + s * 200 * u, top: -s * 260 * u, ...f(60 * u, 600, N.pInk), opacity: 1 - s }}>✉</div>}
      </div>
      {s >= 1 && <div style={{ ...f(24 * u, 500, N.pSub), marginTop: 10 * u, textAlign: "right" }}>A link to set up their sign-in is on its way to {email}</div>}
    </Card>; }}</Z>
);
