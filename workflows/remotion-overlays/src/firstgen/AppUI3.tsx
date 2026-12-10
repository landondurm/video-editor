// Round-4 test (cleaning H1, two layouts). Version A: a full-width product STAGE on the top half (1080×960 of the
// 1080×1920 frame), Brent tight on the bottom half. Version B: one fixed PANEL (same size and spot for every overlay).
// Each stage item is one idea, held 2–3 s, eased in/out.
import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, OffthreadVideo, staticFile } from "remotion";
import { useClock, useInOut } from "./ui";
import { clamp, font, K, loadGeist, p01 } from "./AppUI";

const ease = Easing.bezier(0.22, 1, 0.36, 1);
const typed = (s: string, t: number, a: number, cps = 18) => s.slice(0, Math.max(0, Math.min(s.length, Math.floor((t - a) * cps))));

// the stage: the top half, design 540×480 scaled ×(width/540); content fades/rises in, fades out
const Stage: React.FC<{ children: React.ReactNode; bg?: string }> = ({ children, bg = "#f4f4f5" }) => {
  loadGeist();
  const { width } = useClock();
  const io = useInOut(0, true);
  const s = width / 540;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: 0, top: 0, width, height: width * 480 / 540, overflow: "hidden", background: bg, opacity: io.opacity }}>
        <div style={{ width: 540, height: 480, transform: `scale(${s})`, transformOrigin: "0 0", position: "relative" }}>{children}</div>
      </div>
    </AbsoluteFill>
  );
};

// A1+A2 — "Homeowners look you up before they ever call, and if they find nothing" — search, results, the first has NO website
export const TopSearch: React.FC<{ query: string; results: { name: string; v: number; n: number; kind: string }[]; noSiteAt: number }> = ({ query, results, noSiteAt }) => {
  const { t } = useClock();
  const ra = 0.2 + query.length / 18 + 0.15;
  const ns = p01(t, noSiteAt, 0.35);
  return (
    <Stage bg="#ffffff">
      <div style={{ padding: "26px 28px 10px" }}>
        <div style={{ border: `1px solid ${K.line}`, borderRadius: 99, padding: "11px 16px", display: "flex", gap: 10, alignItems: "center", boxShadow: "0 1px 6px rgba(0,0,0,.08)" }}>
          <svg width={16} height={16} viewBox="0 0 16 16"><circle cx={7} cy={7} r={5} stroke="#777" strokeWidth={2} fill="none" /><path d="M11 11 L15 15" stroke="#777" strokeWidth={2} /></svg>
          <div style={font(17, 400)}>{typed(query, t, 0.2)}{t < ra && Math.floor(t * 3) % 2 === 0 ? "|" : ""}</div>
        </div>
      </div>
      {results.map((r, i) => { const a = p01(t, ra + 0.12 * i, 0.35); const first = i === 0; return (
        <div key={i} style={{ margin: "8px 28px", padding: "12px 16px", borderRadius: 12, border: `1px solid ${first && ns > 0 ? "#e7e5e4" : K.line}`,
          background: first ? `rgba(244,244,245,${ns})` : "#fff", opacity: a, transform: `translateY(${(1 - a) * 10}px)`, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div><div style={font(17, 600)}>{r.name}</div>
            <div style={font(13, 500, K.muted)}><span style={{ color: "#e0a100" }}>{"★★★★★".slice(0, Math.round(r.v))}</span> {r.v.toFixed(1)} ({r.n}) · {r.kind}</div></div>
          <div style={{ display: "flex", gap: 6 }}>
            {["Call", "Directions"].map((b) => <div key={b} style={{ ...font(12, 600, "#1a73e8"), border: `1px solid ${K.line}`, borderRadius: 99, padding: "5px 10px" }}>{b}</div>)}
            {first ? <div style={{ ...font(12, 600, "#b91c1c"), border: `1.5px dashed #fca5a5`, borderRadius: 99, padding: "5px 10px", opacity: ns }}>No website</div>
              : <div style={{ ...font(12, 600, "#1a73e8"), border: `1px solid ${K.line}`, borderRadius: 99, padding: "5px 10px" }}>Website</div>}
          </div>
        </div>); })}
    </Stage>
  );
};

// A3 — "or if the website looks like it's from 2012" — a made-up dated site: slow load, then janky
export const TopDated: React.FC<{ name: string; phone: string }> = ({ name, phone }) => {
  const { t } = useClock();
  const loading = t < 0.6;
  const jank = Math.floor(Math.max(0, t - 0.9) / 0.3);
  return (
    <Stage bg="#c0c0c0">
      {loading ? <AbsoluteFill style={{ background: "#fff", justifyContent: "center", alignItems: "center" }}>
        <div style={{ width: 34, height: 34, borderRadius: 99, border: "4px solid #ddd", borderTopColor: "#888", transform: `rotate(${t * 720}deg)` }} /></AbsoluteFill>
        : <div style={{ transform: `translateY(${-Math.min(jank, 4) * 30}px)`, fontFamily: "Times New Roman, serif", minHeight: 700, padding: 14,
            backgroundImage: "repeating-linear-gradient(45deg,#c9c9c9 0 7px,#bdbdbd 7px 14px)" }}>
          <div style={{ background: "#000080", color: "#ffff00", fontSize: 30, fontWeight: 700, textAlign: "center", padding: "12px 6px" }}>Welcome to {name}!!!</div>
          <div style={{ color: "red", fontSize: 17, whiteSpace: "nowrap", overflow: "hidden", marginTop: 8 }}>
            <span style={{ display: "inline-block", transform: `translateX(${520 - ((t * 110) % 1000)}px)` }}>*** CALL US TODAY *** {phone} *** BEST PRICES IN TOWN ***</span></div>
          <div style={{ display: "flex", gap: 12, marginTop: 12 }}>
            <div style={{ background: "#fff", border: "3px ridge #888", padding: 12, fontSize: 18, width: 150 }}>
              {["Home", "Services", "Contact Us", "Links"].map((l, i) => <div key={l} style={{ color: i === 2 ? "#551a8b" : "#0000ee", textDecoration: "underline" }}>{l}</div>)}</div>
            <div style={{ flex: 1 }}>
              <div style={{ background: "#ffffcc", border: "2px solid #999", padding: 12, fontSize: 17 }}>This page is under construction. Please check back soon!</div>
              <div style={{ marginTop: 10, fontSize: 14, color: "#333" }}>Visitors: <span style={{ background: "#000", color: "#0f0", fontFamily: "monospace", padding: "0 5px" }}>004213</span></div>
              <div style={{ marginTop: 6, fontSize: 12, color: "#333" }}>Best viewed in Internet Explorer 6 · © 2012</div>
            </div>
          </div>
        </div>}
    </Stage>
  );
};

// A4/B2 — the new site, scrolling (constant-speed video sized to the stage), slim browser bar
export const TopSite: React.FC<{ src: string; url: string }> = ({ src, url }) => {
  loadGeist();
  const { width } = useClock();
  const io = useInOut(0, true);
  const H = width * 480 / 540, bar = 40 * width / 1080;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: 0, top: 0, width, height: H, overflow: "hidden", background: "#fff", opacity: io.opacity }}>
        <div style={{ height: bar, background: "#f4f4f5", borderBottom: "1px solid #e7e5e4", display: "flex", alignItems: "center", gap: 8 * width / 1080, padding: `0 ${16 * width / 1080}px` }}>
          {["#ff5f57", "#febc2e", "#28c840"].map((c) => <div key={c} style={{ width: 11 * width / 1080, height: 11 * width / 1080, borderRadius: 9, background: c }} />)}
          <div style={{ ...font(15 * width / 1080, 400, K.muted), marginLeft: 12 * width / 1080, background: "#fff", borderRadius: 6, padding: `${2 * width / 1080}px ${12 * width / 1080}px` }}>{url}</div>
        </div>
        <OffthreadVideo src={staticFile(src)} muted style={{ width, height: H - bar, objectFit: "cover", display: "block" }} />
      </div>
    </AbsoluteFill>
  );
};

// a plain stage background (top half, or B's fixed panel) under a window that doesn't fill it
export const Backdrop: React.FC<{ box?: { x: number; y: number; w: number; h: number }; radius?: number; color?: string }> = ({ box, radius = 0, color = "#f4f4f5" }) => {
  const { width, height, u } = useClock();
  const io = useInOut(0, true);
  const b = box ?? { x: 0, y: 0, w: 1, h: (width * 480 / 540) / height };
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: b.x * width, top: b.y * height, width: b.w * width, height: b.h * height, background: color,
        borderRadius: radius * u, opacity: io.opacity, transform: io.transform, boxShadow: radius ? `0 ${16 * u}px ${40 * u}px rgba(0,0,0,0.3)` : undefined }} />
    </AbsoluteFill>
  );
};

// ── round 6 ─────────────────────────────────────────────────────────────────────────────────────────────────────
// A real page (full-page capture) seen through the card with a camera: keys [t, cx, cy, z] in IMAGE px (z = 1 → the
// image's width fills the card). Optional finger tap at an image point. Always drifting, so it never sits still.
export const Page: React.FC<{ src: string; imgW: number; imgH: number; box: { x: number; y: number; w: number; h: number }; cam: [number, number, number, number][];
  tap?: { t: number; x: number; y: number }; radius?: number }> = ({ src, imgW, imgH, box, cam, tap, radius = 18 }) => {
  const { t, u, width, height } = useClock();
  const io = useInOut(0, true);
  const Wb = box.w * width, Hb = box.h * height;
  let k = cam[cam.length - 1];
  for (let i = 0; i < cam.length - 1; i++) if (t <= cam[i + 1][0]) {
    const a = cam[i], b = cam[i + 1]; const e = Easing.bezier(0.45, 0, 0.25, 1)(Math.max(0, Math.min(1, (t - a[0]) / Math.max(1e-3, b[0] - a[0]))));
    k = [t, a[1] + (b[1] - a[1]) * e, a[2] + (b[2] - a[2]) * e, a[3] + (b[3] - a[3]) * e]; break;
  }
  if (t < cam[0][0]) k = cam[0];
  const s = Wb / imgW * k[3];
  const L = Wb / 2 - k[1] * s, T = Hb / 2 - k[2] * s;
  const tp = tap && t >= tap.t - 0.35 && t < tap.t + 0.5;
  const rip = tap && t >= tap.t ? (t - tap.t) / 0.5 : 0;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: box.x * width, top: box.y * height, width: Wb, height: Hb, overflow: "hidden", borderRadius: radius * u, background: "#fff", ...io }}>
        <Img src={staticFile(src)} style={{ position: "absolute", left: L, top: T, width: imgW * s, height: imgH * s, maxWidth: "none" }} />
        {tp && <div style={{ position: "absolute", left: L + tap!.x * s - 34 * u, top: T + tap!.y * s - 34 * u, width: 68 * u, height: 68 * u, borderRadius: 99,
          background: "rgba(0,0,0,0.3)", transform: `scale(${t >= tap!.t && t < tap!.t + 0.15 ? 0.82 : 1})` }} />}
        {tap && t >= tap.t && rip < 1 && <div style={{ position: "absolute", left: L + tap.x * s - (34 + 50 * rip) * u, top: T + tap.y * s - (34 + 50 * rip) * u,
          width: (68 + 100 * rip) * u, height: (68 + 100 * rip) * u, borderRadius: 99, border: `${3 * u}px solid rgba(0,0,0,0.35)`, opacity: 1 - rip }} />}
      </div>
    </AbsoluteFill>
  );
};

// A big down-arrow (white, soft shadow), bobbing — "learn more below".
export const ArrowDown: React.FC<{ y: number; size?: number }> = ({ y, size = 120 }) => {
  const { t, u, width, height } = useClock();
  const io = useInOut(0, true);
  const S = size * u, bob = 10 * u * Math.sin(t * 5.5);
  return (
    <AbsoluteFill>
      <svg width={S} height={S} viewBox="0 0 100 100" style={{ position: "absolute", left: width / 2 - S / 2, top: y * height + bob, opacity: io.opacity,
        filter: `drop-shadow(0 ${3 * u}px ${8 * u}px rgba(0,0,0,.55))` }}>
        <path d="M50 8 L50 84" stroke="#fff" strokeWidth={10} strokeLinecap="round" />
        <path d="M18 56 L50 88 L82 56" stroke="#fff" strokeWidth={10} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </AbsoluteFill>
  );
};

// The hook's disclaimer as a slim strip along the card's bottom edge (inside the card), same text size as before.
export const Strip: React.FC<{ line: string; box: { x: number; y: number; w: number; h: number }; radius?: number }> = ({ line, box, radius = 18 }) => {
  loadGeist();
  const { u, width, height } = useClock();
  const io = useInOut(0, true);
  const h = 46 * u;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: box.x * width, top: (box.y + box.h) * height - h, width: box.w * width, height: h, background: "rgba(0,0,0,0.85)",
        borderBottomLeftRadius: radius * u, borderBottomRightRadius: radius * u, display: "flex", alignItems: "center", justifyContent: "center", ...io }}>
        <div style={{ fontFamily: "SoraFG", fontWeight: 500, fontSize: 30 * u, color: "#fff", whiteSpace: "nowrap" }}>{line}</div>
      </div>
    </AbsoluteFill>
  );
};
