"""Shared helpers for the sound scripts: files, filters, loops, loudness."""
import os
import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def stereo(x):
    return np.column_stack([x, x]) if x.ndim == 1 else x


def filt(x, lo=None, hi=None, order=2):
    """Band-pass, high-pass (only lo) or low-pass (only hi), in Hz."""
    if lo and hi: sos = signal.butter(order, [lo, hi], "bandpass", fs=SR, output="sos")
    elif lo: sos = signal.butter(order, lo, "highpass", fs=SR, output="sos")
    else: sos = signal.butter(order, hi, "lowpass", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def fade(x, start=0.005, end=0.02):
    """Fades both ends, in seconds, so that nothing clicks."""
    x = x.copy()
    a, b = min(int(start * SR), len(x)), min(int(end * SR), len(x))
    shape = (-1,) + (1,) * (x.ndim - 1)
    if a: x[:a] *= (np.sin(np.linspace(0, np.pi / 2, a)) ** 2).reshape(shape)
    if b: x[-b:] *= (np.cos(np.linspace(0, np.pi / 2, b)) ** 2).reshape(shape)
    return x


def loop(x, cross=2.0):
    """Folds the tail over the head with equal power, so that the end runs on into the start."""
    n = int(cross * SR)
    t = np.linspace(0, np.pi / 2, n).reshape((-1,) + (1,) * (x.ndim - 1))
    y = x[:-n].copy()
    y[:n] = x[:n] * np.sin(t) + x[-n:] * np.cos(t)
    return y


def loudness(x):
    """Integrated loudness in LUFS (BS.1770 weighting, gated)."""
    x = stereo(x)
    k = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x, axis=0)
    k = signal.lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], k, axis=0)
    size, hop = int(0.4 * SR), int(0.1 * SR)
    if len(k) < size: k = np.vstack([k, np.zeros((size - len(k), 2))])
    total = np.vstack([np.zeros((1, 2)), np.cumsum(k ** 2, axis=0)])
    at = np.arange(0, len(k) - size + 1, hop)
    power = ((total[at + size] - total[at]) / size).sum(axis=1)
    level = -0.691 + 10 * np.log10(power + 1e-12)
    keep = level > -70
    if not keep.any(): return -70.0
    keep &= level > -0.691 + 10 * np.log10(power[keep].mean()) - 10
    return -0.691 + 10 * np.log10(power[keep].mean())


def save(name, x, lufs, peak=-1.5):
    """Writes Art/Audio/<name>.flac or .ogg at the asked loudness, turned down when a peak would go over the limit."""
    x = np.asarray(x, dtype=np.float64)
    x = x - x.mean(axis=0)
    gain = 10 ** ((lufs - loudness(x)) / 20)
    top, limit = np.abs(x).max() * gain, 10 ** (peak / 20)
    if top > limit: gain *= limit / top
    x = x * gain
    # Triangular dither keeps quiet tails smooth at 16 bits.
    r = np.random.default_rng(1)
    if len(x) > 20 * SR:                                      # music and ambience: Vorbis at its best quality saves 100 MB
        with sf.SoundFile(os.path.join(OUT, name + ".ogg"), "w", SR, x.shape[1] if x.ndim > 1 else 1, "VORBIS", format="OGG", compression_level=0.1) as f:
            for i in range(0, len(x), SR): f.write(x[i:i + SR])
    else:
        x = np.clip(x + (r.random(x.shape) - r.random(x.shape)) / 32768, -1, 1)
        sf.write(os.path.join(OUT, name + ".flac"), x, SR, subtype="PCM_16")
    print(f"{name:24s} {len(x) / SR:6.1f} s  {'stereo' if x.ndim > 1 else 'mono':6s} {loudness(x):6.1f} LUFS  peak {20 * np.log10(np.abs(x).max()):5.1f} dB", flush=True)


def room(seconds, bright, seed, early=12):
    """Impulse response of a wooden hall: a few early reflections and a smooth stereo tail."""
    r = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    tail = r.standard_normal((n, 2)) * np.exp(-6.9 * t / seconds)[:, None]
    low = filt(tail, 180, bright)
    dull = filt(tail, 180, bright * 0.35)
    mix = np.clip(t / seconds * 2.5, 0, 1)[:, None]          # high tones die out first
    ir = low * (1 - mix) + dull * mix
    ir[: int(0.012 * SR)] = 0
    ir /= np.sqrt((ir ** 2).sum(axis=0))
    for _ in range(early):
        ir[int(r.uniform(0.008, 0.06) * SR), r.integers(2)] += r.uniform(0.05, 0.16) * r.choice([-1, 1])
    return ir


def convolve(x, ir):
    x = stereo(x)
    return np.column_stack([signal.fftconvolve(x[:, c], ir[:, c]) for c in (0, 1)])
