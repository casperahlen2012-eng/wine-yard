"""Makes the ambience, the work sounds and the interface sounds.

Mixes free recordings from ../source (see ../SOURCES.md) with sounds that are computed here.
Needs: pip install numpy scipy soundfile, and ffmpeg. Run: python3 effects.py [name or start of a name ...]
Names that end in _1, _2, ... are variants of one sound; the game picks one of them each time.
"""
import os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import numpy as np
from common import OUT, SR, convolve, fade, filt, loop, room, save, stereo

JOBS = {}


def sound(name, lufs, variants=1, peak=-1.5):
    def add(make):
        for v in range(variants):
            JOBS[name + (f"_{v + 1}" if variants > 1 else "")] = (make, v, lufs, peak)
        return make
    return add


def rng(*key): return np.random.default_rng(sum(ord(c) * 31 ** i for i, c in enumerate(" ".join(map(str, key)))) % 2 ** 32)


# ------------------------------------------------------------------ building blocks
@lru_cache(None)
def _clip(name):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(OUT, "source", name + ".mp3"), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], check=True, capture_output=True).stdout
    x = np.frombuffer(raw, np.float32).astype(float)
    return x / np.abs(x).max()


def clip(name, speed=1.0, lo=None, hi=None, start=0.0, end=None):
    """A recording, optionally faster (and higher), filtered and cut in seconds."""
    x = _clip(name)[int(start * SR): int(end * SR) if end else None]
    if speed != 1: x = np.interp(np.arange(0, len(x) - 1, speed), np.arange(len(x)), x)
    if lo or hi: x = filt(x, lo, hi)
    return fade(x, 0.003, 0.03)


def time(seconds): return np.arange(int(seconds * SR)) / SR


def noise(seconds, r, colour=0.0):
    """Noise whose power falls with frequency: 0 white, 1 pink, 2 brown."""
    n = int(seconds * SR)
    f = np.fft.rfftfreq(n, 1 / SR); f[0] = f[1]
    x = np.fft.irfft(np.fft.rfft(r.standard_normal(n)) / np.maximum(f, 20) ** (colour / 2), n)
    return x / x.std()


def wander(seconds, r, pace, low=0.0, high=1.0):
    """A slow random curve between low and high that changes about once every `pace` seconds, and that loops."""
    k = max(3, int(seconds / pace))
    p = r.random(k)
    x = np.arange(int(seconds * SR)) / (seconds * SR) * k
    i = x.astype(int); f = (1 - np.cos((x - i) * np.pi)) / 2
    return low + (high - low) * (p[i % k] * (1 - f) + p[(i + 1) % k] * f)


def modes(freqs, decays, gains, seconds, r=None):
    """A struck object: a sum of ringing tones."""
    t = time(seconds); x = np.zeros(len(t))
    for f, d, g in zip(freqs, decays, gains):
        x += g * np.exp(-t * 6.9 / d) * np.sin(2 * np.pi * f * t + (r.uniform(0, 6.28) if r else 0))
    return fade(x, 0.0008, 0.02)


def bar(f, seconds=0.7, bright=0.5):
    """A soft marimba or glockenspiel note."""
    return modes([f, f * 3.93, f * 9.2], [seconds, seconds * 0.35, seconds * 0.12], [1, bright * 0.5, bright * 0.2], seconds * 1.1)


def glide(points, seconds, harmonics=(1,)):
    """A tone that follows (part of the time, Hz) points."""
    t = time(seconds)
    f = np.exp(np.interp(t / seconds, [p[0] for p in points], np.log([p[1] for p in points])))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return sum(a * np.sin((i + 1) * ph) for i, a in enumerate(harmonics))


def put(bed, x, at, gain=1.0, pan=0.0, wrap=True):
    """Adds x to a stereo or mono bed at a time in seconds. In a loop the tail runs on at the start."""
    if bed.ndim == 2:
        x = stereo(x) * [np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414]
    i = int(at * SR)
    if wrap:
        while len(x):
            i %= len(bed); n = min(len(x), len(bed) - i)
            bed[i:i + n] += gain * x[:n]; x = x[n:]; i += n
    elif i < len(bed):
        n = min(len(x), len(bed) - i); bed[i:i + n] += gain * x[:n]


def far(x, amount, seconds=1.8, seed=3, bright=3500):
    """Pushes a sound away: softer highs and an outdoor or indoor echo."""
    wet = convolve(x, room(seconds, bright, seed)) * amount
    wet[: len(x)] += stereo(x) * (1 - amount)
    return wet


def wide(make, seconds, cross=2.0):
    """Two unrelated takes, left and right, made into a loop."""
    return loop(np.column_stack([make(seconds + cross, 0), make(seconds + cross, 1)]), cross)


def tile(name, seconds, r, lo=None, hi=None, cross=1.2):
    """Makes a long, even take from a short recording by overlapping random parts of it."""
    x = _clip(name)
    if lo or hi: x = filt(x, lo, hi)
    part = min(len(x) / SR * 0.8, 5.0); cross = min(cross, part * 0.45)
    out = np.zeros(int((seconds + part) * SR)); n = int(part * SR); k = int(cross * SR)
    win = np.ones(n); win[:k] = np.sin(np.linspace(0, np.pi / 2, k)); win[-k:] = np.cos(np.linspace(0, np.pi / 2, k))
    t = 0.0
    while t < seconds:
        s = r.integers(0, len(x) - n + 1); i = int(t * SR)
        out[i:i + n] += x[s:s + n] * win; t += part - cross
    return out[: int(seconds * SR)]


# ------------------------------------------------------------------ birds
def bird(kind, r):
    """A short phrase of a garden bird."""
    out, t = np.zeros(int(4 * SR)), 0.0
    def tone(points, d, g=1.0, h=(1, 0.12, 0.04)):
        nonlocal t
        x = glide(points, d, h) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 0.6
        put(out, x, t, g, wrap=False); t += d
    if kind == "tit":                                             # great tit: tea-cher, tea-cher
        hi, lo = r.uniform(4300, 5000), r.uniform(3200, 3700)
        for _ in range(r.integers(3, 6)): tone([(0, hi), (1, hi * 0.97)], 0.10); t += 0.03; tone([(0, lo), (1, lo * 0.98)], 0.15); t += 0.07
    elif kind == "blackbird":                                     # slow flutes with a squeaky end
        for _ in range(r.integers(4, 7)):
            a = r.uniform(1700, 2700); tone([(0, a), (0.5, a * r.uniform(0.8, 1.25)), (1, a * r.uniform(0.85, 1.15))], r.uniform(0.12, 0.32)); t += r.uniform(0.02, 0.09)
        for _ in range(5): a = r.uniform(4500, 6500); tone([(0, a), (1, a * r.uniform(0.7, 1.3))], 0.045, 0.25); t += 0.015
    elif kind == "finch":                                         # a falling trill with a flourish
        a = r.uniform(5200, 5900)
        for i in range(14): tone([(0, a * 1.15), (1, a * 0.85)], 0.06, 0.4 + 0.04 * i); t += 0.03 - 0.0012 * i; a *= 0.965
        tone([(0, 2700), (0.4, 4300), (1, 2300)], 0.2, 1.1)
    elif kind == "robin":                                         # thin, clear and hesitant
        for _ in range(r.integers(5, 9)):
            a = r.uniform(3000, 6200); tone([(0, a), (0.3, a * r.uniform(0.8, 1.2)), (1, a * r.uniform(0.6, 1.1))], r.uniform(0.06, 0.22), r.uniform(0.4, 1)); t += r.uniform(0.01, 0.12)
    elif kind == "sparrow":
        for _ in range(r.integers(2, 6)): a = r.uniform(3300, 4200); tone([(0, a), (0.35, a * 1.35), (1, a * 0.8)], 0.08, r.uniform(0.6, 1), (1, 0.35, 0.15)); t += r.uniform(0.1, 0.3)
    elif kind == "nightingale":
        for _ in range(r.integers(5, 9)): a = r.uniform(1900, 2300); tone([(0, a), (1, a * 1.02)], 0.2, 0.7); t += 0.07
        for _ in range(12): tone([(0, 3800), (1, 2500)], 0.045); t += 0.02
    elif kind == "cuckoo": tone([(0, 690), (1, 670)], 0.2, 1, (1, 0.08)); t += 0.12; tone([(0, 560), (1, 545)], 0.33, 1, (1, 0.08)); t += 0.1
    elif kind == "dove":
        for d, g in ((0.32, 0.7), (0.6, 1), (0.36, 0.8), (0.2, 0.5), (0.26, 0.6)): tone([(0, 440), (0.3, 520), (1, 455)], d, g, (1, 0.15, 0.05)); t += 0.09
    return fade(out[: int((t + 0.02) * SR)], 0.002, 0.02)


def birdlife(seconds, kinds, per_minute, r, near=0.35):
    """Birds spread over the garden, some close and most far."""
    out = np.zeros((int(seconds * SR), 2))
    names, weights = list(kinds), np.array(list(kinds.values()), float)
    for _ in range(int(seconds / 60 * per_minute)):
        k = names[r.choice(len(names), p=weights / weights.sum())]
        away = 1 - (r.random() < near) * r.uniform(0.3, 0.8)
        x = filt(bird(k, r), hi=9000 - 5000 * away, order=1)
        put(out, far(x, 0.25 + 0.55 * away, 1.6, 5), r.uniform(0, seconds), (0.9 - 0.65 * away) * r.uniform(0.6, 1), r.uniform(-0.9, 0.9))
    return out


def breeze(seconds, seed, strength=0.5):
    def take(s, c):
        r = rng("breeze", seed, c)
        low = filt(noise(s, r, 1.2), 90, 700) * wander(s, r, 5, 0.35, 1)
        high = filt(noise(s, r, 0.4), 1800, 7500) * wander(s, r, 3, 0.05, 1) ** 2           # leaves
        return low * 0.05 * strength + high * 0.012 * strength
    return wide(take, seconds)


# ------------------------------------------------------------------ ambience, stereo loops
@sound("amb_spring", -30)
def _(v):
    r = rng("spring"); x = breeze(48, 1, 0.5) + birdlife(48, dict(tit=3, blackbird=4, finch=3, robin=2, sparrow=3, cuckoo=0.7, dove=1), 58, r) * 0.32
    f = tile("forest-1", 50, r, 1500); put(x, f[: 48 * SR], 0, 0.10, -0.4); put(x, f[SR:], 7, 0.08, 0.5)
    return x

@sound("amb_summer", -31)
def _(v):
    r = rng("summer"); x = breeze(48, 2, 0.45) + birdlife(48, dict(sparrow=4, dove=2, finch=2, blackbird=1), 28, r, 0.25) * 0.3
    for at, pan in ((6, -0.7), (27, 0.6)):                         # a bee passes
        t = time(5); b = sum(np.sin(2 * np.pi * k * np.cumsum(190 + 14 * np.sin(t * 2.1 + at)) / SR) / k ** 1.2 for k in range(1, 9))
        put(x, stereo(filt(b, 150, 2500) * np.sin(np.pi * t / 5) ** 3 * (1 + 0.3 * np.sin(2 * np.pi * 11 * t))) * [1 - pan, 1 + pan], at, 0.012)
    return x

@sound("amb_cicadas", -33)
def _(v):
    out = np.zeros((40 * SR, 2)); r = rng("cicadas")
    for i in range(7):                                            # each tree has its own rhythm
        s = 40.0; t = time(s); f = r.uniform(4200, 6200); rate = round(r.uniform(7, 11) * s) / s
        pulse = np.clip(np.sin(2 * np.pi * rate * t + r.uniform(0, 6)), 0, 1) ** 0.7
        click = 0.55 + 0.45 * np.sin(2 * np.pi * round(r.uniform(170, 230) * s) / s * t)
        n = filt(np.tile(noise(s, r), 2), f - 900, f + 1100)[len(t):]
        put(out, n * (0.15 + pulse) * click * wander(s, r, 6, 0.1, 1), 0, 0.05 * r.uniform(0.4, 1), r.uniform(-0.9, 0.9))
    return out

@sound("amb_autumn", -31)
def _(v):
    r = rng("autumn"); x = breeze(48, 3, 0.95) + birdlife(48, dict(robin=4, tit=1, dove=1), 20, r) * 0.3
    for i in range(9): put(x, clip(f"leaves-{1 + i % 5}", r.uniform(0.8, 1.1), 300), r.uniform(0, 48), 0.035, r.uniform(-0.8, 0.8))
    for i in range(3): put(x, far(clip("crow-1", r.uniform(0.9, 1.02)), 0.8), 14 + i * 0.9, 0.05, 0.6)
    return x

@sound("amb_winter", -33)
def _(v):
    r = rng("winter")
    def take(s, c):
        q = rng("winterwind", c); n = noise(s, q, 1); a = wander(s, q, 6)
        return filt(n, 140, 420) * (0.3 + a) * 0.05 + filt(n, 600, 900) * a ** 3 * 0.02
    return wide(take, 48) + birdlife(48, dict(robin=3, tit=1), 9, r, 0.3) * 0.25

@sound("amb_night", -33)
def _(v):
    r = rng("night"); x = breeze(48, 5, 0.35)
    for name, pan, g, sp in (("crickets-1", -0.6, 0.05, 1.0), ("crickets-4", 0.7, 0.05, 0.94), ("crickets-1", 0.2, 0.025, 1.07), ("crickets-4", -0.9, 0.03, 1.04)):
        c = clip(name, sp); at = r.uniform(0, 3)
        while at < 46: put(x, c, at, g * r.uniform(0.7, 1), pan); at += len(c) / SR + r.uniform(0.2, 1.5)
    for i in range(12): put(x, far(clip(f"frog-{1 + i % 3}", r.uniform(0.9, 1.1), 200), 0.6), r.uniform(0, 48), 0.03, r.uniform(0.3, 0.9))
    return x

@sound("amb_nightcold", -36)
def _(v): return breeze(40, 8, 0.4)

@sound("amb_wind", -27)
def _(v):
    def take(s, c):
        r = rng("wind", c); n = noise(s, r, 1.3); a = wander(s, r, 3.5)
        return filt(n, 70, 500) * (0.35 + a) + filt(n, 500, 1300) * a ** 2 * 0.9 + filt(noise(s, r, 0.3), 2000, 8000) * a ** 2 * 0.16
    return wide(take, 40)

@sound("amb_rain", -27)
def _(v):
    x = wide(lambda s, c: tile("rain-2", s, rng("rain", c), 250, 9500) * 0.5 + tile("rain-3", s, rng("drops", c), 500) * 0.35, 40)
    r = rng("plops")
    for _ in range(170): f = r.uniform(700, 2200); put(x, glide([(0, f), (1, f * 1.5)], 0.035) * np.exp(-time(0.035) * 90), r.uniform(0, 40), r.uniform(0.01, 0.05), r.uniform(-1, 1))
    return x

@sound("amb_storm", -24)
def _(v):
    def take(s, c):
        r = rng("storm", c); return tile("rain-2", s, r, 120) * (0.6 + 0.4 * wander(s, r, 3)) + filt(noise(s, r, 1.4), 60, 400) * wander(s, r, 4) * 0.14
    x = wide(take, 40); r = rng("hail")
    for _ in range(420): put(x, modes([r.uniform(1800, 5200)], [0.03], [1], 0.04), r.uniform(0, 40), r.uniform(0.01, 0.07), r.uniform(-1, 1))
    return x

@sound("amb_river", -30)
def _(v):
    x = wide(lambda s, c: tile("water_flow-2", s, rng("river", c), 250, 5200) * 0.4 + tile("water_flow-1", s, rng("ripple", c), 400, 7000) * 0.35, 36)
    r = rng("gurgle")
    for _ in range(110): f = r.uniform(350, 1100); put(x, glide([(0, f), (1, f * r.uniform(1.2, 1.8))], 0.07) * np.sin(np.linspace(0, np.pi, int(0.07 * SR))), r.uniform(0, 36), r.uniform(0.01, 0.06), r.uniform(-0.9, 0.9))
    return x

@sound("amb_sea", -31)
def _(v):
    r = rng("sea"); x = wide(lambda s, c: filt(noise(s, rng("seabed", c), 1.2), 90, 1500) * 0.02, 44)
    at = 0.0
    while at < 43:                                                # small, friendly waves on a beach
        c = clip(f"ocean_wave-{r.integers(1, 5)}", r.uniform(0.55, 0.75), 150, 4500); n = len(c)
        c = c * np.sin(np.linspace(0, np.pi, n)) ** 1.2
        put(x, c, at, r.uniform(0.18, 0.34), r.uniform(-0.6, 0.6)); at += r.uniform(2.6, 4.2)
    for i in range(2): put(x, far(clip(f"seagull-{2 + i}", 1, 600), 0.8), 11 + 19 * i, 0.05, 0.7 - 1.3 * i)
    return x

@sound("amb_winery", -32)
def _(v):
    """Inside grandma's winery: thick walls, a small fire, slow drips, wood that settles."""
    r = rng("winery"); s = 48
    x = wide(lambda q, c: filt(noise(q, rng("roomtone", c), 1.6), 60, 260) * 0.02 + tile("campfire-1", q, rng("fire", c), 200, 7000) * 0.05, s)
    dry = np.zeros((s * SR, 2))
    for _ in range(12): f = r.uniform(900, 1700); put(dry, glide([(0, f), (0.3, f * 0.9), (1, f * 1.7)], 0.06) * np.exp(-time(0.06) * 60), r.uniform(0, s), r.uniform(0.05, 0.12), r.uniform(-0.8, 0.8))
    for i in range(5): put(dry, clip(f"creak{1 + i % 3}", r.uniform(0.6, 0.8), 150, 3000), r.uniform(0, s), 0.04, r.uniform(-0.8, 0.8))
    wet = convolve(dry, room(2.2, 3500, 9)); out = x + dry * 0.5
    put(out, wet, 0, 0.9)
    return out

@sound("amb_ferment", -33)
def _(v):
    """Airlocks on the vats: soft bubbles, each vat with its own note."""
    r = rng("ferment"); out = np.zeros((24 * SR, 2))
    for f, pan, pace in ((420, -0.6, 0.9), (530, 0.1, 1.25), (350, 0.7, 1.6)):
        at = r.uniform(0, 1)
        while at < 24:
            for k in range(r.integers(1, 4)): d = 0.05; g = f * r.uniform(0.95, 1.1); put(out, glide([(0, g), (1, g * 1.6)], d) * np.sin(np.linspace(0, np.pi, int(d * SR))) ** 0.7, at + k * 0.07, r.uniform(0.3, 0.8), pan)
            at += pace * r.uniform(0.7, 1.5)
    put(out, tile("bubbles-1", 22, r, 300, 3500), 0, 0.12)
    wet = convolve(out, room(1.4, 3000, 4)); y = out.copy(); put(y, wet, 0, 0.5)
    return y


# ------------------------------------------------------------------ now and then
@sound("far_thunder", -23, 3)
def _(v):
    r = rng("thunder", v); t = time(7); n = noise(7, r, 2)
    env = sum(g * np.clip((t - a) / 0.12, 0, 1) * np.exp(-np.clip(t - a, 0, None) / d) for a, d, g in [(0.05, 0.9, 1)] + [(r.uniform(0.3, 3), r.uniform(0.4, 1.3), r.uniform(0.3, 0.8)) for _ in range(5)])
    x = filt(n, 35, 260 + 160 * v) * env * 0.5
    put(x, clip("thunder-1", 0.75 + 0.1 * v), 0.1, 0.4, wrap=False)
    return fade(far(x, 0.35, 2.5, 6, 1500), 0.02, 1.5)

@sound("far_rooster", -28, 2)
def _(v): return far(clip(("rooster-4", "rooster-1")[v], 1, 300), 0.62, 1.8)
@sound("far_owl", -30, 2)
def _(v): return far(clip(("owl-1", "owl-3")[v], 1, 200, 2500), 0.6, 2.4)
@sound("far_dog", -31)
def _(v):
    x = np.zeros(int(1.6 * SR)); put(x, clip("dog-1"), 0.02); put(x, clip("dog-2"), 0.42); put(x, clip("dog-1", 1.03), 0.95)
    return far(x, 0.7, 1.8)
@sound("far_nightingale", -31, 2)
def _(v): return far(bird("nightingale", rng("night", v)), 0.55, 2.0)
@sound("far_bell", -28)
def _(v):
    """The church of Valmoret, across the water. One stroke; the game counts the hours."""
    f = 392; x = modes([f * k for k in (0.5, 1, 1.19, 1.5, 2, 2.51, 3.01, 4.2)], [5.5, 3.6, 3, 2.2, 2, 1.2, 0.9, 0.5], [0.5, 0.8, 0.5, 0.25, 0.6, 0.25, 0.2, 0.12], 5.5)
    return far(filt(x, hi=2600), 0.55, 2.6)

@sound("animal_sheep", -24, 3)
def _(v): return clip(f"sheep-{v + 1}", 1.08, 150)
@sound("animal_cow", -25)
def _(v): return clip("cow-1", 1.0, 90)
@sound("animal_chicken", -26, 3)
def _(v): return clip(f"chicken-{v + 1}", 1.05, 250)
@sound("animal_dog", -25, 2)
def _(v):
    x = np.zeros(int(0.8 * SR)); put(x, clip(f"dog-{v + 1}", 1.12), 0, wrap=False); put(x, clip(f"dog-{2 - v}", 1.16), 0.34, 0.8, wrap=False); return x
@sound("animal_bees", -30)
def _(v):
    r = rng("bees"); s = 12; x = tile("bee-1", s + 1.5, r, 130, 5000) * 0.3
    for i in range(6):
        f = r.uniform(170, 250); t = time(s + 1.5); ph = 2 * np.pi * np.cumsum(f + 12 * wander(s + 1.5, r, 0.5, -1, 1)) / SR
        x += filt(sum(np.sin(k * ph) / k for k in range(1, 8)), 140, 3000) * wander(s + 1.5, r, 1.2, 0, 1) ** 2 * 0.12
    return loop(x, 1.5)


# ------------------------------------------------------------------ work in the field, mono, one stroke each
def thud(f, d, r, grit=0.3):
    t = time(d); return np.sin(2 * np.pi * np.cumsum(f * (1 + 0.8 * np.exp(-t * 45))) / SR) * np.exp(-t * 7 / d) + filt(noise(d, r, 0.8), 200, 2500) * np.exp(-t * 16 / d) * grit

@sound("work_clear", -23, 3)                                      # chopping brambles
def _(v):
    r = rng("clear", v); x = np.zeros(int(0.7 * SR)); put(x, clip(f"wood_chop-{v + 2}", 1.1), 0, 0.7, wrap=False); put(x, clip(f"twig_snap-{1 + v % 2}", 1 + 0.12 * v), 0.05, 0.5, wrap=False)
    put(x, clip(f"leaves-{1 + v * 2}", 1.3, 400), 0.08, 0.45, wrap=False); return fade(x, 0.001, 0.15)

@sound("work_till", -23, 3)                                       # a spade in soft earth
def _(v):
    r = rng("till", v); x = np.zeros(int(0.75 * SR)); put(x, thud(105 - 9 * v, 0.2, r, 0.5), 0, 0.6, wrap=False); put(x, clip("dig-1", 1 + 0.1 * v, 120, 7000), 0.0, 0.8, wrap=False)
    for _ in range(14): put(x, filt(noise(0.02, r), 900, 5000) * np.exp(-time(0.02) * 200), r.uniform(0.2, 0.6), r.uniform(0.02, 0.09), wrap=False)
    return fade(x, 0.001, 0.1)

@sound("work_plant", -22, 3)                                      # a hole, a pat and a happy little pop
def _(v):
    r = rng("plant", v); x = np.zeros(int(0.8 * SR)); put(x, clip(f"footstep_grass_00{v}", 1.15), 0, 0.55, wrap=False); put(x, thud(150, 0.12, r), 0.17, 0.45, wrap=False); put(x, thud(170, 0.1, r), 0.29, 0.35, wrap=False)
    f = (523, 587, 659)[v]; put(x, glide([(0, f * 0.8), (1, f * 1.6)], 0.07) * np.sin(np.linspace(0, np.pi, int(0.07 * SR))), 0.4, 0.45, wrap=False); put(x, bar(f * 2, 0.35, 0.3), 0.46, 0.2, wrap=False)
    return fade(x, 0.001, 0.08)

@sound("work_water", -26, 2)                                      # a watering can
def _(v):
    r = rng("water", v); d = 1.5; t = time(d); x = tile("rain-3", d, r, 900) * 0.5 + tile("pour-2", d, r, 300, 6000) * 0.3
    return fade(x * (0.8 + 0.2 * np.sin(2 * np.pi * 2.2 * t)), 0.18, 0.4)

@sound("work_fertilize", -26, 2)                                  # a handful thrown over the row
def _(v):
    r = rng("fert", v); d = 0.55; t = time(d); x = filt(noise(d, r), 1500, 8000) * np.sin(np.pi * (t / d) ** 0.5) ** 2 * 0.2
    for _ in range(60): put(x, filt(noise(0.008, r), 1500) * np.exp(-time(0.008) * 500), 0.1 + r.beta(2, 3) * 0.42, r.uniform(0.05, 0.25), wrap=False)
    return fade(x, 0.01, 0.08)

@sound("work_weed", -24, 3)                                       # roots that let go
def _(v):
    r = rng("weed", v); x = np.zeros(int(0.6 * SR)); put(x, clip(f"footstep_grass_00{v + 2}", 1.3, 300), 0, 0.6, wrap=False); put(x, clip(f"cloth{v + 1}", 1.4, 500), 0.05, 0.3, wrap=False)
    f = 260 + 40 * v; put(x, glide([(0, f), (1, f * 2.2)], 0.06) * np.sin(np.linspace(0, np.pi, int(0.06 * SR))), 0.25, 0.5, wrap=False); return fade(x, 0.001, 0.1)

@sound("work_prune", -25, 3)
def _(v): return clip(f"scissors-{v + 1}", 1.05, 500)
@sound("work_spray", -29, 2)
def _(v): return fade(clip("spray-2", 1 + 0.08 * v, 1200, 9000, 0.1 + 0.4 * v, 0.95 + 0.4 * v), 0.06, 0.3)

@sound("work_harvest", -22, 3)                                    # snip, and the bunch lands in the crate
def _(v):
    r = rng("harvest", v); x = np.zeros(int(0.9 * SR)); put(x, clip(f"scissors-{v + 1}", 1.15, 700), 0, 0.35, wrap=False); put(x, clip(f"leaves-{1 + v}", 1.5, 700), 0.05, 0.22, wrap=False)
    for i in range(6): put(x, thud(r.uniform(240, 420), 0.06, r, 0.2), 0.27 + i * r.uniform(0.012, 0.03), 0.4 / (1 + i * 0.4), wrap=False)
    f = (659, 784, 880)[v]; put(x, bar(f, 0.4, 0.25), 0.33, 0.25, wrap=False); return fade(x, 0.001, 0.1)

@sound("work_uproot", -23, 2)
def _(v):
    r = rng("uproot", v); x = np.zeros(int(1.1 * SR)); put(x, clip(f"creak{v + 1}", 0.8, 150), 0, 0.5, wrap=False); put(x, clip(f"twig_snap-{v + 1}", 0.8), 0.42, 0.6, wrap=False); put(x, thud(85, 0.25, r, 0.6), 0.55, 0.7, wrap=False); return fade(x, 0.002, 0.15)


# ------------------------------------------------------------------ machines, mono loops
def engine(rate, seconds, r, bore, rough, bright):
    """A small engine: every stroke is a muffled pop in the exhaust, a little uneven."""
    n = int(seconds * SR); x = np.zeros(n); strokes = round(rate * seconds)
    for i in range(strokes):
        d = 0.09; t = time(d); f = bore * r.uniform(0.97, 1.03)
        pop = np.sin(2 * np.pi * f * t) * np.exp(-t * 55) + 0.4 * np.sin(2 * np.pi * f * 2.3 * t) * np.exp(-t * 90) + rough * filt(noise(d, r), 150, bright) * np.exp(-t * 110)
        put(x, pop, (i + r.normal(0, 0.03)) / rate, (1.0 if i % 2 == 0 else 0.78) * r.uniform(0.9, 1.08))
    t = time(seconds); k = round(rate * 6 * seconds) / seconds
    return x + 0.05 * np.sin(2 * np.pi * k * t) * (1 + 0.4 * np.sin(2 * np.pi * rate * t))

@sound("tractor_old_idle", -27)                                   # Babette: tuf, tuf, tuf
def _(v):
    r = rng("babette"); x = engine(6.5, 8, r, 78, 0.35, 1800)
    for i in range(20): put(x, modes([1850, 2900, 4300], [0.06, 0.05, 0.03], [1, 0.6, 0.4], 0.07), i * 0.4 + 0.05, 0.07)
    return x
@sound("tractor_old_drive", -24)
def _(v): return engine(13, 6, rng("babette drives"), 92, 0.4, 2400)
@sound("tractor_new_idle", -29)
def _(v): return filt(engine(20, 5, rng("new"), 88, 0.15, 1200), hi=1800)
@sound("tractor_new_drive", -26)
def _(v): return filt(engine(34, 5, rng("new drives"), 105, 0.2, 1800), hi=2600)
@sound("tractor_electric", -30)
def _(v):
    t = time(5); w = 1 + 0.004 * np.sin(2 * np.pi * 0.4 * t)
    return sum(g * np.sin(2 * np.pi * f * np.round(5) / 5 * t + 0.3 * np.sin(2 * np.pi * 3 * t)) for f, g in ((220, 1), (440, 0.4), (882, 0.25), (1320, 0.12))) * w * (1 + 0.08 * np.sin(2 * np.pi * 4 * t)) + filt(np.tile(noise(5, rng("tyres"), 1), 2), 150, 900)[len(t):] * 0.2
@sound("tractor_start", -24)
def _(v):
    x = np.zeros(int(2.6 * SR)); put(x, clip("car_start-1", 0.8, 80, 4000, 0, 1.4), 0, 0.5, wrap=False); e = engine(5, 1.4, rng("start"), 78, 0.4, 1800); put(x, fade(e, 0.02, 0.6), 1.2, 0.8, wrap=False); return x
@sound("tractor_horn", -24)
def _(v):
    x = np.zeros(int(0.75 * SR))
    for at, d in ((0, 0.13), (0.22, 0.36)): put(x, fade(filt(glide([(0, 392), (1, 388)], d, [1 / k for k in range(1, 9)]) + glide([(0, 494), (1, 490)], d, [1 / k for k in range(1, 7)]), 250, 2600), 0.015, 0.05), at, 0.4, wrap=False)
    return x


# ------------------------------------------------------------------ in the winery
def cellar(x, amount=0.3): return stereo_to_mono(far(x, amount, 1.0, 9, 3200))
def stereo_to_mono(x): return x.mean(axis=1)

@sound("winery_press", -25, 2)                                    # the screw creaks, the juice runs
def _(v):
    r = rng("press", v); x = np.zeros(int(2.2 * SR)); put(x, clip(f"creak{v + 1}", 0.55, 120, 3500), 0, 0.6, wrap=False); put(x, clip(f"creak{2 + v}", 0.7, 120, 3500), 0.9, 0.35, wrap=False)
    put(x, fade(clip("pour-2", 0.95, 300, 5000, 0.3, 2.0), 0.3, 0.6), 0.5, 0.3, wrap=False); return cellar(x)
@sound("winery_machine", -30)                                     # the later presses and the bottling line
def _(v):
    r = rng("machine"); s = 6; t = time(s); x = sum(g * np.sin(2 * np.pi * f * t) for f, g in ((50, 0.7), (100, 1), (200, 0.35), (300, 0.2))) * 0.1 * (1 + 0.15 * np.sin(2 * np.pi * 2 * t))
    for i in range(12): put(x, modes([620, 1430, 2650], [0.05, 0.04, 0.03], [1, 0.5, 0.3], 0.06), i * 0.5, 0.25 if i % 2 else 0.4); put(x, filt(noise(0.12, r), 1500, 6000) * np.exp(-time(0.12) * 30), i * 0.5 + 0.22, 0.03)
    return x
@sound("winery_bottle", -24, 3)                                   # filled to the neck: the note climbs
def _(v):
    d = 0.85; t = time(d); f = 330 * (1 + 0.06 * v); gl = np.zeros(int(1.25 * SR)); r = rng("fill", v); n = filt(noise(d, r), 300, 5000)
    ph = 2 * np.pi * np.cumsum(f * (1 + 1.7 * (t / d) ** 2)) / SR
    put(gl, fade((n * 0.12 + np.sin(ph) * (0.25 + 0.2 * np.interp(t * 23 % 1, [0, 1], [1, 0]))) * 0.5, 0.05, 0.05), 0, wrap=False); put(gl, clip(f"impactGlass_light_00{v}"), 0.92, 0.45, wrap=False); return cellar(gl, 0.25)
@sound("winery_cork", -22, 3)
def _(v):
    r = rng("cork", v); x = np.zeros(int(0.35 * SR)); d = 0.09; t = time(d); f = 420 + 55 * v
    put(x, glide([(0, f * 0.7), (0.4, f * 1.5), (1, f * 1.2)], d) * np.exp(-t * 38) + filt(noise(d, r), 700, 6000) * np.exp(-t * 120) * 0.3, 0.004, wrap=False); return cellar(x, 0.3)
@sound("winery_barrel", -24, 2)
def _(v):
    x = np.zeros(int(1.2 * SR))
    for i, g in enumerate((1, 0.55, 0.3)): put(x, clip(f"impactWood_heavy_00{i + v}", 0.6 - 0.04 * v, 60, 3000), 0.02 + i * 0.27, g, wrap=False)
    return cellar(x, 0.35)
@sound("winery_taste", -24)                                       # a glass is poured and touched
def _(v):
    x = np.zeros(int(2.4 * SR)); put(x, clip("pour-1", 1, 300), 0, 0.5, wrap=False); put(x, modes([2093, 4350, 6900], [1.1, 0.7, 0.4], [1, 0.35, 0.15], 1.2), 1.15, 0.3, wrap=False); return cellar(x, 0.25)
@sound("winery_enter", -24)
def _(v):
    x = np.zeros(int(1.9 * SR)); put(x, clip("unlock-2", 0.95), 0, 0.35, wrap=False); put(x, clip("creak1", 0.75, 120, 4000), 0.22, 0.4, wrap=False); put(x, clip("doorOpen_1", 0.85), 0.3, 0.6, wrap=False); return far(x, 0.4, 1.4, 9)
@sound("winery_leave", -24)
def _(v):
    x = np.zeros(int(1.0 * SR)); put(x, clip("doorClose_1", 0.85), 0.05, 0.8, wrap=False); return far(x, 0.2, 0.8, 9)


# ------------------------------------------------------------------ tiles
def tune(notes, step, make, tail=1.0):
    x = np.zeros(int((len(notes) * step + tail) * SR))
    for i, f in enumerate(notes):
        if f: put(x, make(f), i * step, 0.5, wrap=False)
    return x
def hz(m): return 440 * 2 ** ((m - 69) / 12)

@sound("tile_click", -25, 3)                                      # a light tap on turf and stone
def _(v):
    r = rng("tap", v); x = np.zeros(int(0.22 * SR)); put(x, bar((587, 659, 698)[v], 0.16, 0.5), 0, 0.5, wrap=False); put(x, thud(210, 0.07, r, 0.4), 0, 0.4, wrap=False); return x
@sound("tile_rotate", -27)
def _(v):
    x = np.zeros(int(0.35 * SR)); put(x, clip("impactWood_light_001", 1.3), 0, 0.5, wrap=False); put(x, filt(noise(0.14, rng("turn")), 600, 3000) * np.sin(np.linspace(0, np.pi, int(0.14 * SR))) ** 2, 0, 0.05, wrap=False); return x
@sound("tile_place", -20, 2)                                      # it drops into the water world: plomp, and it sparkles
def _(v):
    r = rng("place", v); x = np.zeros((int(2.0 * SR), 2)); w = 0.16
    put(x, filt(noise(w, r), 500, 4000) * np.linspace(0, 1, int(w * SR)) ** 2, 0, 0.12, wrap=False); put(x, thud(88 + 6 * v, 0.38, r, 0.5), w, 0.9, wrap=False)
    put(x, clip(f"impactPlank_medium_00{v}", 0.9, 80, 5000), w, 0.3, wrap=False); put(x, clip(f"splash-{1 + v * 4}", 0.9, 250), w + 0.04, 0.3, wrap=False)
    for i, m in enumerate((72, 76, 79, 84)): put(x, bar(hz(m), 0.8, 0.5), w + 0.18 + i * 0.075, 0.24, -0.5 + 0.33 * i, wrap=False)
    return fade(x, 0.002, 0.3)
@sound("tile_build", -23, 2)                                      # hammering, for a building that rises
def _(v):
    x = np.zeros(int(1.6 * SR))
    for i, at in enumerate((0, 0.24, 0.48, 0.86, 1.1)): put(x, clip(f"hammer-{1 + (i + v) % 5}", 1 + 0.03 * i), at, 0.6, wrap=False); put(x, clip(f"impactWood_medium_00{(i + v) % 5}", 1.1), at, 0.35, wrap=False)
    return x
@sound("tile_ready", -26)                                         # ripe: this field is waiting for you
def _(v): return tune([hz(m) for m in (76, 79, 83, 88)], 0.09, lambda f: bar(f, 0.6, 0.4), 0.7)
@sound("xp_gain", -29, 3)
def _(v): return tune([hz(84 + 2 * v), hz(91 + 2 * v)], 0.055, lambda f: bar(f, 0.22, 0.3), 0.25)


# ------------------------------------------------------------------ interface
@sound("ui_hover", -38)
def _(v): return bar(1318, 0.05, 0.2)
@sound("ui_click", -28)
def _(v):
    x = np.zeros(int(0.13 * SR)); put(x, bar(880, 0.1, 0.6), 0, 0.6, wrap=False); put(x, clip("impactWood_light_000", 1.7), 0, 0.35, wrap=False); return x
@sound("ui_back", -28)
def _(v): return tune([880, 659], 0.055, lambda f: bar(f, 0.12, 0.4), 0.12)
@sound("ui_open", -29)
def _(v):
    x = np.zeros(int(0.7 * SR)); put(x, clip("bookFlip1", 1.15), 0, 0.5, wrap=False); put(x, bar(784, 0.25, 0.3), 0.06, 0.16, wrap=False); put(x, bar(1175, 0.25, 0.3), 0.12, 0.13, wrap=False); return x
@sound("ui_buy", -25)
def _(v):
    x = np.zeros(int(0.8 * SR)); put(x, clip("handleCoins2", 1.1, 500), 0, 0.5, wrap=False); put(x, bar(988, 0.3, 0.5), 0.1, 0.3, wrap=False); put(x, bar(1318, 0.45, 0.5), 0.18, 0.3, wrap=False); return x
@sound("ui_sell", -23)
def _(v):
    x = np.zeros(int(1.3 * SR)); put(x, clip("handleCoins", 1.05, 400), 0, 0.6, wrap=False)
    for i, m in enumerate((79, 83, 86, 91)): put(x, bar(hz(m), 0.5, 0.5), 0.12 + i * 0.07, 0.26, wrap=False)
    return x
@sound("ui_refuse", -28)
def _(v): return tune([hz(56), hz(53)], 0.11, lambda f: filt(bar(f, 0.2, 0.8), hi=1800), 0.2)
@sound("ui_letter", -25)
def _(v):
    x = np.zeros(int(1.3 * SR)); put(x, clip("bookFlip2", 1.0), 0, 0.5, wrap=False); put(x, clip("ding-3"), 0.22, 0.25, wrap=False); put(x, bar(1568, 0.6, 0.3), 0.36, 0.18, wrap=False); return x
@sound("ui_note", -28)
def _(v): return tune([hz(79), hz(84)], 0.09, lambda f: bar(f, 0.4, 0.3), 0.4)


def run(name):
    make, v, lufs, peak = JOBS[name]
    try: save(name, make(v), lufs, peak)
    except Exception as e: print(f"{name}: {e!r}", flush=True); return 1
    return 0

if __name__ == "__main__":
    wanted = [n for n in JOBS if not sys.argv[1:] or any(n.startswith(a) for a in sys.argv[1:])]
    wanted.sort(key=lambda n: not n.startswith("amb_"))
    with ProcessPoolExecutor(4) as pool: sys.exit(sum(pool.map(run, wanted)) > 0)
