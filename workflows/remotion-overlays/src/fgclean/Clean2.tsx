// brent-cleaning-ads — card components for Ads A and C (2026-12-07, round 2). Same rules as Clean.tsx + the template
// rules in projects/brent-cleaning-ads/NOTES.md: one screen at a time, the card always full and moving to Brent's words,
// headline + key row ~2× the body (body ≥ 34 px, key ≥ 60 px in the 994 × 588 card), no purple fills (green / bold /
// real platform styling). Real copy from firstgen-platform (build-bar.tsx, domain-step.tsx, connect-flow.tsx,
// trial-flow.tsx) and firstgen.dev/start?ads=clean. Sample business: Fern & Fold Home Cleaning, Larkhaven (made up).
import React from "react";
import { interpolate, staticFile } from "remotion";
import { useClock } from "../firstgen/ui";
import { Card, Screens, Tap, Caret, typed, num, Pane, Fern, D, S, SITE, k01, clamp, ease, INTER, GEIST, SERIF, SANS, SiteShot } from "./Clean";
import type { Box } from "./Clean";

const rise = (p: number, u: number, d = 24) => ({ opacity: p, transform: `translateY(${(1 - p) * d * u}px)` });
const pop = (t: number, at: number, amp = 0.08) => 1 + amp * Math.sin(Math.PI * Math.max(0, Math.min(1, (t - at) / 0.4)));
const Check: React.FC<{ on: number; size: number }> = ({ on, size }) => {
  const { u } = useClock();
  return <div style={{ width: size * u, height: size * u, borderRadius: 99, flex: "none", background: on > 0.5 ? D.green : "#fff", boxShadow: `0 0 0 ${2 * u}px ${on > 0.5 ? D.green : "#d4d4d8"}`,
    color: "#fff", display: "flex", alignItems: "center", justifyContent: "center", fontSize: size * 0.6 * u, fontWeight: 700, transform: `scale(${0.85 + 0.15 * on})` }}>{on > 0.5 ? "✓" : ""}</div>;
};
const SiteBar: React.FC<{ right?: React.ReactNode }> = ({ right }) => {
  const { u } = useClock();
  return (
    <div style={{ height: 92 * u, display: "flex", alignItems: "center", justifyContent: "space-between", padding: `0 ${40 * u}px`, borderBottom: `${2 * u}px solid #e2dccf`, fontFamily: SANS, color: SITE.ink }}>
      <div style={{ display: "flex", alignItems: "center", gap: 12 * u, fontFamily: SERIF, fontSize: 42 * u }}><Fern size={46 * u} />Fern &amp; Fold</div>{right}
    </div>
  );
};

// ── FLIP (Ad A hook): three boxes, 1–2 words each. Other companies: Pay first → Wait → Works? — "flipped" turns
// each box over to FirstGen's order: $0 today → It works → Then pay.
export const CxFlip: React.FC<{ box: Box; moneyAt: number; waitAt: number; worksAt: number; flipAt: number }> = ({ box, moneyAt, waitAt, worksAt, flipAt }) => {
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
export const CxPages: React.FC<{ box: Box; servicesAt: number; townsAt: number; reviewsAt?: number }> = ({ box, servicesAt, townsAt, reviewsAt }) => {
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
        if (i === 1) return list("A page for every service", "12", ["Deep cleaning", "Move-out cleaning", "Recurring cleaning", "Office cleaning"], l);
        if (i === 2) return list("A page for every town", "18", ["Larkhaven", "Ashbury", "Cold Spring", "Fenwick"], l);
        return list("Your Google reviews", "127", ["★★★★★ “Spotless, every time”", "★★★★★ “On time and thorough”", "★★★★★ “Worth every penny”"], l);
      }} />
    </Card>
  );
};

// ── REVIEWS: the Google listing → the reviews land on the site ────────────────────────────────────────────────────
const REV = [["Dana R.", "Spotless, every single time."], ["Marcus T.", "On time, thorough, friendly."]];
export const CxReviews: React.FC<{ box: Box; siteAt: number }> = ({ box, siteAt }) => {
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
            <div style={{ fontSize: 48 * u, fontWeight: 700 }}>Fern &amp; Fold Home Cleaning</div></div>
          <div style={{ display: "flex", alignItems: "baseline", gap: 16 * u, margin: `${10 * u}px 0 ${18 * u}px` }}>
            <span style={{ fontSize: 72 * u, fontWeight: 700 }}>4.9</span><span style={{ fontSize: 48 * u, color: "#f4b400" }}>★★★★★</span><span style={{ fontSize: 36 * u, color: D.mute }}>127 reviews</span></div>
          <div style={{ display: "grid", gap: 14 * u }}>{REV.map(([n, x], k) => card(n, x, k01(l, 0.15 + k * 0.2), false))}</div>
        </div>
      ) : (
        <SiteShot src="reviews.png" css={820} zoom={820} scroll={[0, 60, siteAt + 0.1, siteAt + 1.5]} />
      )} />
    </Card>
  );
};

// ── LEAD: the quote form is sent → the lead lands in Leads → the owner's text → (How they found you) ──────────────
export const CxLead: React.FC<{ box: Box; submitAt: number; dashAt: number; textAt: number; sourceAt?: number }> = ({ box, submitAt, dashAt, textAt, sourceAt }) => {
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
          const rows = [["Ellie K.", "Deep cleaning", "Yesterday"], ["Dana R.", "Recurring cleaning", "Mon"]];
          const p = k01(l, 0.1, 0.45);
          return (
            <Pane title="Leads" right={<div style={{ fontSize: 36 * u, color: D.mute }}>This week</div>}>
              <div style={{ height: 150 * u * p, overflow: "hidden" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: `${16 * u}px ${22 * u}px`, borderRadius: 12 * u, background: "#eef7f1", boxShadow: `0 0 0 ${3 * u}px ${D.green}`, transform: `translateY(${(1 - p) * -60 * u}px)` }}>
                  <div><div style={{ fontSize: 60 * u, fontWeight: 700, letterSpacing: "-0.02em" }}>Marcus T.</div><div style={{ fontSize: 36 * u, color: D.ink2 }}>Move-out cleaning</div></div>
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
                <b>New lead from your site:</b> Marcus T., (317) 555-0148. “Move-out clean, 3-bed townhouse” <span style={{ color: "#0a66d6" }}>fgn.to/l/8k2</span></div>
            </div>
          );
        }
        return (                // lead detail: How they found you
          <Pane title="How they found you" right={<div style={{ fontSize: 36 * u, color: D.mute }}>Marcus T.</div>}>
            <div style={{ display: "flex", alignItems: "center", gap: 24 * u, marginTop: 16 * u, ...rise(k01(l, 0.1), u) }}>
              <img src={staticFile("fgclean/google-g.svg")} style={{ width: 84 * u }} />
              <div style={{ fontSize: 88 * u, fontWeight: 700, letterSpacing: "-0.03em", color: D.green }}>Google Maps</div></div>
            <div style={{ fontSize: 40 * u, color: D.ink2, marginTop: 30 * u, ...rise(k01(l, 0.4), u) }}>Searched “move out cleaning larkhaven”</div>
            <div style={{ fontSize: 40 * u, color: D.ink2, marginTop: 14 * u, ...rise(k01(l, 0.65), u) }}>Landed on your Move-out cleaning page</div>
          </Pane>
        );
      }} />
    </Card>
  );
};

// ── STEPS (Ad A "use it first"): /start's four steps run down to "Go live · You approve it"; "$0 today" lights ─────
export const CxSteps: React.FC<{ box: Box; runAt: number; firstAt: number }> = ({ box, runAt, firstAt }) => {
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
export const CxTrial: React.FC<{ box: Box; leadsAt: number }> = ({ box, leadsAt }) => {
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
export const CxWait: React.FC<{ box: Box; weeksAt: number; callsAt: number; seeAt: number }> = ({ box, weeksAt, callsAt, seeAt }) => {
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
const SiteHero: React.FC<{ l: number; town?: string }> = ({ l, town = "Larkhaven" }) => {
  const { u } = useClock();
  return (
    <div style={{ position: "absolute", inset: 0, background: SITE.bg, fontFamily: SANS, color: SITE.ink }}>
      <SiteBar right={<div style={{ fontFamily: INTER, fontSize: 34 * u, fontWeight: 700, background: "#111", color: "#fff", borderRadius: 8 * u, padding: `${10 * u}px ${20 * u}px` }}>Get a quote</div>} />
      <div style={{ padding: `${30 * u}px ${44 * u}px` }}>
        <div style={{ fontSize: 30 * u, fontWeight: 700, letterSpacing: "0.12em", color: SITE.green, ...rise(k01(l, 0.05), u) }}>HOUSE CLEANING · {town.toUpperCase()}</div>
        <div style={{ fontFamily: SERIF, fontSize: 84 * u, lineHeight: 1.02, margin: `${12 * u}px 0`, ...rise(k01(l, 0.15), u) }}>Cleaning services in {town}</div>
        <div style={{ display: "flex", gap: 22 * u, fontSize: 38 * u, ...rise(k01(l, 0.3), u) }}><span style={{ color: "#f4b400" }}>★★★★★</span><b>4.9</b><span style={{ color: "#5d5a52" }}>127 Google reviews</span></div>
      </div>
    </div>
  );
};
const DashHome: React.FC<{ l: number }> = ({ l }) => {
  const { u } = useClock();
  const days = [22, 30, 26, 35, 31, 28, 40, 38, 33, 45, 41, 37, 48, 44];
  return (
    <Pane title="Home · Fern & Fold" right={<img src={staticFile("fgclean/firstgen-lockup.svg")} style={{ height: 40 * u }} />}>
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
export const CxBuild: React.FC<{ box: Box; websiteAt: number; dashAt: number; hourAt: number }> = ({ box, websiteAt, dashAt, hourAt }) => {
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
export const CxReady: React.FC<{ box: Box; payAt: number }> = ({ box, payAt }) => {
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
export const CxApprove: React.FC<{ box: Box; lookAt: number; approveAt: number }> = ({ box, lookAt, approveAt }) => {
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
export const CxFind: React.FC<{ box: Box; typeAt: number; googleAt: number; buildAt: number }> = ({ box, typeAt, googleAt, buildAt }) => {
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
            <span>{typed("Fern & Fold Larkhaven", t, typeAt, Math.max(0.4, googleAt - typeAt - 0.3))}{t < googleAt ? <Caret h={46} /> : null}</span></div>
          <div style={{ marginTop: 18 * u, border: `${3 * u}px solid ${D.green}`, borderRadius: 12 * u, padding: `${16 * u}px ${24 * u}px`, display: "flex", justifyContent: "space-between", alignItems: "center", ...rise(k01(t, googleAt - 0.15), u, 40) }}>
            <div><div style={{ fontSize: 46 * u, fontWeight: 700 }}>Fern &amp; Fold Home Cleaning</div><div style={{ fontSize: 34 * u, color: S.soft }}>Larkhaven · ★ 4.9 · 127 reviews</div></div>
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
export const CxDomain: React.FC<{ box: Box; clickAt: number; liveAt: number }> = ({ box, clickAt, liveAt }) => {
  const { t, u, total, width } = useClock();
  const cardW = box.w * width;
  return (
    <Card box={box} bg="#fff">
      <Screens at={[0, liveAt]} end={total} bg={["#fff", "#fff"]} render={(i, l) => i === 0 ? (
        <div style={{ position: "absolute", inset: 0, padding: `${30 * u}px ${44 * u}px`, fontFamily: INTER, color: D.ink }}>
          <div style={{ fontSize: 60 * u, fontWeight: 700, letterSpacing: "-0.025em" }}>Connect your web address</div>
          <div style={{ height: 92 * u, marginTop: 20 * u, border: `${2 * u}px solid ${D.line}`, borderRadius: 12 * u, display: "flex", alignItems: "center", justifyContent: "space-between", padding: `0 ${26 * u}px`, fontSize: 46 * u }}>
            <span>{typed("fernandfold.com", l, 0.1, 0.5)}</span><span style={{ fontSize: 36 * u, fontWeight: 700, color: D.green, opacity: k01(l, 0.65) }}>Found</span></div>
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
          <div style={{ fontSize: 96 * u, fontWeight: 700, letterSpacing: "-0.035em", ...rise(k01(l, 0.15), u) }}>fernandfold.com</div>
          <div style={{ fontSize: 40 * u, color: D.ink2, marginTop: 10 * u, opacity: k01(l, 0.5) }}>You're done.</div>
        </div>
      )} />
    </Card>
  );
};

// ── CHAT (Ad C "No designer, no waiting weeks, no calling anyone to make changes"): two requests, each done, Live ──
export const CxChat: React.FC<{ box: Box; chatAt?: number; msg1At: number; liveAt: number; msg2At: number }> = ({ box, chatAt = 0, msg1At, liveAt, msg2At }) => {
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
            {bubble("Make my headline about move-out cleans", msg1At, true)}
            {bubble("✓ Done. Headline updated.", msg1At + 0.6, false)}
            {bubble("We're open Saturdays 8 to 2 now", msg2At, true)}
            {bubble("✓ Done. Hours updated.", msg2At + 0.6, false)}
          </div>
        </div>
      )} />
    </Card>
  );
};

export { num };
