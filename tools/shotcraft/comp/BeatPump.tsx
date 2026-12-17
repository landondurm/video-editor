// Overlay version of video-shotcraft's "font-weight-pump" (demos/typography/type-rhythm-sync, Apache-2.0) for the
// graphics step: TRANSPARENT background (tools/overlay.py renders ProRes 4444 alpha), Sora variable (100-800), FirstGen
// purple, and the beats come from the job's own music (librosa → tools/overlay.py → props.beats, seconds in the part).
// Each letter sits in a slot laid out at the peak weight, so the stroke thickens in place on every beat and springs back;
// downbeats get the purple accent + a small horizontal stretch. A second line rises word by word after the first beat.
import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { SORA } from './sora';

export type BeatPumpProps = {
  text: string; sub?: string; beats: number[]; downbeats?: number[];
  dur: number; fps: number; w: number; h: number; y?: number; size?: number;
};
export const beatPumpDefaults: BeatPumpProps = {
  text: 'MORE JOBS', sub: 'Booked straight from your site.', beats: [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0], downbeats: [0.5, 2.5],
  dur: 5, fps: 30, w: 1080, h: 1920, y: 560, size: 170,
};
const PURPLE = '#8913EB', LILAC = '#C9A7FF', INK = '#F4F1F8';
const W_REST = 260, W_PEAK = 800;
const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
const a = (hex: string, o: number) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${o})`; };

export const BeatPump: React.FC<BeatPumpProps> = (p) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig();
  const beats = p.beats.map((b) => Math.round(b * fps));
  const downs = new Set((p.downbeats ?? []).map((b) => Math.round(b * fps)));
  const gaps = beats.slice(1).map((b, i) => b - beats[i]);
  const decay = Math.max(4, Math.min(13, Math.floor(0.85 * Math.min(14, ...(gaps.length ? gaps : [14])))));
  const env = (f: number, d: number) => {           // strongest active beat envelope at frame f
    let e = 0, down = false;
    for (const b of beats) { const t = f - b; if (t >= 0 && t < d) { const v = Math.pow(1 - t / d, 0.8); if (v > e) { e = v; down = downs.has(b); } } }
    return { e, down };
  };
  const size = p.size ?? 170, cy = p.y ?? 560;
  const chars = p.text.split(''); const center = (chars.length - 1) / 2;
  const intro = clamp01(frame / 8);
  const out = clamp01((p.dur * fps - frame) / 8);
  const { e: eMain, down } = env(frame, decay);
  const words = (p.sub ?? '').split(' ').filter(Boolean);
  const subStart = (beats[0] ?? 8) + 4;
  return (
    <AbsoluteFill style={{ fontFamily: SORA, opacity: Math.min(intro, out) }}>
      <div style={{ position: 'absolute', left: 140, right: 140, top: cy - size * 1.1, height: size * 2.2, borderRadius: '50%',
        background: `radial-gradient(ellipse 50% 50% at 50% 50%, ${a(PURPLE, 0.18 + 0.32 * eMain * (down ? 1.25 : 1))} 0%, ${a(PURPLE, 0)} 100%)` }} />
      <div style={{ position: 'absolute', left: 0, right: 0, top: cy - size / 2, display: 'flex', justifyContent: 'center',
        transform: `scaleX(${(1 + 0.06 * (down ? eMain : 0)).toFixed(4)})` }}>
        <div style={{ display: 'flex', whiteSpace: 'pre', fontSize: size, lineHeight: 1, letterSpacing: '-0.01em' }}>
          {chars.map((ch, i) => {
            const d = decay + Math.max(0, Math.abs(i - center) - 0.5) * 1.4;
            const { e, down: dn } = env(frame, d);
            const col = dn ? `rgb(${Math.round(244 - (244 - 180) * e)},${Math.round(241 - (241 - 110) * e)},${Math.round(248 - (248 - 255) * e)})` : INK;
            return (
              <span key={i} style={{ position: 'relative', display: 'inline-block' }}>
                <span style={{ visibility: 'hidden', fontWeight: W_PEAK }}>{ch}</span>
                <span style={{ position: 'absolute', left: '50%', top: 0, transform: 'translateX(-50%)', fontWeight: Math.round(W_REST + (W_PEAK - W_REST) * e),
                  color: col, textShadow: `0 4px 24px rgba(0,0,0,0.55), 0 0 ${(20 * e).toFixed(1)}px ${a(PURPLE, 0.7 * e)}, 0 0 ${(70 * e).toFixed(1)}px ${a(PURPLE, 0.45 * e)}` }}>{ch}</span>
              </span>
            );
          })}
        </div>
      </div>
      <div style={{ position: 'absolute', left: 80, right: 80, top: cy + size * 0.72, textAlign: 'center', fontSize: 46, fontWeight: 600, color: LILAC,
        textShadow: '0 3px 16px rgba(0,0,0,0.6)' }}>
        {words.map((w, k) => { const t = clamp01((frame - subStart - k * 5) / 8);
          return <span key={k} style={{ display: 'inline-block', margin: '0 8px', opacity: t, transform: `translateY(${(1 - t) * 24}px)` }}>{w}</span>; })}
      </div>
      <div style={{ position: 'absolute', left: 0, right: 0, top: cy + size * 0.72 + 90, display: 'flex', justifyContent: 'center', gap: 12 }}>
        {beats.slice(0, 16).map((b, i) => { const e = frame >= b && frame < b + decay ? Math.pow(1 - (frame - b) / decay, 0.8) : 0;
          const passed = frame >= b; const dn = downs.has(b);
          return <div key={i} style={{ width: 22, height: 22, borderRadius: 6, border: `2px solid ${a(dn ? PURPLE : LILAC, 0.8)}`,
            background: passed ? a(dn ? PURPLE : LILAC, 0.25 + 0.75 * e) : 'rgba(10,8,16,0.5)', transform: `scale(${1 + 0.15 * e})` }} />; })}
      </div>
    </AbsoluteFill>
  );
};
