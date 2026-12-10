// brent-cleaning-ads card components (2026-12-07). NEW for these ads (user: don't reuse r8's card components/captures).
// Built from the CURRENT platform screens (firstgen-platform origin/main + firstgen.dev/start?ads=clean live), recreated
// with their real tokens: /start = Geist, rail #1d1d20, ink #18181b, field border #d6d3ca, button #8913eb (the page's
// real button); dashboard = Inter, chrome #f7f7f8, pane #fff, hairline #ebebed, text #1d1e21 / #4a4c52 / #73757b,
// green #1a7f45; funnel bars blue #79c2f5 / pink #ee6c9c / green #34a853; generated cleaning site (sample Fern & Fold,
// town made up) = cream #f3efe8, ink #1f1e1b, forest green #2f6b47, display serif + geometric sans.
// Rules (user): ONE screen at a time in the card (0.2 s crossfade between), body ≥ 34 px and key number/row ≥ 60 px at
// card scale (card = 994 × 588 px in the 1080-wide frame), always moving, animated TO Brent's words (cue times arrive as
// seconds from the layer start), no purple highlight chips/fills (green, bold, or the platform's real styling).
import React from "react";
import { AbsoluteFill, continueRender, delayRender, Easing, Img, interpolate, staticFile } from "remotion";
import { loadFont as loadSerif } from "@remotion/google-fonts/DMSerifDisplay";
import { loadFont as loadDMSans } from "@remotion/google-fonts/DMSans";
import { useClock, useInOut } from "../firstgen/ui";

const { fontFamily: SERIF } = loadSerif();
const { fontFamily: SANS } = loadDMSans();
const GEIST = "GeistClean", INTER = "InterClean";
let fontsLoaded = false;
const loadFonts = () => {
  if (fontsLoaded || typeof document === "undefined") return;
  fontsLoaded = true;
  const h = delayRender("clean-fonts");
  const faces = [
    ...[400, 500, 600, 700].map((w) => new FontFace(GEIST, `url(${staticFile(`fgclean/fonts/geist-${w}-normal.woff2`)}) format("woff2")`, { weight: String(w) })),
    new FontFace(INTER, `url(${staticFile("fgclean/fonts/inter-variable-ui-latin.woff2")}) format("woff2")`, { weight: "100 900" }),
  ];
  Promise.all(faces.map((f) => f.load().then((ff) => document.fonts.add(ff)))).then(() => continueRender(h)).catch(() => continueRender(h));
};

// tokens
const D = { chrome: "#f7f7f8", pane: "#ffffff", ink: "#1d1e21", ink2: "#4a4c52", mute: "#73757b", faint: "#a4a6ab", line: "#ebebed",
  fill: "#f4f4f5", green: "#1a7f45", dot: "#289660", amber: "#946200", blue: "#79c2f5", pink: "#ee6c9c", pinkText: "#d6457d", barGreen: "#34a853" };
const S = { rail: "#1d1d20", ink: "#18181b", soft: "#5f5f5f", label: "#616161", field: "#d6d3ca", purple: "#8913eb", page: "#fffefa" };
const SITE = { bg: "#f3efe8", ink: "#1f1e1b", green: "#2f6b47", line: "#d4d4d4" };

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ease = Easing.bezier(0.22, 1, 0.36, 1);
const k01 = (t: number, a: number, d = 0.35) => interpolate(t, [a, a + d], [0, 1], { ...clamp, easing: ease });
type Box = { x: number; y: number; w: number; h: number };

// The card window: the r8 card rect (box), 18 px radius, slides in / fades per the Stack layer (useInOut).
const Card: React.FC<{ box: Box; bg: string; children: React.ReactNode }> = ({ box, bg, children }) => {
  const { width, height, u } = useClock(); loadFonts();
  const io = useInOut(0, true);
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: box.x * width, top: box.y * height, width: box.w * width, height: box.h * height, overflow: "hidden",
        borderRadius: 18 * u, background: bg, opacity: io.opacity, transform: io.transform }}>{children}</div>
    </AbsoluteFill>
  );
};

// One screen at a time: screen i shows from at[i]; the next one fades in over 0.2 s on top, then the previous is gone.
// Each screen drifts (slow push 1.00 → 1.03 over its life) so nothing in the card ever sits still.
const Screens: React.FC<{ at: number[]; end: number; render: (i: number, local: number) => React.ReactNode; bg?: string[] }> = ({ at, end, render, bg }) => {
  const { t } = useClock();
  return (
    <>
      {at.map((a, i) => {
        const nxt = i + 1 < at.length ? at[i + 1] : Infinity;
        if (t < a - 0.001 || t >= nxt + 0.2) return null;
        const op = i === 0 ? 1 : k01(t, a, 0.2);
        const life = Math.max(0.5, Math.min(nxt, end) - a);
        const z = 1 + 0.03 * Math.min(1, Math.max(0, (t - a) / life));
        return (
          <div key={i} style={{ position: "absolute", inset: 0, opacity: op, background: bg?.[i] }}>
            <div style={{ position: "absolute", inset: 0, transform: `scale(${z})`, transformOrigin: "50% 40%" }}>{render(i, t - a)}</div>
          </div>
        );
      })}
    </>
  );
};

const Tap: React.FC<{ x: number; y: number; at: number }> = ({ x, y, at }) => {
  const { t, u } = useClock();
  if (t < at - 0.35 || t > at + 0.6) return null;
  const press = t >= at && t < at + 0.15; const rip = t >= at ? (t - at) / 0.6 : 0;
  return (
    <>
      <div style={{ position: "absolute", left: x - 40 * u, top: y - 40 * u, width: 80 * u, height: 80 * u, borderRadius: 99, background: "rgba(0,0,0,0.28)",
        transform: `scale(${press ? 0.8 : 1})`, opacity: t < at + 0.35 ? 1 : 0 }} />
      {t >= at && <div style={{ position: "absolute", left: x - (40 + 60 * rip) * u, top: y - (40 + 60 * rip) * u, width: (80 + 120 * rip) * u, height: (80 + 120 * rip) * u,
        borderRadius: 99, border: `${4 * u}px solid rgba(0,0,0,0.3)`, opacity: 1 - rip }} />}
    </>
  );
};

const Caret: React.FC<{ h: number; color?: string }> = ({ h, color = D.ink }) => {
  const { t, u } = useClock();
  return <span style={{ display: "inline-block", width: 3 * u, height: h * u, background: color, marginLeft: 4 * u, verticalAlign: "middle", opacity: Math.floor(t * 2.2) % 2 ? 0 : 1 }} />;
};
const typed = (s: string, t: number, a: number, d: number) => s.slice(0, Math.round(s.length * Math.max(0, Math.min(1, (t - a) / Math.max(0.05, d)))));
const num = (n: number) => n.toLocaleString("en-US");

// ── SiteShot (round 5, user: every website in the card = the REAL Prescott Custom site build with the cleaning content
// swapped in, captured — no drawn sites). Captures: public/fgclean/site/*.png at 2× (1280 CSS px wide = card width).
// `top` = CSS px of the capture at the card's top edge; `scroll` = [from, to, t0, t1] scrolls it; `fade` = crossfade 0→1 to `to`.
const SiteShot: React.FC<{ src: string; to?: string; fade?: number; css?: number; zoom?: number; cx?: number; top?: number; scroll?: [number, number, number, number] }> =
  ({ src, to, fade = 0, css = 1280, zoom, cx, top = 0, scroll }) => {
  const { t, width: fw } = useClock();
  const cardW = 0.92 * fw; const z = zoom ?? css; const k = cardW / z;      // card shows `z` CSS px across, centred on `cx`
  const y = scroll ? interpolate(t, [scroll[2], scroll[3]], [scroll[0], scroll[1]], { ...clamp, easing: ease }) : top;
  const x0 = (cx ?? css / 2) - z / 2;
  const im = (f: string, o: number) => <Img src={staticFile(`fgclean/site/${f}`)} style={{ position: "absolute", left: -x0 * k, top: -y * k, width: css * k, opacity: o }} />;
  return <div style={{ position: "absolute", inset: 0, overflow: "hidden", background: "#f7f4ee" }}>{im(src, 1)}{to ? im(to, fade) : null}</div>;
};
export { SiteShot };

// ── dashboard pane (Inter) ──────────────────────────────────────────────────────────────────────────────────────
const Pane: React.FC<{ title: string; right?: React.ReactNode; children: React.ReactNode; pad?: number }> = ({ title, right, children, pad = 40 }) => {
  const { u } = useClock();
  return (
    <div style={{ position: "absolute", inset: 18 * u, background: D.pane, borderRadius: 12 * u, boxShadow: `0 0 0 ${2 * u}px ${D.line}`, padding: `${30 * u}px ${pad * u}px`, fontFamily: INTER, color: D.ink }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 22 * u }}>
        <div style={{ fontSize: 42 * u, fontWeight: 600, letterSpacing: "-0.02em" }}>{title}</div>{right}
      </div>
      {children}
    </div>
  );
};

// ── FIX (Ad B hook): funnel → the site's form loses its address field → funnel again, "Sent it" grows ─────────────
const FUNNEL = [["Started typing", 100, D.blue], ["Added their name", 92, D.blue], ["Added an address", 41, D.pink], ["Picked a service", 38, D.blue], ["Sent it", 31, D.barGreen]] as const;
// round 2 (user): headline and the flagged row ~2× the body, readable on a phone. Before: the pink "Added an address"
// row is the big one; after: the address step is gone and the green "Sent it" row is the big one, growing 31 → 58.
const Funnel: React.FC<{ local: number; after?: boolean }> = ({ local, after }) => {
  const { u } = useClock();
  const rows = after ? FUNNEL.filter((r) => r[0] !== "Added an address").map((r) => (r[0] === "Picked a service" ? [r[0], 86, D.blue] : r)) : FUNNEL;
  return (
    <div style={{ position: "absolute", inset: 18 * u, background: D.pane, borderRadius: 12 * u, boxShadow: `0 0 0 ${2 * u}px ${D.line}`, padding: `${26 * u}px ${40 * u}px`, fontFamily: INTER, color: D.ink }}>
      <div style={{ fontSize: 66 * u, fontWeight: 700, letterSpacing: "-0.025em", lineHeight: 1.04, marginBottom: 18 * u }}>Where people give up on your quote form</div>
      <div style={{ display: "grid", gap: 12 * u }}>
        {rows.map(([label, v, c], i) => {
          const sent = label === "Sent it"; const key = after ? sent : c === D.pink;
          const target = after && sent ? interpolate(local, [0.15, 1.0], [31, 58], { ...clamp, easing: ease }) : (v as number);
          const g = after && !sent ? 1 : k01(local, 0.1 + i * 0.12, 0.55);
          const w = (target as number) / 100 * g;
          const col = key ? (after ? D.green : D.pinkText) : D.ink;
          if (key) return (
            <div key={label as string} style={{ padding: `${4 * u}px 0` }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", fontSize: 62 * u, fontWeight: 700, color: col, lineHeight: 1.05 }}>
                <span>{after ? "Sent it" : "Added an address"}</span>
                <span style={{ fontVariantNumeric: "tabular-nums" }}>{after ? Math.round(target as number) : "51 quit"}</span></div>
              <div style={{ height: 30 * u, borderRadius: 99, background: D.fill, overflow: "hidden", marginTop: 8 * u }}><div style={{ width: `${w * 100}%`, height: "100%", borderRadius: 99, background: c as string }} /></div>
            </div>);
          return (
            <div key={label as string} style={{ display: "grid", gridTemplateColumns: `${330 * u}px 1fr ${90 * u}px`, alignItems: "center", gap: 18 * u }}>
              <div style={{ fontSize: 34 * u, fontWeight: sent ? 600 : 400, whiteSpace: "nowrap" }}>{label as string}</div>
              <div style={{ height: 22 * u, borderRadius: 99, background: D.fill, overflow: "hidden" }}><div style={{ width: `${w * 100}%`, height: "100%", borderRadius: 99, background: c as string }} /></div>
              <div style={{ fontSize: 34 * u, fontWeight: 600, textAlign: "right", fontVariantNumeric: "tabular-nums" }}>{Math.round(target as number)}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
export const CxFix: React.FC<{ box: Box; fixedAt: number; jobsAt: number }> = ({ box, fixedAt, jobsAt }) => {
  const { u, total } = useClock();
  return (
    <Card box={box} bg={D.chrome}>
      <Screens at={[0, fixedAt - 0.1, jobsAt - 0.1]} end={total} bg={[D.chrome, "#f7f4ee", D.chrome]} render={(i, l) => {
        if (i === 0) return <Funnel local={l} />;
        if (i === 2) return <Funnel local={l} after />;
        // the REAL site's quote form (contact step, page 2): the address field is taken out on "itself"
        const gone = k01(l, 0.35, 0.45);
        return (
          <>
            <SiteShot src="form-page2.png" to="form-page2-no-address.png" fade={gone} css={560} zoom={560} top={6} />
            <div style={{ position: "absolute", left: 40 * u, bottom: 24 * u, background: "#fff", borderRadius: 10 * u, padding: `${8 * u}px ${18 * u}px`, boxShadow: "0 4px 18px rgba(0,0,0,0.15)", opacity: k01(l, 0.6) }}>
              <Tag text="Address field removed" p={k01(l, 0.6)} /></div>
          </>
        );
      }} />
    </Card>
  );
};

// ── PRICE: the /start rail's price box (Geist on #1d1d20) ─────────────────────────────────────────────────────────
export const CxPrice: React.FC<{ box: Box; mode?: "intro" | "trial"; freeAt: number; thirtyAt: number; priceAt?: number; cancelAt?: number; nothingAt?: number }> =
  ({ box, mode = "intro", freeAt, thirtyAt, priceAt = 1e9, cancelAt, nothingAt = 1e9 }) => {
  const { t, u, total } = useClock();
  const W = "rgba(255,255,255,0.88)";
  const box_ = (l: number, intro: boolean) => {
    // round 2 (user): no "Step 1 of 4" rail first — the big $0.00 box from frame 1; "$0.00" pops in, the rest lands on his words
    const pop = intro ? 0.85 + 0.15 * k01(t, 0.05, 0.4) : 1;
    const row2 = intro ? k01(t, 0.35) : 1; const row3 = cancelAt !== undefined ? k01(t, cancelAt - 0.05) : k01(t, 0.6);   // the whole box, filled
    const bump = 1 + 0.08 * Math.sin(Math.PI * Math.max(0, Math.min(1, (t - priceAt) / 0.4)));
    const zero = t >= nothingAt ? 1 + 0.06 * Math.sin(Math.PI * Math.max(0, Math.min(1, (t - nothingAt) / 0.45))) : 1;
    const freeHi = t >= freeAt && t < freeAt + 1.2;
    return (
      <div style={{ position: "absolute", inset: 0, padding: `${44 * u}px ${70 * u}px`, fontFamily: GEIST, color: "#fff" }}>
        <img src={staticFile("fgclean/firstgen-lockup-white.svg")} style={{ height: 46 * u, marginBottom: 34 * u }} />
        <div style={{ borderTop: `${2 * u}px solid rgba(255,255,255,0.28)`, paddingTop: 30 * u, display: "grid", gap: 26 * u }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
            <div style={{ fontSize: 46 * u, fontWeight: 600 }}>Due today</div>
            <div style={{ fontSize: 92 * u, fontWeight: 700, fontVariantNumeric: "tabular-nums", letterSpacing: "-0.02em", color: t >= nothingAt ? "#22a06b" : "#fff",
              transform: `scale(${zero * pop})`, transformOrigin: "100% 60%" }}>$0.00</div>
          </div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", opacity: row2, transform: `translateY(${(1 - row2) * 24 * u}px)` }}>
            <div style={{ fontSize: 42 * u, color: freeHi ? "#22a06b" : W, fontWeight: freeHi ? 700 : 400 }}>After 30 days free</div>
            <div style={{ fontSize: 62 * u, fontWeight: 600, fontVariantNumeric: "tabular-nums", transform: `scale(${bump})`, transformOrigin: "100% 60%" }}>$197/mo</div>
          </div>
          <div style={{ fontSize: 40 * u, color: W, opacity: row3, transform: `translateY(${(1 - row3) * 20 * u}px)` }}>
            <span style={{ backgroundImage: "linear-gradient(#fff,#fff)", backgroundSize: `${(cancelAt !== undefined ? k01(t, cancelAt + 0.2, 0.6) : 0) * 100}% ${3 * u}px`,
              backgroundPosition: "0 100%", backgroundRepeat: "no-repeat", paddingBottom: 4 * u }}>Cancel anytime before you're charged.</span></div>
        </div>
      </div>
    );
  };
  if (mode === "trial") return <Card box={box} bg={S.rail}><Screens at={[0]} end={total} render={(i, l) => box_(l, false)} /></Card>;
  return <Card box={box} bg={S.rail}><Screens at={[0]} end={total} render={(i, l) => box_(l, true)} /></Card>;
};

// ── WATCH (Ad B line 3): one real dashboard panel per clause ──────────────────────────────────────────────────────
export const CxWatch: React.FC<{ box: Box; pagesAt: number; quoteAt: number; townsAt: number; googleAt: number }> = ({ box, pagesAt, quoteAt, townsAt, googleAt }) => {
  const { u, total } = useClock();
  const row = (i: number, l: number) => k01(l, 0.1 + i * 0.16, 0.4);
  return (
    <Card box={box} bg={D.chrome}>
      <Screens at={[0, pagesAt, quoteAt, townsAt, googleAt]} end={total} render={(i, l) => {
        if (i === 0) {        // Home: Website visits, last 30 days — the count climbs as the days draw in
          const days = [22, 30, 26, 35, 31, 28, 40, 38, 33, 45, 41, 37, 48, 44, 39, 52, 47, 50, 46, 55, 49, 58, 53, 51, 60, 57, 54, 63, 59, 66];
          const p = interpolate(l, [0.1, Math.max(1.2, pagesAt - 0.3)], [0, 1], clamp);
          return (
            <Pane title="Website visits" right={<div style={{ fontSize: 34 * u, color: D.mute }}>Last 30 days</div>}>
              <div style={{ display: "flex", alignItems: "baseline", gap: 26 * u }}>
                <div style={{ fontSize: 110 * u, fontWeight: 600, letterSpacing: "-0.03em", fontVariantNumeric: "tabular-nums" }}>{num(Math.round(1284 * (0.55 + 0.45 * p)))}</div>
                <div style={{ fontSize: 40 * u, fontWeight: 600, color: D.green }}>+18%</div>
              </div>
              <div style={{ display: "flex", alignItems: "flex-end", gap: 8 * u, height: 190 * u, marginTop: 14 * u }}>
                {days.map((d, k) => <div key={k} style={{ flex: 1, height: `${d / 66 * 100 * Math.min(1, Math.max(0, p * 30 - k))}%`, borderRadius: 4 * u, background: k > 22 ? D.ink : "#cfcfd4" }} />)}
              </div>
            </Pane>
          );
        }
        if (i === 1) {        // Website Performance: Pages that bring leads
          const rows = [["Move-out cleaning", "9 leads · 212 visits"], ["Deep cleaning", "6 leads · 180 visits"], ["Larkhaven", "4 leads · 96 visits"], ["Recurring cleaning", "0 leads · 140 visits"]];
          return (
            <Pane title="Pages that bring leads">
              {rows.map(([a, b], k) => (
                <div key={a} style={{ display: "flex", justifyContent: "space-between", fontSize: 36 * u, padding: `${17 * u}px 0`, borderTop: k ? `${2 * u}px solid ${D.line}` : "none",
                  opacity: row(k, l), transform: `translateX(${(1 - row(k, l)) * 40 * u}px)` }}>
                  <span style={{ fontWeight: 500 }}>{a}</span><span style={{ color: k === 3 ? D.amber : D.ink2, fontWeight: k === 3 ? 600 : 400 }}>{b}</span></div>))}
            </Pane>
          );
        }
        if (i === 2) {        // Lead detail: What they said
          const msg = "Move-out clean for a 3-bed townhouse. Keys go back Friday.";
          return (
            <Pane title="What they said" right={<div style={{ fontSize: 34 * u, color: D.mute }}>Marcus T.</div>}>
              <div style={{ fontSize: 46 * u, lineHeight: 1.35, fontWeight: 500 }}>{typed(msg, l, 0.05, 0.85)}<Caret h={46} /></div>
              <div style={{ fontSize: 34 * u, color: D.mute, marginTop: 28 * u }}>Quote request · from your Move-out cleaning page</div>
            </Pane>
          );
        }
        if (i === 3) {        // Reports: Leads by town
          const rows: [string, number][] = [["Larkhaven", 12], ["Ashbury", 7], ["Cold Spring", 4], ["Fenwick", 2]];
          return (
            <Pane title="Leads by town">
              <div style={{ display: "grid", gap: 26 * u }}>
                {rows.map(([a, v], k) => (
                  <div key={a} style={{ display: "grid", gridTemplateColumns: `${270 * u}px 1fr ${70 * u}px`, alignItems: "center", gap: 20 * u, fontSize: 36 * u }}>
                    <span>{a}</span><div style={{ height: 22 * u, background: D.line, borderRadius: 99 }}><div style={{ width: `${v / 12 * 100 * k01(l, 0.1 + k * 0.12, 0.6)}%`, height: "100%", background: D.ink, borderRadius: 99 }} /></div>
                    <span style={{ textAlign: "right", fontWeight: 600, fontVariantNumeric: "tabular-nums" }}>{v}</span></div>))}
              </div>
              <div style={{ fontSize: 34 * u, color: D.ink2, marginTop: 26 * u, opacity: k01(l, 0.9) }}>Larkhaven sends the most leads (12).</div>
            </Pane>
          );
        }
        const rows: [string, number, number][] = [["house cleaning larkhaven", 3, 2], ["move out cleaning larkhaven", 4, 3], ["deep cleaning ashbury", 8, 1]];
        return (                  // Google: Your spot for each search
          <Pane title="Your spot for each search">
            {rows.map(([q, r, up], k) => {
              const p = k01(l, 0.15 + k * 0.15, 0.5); const rank = Math.round(r + up * (1 - p));
              return (
                <div key={q} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: `${10 * u}px 0`, borderTop: k ? `${2 * u}px solid ${D.line}` : "none" }}>
                  <span style={{ fontSize: 36 * u }}>{q}</span>
                  <span style={{ display: "flex", alignItems: "baseline", gap: 14 * u }}><span style={{ fontSize: 64 * u, fontWeight: 600, fontVariantNumeric: "tabular-nums" }}>#{rank}</span>
                    <span style={{ fontSize: 34 * u, fontWeight: 600, color: D.green, opacity: p }}>↑{up}</span></span></div>);
            })}
          </Pane>
        );
      }} />
    </Card>
  );
};

// ── the generated site (sample "Fern & Fold Home Cleaning", town made up: Larkhaven) ───────────────────────────────
const Fern: React.FC<{ size: number }> = ({ size }) => (
  <svg width={size} height={size} viewBox="0 0 40 40"><path d="M20 37 C20 24 20 14 20 4" stroke={SITE.green} strokeWidth="2.6" fill="none" strokeLinecap="round" />
    {[8, 13, 18, 23, 28].map((y, i) => <g key={i}><path d={`M20 ${y + 3} C14 ${y} 10 ${y - 2} 7 ${y - 1}`} stroke={SITE.green} strokeWidth="2.4" fill="none" strokeLinecap="round" />
      <path d={`M20 ${y + 3} C26 ${y} 30 ${y - 2} 33 ${y - 1}`} stroke={SITE.green} strokeWidth="2.4" fill="none" strokeLinecap="round" /></g>)}</svg>
);
const Tag: React.FC<{ text: string; p: number }> = ({ text, p }) => {
  const { u } = useClock();
  return <div style={{ fontFamily: INTER, fontSize: 36 * u, fontWeight: 700, color: D.green, opacity: p, transform: `translateY(${(1 - p) * 16 * u}px)`, whiteSpace: "nowrap" }}>✓ {text}</div>;
};

// ── BETTER (1C): Day 1 → Day 30; the changes appear on their own on Brent's words ─────────────────────────────────
export const CxBetter: React.FC<{ box: Box; headlineAt: number; formAt: number; pagesAt: number }> = ({ box, headlineAt, formAt, pagesAt }) => {
  const { t, u, total } = useClock();
  const day = Math.max(1, Math.min(30, Math.round(interpolate(t, [0.3, pagesAt + 0.6], [1, 30], clamp))));
  // round 5: the REAL site (Prescott Custom codebase, Fern & Fold content). Each change is a real content edit, captured:
  // hero headline A → B on "headline", the quote form's contact page loses two fields (one step fewer) on "quote form",
  // the new Ashbury town page arrives on "new pages". Changes appear on their own (user, 1C). One screen at a time.
  const chip = (txt: string, p: number) => <div style={{ position: "absolute", left: 30 * u, bottom: 26 * u, background: "#fff", borderRadius: 10 * u, padding: `${8 * u}px ${18 * u}px`, boxShadow: "0 4px 18px rgba(0,0,0,0.18)", opacity: p }}><Tag text={txt} p={p} /></div>;
  return (
    <Card box={box} bg="#f7f4ee">
      <Screens at={[0, formAt - 0.1, pagesAt - 0.1]} end={total} render={(i, l) => {
        if (i === 0) { const hw = k01(t, headlineAt, 0.5); return (<>
          <SiteShot src="home-a.png" to="home-b.png" fade={hw} top={0} />{chip("Stronger headline", k01(t, headlineAt + 0.35))}</>); }
        if (i === 1) { const fw = k01(l, 0.25, 0.45); return (<>
          <SiteShot src="form-page2.png" to="form-page2-short.png" fade={fw} css={560} zoom={560} top={6} />{chip("Clearer quote form", k01(l, 0.55))}</>); }
        const pw = k01(l, 0.05, 0.45);
        return (<div style={{ position: "absolute", inset: 0, transform: `translateY(${(1 - pw) * 80 * u}px) scale(${0.9 + 0.1 * pw})`, opacity: Math.min(1, pw * 1.5), transformOrigin: "50% 100%" }}>
          <SiteShot src="ashbury.png" top={0} />{chip("New town page: Ashbury", k01(l, 0.4))}</div>);
      }} />
      <div style={{ position: "absolute", right: 24 * u, top: 22 * u, fontFamily: INTER, fontSize: 38 * u, fontWeight: 700, background: "#fff", border: `${2 * u}px solid ${D.line}`, borderRadius: 12 * u, padding: `${8 * u}px ${20 * u}px`, fontVariantNumeric: "tabular-nums", boxShadow: "0 4px 18px rgba(0,0,0,0.18)" }}>Day {day}</div>
    </Card>
  );
};

// ── EDIT: "Change my site" — chat → type → preview with the new service → Publish → Published ──────────────────────
export const CxEdit: React.FC<{ box: Box; focusAt: number; typeAt: number; sendAt: number; previewAt: number; publishAt: number; text: string; subAt?: number; chipsAt?: number[] }> =
  ({ box, focusAt, typeAt, sendAt, previewAt, publishAt, text, subAt = 0.3, chipsAt = [0.5, 0.75] }) => {
  const { t, u, total, width } = useClock();
  const cardW = box.w * width;
  return (
    <Card box={box} bg={D.chrome}>
      <Screens at={[0, previewAt - 0.05]} end={total} render={(i, l) => {
        if (i === 0) {   // round 2 (user): bigger, and the typing starts on "just type it" (typeAt) — no empty box
          const sent = t >= sendAt; const focus = t >= focusAt;
          const paneW = cardW - 36 * u, paneH = 588 * u - 36 * u;
          return (
            <div style={{ position: "absolute", inset: 18 * u, background: D.pane, borderRadius: 12 * u, boxShadow: `0 0 0 ${2 * u}px ${D.line}`, fontFamily: INTER, color: D.ink, padding: `${30 * u}px ${40 * u}px` }}>
              {!sent ? (
                <div style={{ opacity: 1 - k01(t, sendAt - 0.2, 0.2) }}>
                  <div style={{ fontSize: 66 * u, fontWeight: 700, letterSpacing: "-0.025em", lineHeight: 1.05 }}>What would you like to change?</div>
                      <div style={{ display: "flex", gap: 18 * u, marginTop: 26 * u }}>
                    {["Change my headline", "Update my hours"].map((c, k) => <div key={c} style={{ fontSize: 40 * u, border: `${2 * u}px solid ${D.line}`, borderRadius: 14 * u, padding: `${12 * u}px ${24 * u}px`,
                      opacity: k01(t, chipsAt[k]), transform: `translateY(${(1 - k01(t, chipsAt[k])) * 20 * u + Math.sin((t + k) * 2) * 3 * u}px)` }}>{c}</div>)}
                  </div>
                </div>
              ) : (
                <div style={{ display: "flex", justifyContent: "flex-end", opacity: k01(t, sendAt, 0.2), transform: `translateY(${(1 - k01(t, sendAt, 0.3)) * 40 * u}px)` }}>
                  <div style={{ maxWidth: "90%", background: "#ececee", borderRadius: `${24 * u}px ${24 * u}px ${8 * u}px ${24 * u}px`, padding: `${22 * u}px ${30 * u}px`, fontSize: 58 * u, fontWeight: 600, lineHeight: 1.15 }}>{text}</div>
                </div>
              )}
              <div style={{ position: "absolute", left: 26 * u, right: 26 * u, bottom: 24 * u, height: 156 * u, borderRadius: 22 * u, background: "#fff",
                boxShadow: `0 0 0 ${(focus ? 3 : 2) * u}px ${focus ? "#c4c4ca" : D.line}`, display: "flex", alignItems: "center", justifyContent: "space-between", padding: `0 ${18 * u}px 0 ${30 * u}px` }}>
                <div style={{ fontSize: 50 * u, fontWeight: 500, lineHeight: 1.15, color: !sent && t >= typeAt ? D.ink : D.faint, flex: 1 }}>
                  {!sent && t >= typeAt ? <>{typed(text, t, typeAt, Math.min(2.4, sendAt - typeAt - 0.15))}<Caret h={48} /></> : <>{focus && !sent ? <Caret h={48} /> : null}Ask FirstGen…</>}</div>
                <div style={{ width: 88 * u, height: 88 * u, borderRadius: 99, background: D.ink, color: "#fff", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 46 * u, flex: "none",
                  transform: `scale(${t >= sendAt && t < sendAt + 0.15 ? 0.88 : 1})` }}>↑</div>
              </div>
              <Tap x={paneW - 26 * u - 18 * u - 44 * u - 40 * u} y={paneH - 24 * u - 78 * u - 30 * u} at={sendAt} />
            </div>
          );
        }
        // the preview: the site's services row; the new card arrives; real status line; black Publish → "Published (1 change)."
        const card = k01(t, previewAt + 0.05, 0.45); const pub = t >= publishAt + 0.12;
        const pubW = 220 * u, pubX = cardW - 18 * u - 24 * u - pubW;
        return (
          <div style={{ position: "absolute", inset: 0, fontFamily: INTER }}>
            <div style={{ height: 96 * u, display: "flex", alignItems: "center", justifyContent: "space-between", padding: `0 ${42 * u}px`, color: D.ink }}>
              <div style={{ display: "flex", alignItems: "center", gap: 14 * u, fontSize: 36 * u, color: pub ? D.ink : D.ink2 }}>
                <span style={{ width: 16 * u, height: 16 * u, borderRadius: 99, background: D.dot }} />{pub ? "Published (1 change)." : "In your preview. Not live until you publish"}</div>
              <div style={{ width: pubW, height: 66 * u, borderRadius: 10 * u, background: D.ink, color: "#fff", display: "flex", alignItems: "center", justifyContent: "center", gap: 12 * u, fontSize: 34 * u, fontWeight: 600 }}>
                {!pub && <span style={{ width: 12 * u, height: 12 * u, borderRadius: 99, background: "#fff" }} />}{pub ? "Live" : "Publish"}</div>
            </div>
            <Tap x={pubX + pubW / 2} y={48 * u} at={publishAt} />
            <div style={{ position: "absolute", left: 0, right: 0, top: 96 * u, bottom: 0, overflow: "hidden" }}>
              <SiteShot src="services-4.png" to="services-5.png" fade={k01(t, previewAt + 0.25, 0.12)} css={820} zoom={820} top={510} />
              <div style={{ position: "absolute", left: 28 * (993.6 / 820) * u, top: (526 - 510) * (993.6 / 820) * u, width: 209 * (993.6 / 820) * u, height: 368 * (993.6 / 820) * u,
                borderRadius: 10 * u, boxShadow: `0 0 0 ${5 * u}px ${D.green}`, opacity: k01(t, previewAt + 0.35, 0.3) }} />
            </div>
          </div>
        );
      }} />
    </Card>
  );
};

// ── START: firstgen.dev/start?ads=clean — "Where should we send your leads?" → Continue → "Let's find your business." ─
export const CxStart: React.FC<{ box: Box; tapAt: number; nextAt: number }> = ({ box, tapAt, nextAt }) => {
  const { t, u, total, width } = useClock();
  const cardW = box.w * width;
  const rail = (step: string) => (
    <div style={{ height: 150 * u, background: S.rail, color: "#fff", padding: `${18 * u}px ${36 * u}px`, fontFamily: GEIST }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 34 * u, fontWeight: 600 }}><span>{step}</span><span style={{ fontWeight: 500, opacity: 0.88 }}>Step 1 of 4</span></div>
      <div style={{ height: 8 * u, borderRadius: 99, background: "rgba(255,255,255,0.3)", margin: `${12 * u}px 0` }}><div style={{ width: "25%", height: "100%", borderRadius: 99, background: "#fff" }} /></div>
      <div style={{ fontSize: 34 * u, fontWeight: 500 }}>$0 today · free 30 days, then $197/mo</div>
    </div>
  );
  return (
    <Card box={box} bg={S.page}>
      <Screens at={[0, nextAt]} end={total} bg={["#fff", "#fff"]} render={(i, l) => i === 0 ? (
        <div style={{ position: "absolute", inset: 0, fontFamily: GEIST, color: S.ink, textAlign: "center" }}>
          {rail("Your business")}
          <div style={{ padding: `${18 * u}px ${44 * u}px 0` }}>
            <div style={{ fontSize: 56 * u, fontWeight: 600, letterSpacing: "-0.03em", lineHeight: 1.1 }}>Where should we send your leads?</div>
            <div style={{ fontSize: 34 * u, color: S.soft, marginTop: 10 * u }}>We text you the moment someone asks for a quote.</div>
            <div style={{ textAlign: "left", fontSize: 34 * u, fontWeight: 600, color: S.label, margin: `${18 * u}px 0 ${8 * u}px` }}>Your cell</div>
            <div style={{ height: 82 * u, border: `${2 * u}px solid ${S.field}`, borderRadius: 12 * u, display: "flex", alignItems: "center", padding: `0 ${24 * u}px`, fontSize: 38 * u, textAlign: "left" }}>
              {typed("(317) 555-0172", t, 0.0, Math.max(0.2, tapAt - 0.2))}{t < tapAt ? <Caret h={38} /> : null}</div>
            <div style={{ height: 92 * u, marginTop: 20 * u, borderRadius: 10 * u, background: S.purple, color: "#fff", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 40 * u, fontWeight: 600,
              transform: `scale(${t >= tapAt && t < tapAt + 0.15 ? 0.97 : 1})` }}>Continue</div>
          </div>
          <Tap x={cardW / 2} y={(150 + 18 + 62 + 10 + 41 + 18 + 41 + 8 + 82 + 20 + 46) * u} at={tapAt} />
        </div>
      ) : (
        <div style={{ position: "absolute", inset: 0, fontFamily: GEIST, color: S.ink, textAlign: "center" }}>
          {rail("Your business")}
          <div style={{ padding: `${40 * u}px ${44 * u}px 0` }}>
            <div style={{ fontSize: 60 * u, fontWeight: 600, letterSpacing: "-0.03em" }}>Let's find your business.</div>
            <div style={{ fontSize: 34 * u, color: S.soft, marginTop: 12 * u, lineHeight: 1.3 }}>We'll pull your services, photos and reviews so you don't have to type them.</div>
            <div style={{ height: 96 * u, marginTop: 32 * u, border: `${2 * u}px solid ${S.field}`, borderRadius: 12 * u, display: "flex", alignItems: "center", gap: 20 * u, padding: `0 ${26 * u}px`, fontSize: 42 * u, textAlign: "left" }}>
              <img src={staticFile("fgclean/google-g.svg")} style={{ width: 44 * u, height: 44 * u }} />
              <span>{typed("Fern & Fold", l, 0.15, 0.8)}<Caret h={42} /></span></div>
          </div>
        </div>
      )} />
    </Card>
  );
};

// shared with Clean2.tsx (Ads A and C)
export { Card, Screens, Tap, Caret, typed, num, Pane, Fern, Tag, D, S, SITE, k01, clamp, ease, INTER, GEIST, SERIF, SANS };
export type { Box };
