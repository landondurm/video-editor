import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, staticFile } from "remotion";
import { SORA } from "./brand";
import { useClock, useInOut } from "./ui";
import { Icon } from "./Anim";

// Vertical shorts, round 4: every visual is built for the zone above Landon (a padded rectangle, `zone` in frame
// fractions), centred in it and sized to use it — no cards floating in black. Nothing here comes from the 16:9 long-form.
// Each component's animation finishes early in its beat and then holds (the builder keeps ≥ 1 s of hold before the cut).
type Zone = { x: number; y: number; w: number; h: number };
const N = { ink: "#FAFAFA", sub: "#A1A1AA", dim: "#52525B", line: "#3F3F46", ok: "#22C55E", bad: "#EF4444", tile: "#1C1C1F" };
const cl = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const ease = Easing.bezier(0.22, 1, 0.36, 1);
const p01 = (t: number, a: number, d = 0.3) => interpolate(t, [a, a + d], [0, 1], { ...cl, easing: ease });
const f = (s: number, w = 600, c = N.ink): React.CSSProperties => ({ fontFamily: SORA, fontWeight: w, fontSize: s, color: c, lineHeight: 1.12, letterSpacing: "-0.015em" });

const Z: React.FC<{ zone: Zone; children: (W: number, H: number, u: number, t: number) => React.ReactNode }> = ({ zone, children }) => {
  const { width, height, u, t } = useClock(); const io = useInOut(0, true);
  const W = zone.w * width, H = zone.h * height;
  return <AbsoluteFill><div style={{ position: "absolute", left: zone.x * width, top: zone.y * height, width: W, height: H, ...io }}>{children(W, H, u, t)}</div></AbsoluteFill>;
};
const Tick: React.FC<{ size: number; p: number }> = ({ size, p }) => (
  <svg width={size} height={size} viewBox="0 0 24 24"><circle cx="12" cy="12" r="11" fill={N.ok} opacity={p} />
    <path d="M7 12.5l3.2 3.2L17 9" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" strokeDasharray="16" strokeDashoffset={16 * (1 - p)} /></svg>
);
const Pointer: React.FC<{ x: number; y: number; s: number; down?: boolean }> = ({ x, y, s, down }) => (
  <svg style={{ position: "absolute", left: x, top: y, width: 44 * s, height: 44 * s, transform: `scale(${down ? 0.86 : 1})`, transformOrigin: "0 0",
    filter: "drop-shadow(0 3px 6px rgba(0,0,0,.45))" }} viewBox="0 0 24 24"><path d="M4 2l16 9-7 1.6L9.5 20z" fill="#111" stroke="#fff" strokeWidth="1.4" /></svg>
);

// ── hook card: the hook line, big, centred at the top of the frame ──────────────────────────────────────────────
export const ZHook: React.FC<{ zone: Zone; lines: string[] }> = ({ zone, lines }) => (
  <Z zone={zone}>{(W, H, u, t) => (
    <div style={{ width: W, height: H, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", textAlign: "center" }}>
      {lines.map((l, i) => { const p = p01(t, 0.05 + i * 0.12, 0.35);
        return <div key={i} style={{ ...f(76 * u, 700), opacity: p, transform: `translateY(${(1 - p) * 18 * u}px)` }}>{l}</div>; })}
    </div>)}</Z>
);

// ── key phrase: centred, big, the whole phrase ──────────────────────────────────────────────────────────────────
export const ZText: React.FC<{ zone: Zone; lines: string[]; size?: number }> = ({ zone, lines, size = 84 }) => (
  <Z zone={zone}>{(W, H, u, t) => (
    <div style={{ width: W, height: H, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", textAlign: "center" }}>
      <div style={{ width: 90 * u, height: 6 * u, borderRadius: 9, background: N.sub, marginBottom: 40 * u, opacity: p01(t, 0, 0.3) }} />
      {lines.map((l, i) => { const p = p01(t, 0.1 + i * 0.15, 0.4);
        return <div key={i} style={{ ...f(size * u, 700), opacity: p, transform: `translateY(${(1 - p) * 20 * u}px)` }}>{l}</div>; })}
    </div>)}</Z>
);

// ── clock: hands spin backwards, then settle ────────────────────────────────────────────────────────────────────
export const ZClock: React.FC<{ zone: Zone; spinFor?: number; label?: string }> = ({ zone, spinFor = 1.1, label }) => (
  <Z zone={zone}>{(W, H, u, t) => {
    const R = Math.min(W, H) * 0.4; const k = interpolate(t, [0, spinFor], [0, 1], { ...cl, easing: Easing.out(Easing.cubic) });
    const m = -k * 1080, h = -k * 90; const cx = W / 2, cy = H / 2 - (label ? 30 * u : 0);
    return <>
      <svg width={W} height={H} style={{ position: "absolute" }}>
        <circle cx={cx} cy={cy} r={R} fill={N.tile} stroke={N.ink} strokeWidth={10 * u} />
        {Array.from({ length: 12 }).map((_, i) => { const a = (i / 12) * Math.PI * 2;
          return <line key={i} x1={cx + Math.sin(a) * R * 0.82} y1={cy - Math.cos(a) * R * 0.82} x2={cx + Math.sin(a) * R * 0.94} y2={cy - Math.cos(a) * R * 0.94} stroke={N.sub} strokeWidth={7 * u} strokeLinecap="round" />; })}
        <line x1={cx} y1={cy} x2={cx + Math.sin((h * Math.PI) / 180) * R * 0.48} y2={cy - Math.cos((h * Math.PI) / 180) * R * 0.48} stroke={N.ink} strokeWidth={16 * u} strokeLinecap="round" />
        <line x1={cx} y1={cy} x2={cx + Math.sin(((m + 150) * Math.PI) / 180) * R * 0.74} y2={cy - Math.cos(((m + 150) * Math.PI) / 180) * R * 0.74} stroke={N.ink} strokeWidth={9 * u} strokeLinecap="round" />
        <circle cx={cx} cy={cy} r={16 * u} fill={N.ink} />
      </svg>
      {label && <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, textAlign: "center", ...f(46 * u, 600, N.sub), opacity: p01(t, 0.3, 0.4) }}>{label}</div>}
    </>;
  }}</Z>
);

// ── icons: a 2×2 grid, each tile drops in on its word; then a "?" over all; then one tile takes the zone ────────
export const ZIcons: React.FC<{ zone: Zone; items: { icon: string; label: string; at: number }[]; askAt?: number; focus?: { index: number; at: number } }> = ({ zone, items, askAt, focus }) => (
  <Z zone={zone}>{(W, H, u, t) => {
    const gap = 28 * u; const cw = (W - gap) / 2, ch = (H - gap) / 2;
    const q = askAt !== undefined ? p01(t, askAt, 0.35) : 0; const fo = focus ? p01(t, focus.at, 0.5) : 0;
    return <>
      {items.map((it, i) => {
        const r = t - it.at; if (r < 0) return null;
        const drop = r < 0.55 ? -Math.cos((r / 0.55) * Math.PI * 1.5) * Math.exp(-r * 7) * 140 * u : 0;
        let x = (i % 2) * (cw + gap), y = Math.floor(i / 2) * (ch + gap) + drop, w = cw, h = ch, op = 1;
        if (focus) { if (i === focus.index) { x = x * (1 - fo); y = y * (1 - fo); w = cw + (W - cw) * fo; h = ch + (H - ch) * fo; } else op = 1 - fo; }
        const isz = Math.min(w, h) * 0.5;
        return <div key={i} style={{ position: "absolute", left: x, top: y, width: w, height: h, borderRadius: 26 * u, background: N.tile, opacity: op * (1 - 0.35 * q * (focus ? 0 : 1)),
          display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 14 * u }}>
          <Icon name={it.icon} size={isz} sw={1.5} />
          <div style={{ ...f((40 + 24 * (focus && i === focus.index ? fo : 0)) * u, 600) }}>{it.label}</div></div>;
      })}
      {q > 0 && <div style={{ position: "absolute", left: W / 2 - 95 * u, top: H / 2 - 95 * u, width: 190 * u, height: 190 * u, borderRadius: 99, background: N.ink,
        display: "flex", alignItems: "center", justifyContent: "center", opacity: q * (1 - fo), transform: `scale(${0.6 + 0.4 * q})`, ...f(130 * u, 700, "#111") }}>?</div>}
    </>;
  }}</Z>
);

// ── thought: a person and their one thought, big ───────────────────────────────────────────────────────────────
export const ZThought: React.FC<{ zone: Zone; bubbles: { at: number; text: string; icon?: string }[]; who?: string }> = ({ zone, bubbles, who }) => (
  <Z zone={zone}>{(W, H, u, t) => {
    const av = Math.min(H * 0.52, 320 * u);
    return <>
      <div style={{ position: "absolute", left: 20 * u, bottom: 20 * u, width: av, textAlign: "center", opacity: p01(t, 0, 0.3) }}>
        <div style={{ width: av, height: av, borderRadius: 999, background: N.tile, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <Icon name="user" size={av * 0.62} color={N.sub} sw={1.4} /></div>
        {who && <div style={{ ...f(36 * u, 600, N.sub), marginTop: 12 * u }}>{who}</div>}</div>
      {[0, 1, 2].map((i) => <div key={i} style={{ position: "absolute", left: av + (10 + i * 34) * u, bottom: av * 0.9 + i * 34 * u, width: (18 + i * 10) * u, height: (18 + i * 10) * u,
        borderRadius: 99, background: N.ink, opacity: p01(t, 0.15 + i * 0.12, 0.2) }} />)}
      {bubbles.map((b, i) => { const p = p01(t, b.at, 0.35); if (p <= 0) return null; const n = bubbles.length;
        const top = n === 1 ? H * 0.08 : i * (H - 40 * u) / n + 10 * u;
        return <div key={i} style={{ position: "absolute", right: 0, top, width: n === 1 ? W - av - 40 * u : undefined, maxWidth: W - av - 40 * u, boxSizing: "border-box",
          background: N.ink, borderRadius: 70 * u, padding: `${(n > 1 ? 30 : 46) * u}px ${(n > 1 ? 44 : 56) * u}px`, display: "flex", alignItems: "center", gap: 26 * u,
          transform: `scale(${0.7 + 0.3 * p})`, transformOrigin: "100% 50%", opacity: p, ...f((n > 1 ? 54 : 84) * u, 700, "#111") }}>
          {b.icon && <Icon name={b.icon} size={(n > 1 ? 60 : 120) * u} color="#111" sw={2} />}<span>{b.text}</span></div>; })}
    </>;
  }}</Z>
);

// ── about page: a mock "About us" page filling the zone; each claim lights, then gets struck ───────────────────
export const ZAbout: React.FC<{ zone: Zone; items: { text: string; at: number }[] }> = ({ zone, items }) => (
  <Z zone={zone}>{(W, H, u, t) => (
    <div style={{ width: W, height: H, borderRadius: 26 * u, background: "#fff", padding: `${44 * u}px ${54 * u}px`, boxSizing: "border-box" }}>
      <div style={{ ...f(28 * u, 600, "#71717A"), letterSpacing: "0.14em", textTransform: "uppercase" }}>About us</div>
      <div style={{ ...f(70 * u, 700, "#111"), margin: `${8 * u}px 0 ${30 * u}px` }}>Our story</div>
      {items.map((it, i) => { const on = p01(t, it.at, 0.25); const k = p01(t, it.at + 0.3, 0.35);
        return <div key={i} style={{ position: "relative", display: "flex", alignItems: "center", gap: 22 * u, marginBottom: 22 * u, padding: `${16 * u}px ${24 * u}px`,
          borderRadius: 16 * u, background: on > 0 ? "#F4F4F5" : "transparent", opacity: 1 - 0.45 * k }}>
          <div style={{ width: 16 * u, height: 16 * u, borderRadius: 99, background: on > 0 ? "#111" : "#D4D4D8" }} />
          <div style={{ position: "relative", ...f(54 * u, 600, on > 0 ? "#111" : "#A1A1AA") }}>{it.text}
            {k > 0 && <div style={{ position: "absolute", left: 0, top: "52%", height: 7 * u, width: `${k * 100}%`, background: N.bad }} />}</div></div>; })}
    </div>)}</Z>
);

// ── path: five steps down the zone in two rows; the site step is lit; a dot runs the path once ─────────────────
export const ZPath: React.FC<{ zone: Zone; nodes: string[]; mine: number; drawFor?: number; dotFrom?: number; dotFor?: number }> = ({ zone, nodes, mine, drawFor = 1.2, dotFrom = 1.4, dotFor = 1.6 }) => (
  <Z zone={zone}>{(W, H, u, t) => {
    const n = nodes.length; const pts = nodes.map((_, i) => { const row = i < 3 ? 0 : 1; const col = row === 0 ? i : 4 - i + 0.5;
      return [W * (0.16 + col * 0.34), H * (row === 0 ? 0.26 : 0.72)]; });
    const d = interpolate(t, [dotFrom, dotFrom + dotFor], [0, n - 1], { ...cl, easing: Easing.inOut(Easing.cubic) });
    const sg = Math.min(n - 2, Math.floor(d)); const fr = d - sg;
    const dot = t >= dotFrom ? [pts[sg][0] + (pts[sg + 1][0] - pts[sg][0]) * fr, pts[sg][1] + (pts[sg + 1][1] - pts[sg][1]) * fr] : null;
    return <>
      <svg width={W} height={H} style={{ position: "absolute" }}>
        {pts.slice(1).map((p, i) => { const q = p01(t, (i / (n - 1)) * drawFor, drawFor / (n - 1));
          return <line key={i} x1={pts[i][0]} y1={pts[i][1]} x2={pts[i][0] + (p[0] - pts[i][0]) * q} y2={pts[i][1] + (p[1] - pts[i][1]) * q} stroke={N.dim} strokeWidth={12 * u}
            strokeLinecap="round" strokeDasharray={`${2 * u} ${22 * u}`} />; })}
        {dot && <circle cx={dot[0]} cy={dot[1]} r={26 * u} fill={N.ok} />}
      </svg>
      {nodes.map((nm, i) => { const p = p01(t, (i / (n - 1)) * drawFor, 0.3); const me = i === mine; const sz = (me ? 120 : 84) * u;
        return <div key={i} style={{ position: "absolute", left: pts[i][0] - 160 * u, top: pts[i][1] - sz / 2, width: 320 * u, textAlign: "center", opacity: p, transform: `scale(${0.7 + 0.3 * p})` }}>
          <div style={{ margin: "0 auto", width: sz, height: sz, borderRadius: 999, background: me ? N.ink : N.tile, border: `${4 * u}px solid ${me ? N.ink : N.line}` }} />
          <div style={{ ...f((me ? 52 : 42) * u, 700, me ? N.ink : N.sub), marginTop: 14 * u }}>{nm}</div></div>; })}
    </>;
  }}</Z>
);

// ── search: a phone-width search, query types, results land, one is clicked, then that site's crop slides in ───
export const ZSearch: React.FC<{ zone: Zone; query: string; results: { name: string; sub: string; mine?: boolean }[]; typeFrom?: number; clickAt?: number;
  land?: { src: string; imgW: number; imgH: number; cx: number; cy: number; z: number } }> = ({ zone, query, results, typeFrom = 0.1, clickAt, land }) => (
  <Z zone={zone}>{(W, H, u, t) => {
    const n = Math.round(query.length * p01(t, typeFrom, Math.max(0.4, query.length * 0.04)));
    const shown = typeFrom + query.length * 0.04 + 0.1; const mi = results.findIndex((r) => r.mine);
    const rh = (H - 170 * u) / results.length; const ry = (i: number) => 150 * u + i * rh;
    const tx = W * 0.7, ty = ry(mi) + rh * 0.4;
    const cur = clickAt !== undefined ? [interpolate(t, [clickAt - 0.8, clickAt - 0.1], [W * 0.92, tx], { ...cl, easing: ease }), interpolate(t, [clickAt - 0.8, clickAt - 0.1], [H * 0.95, ty], { ...cl, easing: ease })] : null;
    const L = land && clickAt !== undefined ? p01(t, clickAt + 0.35, 0.45) : 0;
    return <div style={{ position: "absolute", inset: 0, borderRadius: 26 * u, background: "#fff", overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 30 * u, right: 30 * u, top: 30 * u, height: 96 * u, borderRadius: 99, border: `${3 * u}px solid #E4E4E7`, display: "flex", alignItems: "center",
        padding: `0 ${34 * u}px`, ...f(46 * u, 500, "#111") }}>
        <svg width={44 * u} height={44 * u} viewBox="0 0 24 24" style={{ marginRight: 20 * u }}><circle cx="11" cy="11" r="7" stroke="#71717A" strokeWidth="2.4" fill="none" />
          <path d="M16.5 16.5L21 21" stroke="#71717A" strokeWidth="2.4" strokeLinecap="round" /></svg>
        {query.slice(0, n)}<span style={{ opacity: t < shown && Math.sin(t * 9) > 0 ? 1 : 0, marginLeft: 3 }}>|</span></div>
      {results.map((r, i) => { const p = p01(t, shown + i * 0.12, 0.3); const hov = clickAt !== undefined && r.mine && t >= clickAt - 0.3;
        return <div key={i} style={{ position: "absolute", left: 30 * u, right: 30 * u, top: ry(i), height: rh - 16 * u, padding: `${10 * u}px ${26 * u}px`, borderRadius: 18 * u,
          background: hov ? "#F4F4F5" : "transparent", opacity: p, transform: `translateY(${(1 - p) * 20 * u}px)`, display: "flex", flexDirection: "column", justifyContent: "center" }}>
          <div style={{ ...f(46 * u, 600, "#1a0dab") }}>{r.name}</div><div style={{ ...f(30 * u, 400, "#4D5156"), marginTop: 8 * u }}>{r.sub}</div></div>; })}
      {cur && t < clickAt! + 0.6 && <>
        {(() => { const r = (t - clickAt!) / 0.5; return r >= 0 && r <= 1 ? <div style={{ position: "absolute", left: tx - (20 + 50 * r) * u, top: ty - (20 + 50 * r) * u,
          width: (40 + 100 * r) * u, height: (40 + 100 * r) * u, borderRadius: 999, border: `${4 * u}px solid rgba(17,17,17,${0.5 * (1 - r)})` }} /> : null; })()}
        <Pointer x={cur[0]} y={cur[1]} s={u} down={t >= clickAt! - 0.08 && t < clickAt! + 0.1} /></>}
      {land && L > 0 && (() => { const s = (W / land.imgW) * land.z; return <div style={{ position: "absolute", inset: 0, transform: `translateY(${(1 - L) * H}px)`, background: "#fff" }}>
        <Img src={staticFile(land.src)} style={{ position: "absolute", left: W / 2 - land.cx * s, top: H / 2 - land.cy * s, width: land.imgW * s, height: land.imgH * s, maxWidth: "none" }} /></div>; })()}
    </div>;
  }}</Z>
);

// ── quote form: fills in field by field, Request pressed, "Request sent" ────────────────────────────────────────
export const ZQuote: React.FC<{ zone: Zone; biz: string; fields: [string, string][]; at: number[]; sendAt: number; title?: string; button?: string; sent?: string;
  doneAt?: number; done?: string; doneSub?: string }> = ({
  zone, biz, fields, at, sendAt, title = "Get a free quote", button = "Request a quote", sent: sentText = "Request sent", doneAt, done, doneSub }) => (
  <Z zone={zone}>{(W, H, u, t) => { const sent = p01(t, sendAt + 0.15, 0.3); const dp = doneAt === undefined ? 0 : p01(t, doneAt, 0.4);   // the resolve: a big ✓ over the filed form
    return <div style={{ position: "absolute", inset: 0, borderRadius: 26 * u, background: "#fff", padding: `${40 * u}px ${50 * u}px`, boxSizing: "border-box",
      display: "flex", flexDirection: "column", justifyContent: "center" }}>
      {dp > 0 && <div style={{ position: "absolute", inset: 0, zIndex: 2, borderRadius: 26 * u, background: `rgba(255,255,255,${0.92 * dp})`, display: "flex",
        flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 18 * u }}>
        <div style={{ transform: `scale(${0.6 + 0.4 * dp})`, opacity: dp }}><Tick size={150 * u} p={p01(t, doneAt! + 0.1, 0.4)} /></div>
        <div style={{ ...f(64 * u, 700, "#111"), opacity: dp }}>{done}</div>
        {doneSub && <div style={{ ...f(32 * u, 500, "#71717A"), opacity: p01(t, doneAt! + 0.3, 0.3) }}>{doneSub}</div>}</div>}
      <div style={{ ...f(26 * u, 600, "#71717A"), letterSpacing: "0.12em", textTransform: "uppercase" }}>{biz}</div>
      <div style={{ ...f(56 * u, 700, "#111"), margin: `${8 * u}px 0 ${22 * u}px` }}>{title}</div>
      {fields.map(([k, v], i) => { const n = Math.round(v.length * p01(t, at[i], Math.max(0.3, v.length * 0.035)));
        return <div key={i} style={{ marginBottom: 16 * u }}><div style={{ ...f(26 * u, 500, "#71717A"), marginBottom: 6 * u }}>{k}</div>
          <div style={{ border: `${3 * u}px solid ${t >= at[i] && t < (at[i + 1] ?? sendAt) ? "#111" : "#E4E4E7"}`, borderRadius: 14 * u, padding: `${12 * u}px ${20 * u}px`,
            ...f(40 * u, 500, "#111"), minHeight: 48 * u }}>{v.slice(0, n)}</div></div>; })}
      <div style={{ alignSelf: "flex-start", display: "inline-flex", alignItems: "center", gap: 14 * u, marginTop: 8 * u, background: sent > 0 ? N.ok : "#111", borderRadius: 99,
        padding: `${18 * u}px ${38 * u}px`, transform: `scale(${t >= sendAt - 0.05 && t < sendAt + 0.12 ? 0.94 : 1})`, ...f(40 * u, 600) }}>
        {sent > 0 ? <><Tick size={38 * u} p={sent} />{sentText}</> : button}</div>
    </div>; }}</Z>
);

// ── phone: the generated site at real mobile width (390 css px, 3× capture) in a plain phone frame, centred in the
// zone. Scrolls slowly between stops and holds; taps, typing into the site's own fields, ✓ badges, a toast; optional
// mobile search screen first (query types, results land, a result is tapped, the site slides in). Image coords = capture px.
type Stop = [number, number];                                 // [t, top of the viewport in image px] — eased moves between stops
export const ZPhone: React.FC<{ zone: Zone; src: string; imgW: number; imgH: number; screenW?: number; scroll: Stop[];
  taps?: { t: number; x: number; y: number }[]; typed?: { at: number; x: number; y: number; text: string; size?: number }[];
  badges?: { at: number; x: number; y: number }[]; toast?: { at: number; text: string };
  search?: { query: string; typeFrom?: number; results: { name: string; sub: string; mine?: boolean }[]; tapAt: number; siteAt: number };
  marks?: { x: number; y: number; w: number; h: number; at: number; label?: string }[]; stars?: { x: number; y: number; size: number; at: number }; label?: string; single?: boolean }> = ({
  zone, src, imgW, imgH, screenW, scroll, taps = [], typed = [], badges = [], toast, search, marks = [], stars, label, single }) => (
  <Z zone={zone}>{(W, H, u, t) => {
    const bez = 14 * u; const sh = H - 2 * bez; const sw = screenW ? screenW * u : Math.min(W - 2 * bez, sh * 0.62);
    const ow = sw + 2 * bez; const s = sw / imgW;
    let y = scroll[scroll.length - 1][1];
    if (t <= scroll[0][0]) y = scroll[0][1];
    else for (let i = 0; i < scroll.length - 1; i++) if (t <= scroll[i + 1][0]) {
      const a = scroll[i], b = scroll[i + 1]; const e = Easing.inOut(Easing.cubic)(Math.min(1, (t - a[0]) / Math.max(1e-3, b[0] - a[0])));
      y = a[1] + (b[1] - a[1]) * e; break; }
    const sb = 54 * u;                                               // status bar: the page starts below the notch
    const P = (x: number, yy: number): [number, number] => [x * s, sb + (yy - y) * s];
    const siteIn = search ? p01(t, search.siteAt, 0.45) : 1;
    return (
      <div style={{ position: "absolute", left: (W - ow) / 2, top: 0, width: ow, height: H, borderRadius: 64 * u, background: "#0A0A0A",
        border: `${3 * u}px solid #3F3F46`, boxSizing: "border-box", boxShadow: "0 20px 60px rgba(0,0,0,.45)" }}>
        <div style={{ position: "absolute", left: bez - 3 * u, top: bez - 3 * u, width: sw, height: sh, borderRadius: 50 * u, overflow: "hidden", background: "#fff" }}>
          {/* the site */}
          <div style={{ position: "absolute", inset: 0, transform: `translateY(${(1 - siteIn) * sh}px)` }}>
            <Img src={staticFile(src)} style={{ position: "absolute", left: 0, top: sb - y * s, width: sw, height: imgH * s, maxWidth: "none" }} />
            <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: sb, background: "#fff" }} />
            {typed.map((k, i) => { const n = Math.round(k.text.length * p01(t, k.at, Math.max(0.3, k.text.length * 0.04))); if (n <= 0) return null; const [x, yy] = P(k.x, k.y);
              return <div key={i} style={{ position: "absolute", left: x - 10 * s, top: yy, transform: "translateY(-50%)", background: "#fff", padding: `${8 * s}px ${10 * s}px`,
                minWidth: 560 * s, ...f((k.size ?? 44) * s, 500, "#111") }}>{k.text.slice(0, n)}</div>; })}            {/* white: covers the field's placeholder */}
            {marks.map((m, i) => { const p = p01(t, m.at, 0.35) * (single && i < marks.length - 1 ? 1 - p01(t, marks[i + 1].at, 0.25) : 1); if (p <= 0) return null;   /* single: one mark at a time */ const [x, yy] = P(m.x, m.y);
              return <div key={"m" + i} style={{ position: "absolute", left: x - 6 * u, top: yy - 6 * u, width: m.w * s + 12 * u, height: m.h * s + 12 * u, borderRadius: 10 * u,
                border: `${4 * u}px solid #111`, opacity: p, transform: `scale(${0.94 + 0.06 * p})` }}>
</div>; })}
            {stars && (() => { const [x, yy] = P(stars.x, stars.y); return <div style={{ position: "absolute", left: x, top: yy, display: "flex", gap: 3 * u, background: "#fff" }}>
              {[0, 1, 2, 3, 4].map((i) => { const p = p01(t, stars.at + i * 0.2, 0.2); return <svg key={i} width={stars.size * s} height={stars.size * s} viewBox="0 0 24 24"
                style={{ transform: `scale(${0.7 + 0.3 * p})` }}><path d="M12 2l3 6.3 6.9 1-5 4.8 1.2 6.9L12 17.8 5.9 21l1.2-6.9-5-4.8 6.9-1z" fill={p > 0.5 ? "#F59E0B" : "#E4E4E7"} /></svg>; })}</div>; })()}
            {badges.map((b, i) => { const p = p01(t, b.at, 0.3); if (p <= 0) return null; const [x, yy] = P(b.x, b.y);
              return <div key={i} style={{ position: "absolute", left: x - 40 * u, top: yy - 40 * u, transform: `scale(${p})`, filter: "drop-shadow(0 4px 10px rgba(0,0,0,.3))" }}>
                <Tick size={80 * u} p={p} /></div>; })}
            {taps.map((k, i) => { const r = (t - k.t) / 0.6; if (r < -0.25 || r > 1) return null; const [x, yy] = P(k.x, k.y);
              const dn = r < 0 ? 1 + r * 4 : 1;
              return <div key={i}><div style={{ position: "absolute", left: x - 34 * u, top: yy - 34 * u, width: 68 * u, height: 68 * u, borderRadius: 99,
                background: "rgba(17,17,17,.28)", opacity: r < 0 ? dn : 1 - r, transform: `scale(${r < 0 ? 1 : 0.85})` }} />
                {r >= 0 && <div style={{ position: "absolute", left: x - (34 + 60 * r) * u, top: yy - (34 + 60 * r) * u, width: (68 + 120 * r) * u, height: (68 + 120 * r) * u,
                  borderRadius: 999, border: `${4 * u}px solid rgba(17,17,17,${0.45 * (1 - r)})` }} />}</div>; })}
            {toast && (() => { const p = p01(t, toast.at, 0.3); if (p <= 0) return null;
              return <div style={{ position: "absolute", left: "50%", bottom: 40 * u, transform: `translate(-50%, ${(1 - p) * 30 * u}px)`, opacity: p, background: "#111",
                padding: `${18 * u}px ${30 * u}px`, borderRadius: 99, display: "flex", gap: 14 * u, alignItems: "center", whiteSpace: "nowrap", ...f(36 * u, 600) }}>
                <Tick size={38 * u} p={p} />{toast.text}</div>; })()}
          </div>
          {/* mobile search first */}
          {search && siteIn < 1 && (() => {
            const n = Math.round(search.query.length * p01(t, search.typeFrom ?? 0.1, Math.max(0.4, search.query.length * 0.04)));
            const shown = (search.typeFrom ?? 0.1) + search.query.length * 0.04 + 0.1;
            return <div style={{ position: "absolute", inset: 0, background: "#fff", padding: `${sb + 16 * u}px ${22 * u}px 0`, boxSizing: "border-box" }}>
              <div style={{ minHeight: 72 * u, borderRadius: 99, background: "#F1F3F4", display: "flex", alignItems: "center", padding: `${12 * u}px ${24 * u}px`, lineHeight: 1.2, boxSizing: "border-box", ...f(28 * u, 500, "#111") }}>
                <svg width={30 * u} height={30 * u} viewBox="0 0 24 24" style={{ marginRight: 16 * u }}><circle cx="11" cy="11" r="7" stroke="#5F6368" strokeWidth="2.4" fill="none" />
                  <path d="M16.5 16.5L21 21" stroke="#5F6368" strokeWidth="2.4" strokeLinecap="round" /></svg>
                {search.query.slice(0, n)}<span style={{ opacity: t < shown && Math.sin(t * 9) > 0 ? 1 : 0 }}>|</span></div>
              {search.results.map((r, i) => { const p = p01(t, shown + i * 0.15, 0.3); const tap = r.mine && t >= search.tapAt - 0.15;
                return <div key={i} style={{ marginTop: 20 * u, padding: `${18 * u}px ${20 * u}px`, borderRadius: 20 * u, border: `${2 * u}px solid #E8EAED`,
                  background: tap ? "#F1F3F4" : "#fff", opacity: p, transform: `translateY(${(1 - p) * 18 * u}px) scale(${tap && t < search.tapAt + 0.12 ? 0.97 : 1})` }}>
                  <div style={{ ...f(29 * u, 600, "#1a0dab"), lineHeight: 1.2 }}>{r.name}</div><div style={{ ...f(22 * u, 400, "#4D5156"), marginTop: 6 * u }}>{r.sub}</div></div>; })}
            </div>; })()}
        </div>
        {marks.map((m, i) => { if (!m.label) return null; const p = p01(t, m.at, 0.35) * (single && i < marks.length - 1 ? 1 - p01(t, marks[i + 1].at, 0.25) : 1); if (p <= 0) return null;
          const [, yy] = P(m.x, m.y); const cy = Math.min(Math.max(bez - 3 * u + yy + m.h * s / 2, 40 * u), H - 40 * u);
          return <div key={"ml" + i} style={{ position: "absolute", left: ow + 22 * u, top: cy, transform: `translateY(-50%) translateX(${(1 - p) * 16 * u}px)`, opacity: p,
            width: "max-content", maxWidth: (W - ow) / 2 - 34 * u, background: "#fff", padding: `${10 * u}px ${18 * u}px`, borderRadius: 12 * u, ...f(28 * u, 700, "#111"), lineHeight: 1.2 }}>
            <div style={{ position: "absolute", left: -14 * u, top: "50%", marginTop: -8 * u, width: 0, height: 0, borderTop: `${8 * u}px solid transparent`,
              borderBottom: `${8 * u}px solid transparent`, borderRight: `${14 * u}px solid #fff` }} />{m.label}</div>; })}
        <div style={{ position: "absolute", left: "50%", top: bez + 8 * u, width: 96 * u, height: 28 * u, marginLeft: -48 * u, borderRadius: 99, background: "#0A0A0A" }} />
        {label && <div style={{ position: "absolute", left: ow + 18 * u, top: 20 * u, background: "#27272A", borderRadius: 8 * u, padding: `${5 * u}px ${12 * u}px`, whiteSpace: "nowrap",
          ...f(20 * u, 600, "#D4D4D8"), letterSpacing: "0.1em", textTransform: "uppercase" }}>{label}</div>}
      </div>
    );
  }}</Z>
);
