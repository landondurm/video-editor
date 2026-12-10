// Round-3 animations (approved from ANIMATION-PITCH.md): the ads' phone search story, the quote form, the "Build my
// website" tap; the explainer's build steps, domain connect flow and phone-tap-to-lead. Same look as AppUI.tsx
// (Geist, sampled FirstGen colours). Every label that exists in the product is the product's own (sources in comments);
// businesses are made up (555 numbers). Each piece eases in and out and holds at least ~2 s.
import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, OffthreadVideo, Sequence, staticFile } from "remotion";
import { useClock } from "./ui";
import { Box, Cam, Check, clamp, Cursor, font, Frame, GEIST, K, p01, Win } from "./AppUI";

const ease = Easing.bezier(0.22, 1, 0.36, 1);
const typed = (s: string, t: number, a: number, cps = 16) => s.slice(0, Math.max(0, Math.min(s.length, Math.floor((t - a) * cps))));

// a finger-tap marker (phones): soft dot that presses + ripples
const Tap: React.FC<{ t: number; x: number; y: number; at: number; show?: [number, number] }> = ({ t, x, y, at, show }) => {
  const [a, b] = show ?? [at - 0.35, at + 0.45];
  if (t < a || t > b) return null;
  const k = t < at ? (t - a) / Math.max(0.01, at - a) : 1;
  const rip = t >= at ? (t - at) / 0.45 : 0;
  return (
    <div style={{ position: "absolute", left: x - 16, top: y - 16, width: 32, height: 32, pointerEvents: "none", zIndex: 20 }}>
      <div style={{ position: "absolute", inset: 0, borderRadius: 99, background: "rgba(0,0,0,0.28)", transform: `scale(${t >= at && t < at + 0.15 ? 0.8 : 1})`, opacity: k }} />
      {t >= at && <div style={{ position: "absolute", left: -20 * rip, top: -20 * rip, width: 32 + 40 * rip, height: 32 + 40 * rip, borderRadius: 99,
        border: "2px solid rgba(0,0,0,0.35)", opacity: 1 - rip }} />}
    </div>
  );
};

const Stars: React.FC<{ v: number; n: number }> = ({ v, n }) => (
  <span style={font(11, 500, K.muted)}><span style={{ color: "#e0a100" }}>{"★★★★★".slice(0, Math.round(v))}</span> {v.toFixed(1)} ({n})</span>
);

const PhoneShell: React.FC<{ children: React.ReactNode; url?: string }> = ({ children }) => (
  <div style={{ width: 320, height: 660, borderRadius: 46, background: "#111", padding: 10 }}>
    <div style={{ width: 300, height: 640, borderRadius: 37, background: "#fff", overflow: "hidden", position: "relative" }}>{children}</div>
  </div>
);

// slide between scenes: the incoming screen pushes in from the right (or left for "back")
const scene = (t: number, a: number, b: number, back = false) => {
  const pin = p01(t, a, 0.35), pout = p01(t, b, 0.35);
  const x = (1 - pin) * (back ? -300 : 300) + pout * -300;
  return { vis: t >= a - 0.01 && t < b + 0.36, style: { position: "absolute" as const, inset: 0, transform: `translateX(${x}px)` } };
};

// ── Ads A1–A4: "Homeowners look you up before they ever call, and if they find nothing, or if the website looks like
//    it's from 2012, they move on to the next guy." — then (B2a) the clean FirstGen site, all on ONE phone ──────────
export type StoryProps = { box: Box; clip?: { x: number; y: number; w: number; h: number }; noMap?: boolean; holdDated?: boolean; cam?: Cam; query: string; results: { name: string; v: number; n: number; kind: string }[];
  dated: { name: string; phone: string }; cleanVideo: string; times: { search: number; listing: number; dated: number; back: number; noSiteAt?: number } };

export const PhoneStory: React.FC<StoryProps> = ({ box, clip, noMap = false, holdDated = false, cam, query, results, dated, cleanVideo, times }) => {
  const mapH = noMap ? 0 : 134;                                            // round 5: no map, so all three results (and the taps) stay in the card
  const { t, fps } = useClock();
  const { listing, dated: td, back } = times;
  const r = results;
  const resultsAt = 0.1 + query.length / 45 + 0.05;   // round 7: results within ~0.6 s (no empty phone)
  const S1 = scene(t, -1, listing), S2 = scene(t, listing, td), S3 = scene(t, td, back), S4 = scene(t, back, 999, true);
  const spinner = t >= td && t < td + 0.7;
  const jank = holdDated ? 0 : Math.floor(Math.max(0, t - td - 0.9) / 0.28);   // 2012 site scrolls in jerky steps (round 5: held on the banner)
  return (
    <Frame box={box} designW={320} designH={660} clip={clip} cam={cam}>
      <PhoneShell>
        {/* 1. search: the query types in, results load */}
        {S1.vis && <div style={S1.style}>
          <div style={{ padding: "48px 14px 10px" }}>
            <div style={{ border: `1px solid ${K.line}`, borderRadius: 99, padding: "10px 14px", display: "flex", gap: 8, alignItems: "center", boxShadow: "0 1px 4px rgba(0,0,0,.08)" }}>
              <svg width={14} height={14} viewBox="0 0 16 16"><circle cx={7} cy={7} r={5} stroke="#777" strokeWidth={2} fill="none" /><path d="M11 11 L15 15" stroke="#777" strokeWidth={2} /></svg>
              <div style={font(14, 400)}>{typed(query, t, 0.1, 45)}{t < resultsAt && Math.floor(t * 3) % 2 === 0 ? "|" : ""}</div>
            </div>
          </div>
          <div style={{ opacity: p01(t, resultsAt, 0.4) }}>
            {!noMap && <div style={{ margin: "4px 14px 10px", height: 120, borderRadius: 12, background: "linear-gradient(135deg,#e8eef0,#dfe7e3)", position: "relative" }}>
              {[[60, 50], [150, 70], [230, 40]].map(([x, y], i) => <div key={i} style={{ position: "absolute", left: x, top: y, width: 14, height: 14, borderRadius: "50% 50% 50% 0",
                transform: "rotate(-45deg)", background: "#d93025", opacity: p01(t, resultsAt + 0.1 * i, 0.3) }} />)}
            </div>}
            {r.map((x, i) => (
              <div key={i} style={{ padding: "10px 16px", borderTop: `1px solid ${K.line}`, opacity: p01(t, resultsAt + 0.15 + 0.12 * i, 0.3) }}>
                <div style={font(14, 600)}>{x.name}</div><Stars v={x.v} n={x.n} /><div style={font(11, 400, K.muted)}>{x.kind}</div>
                {i === 0 && times.noSiteAt !== undefined && <div style={{ ...font(11, 600, "#b91c1c"), border: "1.5px dashed #fca5a5", borderRadius: 99, padding: "2px 8px",
                  display: "inline-block", marginTop: 4, opacity: p01(t, times.noSiteAt, 0.35) }}>No website</div>}
              </div>))}
          </div>
          <Tap t={t} x={110} y={times.noSiteAt !== undefined ? 233 + mapH : 258} at={listing - 0.1} />
        </div>}
        {/* 2. the first listing: no website — Call, Directions, Share, nothing to tap for a site */}
        {S2.vis && <div style={{ ...S2.style, background: "#fff" }}>
          <div style={{ height: 150, background: "linear-gradient(135deg,#dfe7e3,#e8eef0)" }} />
          <div style={{ padding: "14px 16px" }}>
            <div style={font(18, 600)}>{r[0].name}</div><Stars v={r[0].v} n={r[0].n} />
            <div style={{ ...font(12, 400, K.muted), marginTop: 2 }}>{r[0].kind}</div>
            <div style={{ display: "flex", gap: 10, marginTop: 16 }}>
              {["Call", "Directions", "Share"].map((b) => <div key={b} style={{ ...font(12, 600, "#1a73e8"), border: `1px solid ${K.line}`, borderRadius: 99, padding: "7px 12px" }}>{b}</div>)}
              <div style={{ width: 70, height: 30, borderRadius: 99, border: `1.5px dashed ${K.stone}`, opacity: p01(t, listing + 0.6, 0.4) }} />
            </div>
            <div style={{ ...font(12, 400, K.muted), marginTop: 14, opacity: p01(t, listing + 0.6, 0.4) }}>No website</div>
          </div>
          <Tap t={t} x={268} y={312} at={td - 0.15} show={[listing + 0.45, td + 0.05]} />
        </div>}
        {/* 3. the next result: a dated site (made up) — slow load, then janky */}
        {S3.vis && <div style={{ ...S3.style, background: "#c0c0c0" }}>
          {spinner ? <AbsoluteFill style={{ background: "#fff", justifyContent: "center", alignItems: "center" }}>
            <div style={{ width: 28, height: 28, borderRadius: 99, border: "3px solid #ddd", borderTopColor: "#888", transform: `rotate(${t * 720}deg)` }} />
          </AbsoluteFill> : <div style={{ transform: `translateY(${-Math.min(jank, 6) * 38}px)`, fontFamily: "Times New Roman, serif",
            backgroundImage: "repeating-linear-gradient(45deg,#c9c9c9 0 6px,#bdbdbd 6px 12px)", minHeight: 900, padding: 10 }}>
            <div style={{ background: "#000080", color: "#ffff00", fontSize: 22, fontWeight: 700, textAlign: "center", padding: "10px 4px" }}>Welcome to {dated.name}!!!</div>
            <div style={{ color: "red", fontSize: 13, whiteSpace: "nowrap", overflow: "hidden", marginTop: 6 }}>
              <span style={{ display: "inline-block", transform: `translateX(${300 - ((t * 90) % 600)}px)` }}>*** CALL US TODAY *** {dated.phone} *** BEST PRICES ***</span></div>
            <div style={{ background: "#fff", border: "3px ridge #888", margin: "10px 0", padding: 10, fontSize: 14, color: "#000" }}>
              <div style={{ color: "#0000ee", textDecoration: "underline" }}>Home</div><div style={{ color: "#0000ee", textDecoration: "underline" }}>Services</div>
              <div style={{ color: "#551a8b", textDecoration: "underline" }}>Contact Us</div></div>
            <div style={{ background: "#ffffcc", border: "2px solid #999", padding: 10, fontSize: 13 }}>This page is under construction. Please check back soon!</div>
            <div style={{ marginTop: 10, fontSize: 11, color: "#333" }}>Visitors: <span style={{ background: "#000", color: "#0f0", fontFamily: "monospace", padding: "0 4px" }}>004213</span></div>
            <div style={{ marginTop: 6, fontSize: 10, color: "#333" }}>Best viewed in Internet Explorer 6. © 2012</div>
          </div>}
          <Tap t={t} x={28} y={62} at={back - 0.12} show={[back - 0.5, back + 0.05]} />
        </div>}
        {/* 4. back, and the clean site (FirstGen's made-up sample business) scrolling smoothly */}
        {S4.vis && <div style={S4.style}>
          {t < back + 1.0 ? <div style={{ position: "absolute", inset: 0, background: "#fff" }}>
            <div style={{ padding: "48px 14px 10px" }}><div style={{ border: `1px solid ${K.line}`, borderRadius: 99, padding: "10px 14px", ...font(14, 400) }}>{query}</div></div>
            <div style={{ height: mapH ? 130 : 0 }} />
            {r.map((x, i) => <div key={i} style={{ padding: "10px 16px", borderTop: `1px solid ${K.line}`, background: i === 2 && t > back + 0.55 ? "#f4f4f5" : "#fff" }}>
              <div style={font(14, 600)}>{x.name}</div><Stars v={x.v} n={x.n} /><div style={font(11, 400, K.muted)}>{x.kind}</div></div>)}
            <Tap t={t} x={120} y={mapH ? 396 : 270} at={back + 0.6} show={[back + 0.3, back + 1.0]} />
          </div> : <div style={{ position: "absolute", inset: 0, opacity: p01(t, back + 1.0, 0.3) }}>
            <Sequence from={Math.round((back + 1.0) * fps)} layout="none">
              <OffthreadVideo src={staticFile(cleanVideo)} startFrom={0} muted style={{ width: 300, height: 640, objectFit: "cover" }} /></Sequence>
          </div>}
        </div>}
      </PhoneShell>
    </Frame>
  );
};

// ── Ads A5: "…people go to your website and they request a quote from you" — the form fills in, Request is clicked ─
export const QuoteForm: React.FC<{ box: Box; biz: string; url: string; job: string; submitAt?: number; size?: [number, number]; cam?: Cam; clip?: Box & { h: number } }> = ({ box, biz, url, job, submitAt, size = [560, 340], cam, clip }) => {
  const [QW, QH] = size;
  const { t, total } = useClock();
  const fields: [string, string][] = [["Name", "Jordan P."], ["Phone", "(317) 555-0143"], ["What do you need?", job]];
  const sub = submitAt ?? total - 0.9;
  const per = (sub - 0.6) / 3;
  const sent = t >= sub + 0.15;
  return (
    <Frame box={box} designW={QW} designH={QH} cam={cam} clip={clip}>
      <div style={{ width: QW, height: QH, borderRadius: 12, overflow: "hidden", background: "#fff", border: `1px solid ${K.line}` }}>
        <div style={{ height: 30, background: "#f4f4f5", borderBottom: `1px solid ${K.line}`, display: "flex", alignItems: "center", gap: 7, padding: "0 12px" }}>
          {["#ff5f57", "#febc2e", "#28c840"].map((c) => <div key={c} style={{ width: 9, height: 9, borderRadius: 9, background: c }} />)}
          <div style={{ ...font(11, 400, K.muted), marginLeft: 10, background: "#fff", borderRadius: 6, padding: "2px 10px" }}>{url}</div>
        </div>
        <div style={{ padding: "16px 22px" }}>
          <div style={font(11, 600, K.muted)}>{biz.toUpperCase()}</div>
          <div style={{ ...font(21, 600), marginTop: 2 }}>Get a free estimate</div>
          {fields.map(([l, v], i) => { const a = 0.35 + i * per; const on = t >= a - 0.2 && t < a + per; return (
            <div key={l} style={{ marginTop: 10 }}>
              <div style={font(11, 500, K.muted)}>{l}</div>
              <div style={{ border: `1.5px solid ${on ? K.purple : K.line}`, borderRadius: 8, padding: "7px 10px", height: 34, boxSizing: "border-box", ...font(13, 400) }}>
                {typed(v, t, a, Math.max(10, v.length / (per * 0.75)))}{on && Math.floor(t * 3) % 2 === 0 ? "|" : ""}</div>
            </div>); })}
          <div style={{ marginTop: 14, display: "inline-flex", gap: 7, alignItems: "center", ...font(13, 600, "#fff"), background: sent ? K.green : K.bar, borderRadius: 99,
            padding: "8px 16px", transform: `scale(${t >= sub && t < sub + 0.18 ? 0.94 : 1})` }}>
            {sent && <svg width={12} height={12} viewBox="0 0 12 12"><path d="M2.5 6.2 L5 8.6 L9.6 3.6" stroke="#fff" strokeWidth={2} fill="none" strokeLinecap="round" /></svg>}
            {sent ? "Sent" : "Request an estimate"}</div>
        </div>
        <Cursor t={t} path={[[sub - 0.75, QW - 140, QH - 10], [sub, 90, 312], [sub + 2, 90, 312]]} clicks={[sub]} />
      </div>
    </Frame>
  );
};

// ── Ads A9: "Click learn more below." — firstgen.dev/go on a phone, a tap on "Build my website" (go.ts GO_CTA) ────
export const GoTap: React.FC<{ box: Box; tapAt?: number; arrowAt?: number; clip?: { x: number; y: number; w: number; h: number } }> = ({ box, tapAt = 1.0, arrowAt, clip }) => {
  const { t } = useClock();
  const pressed = t >= tapAt && t < tapAt + 0.18;
  const arrow = p01(t, arrowAt ?? tapAt + 0.25, 0.4);
  return (
    <Frame box={box} designW={320} designH={660} clip={clip}>
      <PhoneShell>
        <div style={{ background: "#fffefa", position: "absolute", inset: 0, padding: clip ? "30px 20px" : "56px 20px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}><Img src={staticFile("firstgen/lockup-black.svg")} style={{ height: 18 }} /></div>
          <div style={{ ...font(12, 500, K.muted), marginTop: clip ? 20 : 46 }}>$197/mo · No contract</div>
          <div style={{ ...font(27, 600, "#262626"), lineHeight: 1.12, marginTop: 8, letterSpacing: "-0.02em" }}>More booked jobs from people searching nearby.</div>
          <div style={{ marginTop: 28, background: "#18181b", borderRadius: 99, padding: "13px 0", textAlign: "center", ...font(15, 600, "#fff"),
            transform: `scale(${pressed ? 0.95 : 1})` }}>Build my website</div>
          <div style={{ ...font(11, 400, K.muted), textAlign: "center", marginTop: 10 }}>$197/mo. No contract. 30-day money-back guarantee.</div>
          <Tap t={t} x={160} y={clip ? 270 : 322} at={tapAt} show={[tapAt - 0.4, tapAt + 0.5]} />
        </div>
      </PhoneShell>
      <svg width={320} height={110} viewBox="0 0 320 110" style={{ position: "absolute", left: 0, top: clip ? 322 : 520, opacity: arrow }}>
        <path d={`M160 ${8 + 8 * Math.sin(t * 6)} L160 ${66 + 8 * Math.sin(t * 6)}`} stroke="#18181b" strokeWidth={4} strokeLinecap="round" />
        <path d={`M140 ${48 + 8 * Math.sin(t * 6)} L160 ${68 + 8 * Math.sin(t * 6)} L180 ${48 + 8 * Math.sin(t * 6)}`} stroke="#18181b" strokeWidth={4} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </Frame>
  );
};

// ── Explainer X2: "working really hard… about 40 minutes" — the build screen, real steps (lib/funnel/build-steps.ts) ─
export const BuildSteps: React.FC<{ box: Box }> = ({ box }) => {
  const { t, total } = useClock();
  const steps = ["Researching your business", "Designing your site", "Building your pages", "Checking quality", "Fixing what the check found", "Final check"];
  const k = interpolate(t, [0.3, total - 0.4], [0, 2.6], clamp);            // the clip shows the first few steps of a 40-min build
  const cur = Math.min(steps.length - 1, Math.floor(k));
  return (
    <Frame box={box} designW={470} designH={420}>
      <Win title="Building your site" w={470} h={420}>
        <div style={{ padding: "16px 18px 0" }}>
          <div style={font(17, 600)}>We're building your site.</div>
          <div style={{ height: 6, background: K.line, borderRadius: 9, marginTop: 12 }}><div style={{ width: `${(k / steps.length) * 100}%`, height: 6, background: K.purple, borderRadius: 9 }} /></div>
          <div style={{ ...font(12, 500, K.muted), marginTop: 8 }}>{steps[cur]} · step {cur + 1} of {steps.length}</div>
        </div>
        <div style={{ marginTop: 12 }}>
          {steps.map((s, i) => { const done = k >= i + 1; const now = i === cur; return (
            <div key={s} style={{ display: "flex", gap: 12, alignItems: "center", padding: "10px 18px", borderTop: `1px solid ${K.line}` }}>
              {done ? <Check on={1} /> : now ? <div style={{ width: 18, height: 18, borderRadius: 99, border: `2px solid ${K.line}`, borderTopColor: K.purple, transform: `rotate(${t * 540}deg)` }} />
                : <div style={{ width: 18, height: 18, borderRadius: 99, border: `1.5px solid ${K.stone}` }} />}
              <div style={font(14, done || now ? 500 : 400, done || now ? K.ink : K.muted)}>{s}</div>
            </div>); })}
        </div>
      </Win>
    </Frame>
  );
};

// ── Explainer X3: "connect it… click by click" — connect-flow.tsx: the two records + Copy, then Check now → right ──
export const DomainConnect: React.FC<{ box: Box; domain?: string }> = ({ box, domain = "yourbusiness.com" }) => {
  const { t, total } = useClock();
  const recs = [["A", "@", "76.76.21.21"], ["CNAME", "www", "cname.vercel-dns.com"]];
  const c1 = 0.9, c2 = 1.7, chk = Math.min(total - 1.3, 2.9);
  const good = t >= chk + 0.5;
  return (
    <Frame box={box} designW={500} designH={360}>
      <Win title={`Connect ${domain}`} w={500} h={360}>
        <div style={{ padding: "16px 18px" }}>
          <div style={font(13, 400, K.muted)}>Add these two records where you manage your domain. Leave everything else as it is; your email keeps working.</div>
          <div style={{ marginTop: 12, border: `1px solid ${K.line}`, borderRadius: 10 }}>
            {recs.map(([ty, nm, v], i) => { const cc = i === 0 ? c1 : c2; const copied = t >= cc + 0.1; return (
              <div key={ty} style={{ display: "grid", gridTemplateColumns: "60px 46px 1fr 74px", alignItems: "center", padding: "10px 12px", borderTop: i ? `1px solid ${K.line}` : "none" }}>
                <div style={font(13, 600)}>{ty}</div><div style={font(13, 400)}>{nm}</div><div style={{ ...font(13, 400), fontFamily: "ui-monospace, Menlo, monospace" }}>{v}</div>
                <div style={{ ...font(12, 600, copied ? K.green : K.ink), border: `1px solid ${K.line}`, borderRadius: 99, padding: "4px 0", textAlign: "center",
                  transform: `scale(${t >= cc && t < cc + 0.16 ? 0.92 : 1})` }}>{copied ? "Copied" : "Copy"}</div>
              </div>); })}
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 16 }}>
            {good ? <Check on={1} /> : <div style={{ width: 16, height: 16, borderRadius: 99, border: `2px solid ${K.line}`, borderTopColor: K.muted, transform: `rotate(${t * (t >= chk ? 720 : 0)}deg)` }} />}
            <div style={font(14, 600, good ? K.green : K.ink)}>{good ? "Your records are right" : "Waiting for your records"}</div>
          </div>
          <div style={{ ...font(12, 400, K.muted), marginTop: 4, marginLeft: 26 }}>{good ? `Your site goes onto ${domain} when you go live.` : "We check every 30 seconds."}</div>
          <div style={{ position: "absolute", right: 18, bottom: 16, ...font(13, 600, "#fff"), background: K.bar, borderRadius: 99, padding: "7px 15px",
            transform: `scale(${t >= chk && t < chk + 0.16 ? 0.93 : 1})` }}>Check now</div>
        </div>
        <Cursor t={t} path={[[0.3, 520, 300], [c1, 450, 106], [c2 - 0.3, 450, 106], [c2, 450, 150], [chk - 0.35, 450, 150], [chk, 445, 340], [chk + 2, 445, 340]]} clicks={[c1, c2, chk]} />
      </Win>
    </Frame>
  );
};

// ── Explainer X11: "…how it functions, meaning people actually click…" — a tap on the phone site → a lead lands ─────
export const PhoneLead: React.FC<{ box: Box; tapAt?: number }> = ({ box, tapAt = 1.6 }) => {
  const { t } = useClock();
  const lead = p01(t, tapAt + 0.6, 0.45);
  return (
    <Frame box={box} designW={760} designH={660} shadow={false}>
      <div style={{ position: "absolute", left: 0, top: 0, filter: "drop-shadow(0 14px 30px rgba(0,0,0,.28))" }}>
        <PhoneShell>
          <div style={{ position: "absolute", inset: 0, background: "#f5f1ea", padding: "52px 20px" }}>
            <div style={{ ...font(12, 600, "#3f3a33"), letterSpacing: "0.04em" }}>FERN &amp; FOLD</div>
            <div style={{ fontFamily: "Georgia, serif", fontSize: 30, lineHeight: 1.1, color: "#2b2723", marginTop: 40 }}>A clean house, <i>and</i> the checklist to prove it.</div>
            <div style={{ ...font(12, 400, "#5e5a54"), marginTop: 14 }}>Recurring, deep and move-out cleaning, with a written checklist every visit.</div>
            <div style={{ display: "flex", gap: 8, marginTop: 22 }}>
              <div style={{ ...font(13, 600, "#fff"), background: "#2b2723", borderRadius: 6, padding: "10px 14px", transform: `scale(${t >= tapAt && t < tapAt + 0.18 ? 0.94 : 1})` }}>Get a quote →</div>
              <div style={{ ...font(13, 500, "#2b2723"), border: "1px solid #cfc8bd", borderRadius: 6, padding: "10px 14px" }}>(317) 555-0153</div>
            </div>
            <Tap t={t} x={78} y={296} at={tapAt} show={[tapAt - 0.5, tapAt + 0.5]} />
          </div>
        </PhoneShell>
      </div>
      <div style={{ position: "absolute", left: 360, top: 250, width: 390, opacity: lead, transform: `translateX(${(1 - lead) * 30}px)`,
        filter: "drop-shadow(0 14px 30px rgba(0,0,0,.28))" }}>
        <Win title="Your dashboard · Leads" w={390} h={150}>
          <div style={{ padding: "14px 16px", background: `rgba(137,19,235,${0.07 * (1 - p01(t, tapAt + 1.4, 1.2))})`, height: "100%", boxSizing: "border-box" }}>
            <div style={{ display: "flex", justifyContent: "space-between" }}><div style={font(14, 600)}>Jordan P. (demo)</div>
              <div style={{ display: "flex", gap: 6, alignItems: "center", ...font(12, 500) }}><div style={{ width: 7, height: 7, borderRadius: 9, background: K.purple }} />New</div></div>
            <div style={{ ...font(12, 400, K.muted), marginTop: 2 }}>Quote request · Deep cleaning</div>
            <div style={{ ...font(12, 500), marginTop: 10 }}>Came from: Google Maps · just now</div>
          </div>
        </Win>
      </div>
    </Frame>
  );
};
