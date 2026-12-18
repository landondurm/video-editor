"""make_sfx.py — the long-form SFX kit, synthesized (Brent's 4-levels video used hyperframes' bundled riser / impact-bass /
whoosh / click / typing; that cache is gone, these stand in): riser, impact, whoosh, whoosh-short, click, typing.
  uv run --with numpy python workflows/longform/sfx/make_sfx.py   → workflows/longform/sfx/*.wav (48 kHz stereo)"""
import os, wave, numpy as np
SR = 48000; HERE = os.path.dirname(os.path.abspath(__file__)); rng = np.random.default_rng(11)
t = lambda d: np.arange(int(d * SR)) / SR
def lp(x, fc):
    fc = np.broadcast_to(fc, x.shape); a = np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); s = 0.0
    for i in range(len(x)): s = a[i] * s + (1 - a[i]) * x[i]; y[i] = s
    return y
def save(name, l, r=None):
    r = l if r is None else r; x = np.stack([l, r], 1); x = x / (np.abs(x).max() + 1e-9) * 0.89
    with wave.open(os.path.join(HERE, name + ".wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
u = t(2.6); p = (u / 2.6) ** 2                                     # riser: rising noise wash + a rising tone, crest at the end
n = rng.standard_normal(len(u)); wash = lp(n - lp(n, 200), 400 + 7000 * p) * p ** 1.2
tone = np.sin(2 * np.pi * np.cumsum(110 + 500 * p) / SR) * p ** 2 * 0.35
save("riser", wash + tone, lp(rng.standard_normal(len(u)), 400 + 7000 * p) * p ** 1.2 + tone)
u = t(1.4); f = 60 * np.exp(-u * 2.2) + 32                        # impact: sub drop + a short broadband hit
hit = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-u * 3.2) + 0.5 * lp(rng.standard_normal(len(u)), 3000) * np.exp(-u * 30)
save("impact", hit)
for name, d in (("whoosh", 0.55), ("whoosh-short", 0.3)):       # band-swept noise, louder in the middle
    u = t(d); n = rng.standard_normal(len(u)); env = np.sin(np.pi * u / d) ** 2
    save(name, lp(n - lp(n, 250), 600 + 5000 * np.sin(np.pi * u / d)) * env)
u = t(0.04); save("click", np.sin(2 * np.pi * 1900 * u) * np.exp(-u * 160) + 0.3 * rng.standard_normal(len(u)) * np.exp(-u * 600))
u = t(1.2); x = np.zeros(len(u))                                   # typing: irregular soft key ticks
for k0 in np.cumsum(rng.uniform(0.06, 0.14, 12)):
    i = int(k0 * SR)
    if i < len(x) - 900: x[i:i + 900] += (np.sin(2 * np.pi * rng.uniform(1500, 2600) * u[:900]) * np.exp(-u[:900] * 260))
save("typing", x)
print("wrote", sorted(f for f in os.listdir(HERE) if f.endswith(".wav")))
