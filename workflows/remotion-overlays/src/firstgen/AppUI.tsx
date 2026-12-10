// Animated recreations of the FirstGen product renders on firstgen.dev (the same windows the site shows as stills:
// "Set up your site", "Your dashboard", "Your dashboard · Leads", the new-lead text, "Change your site") — so every
// visual MOVES (round-2 note: no still images). Geist (the product's font, self-hosted copies from firstgen-website),
// colours sampled from the site renders: title bar #231f23, white body, stone bars #d6d3d1, bubble #e9e9eb, purple
// #8913eb. Sample data only (demo names, 555 numbers), as on the site.
import React from "react";
import { AbsoluteFill, continueRender, delayRender, Easing, Img, interpolate, staticFile } from "remotion";
import { useClock, useInOut } from "./ui";
import { C } from "./brand";

export const GEIST = "GeistFG";
let geistLoaded = false;
export const loadGeist = () => {
  if (geistLoaded || typeof document === "undefined") return;
  geistLoaded = true;
  const h = delayRender("Geist");
  Promise.all([400, 500, 600, 700].map((w) => new FontFace(GEIST, `url(${staticFile(`firstgen/geist/geist-${w}-normal.woff2`)}) format("woff2")`,
    { weight: String(w) }).load().then((f) => document.fonts.add(f)))).then(() => continueRender(h)).catch(() => continueRender(h));
};

export const K = { bar: "#231f23", ink: "#262626", muted: "#737373", line: "#e7e5e4", stone: "#d6d3d1", bubble: "#e9e9eb", purple: "#8913eb", green: "#16a34a" };
export const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ease = Easing.bezier(0.22, 1, 0.36, 1);
export const p01 = (t: number, a: number, d: number) => interpolate(t, [a, a + d], [0, 1], { ...clamp, easing: ease });
export const font = (size: number, weight = 500, color = K.ink): React.CSSProperties => ({ fontFamily: GEIST, fontSize: size, fontWeight: weight, color, lineHeight: 1.3 });

// ── frame: the box (fractions of the frame), contents authored at a design width and scaled to fit ─────────────
export type Box = { x: number; y: number; w: number; h?: number };
// cam (round 6): keyframes [t, cx, cy, z] in DESIGN px — that point sits at the centre of the clip viewport, at z× the
// box scale; eased between keys. Lets a big window/phone show only the part being talked about, and keep drifting.
export type Cam = [number, number, number, number][];
export const camAt = (cam: Cam, t: number) => {
  if (t <= cam[0][0]) return cam[0].slice(1) as [number, number, number];
  for (let i = 0; i < cam.length - 1; i++) {
    const [ta, ...a] = cam[i], [tb, ...b] = cam[i + 1];
    if (t <= tb) { const k = Easing.bezier(0.45, 0, 0.25, 1)((t - ta) / Math.max(1e-3, tb - ta)); return a.map((v, j) => v + (b[j] - v) * k) as [number, number, number]; }
  }
  return cam[cam.length - 1].slice(1) as [number, number, number];
};
export const Frame: React.FC<{ box: Box; designW: number; designH: number; children: React.ReactNode; shadow?: boolean;
  clip?: { x: number; y: number; w: number; h: number }; cam?: Cam }> = ({ box, designW, designH, children, shadow = true, clip, cam }) => {
  loadGeist();
  const { t, width, height, u } = useClock();
  const io = useInOut(0, true);
  const W0 = box.w * width; let s = W0 / designW; let L = box.x * width, T = box.y * height;
  if (cam && clip) {
    const [cx, cy, z] = camAt(cam, t); s = s * z;
    L = clip.x * width + clip.w * width / 2 - cx * s; T = clip.y * height + clip.h * height / 2 - cy * s;
  }
  const W = designW * s;
  const inner = (
      <div style={{ position: "absolute", left: L - (clip ? clip.x * width : 0), top: T - (clip ? clip.y * height : 0), width: W, height: designH * s, ...(clip ? {} : io) }}>
        <div style={{ width: designW, height: designH, transform: `scale(${s})`, transformOrigin: "0 0",
          filter: shadow ? `drop-shadow(0 ${14 / s * u}px ${30 / s * u}px rgba(0,0,0,0.28))` : undefined }}>{children}</div>
      </div>);
  return (
    <AbsoluteFill>
      {clip ? <div style={{ position: "absolute", left: clip.x * width, top: clip.y * height, width: clip.w * width, height: clip.h * height, overflow: "hidden",
        borderRadius: 18 * u, ...io }}>{inner}</div> : inner}
    </AbsoluteFill>
  );
};

export const Win: React.FC<{ title: string; w: number; h: number; children: React.ReactNode }> = ({ title, w, h, children }) => (
  <div style={{ width: w, height: h, borderRadius: 12, overflow: "hidden", background: "#fff", border: `1px solid ${K.line}` }}>
    <div style={{ height: 34, background: K.bar, display: "flex", alignItems: "center", padding: "0 12px", gap: 7 }}>
      {["#ff5f57", "#febc2e", "#28c840"].map((c) => <div key={c} style={{ width: 10, height: 10, borderRadius: 9, background: c }} />)}
      <div style={{ ...font(13, 500, "#fff"), marginLeft: 8, flex: 1 }}>{title}</div>
      <Img src={staticFile("firstgen/mark-lilac.svg")} style={{ height: 14 }} />
    </div>
    <div style={{ height: h - 34, position: "relative" }}>{children}</div>
  </div>
);

// cursor: keyframes [t, x, y] in design px; clicks at times → press + ripple
export const Cursor: React.FC<{ t: number; path: [number, number, number][]; clicks?: number[] }> = ({ t, path, clicks = [] }) => {
  if (!path.length || t < path[0][0]) return null;
  let x = path[path.length - 1][1], y = path[path.length - 1][2];
  for (let i = 0; i < path.length - 1; i++) {
    const [ta, xa, ya] = path[i], [tb, xb, yb] = path[i + 1];
    if (t >= ta && t <= tb) { const k = Easing.bezier(0.45, 0, 0.2, 1)((t - ta) / Math.max(1e-3, tb - ta)); x = xa + (xb - xa) * k; y = ya + (yb - ya) * k; break; }
  }
  const c = clicks.find((ct) => t >= ct && t < ct + 0.45);
  const press = c !== undefined ? 1 - 0.12 * Math.sin(Math.min(1, (t - c) / 0.18) * Math.PI) : 1;
  const rip = c !== undefined ? (t - c) / 0.45 : 0;
  return (
    <div style={{ position: "absolute", left: x, top: y, pointerEvents: "none", zIndex: 10 }}>
      {c !== undefined && <div style={{ position: "absolute", left: -18 * rip - 4, top: -18 * rip - 4, width: 36 * rip + 8, height: 36 * rip + 8,
        borderRadius: 99, border: `2px solid ${K.purple}`, opacity: 1 - rip }} />}
      <svg width={22} height={26} viewBox="0 0 22 26" style={{ transform: `scale(${press})`, transformOrigin: "0 0", filter: "drop-shadow(0 2px 3px rgba(0,0,0,.35))" }}>
        <path d="M2 2 L2 21 L7 16 L10.5 24 L13.5 22.7 L10 15 L17 15 Z" fill="#111" stroke="#fff" strokeWidth={1.6} strokeLinejoin="round" />
      </svg>
    </div>
  );
};

export const Check: React.FC<{ on: number }> = ({ on }) => (
  <div style={{ width: 18, height: 18, borderRadius: 99, flexShrink: 0, border: on > 0.5 ? "none" : `1.5px solid ${K.stone}`,
    background: on > 0.5 ? K.green : "transparent", display: "flex", alignItems: "center", justifyContent: "center", transform: `scale(${0.6 + 0.4 * Math.min(1, on * 1.4)})` }}>
    {on > 0.5 && <svg width={11} height={11} viewBox="0 0 12 12"><path d="M2.5 6.2 L5 8.6 L9.6 3.6" stroke="#fff" strokeWidth={2} fill="none" strokeLinecap="round" /></svg>}
  </div>
);

// ── 1. Set up your site: checklist ticks, progress fills, cursor clicks "Approve & go live" ─────────────────────
export const Setup: React.FC<{ box: Box; clickAt?: number; size?: [number, number]; cam?: Cam; clip?: Box & { h: number } }> = ({ box, clickAt, size = [470, 452], cam, clip }) => {
  const [SW_, SH_] = size;
  const rowPad = SH_ < 452 ? 8 : 11;
  const { t, total } = useClock();
  const items = ["Your business details", "Your services", "Photos and logo", "Business hours", "Cell for lead texts", "Typical job value"];
  const ca = clickAt ?? total * 0.78;
  const tick = (i: number) => p01(t, 0.15 + i * (ca * 0.62 - 0.15) / items.length, 0.18);
  const done = items.reduce((a, _, i) => a + (tick(i) > 0.5 ? 1 : 0), 0);
  const prog = interpolate(t, [0.1, ca * 0.66], [0.55, 1], { ...clamp, easing: ease });
  const pressed = t >= ca && t < ca + 0.2;
  const after = t >= ca + 0.12;
  return (
    <Frame box={box} designW={SW_} designH={SH_} cam={cam} clip={clip}>
      <Win title="Set up your site" w={SW_} h={SH_}>
        <div style={{ padding: "16px 18px 0" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div style={font(16, 600)}>A few quick questions</div>
            <div style={{ ...font(12, 500, K.muted), border: `1px solid ${K.line}`, borderRadius: 99, padding: "2px 9px" }}>{Math.max(4, done)} of 6</div>
          </div>
          <div style={{ height: 5, background: K.line, borderRadius: 9, marginTop: 12 }}><div style={{ width: `${prog * 100}%`, height: 5, background: K.purple, borderRadius: 9 }} /></div>
        </div>
        {items.map((it, i) => (
          <div key={it} style={{ display: "flex", gap: 12, alignItems: "center", padding: `${rowPad}px 18px`, borderTop: `1px solid ${K.line}`, marginTop: i === 0 ? 14 : 0 }}>
            <Check on={tick(i)} /><div style={font(14, 500, tick(i) > 0.5 ? K.ink : K.muted)}>{it}</div>
          </div>
        ))}
        <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 58, borderTop: `1px solid ${K.line}`, display: "flex", alignItems: "center",
          justifyContent: "space-between", padding: "0 16px" }}>
          <div style={font(12, 400, K.muted)}>Only what you confirm goes on your site</div>
          <div style={{ ...font(13, 600, "#fff"), background: after ? K.green : K.bar, borderRadius: 99, padding: "8px 15px", transform: `scale(${pressed ? 0.94 : 1})`,
            display: "flex", gap: 6, alignItems: "center" }}>{after && <svg width={12} height={12} viewBox="0 0 12 12"><path d="M2.5 6.2 L5 8.6 L9.6 3.6" stroke="#fff" strokeWidth={2} fill="none" strokeLinecap="round" /></svg>}Approve &amp; go live</div>
        </div>
        <Cursor t={t} path={[[ca * 0.55, SW_, SH_ - 22], [ca, SW_ - 75, SH_ - 32], [ca + 1, SW_ - 75, SH_ - 32]]} clicks={[ca]} />
      </Win>
    </Frame>
  );
};

// ── 2. Your dashboard: tiles count up, bars grow, activity rows slide in ─────────────────────────────────────────
export type Activity = { who: string; what: string; src: string; when: string; kind: string };
export const Dash: React.FC<{ box: Box; rows: Activity[] }> = ({ box, rows }) => {
  const { t } = useClock();
  const tiles: [string, number, string][] = [["Visits", 1284, "+18%"], ["Calls", 37, "+9"], ["Forms", 22, "+6"]];
  const bars = [30, 38, 34, 46, 44, 52, 47, 58, 56, 63, 62, 70, 68, 100];
  const k = p01(t, 0.1, 1.1);
  return (
    <Frame box={box} designW={500} designH={600}>
      <Win title="Your dashboard" w={500} h={600}>
        <div style={{ padding: "14px 16px", display: "flex", justifyContent: "space-between" }}>
          <div style={font(13, 600)}>This month</div>
          <div style={{ ...font(12, 500, K.muted), display: "flex", gap: 6, alignItems: "center" }}><div style={{ width: 7, height: 7, borderRadius: 9, background: K.green }} />Example</div>
        </div>
        <div style={{ display: "flex", gap: 10, padding: "0 16px" }}>
          {tiles.map(([l, v, d]) => (
            <div key={l} style={{ flex: 1, border: `1px solid ${K.line}`, borderRadius: 10, padding: "10px 12px" }}>
              <div style={font(12, 500, K.muted)}>{l}</div>
              <div style={{ ...font(24, 600), marginTop: 4 }}>{Math.round(v * k).toLocaleString("en-US")}</div>
              <div style={font(11, 500, K.green)}>{d}</div>
            </div>
          ))}
        </div>
        <div style={{ padding: "16px 16px 6px", display: "flex", justifyContent: "space-between" }}>
          <div style={font(12, 600)}>Visits, last 14 days</div><div style={font(11, 500, K.muted)}>Daily</div>
        </div>
        <div style={{ height: 96, display: "flex", alignItems: "flex-end", gap: 6, padding: "0 16px" }}>
          {bars.map((b, i) => { const g = p01(t, 0.15 + i * 0.05, 0.5); return <div key={i} style={{ flex: 1, height: b * 0.9 * g, background: i === bars.length - 1 ? K.purple : K.stone, borderRadius: 2 }} />; })}
        </div>
        <div style={{ marginTop: 14 }}>
          {rows.map((r, i) => { const a = p01(t, 0.9 + i * 0.35, 0.35); return (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: 12, padding: "10px 16px", borderTop: `1px solid ${K.line}`, opacity: a, transform: `translateY(${(1 - a) * 10}px)` }}>
              <div style={{ width: 28, height: 28, borderRadius: 99, border: `1px solid ${K.line}`, display: "flex", alignItems: "center", justifyContent: "center", ...font(12, 600) }}>{r.who[0]}</div>
              <div style={{ flex: 1 }}><div style={font(13, 600)}>{r.what}</div><div style={font(11, 500, K.muted)}>{r.src} · {r.when}</div></div>
              <div style={font(12, 500)}>{r.kind}</div>
            </div>); })}
        </div>
      </Win>
    </Frame>
  );
};

// ── 3. Leads table: rows already there, new ones slide in at the top ("Came from" = where they found you) ───────
export type Lead = { name: string; what: string; status: string; from: string; job?: string };
export const Leads: React.FC<{ box: Box; rows: Lead[]; incoming: { at: number; row: Lead }[]; tall?: boolean; size?: [number, number]; zoomAt?: number; cam?: Cam; clip?: Box & { h: number } }> = ({ box, rows, incoming, tall = false, size, zoomAt, cam, clip }) => {
  const { t } = useClock();
  const arrived = incoming.filter((r) => t >= r.at);
  const LW = size ? size[0] : 760, H = size ? size[1] : tall ? 560 : 460, rowH = 46;
  const zk = zoomAt !== undefined ? 1 + 0.2 * p01(t, zoomAt, 0.8) : 1;   // round 5: push in on the new lead as it lands
  const shift = arrived.reduce((a, r) => a + p01(t, r.at, 0.4), 0);
  const all = [...[...arrived].reverse().map((r) => ({ ...r.row, _at: r.at })), ...rows.map((r) => ({ ...r, _at: -1 }))];
  return (
    <Frame box={box} designW={LW} designH={H} cam={cam} clip={clip}>
      <Win title="Your dashboard · Leads" w={LW} h={H}>
        <div style={{ transform: `scale(${zk})`, transformOrigin: "0% 0%", height: H - 34 }}>
        <div style={{ display: "grid", gridTemplateColumns: "2.3fr 1.1fr 1.3fr 0.6fr", padding: "10px 18px", borderBottom: `1px solid ${K.line}`, ...font(11, 500, K.muted) }}>
          <div>Name</div><div>Status</div><div>Came from</div><div style={{ textAlign: "right" }}>Job</div>
        </div>
        <div style={{ position: "relative", height: H - 34 - 36, overflow: "hidden" }}>
          <div style={{ transform: `translateY(${(shift - arrived.length) * rowH}px)` }}>
            {all.map((r, i) => { const fresh = r._at >= 0 ? 1 - p01(t, r._at + 0.5, 1.4) : 0; const a = r._at >= 0 ? p01(t, r._at, 0.4) : 1; return (
              <div key={i} style={{ display: "grid", gridTemplateColumns: "2.3fr 1.1fr 1.3fr 0.6fr", alignItems: "center", height: rowH, padding: "0 18px",
                borderBottom: `1px solid ${K.line}`, background: `rgba(137,19,235,${0.07 * fresh})`, opacity: a }}>
                <div><div style={font(13, 600)}>{r.name}</div><div style={font(11, 400, K.muted)}>{r.what}</div></div>
                <div style={{ display: "flex", alignItems: "center", gap: 6, ...font(12, 500) }}><div style={{ width: 7, height: 7, borderRadius: 9,
                  background: r.status === "New" ? K.purple : r.status === "Won" ? K.green : K.stone }} />{r.status}</div>
                <div style={font(12, 500)}>{r.from}</div>
                <div style={{ ...font(12, 600), textAlign: "right" }}>{r.job ?? "—"}</div>
              </div>); })}
          </div>
        </div>
        </div>
      </Win>
    </Frame>
  );
};

// ── 4. A text message coming in on a phone ───────────────────────────────────────────────────────────────────────
export const Sms: React.FC<{ box: Box; lines: string[]; link?: string; at?: number; time?: string }> = ({ box, lines, link, at = 0.45, time = "Today 2:14 PM" }) => {
  const { t } = useClock();
  const typing = t >= at - 0.4 && t < at;
  const a = p01(t, at, 0.35);
  return (
    <Frame box={box} designW={300} designH={420}>
      <div style={{ width: 300, height: 420, borderRadius: 44, background: "#111", padding: 9 }}>
        <div style={{ width: 282, height: 402, borderRadius: 36, background: "#fff", overflow: "hidden", position: "relative" }}>
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center", paddingTop: 26, borderBottom: `1px solid ${K.line}`, paddingBottom: 12 }}>
            <div style={{ width: 42, height: 42, borderRadius: 99, background: "#231f23", display: "flex", alignItems: "center", justifyContent: "center" }}>
              <Img src={staticFile("firstgen/mark-white.svg")} style={{ height: 20 }} /></div>
            <div style={{ ...font(14, 600), marginTop: 6 }}>FirstGen</div>
            <div style={font(11, 400, K.muted)}>Text Message · {time}</div>
          </div>
          <div style={{ position: "absolute", left: 12, right: 12, bottom: 18 }}>
            {typing && <div style={{ background: K.bubble, borderRadius: 16, padding: "10px 14px", width: 54, display: "flex", gap: 5 }}>
              {[0, 1, 2].map((i) => <div key={i} style={{ width: 7, height: 7, borderRadius: 9, background: "#8e8e93", opacity: 0.4 + 0.6 * Math.abs(Math.sin((t * 6) + i)) }} />)}</div>}
            {t >= at && <div style={{ background: K.bubble, borderRadius: 18, padding: "10px 13px", opacity: a, transform: `translateY(${(1 - a) * 14}px) scale(${0.96 + 0.04 * a})`, transformOrigin: "0 100%" }}>
              {lines.map((l, i) => <div key={i} style={font(14, 400, "#111")}>{l}</div>)}
              {link && <div style={{ ...font(13, 400, "#0a66d8"), textDecoration: "underline", wordBreak: "break-all", marginTop: 2 }}>{link}</div>}
            </div>}
          </div>
        </div>
      </div>
    </Frame>
  );
};

// ── 5. Change your site: the request types in, the reply ticks, cursor clicks Publish ──────────────────────────
export const Editor: React.FC<{ box: Box; request?: string; changes?: string[]; typeAt?: number }> = ({ box, request, changes, typeAt = 0.3 }) => {
  const { t, total } = useClock();
  const req = request ?? "Put this photo first and add deck staining to our services";
  const n = Math.round(interpolate(t, [typeAt, typeAt + req.length * 0.045], [0, req.length], clamp));
  const tr = typeAt + req.length * 0.045 + 0.35;
  const pub = Math.min(total - 0.6, tr + 1.6);
  return (
    <Frame box={box} designW={466} designH={506}>
      <Win title="Change your site" w={466} h={506}>
        <div style={{ padding: 16 }}>
          <div style={{ marginLeft: 60, background: K.bar, borderRadius: 14, padding: "10px 13px", minHeight: 40, opacity: t >= typeAt - 0.2 ? 1 : 0 }}>
            <div style={font(13, 400, "#fff")}>{req.slice(0, n)}{n < req.length && t > typeAt ? "▍" : ""}</div></div>
          {t >= tr && <div style={{ marginTop: 12, marginRight: 70, background: "#f5f5f4", borderRadius: 14, padding: "10px 13px", opacity: p01(t, tr, 0.3) }}>
            <div style={font(13, 500)}>Done. Check the draft, then publish.</div>
            {(changes ?? ["Photo moved to the top", "New service: Deck staining"]).map((x, i) => (
              <div key={x} style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 6, opacity: p01(t, tr + 0.3 + i * 0.3, 0.25) }}><Check on={p01(t, tr + 0.3 + i * 0.3, 0.25)} /><div style={font(12, 500, K.muted)}>{x}</div></div>))}
          </div>}
        </div>
        <div style={{ position: "absolute", left: 0, right: 0, bottom: 46, height: 48, borderTop: `1px solid ${K.line}`, display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 14px" }}>
          <div style={font(12, 500, K.muted)}>{t >= tr ? "Draft · 2 changes" : "Draft"}</div>
          <div style={{ display: "flex", gap: 8 }}>
            <div style={{ ...font(12, 500), border: `1px solid ${K.line}`, borderRadius: 99, padding: "5px 12px" }}>Undo</div>
            <div style={{ ...font(12, 600, "#fff"), background: t >= pub + 0.1 ? K.green : K.purple, borderRadius: 99, padding: "5px 13px", transform: `scale(${t >= pub && t < pub + 0.2 ? 0.93 : 1})` }}>{t >= pub + 0.1 ? "Published" : "Publish"}</div>
          </div>
        </div>
        <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 46, borderTop: `1px solid ${K.line}`, display: "flex", alignItems: "center", padding: "0 14px", ...font(12, 400, K.muted) }}>What should change?</div>
        <Cursor t={t} path={[[tr + 0.6, 470, 380], [pub, 415, 427], [pub + 2, 415, 427]]} clicks={[pub]} />
      </Win>
    </Frame>
  );
};

// ── 6. "Ask FirstGen": a clean curved arrow draws on (stroke = the button's border weight, head aligned to the curve's
//       end tangent, stopping just short of the button), THEN the button pops in bottom-right ──────────────────────
export const AskButton: React.FC<{ at?: number }> = ({ at = 0.15 }) => {
  loadGeist();
  const { t, u, width, height } = useClock();
  const io = useInOut(0, true);
  const SW = 3.5 * u;                                                     // arrow stroke = the button's border
  const draw = p01(t, at, 0.7);
  const pop = interpolate(t, [at + 0.75, at + 1.05, at + 1.2], [0, 1.06, 1], { ...clamp, easing: Easing.bezier(0.34, 1.56, 0.64, 1) });
  const bw = 330 * u, bh = 64 * u, right = 64 * u, bottom = 64 * u;
  const bx0 = width - right - bw, by0 = height - bottom - bh;              // button's left edge, top edge
  const E = { x: bx0 + 70 * u, y: by0 - 20 * u };                           // arrow tip: just short of the button's top
  const S = { x: E.x - 220 * u, y: E.y - 230 * u };                         // start: up and to the left, clear of the captions
  const Cp = { x: E.x - 10 * u, y: S.y + 10 * u };                          // control: runs right, then curves down into the button
  const ang = Math.atan2(E.y - Cp.y, E.x - Cp.x);                          // end tangent
  const hl = 22 * u, hs = 0.5;                                              // head length, half-angle (rad)
  const h1 = { x: E.x - hl * Math.cos(ang - hs), y: E.y - hl * Math.sin(ang - hs) }, h2 = { x: E.x - hl * Math.cos(ang + hs), y: E.y - hl * Math.sin(ang + hs) };
  const shadow = { filter: `drop-shadow(0 ${2 * u}px ${6 * u}px rgba(0,0,0,.45))` };
  return (
    <AbsoluteFill style={{ opacity: io.opacity }}>
      <svg width={width} height={height} style={{ position: "absolute", inset: 0 }}>
        <path d={`M ${S.x} ${S.y} Q ${Cp.x} ${Cp.y} ${E.x} ${E.y}`} stroke="#fff" strokeWidth={SW} fill="none" strokeLinecap="round"
          pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw} style={shadow} />
        <path d={`M ${h1.x} ${h1.y} L ${E.x} ${E.y} L ${h2.x} ${h2.y}`} stroke="#fff" strokeWidth={SW} fill="none" strokeLinecap="round"
          strokeLinejoin="round" style={{ ...shadow, opacity: draw >= 0.98 ? 1 : 0 }} />
      </svg>
      <div style={{ position: "absolute", right, bottom, width: bw, height: bh, transform: `scale(${pop})`, transformOrigin: "50% 50%", opacity: Math.min(1, pop * 3),
        background: "#0a0a0a", borderRadius: 999, display: "flex", alignItems: "center", justifyContent: "center", gap: 12 * u,
        boxShadow: `0 ${10 * u}px ${30 * u}px rgba(0,0,0,0.35)`, border: `${SW}px solid #fff`, boxSizing: "border-box" }}>
        <Img src={staticFile("firstgen/mark-white.svg")} style={{ height: 24 * u }} />
        <div style={{ fontFamily: GEIST, fontWeight: 600, fontSize: 26 * u, color: "#fff" }}>Ask FirstGen</div>
      </div>
    </AbsoluteFill>
  );
};

// ── 7. Full-screen leads (explainer): branded ground, the table large, leads arriving ──────────────────────────
export const LeadsFull: React.FC<{ rows: Lead[]; incoming: { at: number; row: Lead }[] }> = ({ rows, incoming }) => {
  loadGeist();
  const { u, width, t, total } = useClock();
  const io = useInOut(0, true);
  const push = 1 + 0.035 * interpolate(t, [0, total], [0, 1], clamp);    // slow continuous push: never a held frame
  return (
    <AbsoluteFill style={{ background: C.light, opacity: io.opacity, transform: `scale(${push})`, transformOrigin: "50% 45%" }}>
      <div style={{ position: "absolute", left: 0.2 * width, top: 50 * u, display: "flex", alignItems: "center", gap: 18 * u }}>
        <Img src={staticFile("firstgen/lockup-black.svg")} style={{ height: 30 * u }} />
        <div style={{ width: 3 * u, height: 26 * u, background: C.purple }} />
        <div style={{ fontFamily: GEIST, fontWeight: 500, fontSize: 24 * u, color: "#52525b" }}>Every lead, and where it came from</div>
      </div>
      <Leads box={{ x: 0.2, y: 0.14, w: 0.6 }} rows={rows} incoming={incoming} tall />
    </AbsoluteFill>
  );
};
