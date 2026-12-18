import React from "react";
import { AbsoluteFill, Easing, interpolate } from "remotion";
import { C, SORA } from "./brand";
import { useClock, useInOut } from "./ui";

// On-screen VISUALS beside the talking head (brent-firstgen-youtube round 2: "replace the pop-up text boxes with visuals —
// icons, cards, the level staircase, mini charts — in the same style as the full-screen animations"). Each one is a dark
// grid panel in the right-hand zone (his face sits at 40 % across). The panel and its first element arrive TOGETHER
// (never an empty box); later elements land on their words. Times = seconds from the layer's start.

export const cl = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
export const snap = Easing.bezier(0.16, 1, 0.3, 1);
export const p01 = (t: number, a: number, d = 0.28) => interpolate(t, [a, a + d], [0, 1], { ...cl, easing: snap });
export const G = { panel: "rgba(8,8,9,0.93)", grid: "rgba(255,255,255,0.07)", card: "#141416", edge: "#2A2A2E", dim: "#52525B", sub: "#A1A1AA", ink: "#F4F4F5" };
export const font = (s: number, w = 600, c: string = G.ink): React.CSSProperties => ({ fontFamily: SORA, fontWeight: w, fontSize: s, color: c, lineHeight: 1.12, letterSpacing: "-0.02em" });
export const caps = (s: number, c: string = G.sub): React.CSSProperties => ({ fontFamily: SORA, fontWeight: 600, fontSize: s, color: c, letterSpacing: "0.14em", textTransform: "uppercase" });
export const pop = (t: number, at: number, u: number, d = 0.26): React.CSSProperties => {
  const p = p01(t, at, d); return { opacity: p, transform: `translateY(${(1 - p) * 16 * u}px) scale(${1 + (1 - p) * 0.08})` };
};
type Box = { x: number; y: number; w: number; h: number };
const ZONE: Box = { x: 0.555, y: 0.115, w: 0.39, h: 0.64 };

// the panel: dark, fine grid, purple hairline on the left; enters with its content (scale .96 → 1 + fade).
// Round 3: sized to its content (`size` = design px at 1080p), placed by `pos`, or `bare` (no box: the visual floats,
// with a soft shadow for legibility — used on the right, where the dark doorway sits behind it).
export type PP = { pos?: "tr" | "r" | "br" | "l" | "tl"; bare?: boolean; size?: [number, number] };
export const Panel: React.FC<PP & { eyebrow?: string; children: (W: number, H: number, u: number, t: number) => React.ReactNode }> = ({ pos = "tr", bare, size = [640, 480], eyebrow, children }) => {
  const { t, u, width, height } = useClock();
  const io = useInOut(0, true); const p = p01(t, 0, 0.3);
  const sc = pos === "l" || pos === "tl" ? 0.8 : 1;                      // the left gap beside his face is narrower
  const W = size[0] * u * sc, H = size[1] * u * sc, pad = (bare ? 8 : 36) * u * sc, eb = eyebrow ? 54 * u * sc : 0;
  const left = pos === "l" || pos === "tl" ? 0.025 * width : 0.555 * width;
  const top = pos === "r" ? 0.45 * height - H / 2 : pos === "br" ? 0.80 * height - H : pos === "l" ? 0.45 * height - H / 2 : 0.09 * height;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left, top, width: W, height: H, borderRadius: 20 * u, overflow: bare ? "visible" : "hidden", boxSizing: "border-box",
        ...(bare ? { filter: `drop-shadow(0 0 ${2 * u}px rgba(0,0,0,0.9)) drop-shadow(0 ${3 * u}px ${14 * u}px rgba(0,0,0,0.7))` } : { background: G.panel, border: `${1.5 * u}px solid ${G.edge}` }),
        opacity: io.opacity * p, transform: `scale(${0.96 + 0.04 * p})`, transformOrigin: pos === "l" || pos === "tl" ? "left center" : "left top" }}>
        {!bare && <div style={{ position: "absolute", inset: 0, backgroundImage: `linear-gradient(${G.grid} 1px, transparent 1px), linear-gradient(90deg, ${G.grid} 1px, transparent 1px)`,
          backgroundSize: `${48 * u}px ${48 * u}px`, backgroundPosition: `${(t * 6 * u) % (48 * u)}px 0` }} />}
        {!bare && <div style={{ position: "absolute", left: 0, top: 22 * u, bottom: 22 * u, width: 3 * u, background: C.purple }} />}
        {eyebrow && <div style={{ position: "absolute", left: pad, top: (bare ? 0 : 28) * u * sc, ...caps(26 * u * sc, bare ? G.ink : G.sub) }}>{eyebrow}</div>}
        <div style={{ position: "absolute", left: pad, top: pad + eb, width: W - 2 * pad, height: H - 2 * pad - eb }}>{children(W - 2 * pad, H - 2 * pad - eb, u * sc, t)}</div>
      </div>
    </AbsoluteFill>
  );
};

export const IC: Record<string, string> = {
  phone: "M7 2h10a1 1 0 0 1 1 1v18a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1zM11 18h2",
  ad: "M3 5h18v14H3zM7 15l2.5-6 2.5 6M8 13h3M15 9v6h1.5a2 2 0 0 0 2-2v-2a2 2 0 0 0-2-2z",
  sheet: "M4 3h16v18H4zM4 9h16M4 15h16M10 3v18", ledger: "M5 3h14v18H5zM9 7h6M9 11h6M9 15h3",
  star: "M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z", doc: "M6 2h9l4 4v16H6zM15 2v4h4M9 12h7M9 16h7",
  mail: "M3 5h18v14H3zM3 6l9 7 9-7", chat: "M4 4h16v12H8l-4 4z", cal: "M4 5h16v16H4zM4 10h16M9 3v4M15 3v4", map: "M9 4l-6 2v14l6-2 6 2 6-2V4l-6 2zM9 4v14M15 6v14",
  card: "M3 6h18v12H3zM3 10h18", folder: "M3 6h7l2 2h9v11H3z", person: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0",
  tag: "M3 12V3h9l9 9-9 9zM7.5 7.5h.01", check: "M5 12.5l4.5 4.5L19 7.5", clock: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3 2",
  bolt: "M13 2L4 14h7l-1 8 9-12h-7z", pencil: "M4 20l4-1 11-11-3-3L5 16zM14 6l3 3", cpu: "M7 7h10v10H7zM10 10h4v4h-4zM9 3v4M15 3v4M9 17v4M15 17v4M3 9h4M3 15h4M17 9h4M17 15h4",
  search: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM21 21l-5-5", report: "M6 2h12v20H6zM9 7h6M9 11h6M9 15h4", alert: "M12 3l10 18H2zM12 10v5M12 18h.01",
  gut: "M12 21s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.5-7 10-7 10z",
};
export const Ico: React.FC<{ n: string; s: number; c?: string; sw?: number }> = ({ n, s, c = G.ink, sw = 1.6 }) => (
  <svg width={s} height={s} viewBox="0 0 24 24" fill="none" stroke={c} strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round"><path d={IC[n]} /></svg>
);
export const Tile: React.FC<{ icon: string; u: number; size?: number; on?: boolean; style?: React.CSSProperties }> = ({ icon, u, size = 96, on, style }) => (
  <div style={{ width: size * u, height: size * u, borderRadius: 16 * u, background: on ? C.white : G.card, border: `${1.5 * u}px solid ${on ? C.white : G.edge}`,
    display: "flex", alignItems: "center", justifyContent: "center", ...style }}><Ico n={icon} s={size * 0.48 * u} c={on ? C.black : G.ink} /></div>
);
export const Strike: React.FC<{ p: number; u: number }> = ({ p, u }) => (
  <div style={{ position: "absolute", left: "-4%", top: "50%", width: `${108 * p}%`, height: 5 * u, background: G.ink, transform: "rotate(-8deg)", transformOrigin: "left" }} />
);
const Label: React.FC<{ u: number; children: React.ReactNode; c?: string; s?: number }> = ({ u, children, c = G.sub, s = 26 }) => <div style={{ ...font(s * u, 600, c), marginTop: 12 * u, textAlign: "center" }}>{children}</div>;

// ── 1  more information or less: two stacks of documents; "obviously" picks More ────────────────────────────────────
export const VChoice: React.FC<{ lessAt: number; pickAt: number } & PP> = ({ lessAt, pickAt, ...pp }) => (
  <Panel size={[500, 430]} {...pp}>{(W, H, u, t) => {
    const pk = p01(t, pickAt, 0.3);
    const stack = (n: number, at: number, label: string, win: boolean) => (
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", opacity: win ? 1 : 1 - 0.6 * pk, ...pop(t, at, u) }}>
        <div style={{ position: "relative", width: 170 * u, height: 260 * u }}>
          {Array.from({ length: n }).map((_, i) => (
            <div key={i} style={{ position: "absolute", left: 10 * u + i * 6 * u, bottom: i * 26 * u, width: 140 * u, height: 90 * u, borderRadius: 10 * u, background: G.card,
              border: `${1.5 * u}px solid ${win && pk > 0.5 ? G.ink : G.edge}`, ...pop(t, at + i * 0.06, u), display: "flex", alignItems: "center", justifyContent: "center" }}>
              <Ico n={["doc", "sheet", "ledger", "mail", "star", "chat"][i % 6]} s={36 * u} c={G.sub} /></div>))}
        </div>
        <Label u={u} c={win && pk > 0.5 ? G.ink : G.sub} s={34}>{label}</Label>
        <div style={{ height: 60 * u, marginTop: 10 * u, opacity: win ? pk : 0 }}><Ico n="check" s={56 * u} sw={2.6} /></div>
      </div>);
    return <div style={{ display: "flex", justifyContent: "space-around", alignItems: "flex-end", height: H }}>{stack(6, 0, "More", true)}{stack(2, lessAt, "Less", false)}</div>;
  }}</Panel>
);

// ── 2  ten different places: ten app tiles drop in, a counter runs to 10 ─────────────────────────────────────────────
export const VTen: React.FC<{ at: number } & PP> = ({ at, ...pp }) => (
  <Panel size={[600, 420]} {...pp}>{(W, H, u, t) => {
    const icons = ["phone", "ad", "sheet", "ledger", "star", "mail", "chat", "cal", "map", "card"];
    const n = icons.filter((_, i) => t >= at + i * 0.12).length;
    const pos = [[0.05, 0.36], [0.3, 0.3], [0.56, 0.4], [0.8, 0.32], [0.12, 0.62], [0.38, 0.66], [0.64, 0.6], [0.86, 0.68], [0.22, 0.88], [0.6, 0.86]];
    return (<>
      <div style={{ ...font(150 * u, 700), position: "absolute", left: 0, top: -14 * u, opacity: p01(t, 0, 0.25), fontVariantNumeric: "tabular-nums" }}>{Math.max(1, n)}</div>
      <div style={{ ...caps(24 * u), position: "absolute", left: 200 * u, top: 70 * u, opacity: p01(t, 0, 0.25) }}>different places</div>
      {icons.map((ic, i) => <div key={i} style={{ position: "absolute", left: pos[i][0] * (W - 96 * u), top: pos[i][1] * (H - 96 * u), ...pop(t, i === 0 ? 0 : at + i * 0.12, u) }}><Tile icon={ic} u={u} size={88} /></div>)}
    </>);
  }}</Panel>
);

// ── 3  30+ years: a timeline filling decade by decade ───────────────────────────────────────────────────────────────
export const VYears: React.FC<{ fillAt: number } & PP> = ({ fillAt, ...pp }) => (
  <Panel size={[620, 330]} {...pp}>{(W, H, u, t) => {
    const f = p01(t, fillAt, 1.2); const yrs = Math.round(30 * f);
    return (<div style={{ display: "flex", flexDirection: "column", justifyContent: "center", height: H }}>
      <div style={{ ...font(170 * u, 700), letterSpacing: "-0.05em", fontVariantNumeric: "tabular-nums" }}>{yrs}+</div>
      <div style={{ ...caps(28 * u), marginTop: 6 * u, marginBottom: 46 * u }}>years building businesses</div>
      <div style={{ position: "relative", height: 16 * u, borderRadius: 8 * u, background: "rgba(255,255,255,0.08)" }}>
        <div style={{ position: "absolute", left: 0, top: 0, bottom: 0, width: `${f * 100}%`, borderRadius: 8 * u, background: G.ink }} />
        {[0, 1, 2, 3].map((i) => <div key={i} style={{ position: "absolute", left: `${(i / 3) * 100}%`, top: 26 * u, transform: i === 3 ? "translateX(-100%)" : i === 0 ? "none" : "translateX(-50%)", whiteSpace: "nowrap", ...caps(20 * u, f * 3 >= i ? G.ink : G.dim) }}>{i === 0 ? "Start" : `${i * 10} yrs`}</div>)}
        {[0, 1, 2, 3].map((i) => <div key={"d" + i} style={{ position: "absolute", left: `${(i / 3) * 100}%`, top: -6 * u, width: 4 * u, height: 28 * u, background: f * 3 >= i ? G.ink : G.dim, transform: "translateX(-50%)" }} />)}
      </div>
    </div>);
  }}</Panel>
);

// ── 4  how fast → all the information → a good decision: icons fly into one card, a check lands ───────────────────
export const VDecision: React.FC<{ infoAt: number; goodAt: number } & PP> = ({ infoAt, goodAt, ...pp }) => (
  <Panel size={[600, 420]} {...pp}>{(W, H, u, t) => {
    const g = p01(t, infoAt, 0.8); const d = p01(t, goodAt, 0.3);
    const ics = ["phone", "ad", "sheet", "ledger", "star"];
    const cx = W / 2 - 48 * u, cy = H * 0.52;
    return (<>
      <div style={{ position: "absolute", left: 0, top: 0, display: "flex", alignItems: "center", gap: 18 * u, ...pop(t, 0, u) }}>
        <Ico n="clock" s={64 * u} /><div style={{ ...font(44 * u, 700) }}>How fast?</div></div>
      {ics.map((ic, i) => { const x0 = (i / 4) * (W - 96 * u), y0 = H * 0.24; return (
        <div key={i} style={{ position: "absolute", left: x0 + (cx - x0) * g, top: y0 + (cy - y0) * g, opacity: (1 - d) * p01(t, 0.05 + i * 0.07, 0.25) }}><Tile icon={ic} u={u} size={96} /></div>); })}
      <div style={{ position: "absolute", left: W / 2 - 190 * u, top: cy - 40 * u, width: 380 * u, height: 176 * u, borderRadius: 18 * u, background: C.white, display: "flex",
        flexDirection: "column", alignItems: "center", justifyContent: "center", ...pop(t, goodAt, u) }}>
        <Ico n="check" s={64 * u} c={C.black} sw={2.6} /><div style={{ ...font(36 * u, 700, C.black), marginTop: 6 * u }}>Good decision</div></div>
    </>);
  }}</Panel>
);

// ── 5  "busy" isn't a number: a gauge with no scale, needle wandering ──────────────────────────────────────────────
export const VGauge: React.FC<{ numberAt: number; feelingAt: number } & PP> = ({ numberAt, feelingAt, ...pp }) => (
  <Panel size={[500, 470]} {...pp}>{(W, H, u, t) => {
    const r = Math.min(W, H) * 0.42, cx = W / 2, cy = H * 0.62;
    const ang = -90 + 60 * Math.sin(t * 2.1) + 25 * Math.sin(t * 5.3);
    const q = p01(t, numberAt, 0.3), f = p01(t, feelingAt, 0.3);
    return (<>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
        <path d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`} fill="none" stroke={G.edge} strokeWidth={22 * u} strokeLinecap="round" />
        <path d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`} fill="none" stroke={G.sub} strokeWidth={4 * u} strokeDasharray={`${3 * u} ${26 * u}`} opacity={0.6} />
        <line x1={cx} y1={cy} x2={cx + r * 0.82 * Math.cos((ang * Math.PI) / 180)} y2={cy + r * 0.82 * Math.sin((ang * Math.PI) / 180)} stroke={G.ink} strokeWidth={6 * u} strokeLinecap="round" />
        <circle cx={cx} cy={cy} r={14 * u} fill={G.ink} />
      </svg>
      <div style={{ position: "absolute", left: 0, right: 0, top: 0, textAlign: "center", ...font(64 * u, 700) }}>“Busy”</div>
      <div style={{ position: "absolute", left: 0, right: 0, top: cy + 34 * u, textAlign: "center", ...font(80 * u, 700, G.sub), opacity: q }}>?</div>
      <div style={{ position: "absolute", left: W / 2 - 150 * u, top: cy + 150 * u, width: 300 * u, display: "flex", justifyContent: "center", alignItems: "center", gap: 12 * u,
        background: C.white, borderRadius: 999, padding: `${12 * u}px 0`, ...pop(t, feelingAt, u), opacity: f }}><Ico n="gut" s={34 * u} c={C.black} /><span style={{ ...font(32 * u, 700, C.black) }}>a feeling</span></div>
    </>);
  }}</Panel>
);

// ── 6  gut-feel decisions: three cards, each stamped with a heart ("felt right") ───────────────────────────────────
export const VGut: React.FC<{ items: { icon: string; label: string; at: number }[] } & PP> = ({ items, ...pp }) => (
  <Panel size={[600, 470]} {...pp} eyebrow="Decided on gut feel">{(W, H, u, t) => (
    <div style={{ display: "flex", flexDirection: "column", gap: 22 * u }}>
      {items.map((it, i) => (
        <div key={i} style={{ display: "flex", alignItems: "center", gap: 24 * u, background: G.card, border: `${1.5 * u}px solid ${G.edge}`, borderRadius: 16 * u,
          padding: `${20 * u}px ${24 * u}px`, ...pop(t, i === 0 ? 0 : it.at, u) }}>
          <Ico n={it.icon} s={52 * u} /><div style={{ ...font(36 * u, 700), flex: 1 }}>{it.label}</div>
          <div style={{ width: 64 * u, height: 64 * u, borderRadius: 999, background: C.white, display: "flex", alignItems: "center", justifyContent: "center",
            ...pop(t, Math.max(i === 0 ? 0 : it.at, it.at) + 0.35, u) }}><Ico n="gut" s={34 * u} c={C.black} /></div>
        </div>))}
    </div>)}</Panel>
);

// ── 7  no looking it up: a magnifier with a slash through it ────────────────────────────────────────────────────────
export const VNoLook: React.FC<{ slashAt: number } & PP> = ({ slashAt, ...pp }) => (
  <Panel size={[440, 400]} {...pp}>{(W, H, u, t) => {
    const s = p01(t, slashAt, 0.35);
    return (<div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", height: H }}>
      <div style={{ position: "relative", width: 230 * u, height: 230 * u }}>
        <Ico n="search" s={230 * u} sw={1.4} />
        <div style={{ position: "absolute", left: "50%", top: "50%", width: 300 * u * s, height: 10 * u, background: G.ink, transform: "translate(-50%,-50%) rotate(-45deg)", borderRadius: 5 * u }} />
      </div>
      <div style={{ ...font(46 * u, 700), marginTop: 30 * u }}>The test</div>
      <div style={{ ...font(30 * u, 500, G.sub), marginTop: 10 * u, opacity: s }}>No looking anything up</div>
    </div>);
  }}</Panel>
);

// ── 8  the level staircase (mini): one level lit, a "you are here" pin; optional "!" badge ───────────────────────
export const VLadder: React.FC<{ lit: number; litAt?: number; pin?: string; bangAt?: number; titles?: string[] } & PP> = ({ lit, litAt = 0.2, pin, bangAt, titles, ...pp }) => (
  <Panel size={[540, 460]} {...pp} eyebrow={`Level ${lit} of 4`}>{(W, H, u, t) => {
    const sw = W / 4, gap = 14 * u; const f = p01(t, litAt, 0.3);
    return (<>
      {[0, 1, 2, 3].map((i) => {
        const h = H * (0.32 + i * 0.2); const on = i + 1 === lit;
        return (<div key={i} style={{ position: "absolute", left: i * sw, bottom: 0, width: sw - gap, height: h * p01(t, i * 0.06, 0.3), borderRadius: 10 * u,
          background: on ? `rgba(244,244,245,${f})` : i + 1 < lit ? "rgba(244,244,245,0.12)" : G.card, border: `${1.5 * u}px solid ${on || i + 1 < lit ? G.ink : G.edge}`,
          boxSizing: "border-box", padding: 16 * u, overflow: "hidden" }}>
          <div style={{ ...font(54 * u, 700, on && f > 0.5 ? C.black : i + 1 < lit ? G.ink : G.dim) }}>{i + 1}</div>
          {titles && <div style={{ ...font(20 * u, 600, on && f > 0.5 ? C.black : G.sub), marginTop: 6 * u }}>{titles[i]}</div>}
        </div>);
      })}
      {pin && <div style={{ position: "absolute", left: (lit - 1) * sw + (sw - gap) / 2 - 80 * u, bottom: H * (0.32 + (lit - 1) * 0.2) + 18 * u, width: 160 * u, textAlign: "center", ...pop(t, litAt + 0.2, u) }}>
        <div style={{ display: "inline-block", background: C.white, borderRadius: 999, padding: `${8 * u}px ${18 * u}px`, ...font(26 * u, 700, C.black) }}>{pin}</div>
        <div style={{ width: 0, height: 0, margin: "0 auto", borderLeft: `${10 * u}px solid transparent`, borderRight: `${10 * u}px solid transparent`, borderTop: `${12 * u}px solid ${C.white}` }} /></div>}
      {bangAt !== undefined && <div style={{ position: "absolute", right: 0, top: 0, width: 84 * u, height: 84 * u, borderRadius: 999, background: C.white, display: "flex",
        alignItems: "center", justifyContent: "center", ...pop(t, bangAt, u) }}><Ico n="alert" s={48 * u} c={C.black} sw={2.2} /></div>}
    </>);
  }}</Panel>
);

// ── 9  decades of experience: a person and a bar that keeps growing ───────────────────────────────────────────────
export const VExperience: React.FC<{ decadesAt: number } & PP> = ({ decadesAt, ...pp }) => (
  <Panel size={[600, 440]} {...pp}>{(W, H, u, t) => {
    const g = p01(t, decadesAt, 1.0);
    return (<div style={{ display: "flex", flexDirection: "column", justifyContent: "center", height: H, gap: 28 * u }}>
      <div style={{ display: "flex", alignItems: "center", gap: 22 * u }}><Ico n="gut" s={80 * u} /><div style={{ ...font(48 * u, 700) }}>Gut feeling</div></div>
      <div style={{ ...caps(24 * u) }}>is built from</div>
      {[0.55, 0.75, 1].map((w, i) => (
        <div key={i} style={{ display: "flex", alignItems: "center", gap: 18 * u }}>
          <div style={{ ...caps(20 * u, G.dim), width: 150 * u, whiteSpace: "nowrap" }}>{["Year 1", "Year 10", "Year 20+"][i]}</div>
          <div style={{ flex: 1, height: 34 * u, borderRadius: 8 * u, background: "rgba(255,255,255,0.06)" }}>
            <div style={{ height: "100%", width: `${w * 100 * (i === 0 ? Math.max(0.3, g) : g)}%`, borderRadius: 8 * u, background: i === 2 ? G.ink : G.dim }} /></div>
        </div>))}
      <div style={{ ...font(34 * u, 600, G.sub), opacity: g }}>decades of experience</div>
    </div>);
  }}</Panel>
);

// ── 10  write everything down: a notepad, lines writing in with a pencil ──────────────────────────────────────────
export const VWrite: React.FC<{ writeAt: number } & PP> = ({ writeAt, ...pp }) => (
  <Panel size={[460, 500]} {...pp} eyebrow="The way off level 1">{(W, H, u, t) => {
    const lines = 6; const pw = W * 0.72;
    const k = (t - writeAt) / 0.45;
    const cur = Math.max(0, Math.min(lines - 1, Math.floor(k))); const fr = Math.max(0, Math.min(1, k - cur));
    return (<div style={{ position: "relative", width: pw, height: H, margin: "0 auto", borderRadius: 14 * u, background: "#F4F4F5", padding: `${40 * u}px ${36 * u}px`, boxSizing: "border-box" }}>
      {Array.from({ length: lines }).map((_, i) => {
        const w = i < cur ? 1 : i === cur && k >= 0 ? fr : 0; const len = [0.9, 0.7, 0.82, 0.6, 0.88, 0.5][i];
        return <div key={i} style={{ height: 3 * u, background: "#D9D9DE", marginBottom: 52 * u, position: "relative" }}>
          <div style={{ position: "absolute", left: 0, bottom: 6 * u, height: 6 * u, borderRadius: 3 * u, width: `${len * w * 100}%`, background: "#18181B" }} /></div>;
      })}
      {k >= 0 && <div style={{ position: "absolute", left: 36 * u + (pw - 72 * u) * [0.9, 0.7, 0.82, 0.6, 0.88, 0.5][cur] * (k >= lines ? 1 : fr) - 10 * u, top: 40 * u + cur * (55 * u) - 58 * u }}>
        <Ico n="pencil" s={64 * u} c="#18181B" sw={1.8} /></div>}
    </div>);
  }}</Panel>
);

// ── 11  uncorrelated (mini): five sources, every link breaks ───────────────────────────────────────────────────────
export const VBroken: React.FC<{ breakAt: number; connAt?: number } & PP> = ({ breakAt, ...pp }) => (
  <Panel size={[480, 500]} {...pp} eyebrow="Uncorrelated">{(W, H, u, t) => {
    const ics = ["phone", "ad", "sheet", "ledger", "star"]; const R = Math.min(W, H) * 0.38, cx = W / 2, cy = H / 2;
    const P = ics.map((_, i) => [cx + R * Math.cos((i / 5) * 2 * Math.PI - Math.PI / 2), cy + R * Math.sin((i / 5) * 2 * Math.PI - Math.PI / 2)]);
    const links = [[0, 1], [1, 2], [2, 3], [3, 4], [4, 0], [0, 2], [1, 3]];
    return (<>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
        {links.map(([a, b], i) => { const x = p01(t, breakAt + i * 0.08, 0.2); const mx = (P[a][0] + P[b][0]) / 2, my = (P[a][1] + P[b][1]) / 2; return (
          <g key={i}><line x1={P[a][0]} y1={P[a][1]} x2={P[b][0]} y2={P[b][1]} stroke={G.sub} strokeWidth={2 * u} strokeDasharray={`${8 * u} ${8 * u}`} opacity={0.7 * (1 - 0.6 * x)} />
            <path d={`M${mx - 12 * u},${my - 12 * u}L${mx + 12 * u},${my + 12 * u}M${mx + 12 * u},${my - 12 * u}L${mx - 12 * u},${my + 12 * u}`} stroke={G.ink} strokeWidth={4 * u} strokeLinecap="round" opacity={x} /></g>); })}
      </svg>
      {ics.map((ic, i) => <div key={i} style={{ position: "absolute", left: P[i][0] - 48 * u, top: P[i][1] - 48 * u, ...pop(t, i * 0.06, u) }}><Tile icon={ic} u={u} /></div>)}
    </>);
  }}</Panel>
);

// ── 12  50,000 sq ft: a floor plan drawing itself in ───────────────────────────────────────────────────────────────
export const VPlan: React.FC<{ numAt: number } & PP> = ({ numAt, ...pp }) => (
  <Panel size={[600, 480]} {...pp} eyebrow="Custom chemical plant">{(W, H, u, t) => {
    const d = p01(t, 0, 1.4); const L = 4000;
    const pw = W, ph = H * 0.68;
    const path = `M0 0H${pw}V${ph}H0Z M${pw * 0.38} 0V${ph * 0.6} M${pw * 0.38} ${ph * 0.6}H${pw * 0.7} M${pw * 0.7} ${ph * 0.25}V${ph} M0 ${ph * 0.35}H${pw * 0.2} M${pw * 0.7} ${ph * 0.25}H${pw}`;
    return (<>
      <svg width={pw} height={ph} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
        <path d={path} fill="none" stroke={G.ink} strokeWidth={3 * u} strokeDasharray={L} strokeDashoffset={L * (1 - d)} />
        {[[0.12, 0.7], [0.55, 0.3], [0.85, 0.65]].map(([x, y], i) => <rect key={i} x={pw * x} y={ph * y} width={60 * u} height={36 * u} fill="none" stroke={G.sub} strokeWidth={2 * u} opacity={p01(t, 0.8 + i * 0.15, 0.3)} />)}
      </svg>
      <div style={{ position: "absolute", left: 0, bottom: 0, ...font(84 * u, 700), ...pop(t, numAt, u) }}>50,000 sq ft</div>
    </>);
  }}</Panel>
);

// ── 13  one place would have caught it: scattered dots snap into one table, an alert pops ──────────────────────────
export const VCatch: React.FC<{ joinAt: number; alertAt: number } & PP> = ({ joinAt, alertAt, ...pp }) => (
  <Panel size={[600, 470]} {...pp}>{(W, H, u, t) => {
    const j = p01(t, joinAt, 0.7); const ics = ["ledger", "doc", "sheet", "card", "report"];
    const tx = W * 0.08, tw = W * 0.84, rh = 66 * u, ty = H * 0.14;
    return (<>
      <div style={{ position: "absolute", left: tx, top: ty - 16 * u, width: tw, height: rh * 5 + 32 * u, borderRadius: 16 * u, border: `${1.5 * u}px solid ${G.edge}`, background: G.card, opacity: j }} />
      {ics.map((ic, i) => {
        const sx = [0.05, 0.62, 0.3, 0.75, 0.12][i] * (W - 90 * u), sy = [0.05, 0.12, 0.5, 0.62, 0.78][i] * (H - 90 * u);
        const ex = tx + 16 * u, ey = ty + i * rh;
        return (<div key={i} style={{ position: "absolute", left: sx + (ex - sx) * j, top: sy + (ey - sy) * j, display: "flex", alignItems: "center", gap: 16 * u, ...pop(t, i * 0.06, u) }}>
          <Tile icon={ic} u={u} size={58} /><div style={{ width: (tw - 120 * u) * j, height: 10 * u, borderRadius: 5 * u, background: i === 3 ? `rgba(244,244,245,${0.3 + 0.7 * p01(t, alertAt, 0.2)})` : "rgba(255,255,255,0.12)" }} /></div>);
      })}
      <div style={{ position: "absolute", left: W / 2 - 170 * u, bottom: 0, width: 340 * u, display: "flex", alignItems: "center", justifyContent: "center", gap: 14 * u, background: C.white,
        borderRadius: 999, padding: `${14 * u}px 0`, ...pop(t, alertAt, u) }}><Ico n="alert" s={36 * u} c={C.black} sw={2.2} /><span style={{ ...font(32 * u, 700, C.black) }}>Caught</span></div>
    </>);
  }}</Panel>
);

// ── 14  same information, different decision: one data card, two roads, one crossed ──────────────────────────────
export const VFork: React.FC<{ splitAt: number } & PP> = ({ splitAt, ...pp }) => (
  <Panel size={[520, 480]} {...pp}>{(W, H, u, t) => {
    const s = p01(t, splitAt, 0.5); const cx = W / 2;
    return (<>
      <div style={{ position: "absolute", left: cx - 150 * u, top: 0, width: 300 * u, borderRadius: 16 * u, background: G.card, border: `${1.5 * u}px solid ${G.edge}`, padding: 20 * u,
        boxSizing: "border-box", ...pop(t, 0, u) }}>
        <div style={{ ...caps(20 * u) }}>Same information</div>
        {[0.9, 0.6, 0.75].map((w, i) => <div key={i} style={{ height: 10 * u, width: `${w * 100}%`, borderRadius: 5 * u, background: "rgba(255,255,255,0.16)", marginTop: 14 * u }} />)}
      </div>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
        <path d={`M${cx} ${170 * u} C ${cx} ${H * 0.45}, ${W * 0.22} ${H * 0.4}, ${W * 0.22} ${H * 0.66}`} fill="none" stroke={G.dim} strokeWidth={4 * u} strokeDasharray={900} strokeDashoffset={900 * (1 - s)} />
        <path d={`M${cx} ${170 * u} C ${cx} ${H * 0.45}, ${W * 0.78} ${H * 0.4}, ${W * 0.78} ${H * 0.66}`} fill="none" stroke={G.ink} strokeWidth={4 * u} strokeDasharray={900} strokeDashoffset={900 * (1 - s)} />
      </svg>
      <div style={{ position: "absolute", left: W * 0.22 - 60 * u, top: H * 0.68, ...pop(t, splitAt + 0.4, u) }}><Tile icon="alert" u={u} size={120} style={{ opacity: 0.45 }} /></div>
      <div style={{ position: "absolute", left: W * 0.78 - 60 * u, top: H * 0.68, ...pop(t, splitAt + 0.55, u) }}><Tile icon="check" u={u} size={120} on /></div>
    </>);
  }}</Panel>
);

// ── 15  compared with businesses like yours: You vs typical, mini bars (example) ─────────────────────────────────
export const VCompare: React.FC<{ rows: { label: string; you: number; typ: number; at: number }[] } & PP> = ({ rows, ...pp }) => (
  <Panel size={[600, 450]} {...pp} eyebrow="You vs businesses like yours · example">{(W, H, u, t) => (
    <div style={{ display: "flex", flexDirection: "column", gap: 44 * u, paddingTop: 10 * u }}>
      <div style={{ display: "flex", gap: 26 * u, ...pop(t, 0, u) }}>
        {[["You", G.ink], ["Typical", G.dim]].map(([l, c]) => <div key={l} style={{ display: "flex", alignItems: "center", gap: 10 * u }}><div style={{ width: 22 * u, height: 22 * u, borderRadius: 6 * u, background: c }} /><span style={{ ...font(26 * u, 600, G.sub) }}>{l}</span></div>)}
      </div>
      {rows.map((r, i) => { const g = p01(t, r.at, 0.8); const a = i === 0 ? 0 : r.at; return (
        <div key={i} style={{ ...pop(t, a, u) }}>
          <div style={{ ...font(34 * u, 700), marginBottom: 16 * u }}>{r.label}</div>
          {[[r.you, G.ink], [r.typ, G.dim]].map(([v, c], k) => <div key={k} style={{ height: 34 * u, borderRadius: 8 * u, background: "rgba(255,255,255,0.05)", marginBottom: 10 * u }}>
            <div style={{ height: "100%", width: `${(v as number) * 100 * g}%`, borderRadius: 8 * u, background: c as string }} /></div>)}
        </div>); })}
    </div>)}</Panel>
);

// ── 16  by hand: a pencil filling a little sheet ──────────────────────────────────────────────────────────────────
export const VByHand: React.FC<{ at?: number } & PP> = ({ at, ...pp }) => (
  <Panel size={[560, 400]} {...pp} eyebrow="Level 3, starting this week">{(W, H, u, t) => {
    const cols = 5, rows = 5, cw = W / cols, rh = (H - 80 * u) / rows; const k = t / 0.18;
    return (<>
      <div style={{ position: "absolute", left: 0, top: 0, width: W, height: rh * rows, borderRadius: 12 * u, border: `${1.5 * u}px solid ${G.edge}`, background: G.card, overflow: "hidden" }}>
        {Array.from({ length: rows * cols }).map((_, i) => { const r = Math.floor(i / cols), c = i % cols; const on = k > i;
          return <div key={i} style={{ position: "absolute", left: c * cw + 14 * u, top: r * rh + rh / 2 - 5 * u, height: 10 * u, borderRadius: 5 * u, width: (cw - 28 * u) * (on ? [0.8, 0.6, 0.9, 0.5, 0.7][(i * 3) % 5] : 0),
            background: r === 0 ? G.ink : "rgba(255,255,255,0.2)" }} />; })}
      </div>
      {(() => { const i = Math.min(rows * cols - 1, Math.floor(k)); const r = Math.floor(i / cols), c = i % cols; return (
        <div style={{ position: "absolute", left: c * cw + cw * 0.6, top: r * rh - 20 * u }}><Ico n="pencil" s={56 * u} /></div>); })()}
      <div style={{ position: "absolute", left: 0, bottom: 0, ...font(54 * u, 700) }}>By hand</div>
    </>);
  }}</Panel>
);

// ── 17  it works: you pull ahead of the competition inside a month (mini line chart) ─────────────────────────────
export const VAhead: React.FC<{ worksAt: number; aheadAt: number } & PP> = ({ worksAt, aheadAt, ...pp }) => (
  <Panel size={[620, 400]} {...pp} eyebrow="Not glamorous. It works.">{(W, H, u, t) => {
    const g = p01(t, worksAt, 1.6); const ch = H * 0.8; const n = 30;
    const you = (i: number) => 0.3 + 0.55 * Math.pow(i / (n - 1), 1.3); const them = (i: number) => 0.34 + 0.04 * Math.sin(i * 0.7);
    const pts = (f: (i: number) => number) => Array.from({ length: n }).map((_, i) => `${(i / (n - 1)) * W},${ch - f(i) * ch}`).join(" ");
    const L = W * 2;
    return (<>
      <svg width={W} height={ch} style={{ position: "absolute", left: 0, top: 0 }}>
        <polyline points={pts(them)} fill="none" stroke={G.dim} strokeWidth={4 * u} strokeDasharray={L} strokeDashoffset={L * (1 - g)} />
        <polyline points={pts(you)} fill="none" stroke={G.ink} strokeWidth={6 * u} strokeDasharray={L} strokeDashoffset={L * (1 - g)} />
        <line x1={W * 0.98} y1={0} x2={W * 0.98} y2={ch} stroke={C.purple} strokeWidth={2 * u} opacity={p01(t, aheadAt, 0.3)} />
      </svg>
      <div style={{ position: "absolute", right: 0, top: ch * 0.02, ...font(30 * u, 700), textAlign: "right", ...pop(t, aheadAt, u) }}>You</div>
      <div style={{ position: "absolute", right: 0, top: ch - 0.42 * ch, ...font(26 * u, 600, G.sub), textAlign: "right", opacity: g }}>Most competitors</div>
      <div style={{ position: "absolute", left: 0, bottom: 0, ...caps(22 * u), opacity: g }}>Week 1</div>
      <div style={{ position: "absolute", right: 0, bottom: 0, ...caps(22 * u, G.ink), ...pop(t, aheadAt, u) }}>Under a month</div>
    </>);
  }}</Panel>
);

// ── 18  option A: hire → report → two weeks → maybe ─────────────────────────────────────────────────────────────
export const VSlow: React.FC<{ steps: { icon: string; label: string; at: number }[]; maybeAt: number } & PP> = ({ steps, maybeAt, ...pp }) => (
  <Panel size={[580, 500]} {...pp} eyebrow="Option A">{(W, H, u, t) => (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 * u }}>
      {steps.map((s, i) => (
        <React.Fragment key={i}>
          <div style={{ display: "flex", alignItems: "center", gap: 22 * u, ...pop(t, i === 0 ? 0 : s.at, u) }}><Tile icon={s.icon} u={u} size={80} /><div style={{ ...font(36 * u, 700) }}>{s.label}</div></div>
          {i < steps.length - 1 && <div style={{ width: 3 * u, height: 22 * u, marginLeft: 38 * u, background: G.dim, opacity: p01(t, steps[i + 1].at - 0.2, 0.2) }} />}
        </React.Fragment>))}
      <div style={{ ...font(40 * u, 700, G.sub), marginLeft: 102 * u, ...pop(t, maybeAt, u) }}>…if at all</div>
    </div>)}</Panel>
);

// ── 19  not handing it to a mindless machine: the machine card crossed, you hold the approve button ───────────
export const VMachine: React.FC<{ crossAt: number } & PP> = ({ crossAt, ...pp }) => (
  <Panel size={[560, 380]} {...pp} eyebrow="Not the other way around">{(W, H, u, t) => {
    const x = p01(t, crossAt, 0.3);
    return (<div style={{ display: "flex", justifyContent: "space-around", alignItems: "center", height: H }}>
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", ...pop(t, 0, u) }}>
        <div style={{ position: "relative" }}><Tile icon="person" u={u} size={150} on /></div><Label u={u} c={G.ink} s={32}>You approve</Label></div>
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", opacity: 1 - 0.5 * x, ...pop(t, 0.12, u) }}>
        <div style={{ position: "relative" }}><Tile icon="cpu" u={u} size={150} /><Strike p={x} u={u} /></div><Label u={u} s={32}>Runs your business</Label></div>
    </div>);
  }}</Panel>
);

// ── 20  not more reports, not more software → better decisions, faster ─────────────────────────────────────────
export const VNotMore: React.FC<{ items: { icon: string; label: string; at: number; strikeAt: number }[]; winAt: number } & PP> = ({ items, winAt, ...pp }) => (
  <Panel size={[600, 440]} {...pp} eyebrow="What every owner wants">{(W, H, u, t) => (
    <div style={{ display: "flex", flexDirection: "column", gap: 22 * u }}>
      {items.map((it, i) => (
        <div key={i} style={{ position: "relative", display: "flex", alignItems: "center", gap: 22 * u, opacity: 1 - 0.5 * p01(t, it.strikeAt, 0.3), ...pop(t, i === 0 ? 0 : it.at, u) }}>
          <Tile icon={it.icon} u={u} size={80} /><div style={{ position: "relative", ...font(40 * u, 700) }}>{it.label}<Strike p={p01(t, it.strikeAt, 0.3)} u={u} /></div></div>))}
      <div style={{ display: "flex", alignItems: "center", gap: 22 * u, background: C.white, borderRadius: 16 * u, padding: `${18 * u}px ${22 * u}px`, marginTop: 12 * u, ...pop(t, winAt, u) }}>
        <Ico n="bolt" s={56 * u} c={C.black} /><div style={{ ...font(38 * u, 700, C.black) }}>Better decisions, faster</div></div>
    </div>)}</Panel>
);

// ── 21  the framework link: a browser bar typing the address ─────────────────────────────────────────────────────
export const VBrowser: React.FC<{ url: string; typeAt: number } & PP> = ({ url, typeAt, ...pp }) => (
  <Panel size={[640, 240]} {...pp} eyebrow="The framework">{(W, H, u, t) => {
    const n = Math.round(url.length * p01(t, typeAt, 0.8));
    return (<div style={{ borderRadius: 14 * u, background: G.card, border: `${1.5 * u}px solid ${G.edge}`, overflow: "hidden" }}>
      <div style={{ display: "flex", gap: 10 * u, padding: `${14 * u}px ${18 * u}px`, borderBottom: `${1.5 * u}px solid ${G.edge}` }}>
        {[0, 1, 2].map((i) => <div key={i} style={{ width: 14 * u, height: 14 * u, borderRadius: 99, background: G.dim }} />)}</div>
      <div style={{ padding: `${24 * u}px ${22 * u}px`, display: "flex", alignItems: "center", gap: 14 * u }}>
        <Ico n="search" s={36 * u} c={G.sub} />
        <div style={{ ...font(44 * u, 700) }}>{url.slice(0, n)}<span style={{ opacity: Math.floor(t * 2.5) % 2 ? 0 : 1 }}>|</span></div></div>
    </div>);
  }}</Panel>
);
