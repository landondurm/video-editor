"""make_sfx.py — synthesizes the paid-social SFX kit (no samples, no downloads): pop, tick, whoosh, thud, swipe, ding.
  uv run --with numpy python presets/styles/paid-social/sfx/make_sfx.py   → presets/styles/paid-social/sfx/*.wav (48 kHz mono)
Short and dry so they sit under the voice: build.py mixes them at the event times it writes to sfx.json."""
import os, wave, numpy as np
SR = 48000; HERE = os.path.dirname(os.path.abspath(__file__)); rng = np.random.default_rng(7)
t = lambda d: np.arange(int(d * SR)) / SR
def lp(x, fc):                                                   # one-pole lowpass, fc may vary per sample
    fc = np.broadcast_to(fc, x.shape); a = np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); s = 0.0
    for i in range(len(x)): s = a[i] * s + (1 - a[i]) * x[i]; y[i] = s
    return y
def save(name, x):
    x = x / (np.abs(x).max() + 1e-9) * 0.89; x[-64:] *= np.linspace(1, 0, 64)
    with wave.open(os.path.join(HERE, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
u = t(0.11); f = 950 * np.exp(-u * 9) + 380                           # pop: pitch-dropping blip + soft click
save("pop", np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-u * 38) + 0.25 * rng.standard_normal(len(u)) * np.exp(-u * 400))
u = t(0.03); save("tick", np.sin(2 * np.pi * 2600 * u) * np.exp(-u * 220))
u = t(0.5); n = rng.standard_normal(len(u)); env = np.sin(np.pi * np.clip(u / 0.5, 0, 1)) ** 2   # whoosh: swept noise
hp = n - lp(n, 300); save("whoosh", lp(hp, 500 + 4500 * (u / 0.5) ** 1.5) * env)
u = t(0.32); f = 75 * np.exp(-u * 3) + 40                              # thud: low sine drop + transient
save("thud", np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-u * 13) + 0.4 * lp(rng.standard_normal(len(u)), 2500) * np.exp(-u * 90))
u = t(0.22); n = rng.standard_normal(len(u)); save("swipe", (n - lp(n, 1800 + 6000 * u / 0.22)) * np.sin(np.pi * u / 0.22) ** 1.5)
u = t(0.7); save("ding", (np.sin(2 * np.pi * 1318.5 * u) + 0.35 * np.sin(2 * np.pi * 2637 * u)) * np.exp(-u * 6) * np.minimum(1, u * 400))
print("wrote", ", ".join(sorted(x for x in os.listdir(HERE) if x.endswith(".wav"))))
