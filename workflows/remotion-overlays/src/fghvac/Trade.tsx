// brent-hvac-ads card components (2026-12-11) — the cleaning-ad cards (fgclean/Clean.tsx + Clean2.tsx, user: "use the
// exact same animations"), carried over line for line with the trade switched: every business name, service, lead, review,
// search, domain and chat line comes from TRADE[niche] (hvac | plumbing), and every website screen is a capture of that
// trade's sample site (the real Prescott Custom codebase with Ridgeline Heating & Air / Ridgeline Plumbing content,
// projects/brent-hvac-ads/site*, captured to public/fghvac/site-<niche>/). Layer props carry `niche`; Stack wraps each Hx
// component in withNiche(). Primitives (Card, Screens, fonts, tokens) are the cleaning ones, imported unchanged.
import React, { createContext, useContext } from "react";
import { Img, interpolate, staticFile } from "remotion";
import { useClock } from "../firstgen/ui";
import { Card, Screens, Tap, Caret, typed, num, Pane, Tag, D, S, SITE, k01, clamp, ease, INTER, GEIST, SERIF, SANS } from "../fgclean/Clean";
import type { Box } from "../fgclean/Clean";

type Trade = { biz: string; short: string; find: string; domain: string; services: string[]; reviewLines: string[]; rev: string[][];
  leadService: string; leadShort: string; leadSnippet: string; leadSearch: string; leadRows: string[][]; watchPages: string[][];
  searches: [string, number, number][]; chat1: string;
  newCard: { x: number; y: number; w: number; h: number } };
export const TRADE: Record<string, Trade> = {
  hvac: { biz: "Ridgeline Heating & Air", short: "Ridgeline", find: "Ridgeline Heating Larkhaven", domain: "ridgelineair.com",
    services: ["AC repair", "Furnace repair", "AC installation", "Heat pump installation"],
    reviewLines: ["★★★★★ “Fixed our AC same day”", "★★★★★ “Clear price up front”", "★★★★★ “Heat back on in an hour”"],
    rev: [["Dana R.", "Fixed our AC the same day."], ["Marcus T.", "Clear price, no surprises."]],
    // round 2 (user): the owner's text reads "Furnace stopped working, house is 58°" (was "AC not cooling, upstairs is 84°"); the
    // lead's service + search follow it so the card doesn't contradict itself
    leadService: "Furnace repair", leadShort: "Furnace stopped working, house is 58°", leadSnippet: "Furnace stopped working, house is 58°.",
    leadSearch: "furnace repair larkhaven", leadRows: [["Ellie K.", "AC repair", "Yesterday"], ["Dana R.", "Maintenance plan", "Mon"]],
    watchPages: [["AC repair", "9 leads · 212 visits"], ["Furnace repair", "6 leads · 180 visits"], ["Larkhaven", "4 leads · 96 visits"], ["Duct cleaning", "0 leads · 140 visits"]],
    searches: [["ac repair larkhaven", 3, 2], ["furnace repair larkhaven", 4, 3], ["hvac company ashbury", 8, 1]],
    chat1: "Make my headline about same-day AC repair",
    newCard: { x: 30, y: 589, w: 243, h: 440 } },          // Duct cleaning in services-5.png (CSS px, measured in the DOM)
  plumbing: { biz: "Ridgeline Plumbing", short: "Ridgeline", find: "Ridgeline Plumbing Larkhaven", domain: "ridgelineplumbing.com",
    services: ["Drain cleaning", "Water heater repair", "Leak repair", "Sewer line repair"],
    reviewLines: ["★★★★★ “Fixed our leak same day”", "★★★★★ “Clear price up front”", "★★★★★ “Hot water back in an hour”"],
    rev: [["Dana R.", "Fixed our leak the same day."], ["Marcus T.", "Clear price, no surprises."]],
    leadService: "Drain cleaning", leadShort: "Kitchen sink backed up", leadSnippet: "Kitchen sink is backed up and won't drain at all.",
    leadSearch: "drain cleaning larkhaven", leadRows: [["Ellie K.", "Water heater repair", "Yesterday"], ["Dana R.", "Leak repair", "Mon"]],
    watchPages: [["Drain cleaning", "9 leads · 212 visits"], ["Water heater repair", "6 leads · 180 visits"], ["Larkhaven", "4 leads · 96 visits"], ["Repiping", "0 leads · 140 visits"]],
    searches: [["plumber larkhaven", 3, 2], ["drain cleaning larkhaven", 4, 3], ["water heater ashbury", 8, 1]],
    chat1: "Make my headline about same-day drain cleaning",
    newCard: { x: 30, y: 616, w: 243, h: 470 } },          // Water heater installation
};
const NicheCtx = createContext("hvac");
const useN = () => TRADE[useContext(NicheCtx)] ?? TRADE.hvac;
export const withNiche = <P extends object>(C: React.FC<P>): React.FC<P & { niche?: string }> =>
  (props) => <NicheCtx.Provider value={props.niche ?? "hvac"}><C {...props} /></NicheCtx.Provider>;

// SiteShot (as fgclean's): captures of the trade's sample site, public/fghvac/site-<niche>/*.png at 2× (1280 CSS px = card width).
const SiteShot: React.FC<{ src: string; to?: string; fade?: number; css?: number; zoom?: number; cx?: number; top?: number; scroll?: [number, number, number, number] }> =
  ({ src, to, fade = 0, css = 1280, zoom, cx, top = 0, scroll }) => {
  const { t, width: fw } = useClock(); const niche = useContext(NicheCtx);
  const cardW = 0.92 * fw; const z = zoom ?? css; const k = cardW / z;
  const y = scroll ? interpolate(t, [scroll[2], scroll[3]], [scroll[0], scroll[1]], { ...clamp, easing: ease }) : top;
  const x0 = (cx ?? css / 2) - z / 2;
  const im = (f: string, o: number) => <Img src={staticFile(`fghvac/site-${niche}/${f}`)} style={{ position: "absolute", left: -x0 * k, top: -y * k, width: css * k, opacity: o }} />;
  return <div style={{ position: "absolute", inset: 0, overflow: "hidden", background: "#f7f4ee" }}>{im(src, 1)}{to ? im(to, fade) : null}</div>;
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
export const HxFix: React.FC<{ box: Box; fixedAt: number; jobsAt: number }> = ({ box, fixedAt, jobsAt }) => {
  const n = useN();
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
export const HxPrice: React.FC<{ box: Box; mode?: "intro" | "trial"; freeAt: number; thirtyAt: number; priceAt?: number; cancelAt?: number; nothingAt?: number }> =
  ({ box, mode = "intro", freeAt, thirtyAt, priceAt = 1e9, cancelAt, nothingAt = 1e9 }) => {
  const n = useN();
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
export const HxWatch: React.FC<{ box: Box; pagesAt: number; quoteAt: number; townsAt: number; googleAt: number }> = ({ box, pagesAt, quoteAt, townsAt, googleAt }) => {
  const n = useN();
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
          const rows = n.watchPages;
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
          const msg = n.leadSnippet;
          return (
            <Pane title="What they said" right={<div style={{ fontSize: 34 * u, color: D.mute }}>Marcus T.</div>}>
              <div style={{ fontSize: 46 * u, lineHeight: 1.35, fontWeight: 500 }}>{typed(msg, l, 0.05, 0.85)}<Caret h={46} /></div>
              <div style={{ fontSize: 34 * u, color: D.mute, marginTop: 28 * u }}>Quote request · from your {n.leadService} page</div>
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
        const rows = n.searches;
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

// ── BETTER (1C): Day 1 → Day 30; the changes appear on their own on Brent's words ─────────────────────────────────
export const HxBetter: React.FC<{ box: Box; headlineAt: number; formAt: number; pagesAt: number }> = ({ box, headlineAt, formAt, pagesAt }) => {
  const n = useN();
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
export const HxEdit: React.FC<{ box: Box; focusAt: number; typeAt: number; sendAt: number; previewAt: number; publishAt: number; text: string; subAt?: number; chipsAt?: number[] }> =
  ({ box, focusAt, typeAt, sendAt, previewAt, publishAt, text, subAt = 0.3, chipsAt = [0.5, 0.75] }) => {
  const n = useN();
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
              <SiteShot src="services-4.png" to="services-5.png" fade={k01(t, previewAt + 0.25, 0.12)} css={820} zoom={820} top={n.newCard.y - 14} />
              <div style={{ position: "absolute", left: (n.newCard.x - 3) * (993.6 / 820) * u, top: 11 * (993.6 / 820) * u, width: (n.newCard.w + 6) * (993.6 / 820) * u,
                height: Math.min((n.newCard.h + 6) * (993.6 / 820) * u, (588 - 96 - 26) * u - 11 * (993.6 / 820) * u),
                borderRadius: 10 * u, boxShadow: `0 0 0 ${5 * u}px ${D.green}`, opacity: k01(t, previewAt + 0.35, 0.3) }} />
            </div>
          </div>
        );
      }} />
    </Card>
  );
};

// ── START: firstgen.dev/start?ads=clean — "Where should we send your leads?" → Continue → "Let's find your business." ─
export const HxStart: React.FC<{ box: Box; tapAt: number; nextAt: number }> = ({ box, tapAt, nextAt }) => {
  const n = useN();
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
              <span>{typed(n.short, l, 0.15, 0.8)}<Caret h={42} /></span></div>
          </div>
        </div>
      )} />
    </Card>
  );
};

const rise = (p: number, u: number, d = 24) => ({ opacity: p, transform: `translateY(${(1 - p) * d * u}px)` });
const pop = (t: number, at: number, amp = 0.08) => 1 + amp * Math.sin(Math.PI * Math.max(0, Math.min(1, (t - at) / 0.4)));
const Check: React.FC<{ on: number; size: number }> = ({ on, size }) => {
  const { u } = useClock();
  return <div style={{ width: size * u, height: size * u, borderRadius: 99, flex: "none", background: on > 0.5 ? D.green : "#fff", boxShadow: `0 0 0 ${2 * u}px ${on > 0.5 ? D.green : "#d4d4d8"}`,
    color: "#fff", display: "flex", alignItems: "center", justifyContent: "center", fontSize: size * 0.6 * u, fontWeight: 700, transform: `scale(${0.85 + 0.15 * on})` }}>{on > 0.5 ? "✓" : ""}</div>;
};
// ── FLIP (Ad A hook): three boxes, 1–2 words each. Other companies: Pay first → Wait → Works? — "flipped" turns
// each box over to FirstGen's order: $0 today → It works → Then pay.
export const HxFlip: React.FC<{ box: Box; moneyAt: number; waitAt: number; worksAt: number; flipAt: number }> = ({ box, moneyAt, waitAt, worksAt, flipAt }) => {
  const n = useN();
  const { t, u, total } = useClock();
  const front = [["Pay", "first"], ["Wait", "weeks"], ["Works?", ""]];
  const back = [["$0", "today"], ["It", "works"], ["Then", "pay"]];
  const at = [moneyAt, waitAt, worksAt];
  const flip = (i: number) => k01(t, flipAt + i * 0.14, 0.5);
  return (
    <Card box={box} bg={D.chrome}>
      <Screens at={[0]} end={total} render={() => {
        const f0 = flip(0) > 0.5;
        return (
          <div style={{ position: "absolute", inset: 0, padding: `${36 * u}px ${40 * u}px`, fontFamily: INTER, color: D.ink }}>
            <div style={{ height: 90 * u, position: "relative" }}>
              <div style={{ position: "absolute", fontSize: 60 * u, fontWeight: 700, letterSpacing: "-0.025em", opacity: 1 - k01(t, flipAt, 0.25) }}>Most website companies</div>
              <div style={{ position: "absolute", display: "flex", alignItems: "center", gap: 18 * u, opacity: k01(t, flipAt + 0.1, 0.3) }}>
                <img src={staticFile("fgclean/firstgen-lockup.svg")} style={{ height: 64 * u }} /></div>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 22 * u, marginTop: 30 * u, perspective: 1600 * u }}>
              {front.map((fw, i) => {
                const p = flip(i); const showBack = p > 0.5; const inP = k01(t, at[i] - 0.1, 0.35); const boxIn = k01(t, 0.05 + i * 0.1, 0.35);
                const w = showBack ? back[i] : inP > 0.02 ? fw : ["?", ""]; const key = showBack ? D.green : i === 2 ? D.pinkText : D.ink;
                return (
                  <div key={i} style={{ height: 330 * u, borderRadius: 20 * u, background: showBack ? "#fff" : "#fff", boxShadow: `0 0 0 ${(showBack ? 4 : 2) * u}px ${showBack ? D.green : D.line}`,
                    display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 6 * u, opacity: showBack ? 1 : boxIn,
                    transform: `rotateY(${p * 180 + (showBack ? 180 : 0)}deg) translateY(${(1 - boxIn) * 30 * u}px) scale(${pop(t, at[i], 0.05)})` }}>
                    <div style={{ fontSize: 30 * u, fontWeight: 600, color: D.mute, marginBottom: 10 * u }}>Step {i + 1}</div>
                    <div style={{ fontSize: 74 * u, fontWeight: 700, letterSpacing: "-0.03em", color: w[0] === "?" ? "#d4d4d8" : key, lineHeight: 1, opacity: w[0] === "?" ? 1 : showBack ? 1 : inP }}>{w[0]}</div>
                    {w[1] ? <div style={{ fontSize: 74 * u, fontWeight: 700, letterSpacing: "-0.03em", color: key, lineHeight: 1 }}>{w[1]}</div> : null}
                  </div>
                );
              })}
            </div>
          </div>
        );
      }} />
    </Card>
  );
};

// ── PAGES: page tiles build, the count runs to 31 → service pages → town pages (→ reviews) — one screen each ──────
export const HxPages: React.FC<{ box: Box; servicesAt: number; townsAt: number; reviewsAt?: number }> = ({ box, servicesAt, townsAt, reviewsAt }) => {
  const n = useN();
  const { u, total } = useClock();
  const at = [0, servicesAt, townsAt, ...(reviewsAt !== undefined ? [reviewsAt] : [])];
  const list = (title: string, n: string, rows: string[], l: number) => (
    <Pane title={title} right={<div style={{ fontSize: 60 * u, fontWeight: 700, color: D.green, fontVariantNumeric: "tabular-nums" }}>{n}</div>}>
      <div style={{ display: "grid", gap: 14 * u }}>
        {rows.map((r, k) => { const p = k01(l, 0.08 + k * 0.16, 0.35); return (
          <div key={r} style={{ display: "flex", alignItems: "center", gap: 22 * u, fontSize: 50 * u, fontWeight: 600, ...rise(p, u) }}>
            <Check on={k01(l, 0.25 + k * 0.16, 0.2)} size={46} />{r}</div>); })}
      </div>
    </Pane>
  );
  return (
    <Card box={box} bg={D.chrome}>
      <Screens at={at} end={total} render={(i, l) => {
        if (i === 0) {
          const n = Math.round(interpolate(l, [0.15, Math.max(1.0, servicesAt - 0.3)], [1, 31], { ...clamp, easing: ease }));
          return (
            <Pane title="Your website" right={<div style={{ fontSize: 96 * u, fontWeight: 700, letterSpacing: "-0.03em", fontVariantNumeric: "tabular-nums", lineHeight: 0.9 }}>{n}<span style={{ fontSize: 44 * u, fontWeight: 600 }}> pages</span></div>}>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(8, 1fr)", gap: 12 * u, marginTop: 10 * u }}>
                {Array.from({ length: 32 }, (_, k) => { const on = k < n; return (
                  <div key={k} style={{ height: 82 * u, borderRadius: 8 * u, background: on ? (k < 1 ? SITE.green : k < 13 ? "#cfe3d6" : "#e8e1d2") : "#f0f0f2",
                    boxShadow: on ? `0 0 0 ${2 * u}px ${k < 1 ? SITE.green : "#d9d2c3"}` : "none", transform: `scale(${on ? 1 : 0.9})`, opacity: k === 31 ? 0 : 1 }} />); })}
              </div>
            </Pane>
          );
        }
        if (i === 1) return list("A page for every service", "12", n.services, l);
        if (i === 2) return list("A page for every town", "18", ["Larkhaven", "Ashbury", "Cold Spring", "Fenwick"], l);
        return list("Your Google reviews", "127", n.reviewLines, l);
      }} />
    </Card>
  );
};

// ── REVIEWS: the Google listing → the reviews land on the site ────────────────────────────────────────────────────
export const HxReviews: React.FC<{ box: Box; siteAt: number }> = ({ box, siteAt }) => {
  const n = useN();
  const { u, total } = useClock();
  const card = (name: string, txt: string, p: number, light: boolean) => (
    <div key={name} style={{ background: light ? "#fff" : "#fff", border: `${2 * u}px solid ${light ? "#d9d2c3" : D.line}`, borderRadius: 14 * u, padding: `${18 * u}px ${24 * u}px`, ...rise(p, u, 50) }}>
      <div style={{ fontSize: 40 * u, color: "#f4b400", letterSpacing: "0.05em" }}>★★★★★</div>
      <div style={{ fontSize: 40 * u, fontWeight: 600, lineHeight: 1.2, margin: `${6 * u}px 0` }}>“{txt}”</div>
      <div style={{ fontSize: 34 * u, color: D.mute }}>{name} · Google</div>
    </div>
  );
  return (
    <Card box={box} bg={D.chrome}>
      <Screens at={[0, siteAt]} end={total} bg={["#fff", "#f7f4ee"]} render={(i, l) => i === 0 ? (
        <div style={{ position: "absolute", inset: 0, padding: `${30 * u}px ${40 * u}px`, fontFamily: INTER, color: D.ink, background: "#fff" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 16 * u }}><img src={staticFile("fgclean/google-g.svg")} style={{ width: 52 * u }} />
            <div style={{ fontSize: 48 * u, fontWeight: 700 }}>{n.biz}</div></div>
          <div style={{ display: "flex", alignItems: "baseline", gap: 16 * u, margin: `${10 * u}px 0 ${18 * u}px` }}>
            <span style={{ fontSize: 72 * u, fontWeight: 700 }}>4.9</span><span style={{ fontSize: 48 * u, color: "#f4b400" }}>★★★★★</span><span style={{ fontSize: 36 * u, color: D.mute }}>127 reviews</span></div>
          <div style={{ display: "grid", gap: 14 * u }}>{n.rev.map(([n, x], k) => card(n, x, k01(l, 0.15 + k * 0.2), false))}</div>
        </div>
      ) : (
        <SiteShot src="reviews.png" css={820} zoom={820} scroll={[0, 60, siteAt + 0.1, siteAt + 1.5]} />
      )} />
    </Card>
  );
};

// ── LEAD: the quote form is sent → the lead lands in Leads → the owner's text → (How they found you) ──────────────
export const HxLead: React.FC<{ box: Box; submitAt: number; dashAt: number; textAt: number; sourceAt?: number }> = ({ box, submitAt, dashAt, textAt, sourceAt }) => {
  const n = useN();
  const { t, u, total, width } = useClock();
  const cardW = box.w * width;
  const at = [0, dashAt, textAt, ...(sourceAt !== undefined ? [sourceAt] : [])];
  return (
    <Card box={box} bg={D.chrome}>
      <Screens at={at} end={total} bg={["#f7f4ee", D.chrome, "#f2f2f7", D.chrome]} render={(i, l) => {
        if (i === 0) {          // the REAL site's quote form (contact step) fills in; tap Next on "submits"
          const k = cardW / 640;                                  // the card shows 640 CSS px across (form captured at 560 px wide)
          return (<>
            <SiteShot src="form-full.png" to="form-filled.png" fade={k01(t, 0.15, Math.max(0.25, submitAt - 0.4))} css={560} zoom={640} top={90} />
            <Tap x={(325 + 40) * k} y={(412 - 90) * k} at={submitAt} />
          </>);
        }
        if (i === 1) {          // Leads: the new row lands on top, green "New"
          const rows = n.leadRows;
          const p = k01(l, 0.1, 0.45);
          return (
            <Pane title="Leads" right={<div style={{ fontSize: 36 * u, color: D.mute }}>This week</div>}>
              <div style={{ height: 150 * u * p, overflow: "hidden" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: `${16 * u}px ${22 * u}px`, borderRadius: 12 * u, background: "#eef7f1", boxShadow: `0 0 0 ${3 * u}px ${D.green}`, transform: `translateY(${(1 - p) * -60 * u}px)` }}>
                  <div><div style={{ fontSize: 60 * u, fontWeight: 700, letterSpacing: "-0.02em" }}>Marcus T.</div><div style={{ fontSize: 36 * u, color: D.ink2 }}>{n.leadService}</div></div>
                  <div style={{ fontSize: 40 * u, fontWeight: 700, color: D.green }}>New · just now</div></div>
              </div>
              {rows.map(([a, b, c]) => (
                <div key={a} style={{ display: "flex", justifyContent: "space-between", fontSize: 38 * u, padding: `${18 * u}px ${22 * u}px`, borderTop: `${2 * u}px solid ${D.line}` }}>
                  <span style={{ fontWeight: 600 }}>{a}</span><span style={{ color: D.ink2 }}>{b}</span><span style={{ color: D.mute }}>{c}</span></div>))}
            </Pane>
          );
        }
        if (i === 2) {          // the owner's text (C12 copy): New lead from your site: {name}, {phone}. "{snippet}" {link}
          const p = k01(l, 0.05, 0.4);
          return (
            <div style={{ position: "absolute", inset: 0, padding: `${30 * u}px ${44 * u}px`, fontFamily: INTER, color: "#111" }}>
              <div style={{ textAlign: "center", fontSize: 34 * u, color: "#6e6e73", marginBottom: 18 * u }}>Text Message · now</div>
              <div style={{ maxWidth: "92%", background: "#e9e9eb", borderRadius: 40 * u, padding: `${24 * u}px ${34 * u}px`, fontSize: 46 * u, lineHeight: 1.25, ...rise(p, u, 60) }}>
                <b>New lead from your site:</b> Marcus T., (317) 555-0148. “{n.leadShort}” <span style={{ color: "#0a66d6" }}>fgn.to/l/8k2</span></div>
            </div>
          );
        }
        return (                // lead detail: How they found you
          <Pane title="How they found you" right={<div style={{ fontSize: 36 * u, color: D.mute }}>Marcus T.</div>}>
            <div style={{ display: "flex", alignItems: "center", gap: 24 * u, marginTop: 16 * u, ...rise(k01(l, 0.1), u) }}>
              <img src={staticFile("fgclean/google-g.svg")} style={{ width: 84 * u }} />
              <div style={{ fontSize: 88 * u, fontWeight: 700, letterSpacing: "-0.03em", color: D.green }}>Google Maps</div></div>
            <div style={{ fontSize: 40 * u, color: D.ink2, marginTop: 30 * u, ...rise(k01(l, 0.4), u) }}>Searched “{n.leadSearch}”</div>
            <div style={{ fontSize: 40 * u, color: D.ink2, marginTop: 14 * u, ...rise(k01(l, 0.65), u) }}>Landed on your {n.leadService} page</div>
          </Pane>
        );
      }} />
    </Card>
  );
};

// ── STEPS (Ad A "use it first"): /start's four steps run down to "Go live · You approve it"; "$0 today" lights ─────
export const HxSteps: React.FC<{ box: Box; runAt: number; firstAt: number }> = ({ box, runAt, firstAt }) => {
  const n = useN();
  const { t, u, total } = useClock();
  const steps = [["Listing and phone", ""], ["Pick a plan", "$0 today"], ["Your site gets built", "You pick an address"], ["Go live", "You approve it"]];
  return (
    <Card box={box} bg={S.page}>
      <Screens at={[0]} end={total} render={() => (
        <div style={{ position: "absolute", inset: 0, padding: `${30 * u}px ${50 * u}px`, fontFamily: GEIST, color: S.ink }}>
          {steps.map(([a, b], k) => {
            const on = k01(t, runAt + k * 0.35, 0.25); const zero = k === 1 && t >= firstAt;
            return (
              <div key={a} style={{ display: "flex", alignItems: "center", gap: 26 * u, padding: `${14 * u}px 0`, borderTop: k ? `${2 * u}px solid #ecebe6` : "none" }}>
                <Check on={on} size={54} />
                <div style={{ flex: 1, fontSize: 50 * u, fontWeight: 600, letterSpacing: "-0.02em" }}>{a}</div>
                {b ? <div style={{ fontSize: zero ? 64 * u : 38 * u, fontWeight: zero ? 700 : 500, color: zero ? D.green : S.soft, transform: `scale(${zero ? pop(t, firstAt, 0.1) : 1})`, transformOrigin: "100% 50%" }}>{b}</div> : null}
              </div>
            );
          })}
        </div>
      )} />
    </Card>
  );
};

// ── TRIAL (Ad A "30 days completely free… real leads"): Day 1 → 30 strip fills, leads drop onto days, $0.00 stays ──
export const HxTrial: React.FC<{ box: Box; leadsAt: number }> = ({ box, leadsAt }) => {
  const n = useN();
  const { t, u, total } = useClock();
  const fill = interpolate(t, [0.1, Math.max(1.2, leadsAt + 0.8)], [0, 30], clamp);
  const leads = [3, 8, 12, 17, 21, 26, 29];
  const nLeads = leads.filter((d, k) => t >= leadsAt + k * 0.12 && d <= fill + 3).length;
  return (
    <Card box={box} bg={S.rail}>
      <Screens at={[0]} end={total} render={() => (
        <div style={{ position: "absolute", inset: 0, padding: `${34 * u}px ${50 * u}px`, fontFamily: GEIST, color: "#fff" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
            <div style={{ fontSize: 66 * u, fontWeight: 700, letterSpacing: "-0.03em" }}>30 days free</div>
            <div style={{ fontSize: 40 * u, fontWeight: 600 }}>Due today <span style={{ color: "#22a06b", fontSize: 60 * u, fontWeight: 700 }}>$0.00</span></div>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(10, 1fr)", gap: 10 * u, marginTop: 30 * u }}>
            {Array.from({ length: 30 }, (_, k) => {
              const on = k < fill; const lead = leads.indexOf(k + 1); const dropped = lead >= 0 && t >= leadsAt + lead * 0.12;
              const dp = lead >= 0 ? k01(t, leadsAt + lead * 0.12, 0.3) : 0;
              return (
                <div key={k} style={{ height: 66 * u, borderRadius: 10 * u, background: on ? "rgba(255,255,255,0.22)" : "rgba(255,255,255,0.07)", position: "relative",
                  display: "flex", alignItems: "center", justifyContent: "center", fontSize: 30 * u, color: on ? "#fff" : "rgba(255,255,255,0.4)", fontVariantNumeric: "tabular-nums" }}>
                  {dropped ? <div style={{ width: 38 * u, height: 38 * u, borderRadius: 99, background: "#22a06b", transform: `scale(${dp}) translateY(${(1 - dp) * -30 * u}px)` }} /> : k + 1}
                </div>
              );
            })}
          </div>
          <div style={{ display: "flex", justifyContent: "space-between", marginTop: 26 * u, fontSize: 44 * u, fontWeight: 600 }}>
            <span>Real customers. Real leads.</span>
            <span style={{ color: "#22a06b", fontSize: 60 * u, fontWeight: 700, opacity: k01(t, leadsAt, 0.2), transform: `scale(${pop(t, leadsAt + 0.3, 0.06)})` }}>{nLeads} leads</span>
          </div>
        </div>
      )} />
    </Card>
  );
};

// ── WAIT (Ad C hook, 2A): a 6-week calendar fills, three call items land, week 6 = "Your site: Coming soon" ────────
export const HxWait: React.FC<{ box: Box; weeksAt: number; callsAt: number; seeAt: number }> = ({ box, weeksAt, callsAt, seeAt }) => {
  const n = useN();
  const { t, u, total } = useClock();
  const wk = interpolate(t, [weeksAt - 0.2, weeksAt + 0.7], [0, 6], clamp);
  const calls: Record<number, string> = { 1: "Kickoff call", 3: "Design call", 5: "Revisions call" };
  return (
    <Card box={box} bg="#fff">
      <Screens at={[0]} end={total} render={() => (
        <div style={{ position: "absolute", inset: 0, padding: `${26 * u}px ${40 * u}px`, fontFamily: INTER, color: D.ink }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 14 * u }}>
            <div style={{ fontSize: 56 * u, fontWeight: 700, letterSpacing: "-0.025em" }}>Your new website</div>
            <div style={{ fontSize: 60 * u, fontWeight: 700, color: D.pinkText, fontVariantNumeric: "tabular-nums", opacity: k01(t, weeksAt - 0.2) }}>{Math.max(1, Math.ceil(wk))} wk</div>
          </div>
          {[1, 2, 3, 4, 5, 6].map((w, k) => {
            const on = k01(t, weeksAt - 0.2 + k * 0.15, 0.25); const call = calls[w]; const ci = [1, 3, 5].indexOf(w);
            const cp = call ? k01(t, callsAt + ci * 0.22, 0.3) : 0; const last = w === 6; const sp = last ? k01(t, seeAt, 0.35) : 0;
            return (
              <div key={w} style={{ display: "flex", alignItems: "center", gap: 20 * u, height: 70 * u, borderTop: `${2 * u}px solid ${D.line}`, opacity: 0.25 + 0.75 * on }}>
                <div style={{ width: 150 * u, fontSize: 36 * u, color: D.mute, fontWeight: 600 }}>Week {w}</div>
                {call ? <div style={{ fontSize: 38 * u, fontWeight: 600, background: D.fill, borderRadius: 10 * u, padding: `${6 * u}px ${18 * u}px`, opacity: cp, transform: `translateX(${(1 - cp) * 40 * u}px) scale(${pop(t, callsAt + ci * 0.22, 0.06)})` }}>📞 {call}</div> : null}
                {last ? <div style={{ fontSize: 40 * u, fontWeight: 700, color: D.pinkText, opacity: sp, transform: `scale(${0.9 + 0.1 * sp})`, transformOrigin: "0 50%" }}>Your site: Coming soon…</div> : null}
              </div>
            );
          })}
        </div>
      )} />
    </Card>
  );
};

// ── BUILD (Ad C "builds your website and your own dashboard in about an hour"): build steps → site → dashboard → done ─
const BUILD = [["Your business", "Listing and phone"], ["Start free", "$0 today"], ["Site built", "From your Google listing"], ["Logo", "Add yours or skip"], ["Domain", "Connect your web address"], ["Approve", "Look over your site"]];
const Steps: React.FC<{ done: number; head: string; right?: React.ReactNode }> = ({ done, head, right }) => {
  const { u } = useClock();
  return (
    <div style={{ position: "absolute", inset: 0, padding: `${24 * u}px ${44 * u}px`, fontFamily: INTER, color: D.ink }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 8 * u }}>
        <div style={{ fontSize: 56 * u, fontWeight: 700, letterSpacing: "-0.025em" }}>{head}</div>{right}</div>
      {BUILD.map(([a, b], k) => { const on = Math.max(0, Math.min(1, done - k)); return (
        <div key={a} style={{ display: "flex", alignItems: "center", gap: 20 * u, height: 76 * u, borderTop: `${2 * u}px solid ${D.line}` }}>
          <Check on={on} size={44} /><div style={{ fontSize: 40 * u, fontWeight: 600, width: 300 * u }}>{a}</div><div style={{ fontSize: 34 * u, color: D.mute }}>{b}</div></div>); })}
    </div>
  );
};
const DashHome: React.FC<{ l: number }> = ({ l }) => {
  const { u } = useClock(); const n = useN();
  const days = [22, 30, 26, 35, 31, 28, 40, 38, 33, 45, 41, 37, 48, 44];
  return (
    <Pane title={`Home · ${n.short}`} right={<img src={staticFile("fgclean/firstgen-lockup.svg")} style={{ height: 40 * u }} />}>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 22 * u }}>
        {[["Website visits", "1,284"], ["New leads", "9"]].map(([a, b], k) => (
          <div key={a} style={{ border: `${2 * u}px solid ${D.line}`, borderRadius: 12 * u, padding: `${16 * u}px ${22 * u}px`, ...rise(k01(l, 0.1 + k * 0.15), u) }}>
            <div style={{ fontSize: 34 * u, color: D.mute }}>{a}</div><div style={{ fontSize: 80 * u, fontWeight: 700, letterSpacing: "-0.03em" }}>{b}</div></div>))}
      </div>
      <div style={{ display: "flex", alignItems: "flex-end", gap: 10 * u, height: 140 * u, marginTop: 20 * u }}>
        {days.map((d, k) => <div key={k} style={{ flex: 1, height: `${d / 48 * 100 * k01(l, 0.2 + k * 0.03, 0.3)}%`, borderRadius: 4 * u, background: k > 10 ? D.ink : "#cfcfd4" }} />)}
      </div>
    </Pane>
  );
};
export const HxBuild: React.FC<{ box: Box; websiteAt: number; dashAt: number; hourAt: number }> = ({ box, websiteAt, dashAt, hourAt }) => {
  const n = useN();
  const { t, u, total } = useClock();
  return (
    <Card box={box} bg="#fff">
      <Screens at={[0, websiteAt, dashAt, hourAt]} end={total} bg={["#fff", SITE.bg, D.chrome, "#fff"]} render={(i, l) => {
        if (i === 1) return <SiteShot src="home-a.png" top={0} />;
        if (i === 2) return <DashHome l={l} />;
        const done = i === 0 ? interpolate(t, [0.1, websiteAt], [0, 3], clamp) : 3 + interpolate(l, [0.05, 0.7], [0, 3], { ...clamp, easing: ease });
        return <Steps done={done} head={i === 0 ? "Building your site" : "Done"} right={
          <div style={{ fontSize: 60 * u, fontWeight: 700, color: i === 3 ? D.green : D.ink, fontVariantNumeric: "tabular-nums" }}>{i === 3 ? "58 min" : `${Math.round(interpolate(t, [0.1, websiteAt], [0, 24], clamp))} min`}</div>} />;
      }} />
    </Card>
  );
};

// ── READY (Ad C "you see the whole thing before you ever pay a dime"): "Your site is ready" → Review my site; $0 today ─
export const HxReady: React.FC<{ box: Box; payAt: number }> = ({ box, payAt }) => {
  const n = useN();
  const { t, u, total } = useClock();
  return (
    <Card box={box} bg="#fff">
      <Screens at={[0]} end={total} render={(i, l) => (
        <div style={{ position: "absolute", inset: 0, padding: `${34 * u}px ${50 * u}px`, fontFamily: INTER, color: D.ink }}>
          <div style={{ display: "flex", alignItems: "center", gap: 20 * u, ...rise(k01(l, 0.05), u) }}><Check on={1} size={64} />
            <div style={{ fontSize: 66 * u, fontWeight: 700, letterSpacing: "-0.03em" }}>Your site is ready</div></div>
          <div style={{ fontSize: 40 * u, color: D.ink2, margin: `${18 * u}px 0 ${26 * u}px`, ...rise(k01(l, 0.25), u) }}>Next: you review your site and approve it.</div>
          <div style={{ display: "flex", gap: 22 * u, alignItems: "center", ...rise(k01(l, 0.45), u) }}>
            <div style={{ height: 100 * u, padding: `0 ${44 * u}px`, borderRadius: 12 * u, background: D.ink, color: "#fff", display: "flex", alignItems: "center", fontSize: 44 * u, fontWeight: 600 }}>Review my site</div>
          </div>
          <div style={{ marginTop: 36 * u, display: "flex", alignItems: "baseline", gap: 20 * u, opacity: 0.35 + 0.65 * k01(t, payAt - 0.1, 0.25) }}>
            <span style={{ fontSize: 44 * u, fontWeight: 600 }}>Due today</span>
            <span style={{ fontSize: 96 * u, fontWeight: 700, color: t >= payAt - 0.1 ? D.green : D.ink, letterSpacing: "-0.03em", transform: `scale(${pop(t, payAt, 0.1)})`, display: "inline-block" }}>$0</span></div>
        </div>
      )} />
    </Card>
  );
};

// ── APPROVE (Ad C "About an hour later, it's done. You look it over and you approve it.") ─────────────────────────
export const HxApprove: React.FC<{ box: Box; lookAt: number; approveAt: number }> = ({ box, lookAt, approveAt }) => {
  const n = useN();
  const { t, u, total, width } = useClock();
  const cardW = box.w * width;
  return (
    <Card box={box} bg="#fff">
      <Screens at={[0, lookAt]} end={total} bg={["#fff", SITE.bg]} render={(i, l) => i === 0
        ? <Steps done={interpolate(l, [0.05, 0.6], [5, 6], clamp)} head="Done" right={<div style={{ fontSize: 60 * u, fontWeight: 700, color: D.green }}>58 min</div>} />
        : (
          <div style={{ position: "absolute", inset: 0, overflow: "hidden" }}>
            <SiteShot src="home-full.png" scroll={[0, 1500, lookAt + 0.1, Math.max(lookAt + 0.8, approveAt - 0.2)]} />
            <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 120 * u, background: "#fff", borderTop: `${2 * u}px solid ${D.line}`, display: "flex", alignItems: "center", justifyContent: "space-between", padding: `0 ${36 * u}px`, fontFamily: INTER }}>
              <div style={{ fontSize: 38 * u, color: D.ink2 }}>{t >= approveAt + 0.15 ? "Approved." : "Look it over."}</div>
              <div style={{ height: 84 * u, padding: `0 ${40 * u}px`, borderRadius: 10 * u, background: t >= approveAt + 0.15 ? D.green : D.ink, color: "#fff", display: "flex", alignItems: "center", fontSize: 42 * u, fontWeight: 600 }}>
                {t >= approveAt + 0.15 ? "✓ Approved" : "Approve"}</div>
            </div>
            <Tap x={cardW - 36 * u - 120 * u} y={588 * u - 60 * u} at={approveAt} />
          </div>
        )} />
    </Card>
  );
};

// ── FIND (Ad C "Just type in your business name, we'll pull all your information from Google and build your full website")
export const HxFind: React.FC<{ box: Box; typeAt: number; googleAt: number; buildAt: number }> = ({ box, typeAt, googleAt, buildAt }) => {
  const n = useN();
  const { t, u, total, width } = useClock();
  const cardW = box.w * width;
  return (
    <Card box={box} bg={S.page}>
      <Screens at={[0, buildAt]} end={total} bg={["#fff", SITE.bg]} render={(i, l) => i === 0 ? (
        <div style={{ position: "absolute", inset: 0, padding: `${30 * u}px ${44 * u}px`, fontFamily: GEIST, color: S.ink }}>
          <div style={{ fontSize: 64 * u, fontWeight: 700, letterSpacing: "-0.03em" }}>Let's find your business.</div>
          <div style={{ fontSize: 36 * u, color: S.soft, marginTop: 6 * u, lineHeight: 1.3 }}>We'll pull your services, photos and reviews so you don't have to type them.</div>
          <div style={{ height: 100 * u, marginTop: 22 * u, border: `${2 * u}px solid ${S.field}`, borderRadius: 12 * u, display: "flex", alignItems: "center", gap: 20 * u, padding: `0 ${26 * u}px`, fontSize: 48 * u }}>
            <img src={staticFile("fgclean/google-g.svg")} style={{ width: 48 * u }} />
            <span>{typed(n.find, t, typeAt, Math.max(0.4, googleAt - typeAt - 0.3))}{t < googleAt ? <Caret h={46} /> : null}</span></div>
          <div style={{ marginTop: 18 * u, border: `${3 * u}px solid ${D.green}`, borderRadius: 12 * u, padding: `${16 * u}px ${24 * u}px`, display: "flex", justifyContent: "space-between", alignItems: "center", ...rise(k01(t, googleAt - 0.15), u, 40) }}>
            <div><div style={{ fontSize: 46 * u, fontWeight: 700 }}>{n.biz}</div><div style={{ fontSize: 34 * u, color: S.soft }}>Larkhaven · ★ 4.9 · 127 reviews</div></div>
            <div style={{ fontSize: 40 * u, fontWeight: 700, color: D.green }}>Use this</div></div>
          <Tap x={cardW - 44 * u - 110 * u} y={(30 + 70 + 100 + 22 + 100 + 18 + 70) * u} at={googleAt + 0.45} />
        </div>
      ) : (
        <div style={{ position: "absolute", inset: 0 }}>
          <SiteShot src="home-a.png" top={0} />
          <div style={{ position: "absolute", left: 44 * u, right: 44 * u, bottom: 30 * u, display: "flex", gap: 16 * u }}>
            {["12 services", "48 photos", "127 reviews"].map((x, k) => { const p = k01(l, 0.25 + k * 0.18, 0.35); return (
              <div key={x} style={{ flex: 1, background: "#fff", border: `${2 * u}px solid ${SITE.green}`, borderRadius: 12 * u, padding: `${14 * u}px`, textAlign: "center", fontFamily: INTER, fontSize: 40 * u, fontWeight: 700, color: SITE.green,
                opacity: p, transform: `translateY(${(1 - p) * -160 * u}px) scale(${0.8 + 0.2 * p})` }}>✓ {x}</div>); })}
          </div>
        </div>
      )} />
    </Card>
  );
};

// ── DOMAIN (Ad C "connect your domain with one click and it's live from that moment") ─────────────────────────────
export const HxDomain: React.FC<{ box: Box; clickAt: number; liveAt: number }> = ({ box, clickAt, liveAt }) => {
  const n = useN();
  const { t, u, total, width } = useClock();
  const cardW = box.w * width;
  return (
    <Card box={box} bg="#fff">
      <Screens at={[0, liveAt]} end={total} bg={["#fff", "#fff"]} render={(i, l) => i === 0 ? (
        <div style={{ position: "absolute", inset: 0, padding: `${30 * u}px ${44 * u}px`, fontFamily: INTER, color: D.ink }}>
          <div style={{ fontSize: 60 * u, fontWeight: 700, letterSpacing: "-0.025em" }}>Connect your web address</div>
          <div style={{ height: 92 * u, marginTop: 20 * u, border: `${2 * u}px solid ${D.line}`, borderRadius: 12 * u, display: "flex", alignItems: "center", justifyContent: "space-between", padding: `0 ${26 * u}px`, fontSize: 46 * u }}>
            <span>{typed(n.domain, l, 0.1, 0.5)}</span><span style={{ fontSize: 36 * u, fontWeight: 700, color: D.green, opacity: k01(l, 0.65) }}>Found</span></div>
          <div style={{ height: 110 * u, marginTop: 22 * u, borderRadius: 12 * u, background: D.ink, color: "#fff", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 48 * u, fontWeight: 600,
            transform: `scale(${t >= clickAt && t < clickAt + 0.15 ? 0.97 : 1})`, ...{ opacity: k01(l, 0.4) } }}>Connect with GoDaddy</div>
          <div style={{ fontSize: 36 * u, color: D.mute, marginTop: 18 * u }}>Nothing changes until you approve your site. Your email keeps working.</div>
          <Tap x={cardW / 2} y={(30 + 66 + 20 + 92 + 22 + 55) * u} at={clickAt} />
        </div>
      ) : (
        <div style={{ position: "absolute", inset: 0, padding: `${44 * u}px ${50 * u}px`, fontFamily: INTER, color: D.ink }}>
          <div style={{ display: "flex", alignItems: "center", gap: 22 * u, ...rise(k01(l, 0.05), u) }}><span style={{ width: 30 * u, height: 30 * u, borderRadius: 99, background: D.dot, boxShadow: `0 0 0 ${10 * u * (0.5 + 0.5 * Math.sin(t * 6))}px rgba(40,150,96,0.25)` }} />
            <span style={{ fontSize: 52 * u, fontWeight: 700, color: D.green }}>Live</span></div>
          <div style={{ fontSize: 44 * u, color: D.ink2, marginTop: 24 * u }}>Your site is live at</div>
          <div style={{ fontSize: 96 * u, fontWeight: 700, letterSpacing: "-0.035em", ...rise(k01(l, 0.15), u) }}>{n.domain}</div>
          <div style={{ fontSize: 40 * u, color: D.ink2, marginTop: 10 * u, opacity: k01(l, 0.5) }}>You're done.</div>
        </div>
      )} />
    </Card>
  );
};

// ── CHAT (Ad C "No designer, no waiting weeks, no calling anyone to make changes"): two requests, each done, Live ──
export const HxChat: React.FC<{ box: Box; chatAt?: number; msg1At: number; liveAt: number; msg2At: number }> = ({ box, chatAt = 0, msg1At, liveAt, msg2At }) => {
  const n = useN();
  const { t, u, total } = useClock();
  const bubble = (txt: string, at: number, me: boolean) => { const p = k01(t, at, 0.3); return (
    <div style={{ display: "flex", justifyContent: me ? "flex-end" : "flex-start", ...rise(p, u, 40) }}>
      <div style={{ maxWidth: "86%", background: me ? "#ececee" : "#eef7f1", color: me ? D.ink : D.green, borderRadius: 22 * u, padding: `${14 * u}px ${24 * u}px`, fontSize: me ? 44 * u : 40 * u, fontWeight: me ? 600 : 700, lineHeight: 1.15 }}>{txt}</div>
    </div>); };
  const shift = interpolate(t, [msg2At - 0.1, msg2At + 0.3], [0, 1], { ...clamp, easing: ease });
  return (
    <Card box={box} bg={D.chrome}>
      <Screens at={chatAt > 0 ? [0, chatAt] : [0]} end={total} render={(i, l) => chatAt > 0 && i === 0 ? <DashHome l={l} /> : (   // "That's FirstGen…" = the owner's dashboard
        <div style={{ position: "absolute", inset: 18 * u, background: D.pane, borderRadius: 12 * u, boxShadow: `0 0 0 ${2 * u}px ${D.line}`, fontFamily: INTER, padding: `${24 * u}px ${34 * u}px`, overflow: "hidden" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 36 * u, color: D.ink2, marginBottom: 16 * u }}>
            <span style={{ display: "flex", alignItems: "center", gap: 12 * u }}><span style={{ width: 16 * u, height: 16 * u, borderRadius: 99, background: D.dot }} />{t >= liveAt ? "Live · just now" : "In your preview. Not live until you publish"}</span>
            <span style={{ fontSize: 34 * u, fontWeight: 600, color: "#fff", background: D.ink, borderRadius: 10 * u, padding: `${8 * u}px ${22 * u}px`, transform: `scale(${t >= liveAt && t < liveAt + 0.15 ? 0.92 : 1})` }}>{t >= liveAt ? "Live" : "Publish"}</span>
          </div>
          <div style={{ display: "grid", gap: 12 * u, transform: `translateY(${-shift * 0 * u}px)` }}>
            {bubble(n.chat1, msg1At, true)}
            {bubble("✓ Done. Headline updated.", msg1At + 0.6, false)}
            {bubble("We're open Saturdays 8 to 2 now", msg2At, true)}
            {bubble("✓ Done. Hours updated.", msg2At + 0.6, false)}
          </div>
        </div>
      )} />
    </Card>
  );
};

