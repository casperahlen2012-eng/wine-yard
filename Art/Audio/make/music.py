"""Writes the music of the game: every note is composed here, played by the MuseScore General sound bank (MIT licence).

Needs: pip install numpy scipy soundfile mido; apt install fluidsynth musescore-general-soundfont-lossless
Run:   python3 music.py [piece ...]
"""
import os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import mido
import numpy as np
import soundfile as sf
from common import SR, convolve, fade, filt, loudness, room, save

BANK = "/usr/share/sounds/sf2/MuseScore_General_Full.sf2"
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
KINDS = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11), "6": (0, 4, 7, 9),
         "m6": (0, 3, 7, 9), "m9": (0, 3, 7, 10, 14), "m7b5": (0, 3, 6, 10), "add9": (0, 4, 7, 14), "dim": (0, 3, 6, 9)}
# name: bank, program, pan (-1..1), loudness in the mix, room send, darkest tone kept, brightest tone kept
PLAYERS = {
    "accordion": (8, 21, -0.18, -20, 0.30, 110, 6500), "musette": (0, 21, -0.18, -31, 0.30, 110, 6000),
    "bandoneon": (0, 23, 0.15, -20, 0.36, 100, 5500), "guitar": (0, 24, 0.35, -24.5, 0.24, 75, 9000),
    "guitar2": (0, 24, -0.38, -20, 0.24, 90, 9000), "pompe": (0, 25, 0.42, -28, 0.18, 140, 6000),
    "bass": (0, 32, 0.02, -25, 0.12, 38, 3500), "piano": (8, 0, -0.10, -21, 0.34, 40, 11000),
    "violin": (8, 40, -0.28, -21, 0.42, 180, 8000), "cello": (0, 42, 0.18, -20, 0.40, 60, 6500),
    "clarinet": (0, 71, -0.22, -20.5, 0.36, 130, 7000), "flute": (0, 73, -0.20, -20.5, 0.42, 220, 9000),
    "strings": (0, 49, 0.0, -30, 0.50, 90, 6500), "harp": (0, 46, 0.45, -27, 0.45, 80, 10000),
    "celesta": (0, 8, 0.30, -28, 0.50, 250, 10000), "pizz": (0, 45, 0.10, -29, 0.40, 50, 6000),
    "ukulele": (8, 24, 0.32, -23.5, 0.22, 150, 9000), "whistle": (0, 78, -0.15, -21.5, 0.40, 300, 7000),
    "glock": (0, 9, 0.38, -27, 0.45, 400, 12000), "marimba": (0, 12, -0.35, -24, 0.35, 80, 8000),
    "recorder": (0, 74, -0.25, -21.5, 0.40, 250, 8000),
}
SUSTAINED = {"accordion", "musette", "bandoneon", "violin", "cello", "clarinet", "flute", "strings", "whistle", "recorder"}


def pitch(s):
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", s)
    return NOTE[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]] + 12 * (int(m[3]) + 1)


def chord(s):
    """'Am7/G' gives (bass pitch class, [pitch classes])."""
    s, _, under = s.partition("/")
    m = re.fullmatch(r"([A-G][#b]?)(.*)", s)
    root = pitch(m[1] + "0") % 12
    tones = [(root + i) % 12 for i in KINDS[m[2]]]
    return (pitch(under + "0") % 12 if under else root), tones


def near(pc, centre):
    """The pitch of this class closest to the centre."""
    return centre + (pc - centre + 6) % 12 - 6


def tune(text, beats):
    """Reads 'E5:2 r:1 | A4:3' and checks that every bar is full."""
    out = []
    for n, bar in enumerate(b for b in text.split("|") if b.strip()):
        t = 0.0
        for word in bar.split():
            p, d = word.split(":")
            if p != "r": out.append((n * beats + t, float(d), pitch(p)))
            t += float(d)
        assert abs(t - beats) < 1e-6, f"bar {n + 1} holds {t} beats: {bar}"
    return out


class Piece:
    def __init__(self, name, bpm, beats, seed, swing=0.0, rubato=0.012, size=2.2):
        self.name, self.bpm, self.beats, self.swing, self.rubato, self.size = name, bpm, beats, swing, rubato, size
        self.r, self.at, self.notes, self.slow = np.random.default_rng(seed), 0, {}, 0

    # ------------------------------------------------ writing
    def play(self, who, start, length, p, vel=70):
        self.notes.setdefault(who, []).append([start, length, int(p), vel])

    def sing(self, who, melody, vel=74, shift=0, legato=0.97, third=None):
        """Plays a melody from the current bar. Long notes and high notes get a little more weight."""
        for i, (t, d, p) in enumerate(melody):
            bar = t / self.beats % 4 / 4
            v = vel + 9 * np.sin(np.pi * bar) + (4 if t % self.beats == 0 else 0) + 0.25 * (p - 72) + self.r.normal(0, 2.5)
            self.play(who, self.at + t, d * legato, p + shift, v)
            if third and d >= 1:                                  # a soft second voice in the chord below the tune
                tones = third[min(int(t // self.beats), len(third) - 1)][1]
                q = max((x for x in range(p - 9, p - 2) if x % 12 in tones), default=None)
                if q: self.play(who, self.at + t, d * legato, q + shift, v - 20)

    def waltz(self, who, chords, vel=54, centre=57, low=43):
        for n, (root, tones) in enumerate(chords):
            t = self.at + n * self.beats
            fifth = tones[2]
            self.play("bass", t, 1.7, near(root if n % 2 == 0 or root != tones[0] else fifth, low), vel + 14)
            hand = sorted(near(x, centre) for x in tones[-3:])
            for b in (1, 2):
                for k, p in enumerate(hand): self.play(who, t + b + k * 0.012, 0.55, p, vel - 4 * (b == 2) + self.r.normal(0, 3))

    def arpeggio(self, who, chords, shape, step, vel=56, low=45, ring=2.5, bass=None):
        """Broken chords. The shape counts chord tones upwards from the bass note; None is a rest."""
        for n, (root, tones) in enumerate(chords):
            t = self.at + n * self.beats
            first = near(root, low)
            ladder = [first] + [p for p in range(first + 3, first + 40) if p % 12 in tones]
            for i, k in enumerate(shape):
                if k is None: continue
                self.play(who, t + i * step, min(ring, self.beats - i * step + 0.4), ladder[k], vel + (9 if i == 0 else 0) + self.r.normal(0, 4))
            if bass: self.play(bass, t, self.beats * 0.9, near(root, 40), vel + 6)

    def pads(self, who, chords, vel=44, centre=62):
        for n, (root, tones) in enumerate(chords):
            for x in tones[:4]: self.play(who, self.at + n * self.beats, self.beats * 1.04, near(x, centre), vel)

    def swingtime(self, chords, vel=54):
        """Walking bass and the soft 'pompe' of a manouche guitar. A bar may hold two chords."""
        for n, pair in enumerate(chords):
            t = self.at + n * 4
            nxt = chords[(n + 1) % len(chords)][0][0]
            for b in range(4):
                root, tones = pair[b * len(pair) // 4]
                if b == 3: p = near(nxt, 43) + self.r.choice([-1, 1, 2])
                else: p = near([root, tones[1], tones[2]][b] if len(pair) == 1 else (root if b % 2 == 0 else tones[2]), 43)
                self.play("bass", t + b, 0.88, p, vel + 16 + 4 * (b % 2 == 0))
                for k, x in enumerate(sorted(near(y, 57) for y in tones[-3:])):
                    self.play("pompe", t + b + k * 0.01, 0.42 if b % 2 == 0 else 0.2, x, vel - 4 + 10 * (b % 2) + self.r.normal(0, 3))

    def strum(self, who, chords, vel=56, centre=66):
        """An island strum in four: down, down-up, up-down."""
        for n, (root, tones) in enumerate(chords):
            t = self.at + n * 4
            hand = sorted(near(x, centre) for x in (tones + tones[:1])[:4])
            for b, down, v in ((0, 1, 6), (1, 1, 0), (1.5, 0, -8), (2.5, 0, -4), (3, 1, 0)):
                for k, p in enumerate(hand if down else hand[::-1]): self.play(who, t + b + k * 0.018, 0.55, p, vel + v + self.r.normal(0, 3))
            for b in (0, 2): self.play("bass", t + b, 1.5, near(root if b == 0 else tones[2], 43), vel + 10)

    def go(self, bars): self.at += bars * self.beats

    # ------------------------------------------------ playing
    def clock(self):
        """Beat to seconds: the pulse breathes over four bars and slows down at the end."""
        end = int(self.at + self.beats * 2) * 16 + 1
        b = np.arange(end) / 16
        pace = 1 + self.rubato * np.sin(2 * np.pi * b / (self.beats * 4) - 0.6)
        last = self.at - self.beats * 2
        pace += self.slow * np.clip((b - last) / (self.beats * 2), 0, 1) ** 1.5
        sec = np.concatenate([[0], np.cumsum(pace[:-1] / 16 * 60 / self.bpm)])
        def at(beat):
            whole, part = np.floor(beat), beat - np.floor(beat)
            if self.swing and abs(part - 0.5) < 0.01: beat = whole + 0.5 + self.swing
            return float(np.interp(beat, b, sec))
        return at

    def stem(self, who):
        at, (bank, prog, pan, level, send, lo, hi) = self.clock(), PLAYERS[who]
        jitter = np.random.default_rng(sum(map(ord, who)))
        events = [(0, 0, mido.Message("control_change", control=0, value=bank)), (0, 1, mido.Message("program_change", program=prog)),
                  (0, 1, mido.Message("control_change", control=91, value=0)), (0, 1, mido.Message("control_change", control=93, value=0))]
        for start, length, p, vel in self.notes[who]:
            t = max(0.02, 0.15 + at(start) + jitter.normal(0, 0.007))
            e = max(t + 0.06, 0.15 + at(start + length))
            if who in SUSTAINED and who != "strings" and e - t > 0.7:    # long tones swell and settle
                for x in np.linspace(0, 1, 14):
                    events.append((t + (e - t) * x * 0.98, 1, mido.Message("control_change", control=11, value=int(98 + 26 * np.sin(np.pi * min(1, x * 1.15)) - 10 * x))))
            elif who in SUSTAINED: events.append((t - 0.005, 1, mido.Message("control_change", control=11, value=112)))
            events.append((t, 3, mido.Message("note_on", note=p, velocity=int(np.clip(vel, 12, 118)))))
            events.append((e, 2, mido.Message("note_off", note=p)))
        mid, track = mido.MidiFile(ticks_per_beat=1000), mido.MidiTrack()
        mid.tracks.append(track)
        now = 0
        for t, _, m in sorted(events, key=lambda x: (x[0], x[1])):
            tick = int(round(t * 2000)); track.append(m.copy(time=max(0, tick - now))); now = max(now, tick)
        with tempfile.TemporaryDirectory() as d:
            mid.save(d + "/a.mid")
            subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.5", "-r", str(SR), "-O", "float", "-T", "wav", "-F", d + "/a.wav", BANK, d + "/a.mid"],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            x, _ = sf.read(d + "/a.wav", always_2d=True)
        x = filt(filt(x, lo=lo), hi=hi, order=1)
        side = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * np.sqrt(2)
        return x * side * 10 ** ((level - loudness(x * side)) / 20), send

    def render(self, lufs=-20):
        stems = [self.stem(w) for w in self.notes]
        size = int((self.clock()(self.at) + self.size + 1.8) * SR)
        dry, wet = np.zeros((size, 2)), np.zeros((size, 2))
        for x, send in stems:
            n = min(len(x), size); dry[:n] += x[:n]; wet[:n] += x[:n] * send
        out = dry + convolve(wet, room(self.size, 5200, 7))[:size]
        save("music_" + self.name, fade(out, 0.02, 2.5), lufs)


def C(text): return [chord(w) for w in text.split()]

# ---------------------------------------------------------------- the pieces
MAMIE_A = C("Am Am Dm Dm E7 E7 Am A7 A7 Dm Dm Am F E7 Am Am")
MAMIE_A_TUNE = """E5:1.5 D5:.5 C5:1 | B4:1 A4:2 | F5:1.5 E5:.5 D5:1 | C5:1 D5:2 | G#4:1 B4:1 D5:1 | F5:1 E5:2 | C5:1 E5:1 A5:1 | G5:1 E5:2 |
G5:1.5 F5:.5 E5:1 | F5:3 | A5:1.5 G5:.5 F5:1 | E5:3 | F5:1 E5:1 D5:1 | E5:1 D5:1 B4:1 | A4:3 | A4:2 r:1"""
MAMIE_B = C("C C G7 G7 Dm G7 C E7 Am Am Dm Dm Am E7 Am Am")
MAMIE_B_TUNE = """G5:2 E5:1 | G5:1 A5:1 G5:1 | F5:2 D5:1 | F5:1 G5:1 F5:1 | F5:2 A5:1 | G5:1 F5:1 D5:1 | E5:3 | E5:1 F#5:1 G#5:1 |
A5:2 C6:1 | B5:1 A5:2 | A5:2 F5:1 | G5:1 F5:2 | E5:1 C5:1 A4:1 | B4:1 G#4:1 B4:1 | A4:3 | r:3"""

def mamie():
    """Valse de Mamie, the theme of the game: accordion, guitar, violin, piano and bass."""
    s, a, b = Piece("mamie", 104, 3, 1), tune(MAMIE_A_TUNE, 3), tune(MAMIE_B_TUNE, 3)
    s.arpeggio("guitar", C("Am Am E7 Am"), (0, 2, 3, 4, 3, 2), 0.5, 52); s.go(4)
    s.waltz("guitar", MAMIE_A); s.sing("accordion", a, 66); s.go(16)
    s.waltz("guitar", MAMIE_B); s.sing("violin", b, 68); s.pads("musette", MAMIE_B, 30, 60); s.go(16)
    s.waltz("guitar", MAMIE_A); s.sing("accordion", a, 70, third=MAMIE_A); s.arpeggio("piano", MAMIE_A, (None, 5, 6, 7, 6, 5), 0.5, 36, 50); s.go(16)
    s.waltz("guitar", MAMIE_B); s.sing("accordion", b, 68, -12); s.sing("violin", b, 60); s.go(16)
    s.waltz("guitar", MAMIE_A, 48); s.sing("piano", a, 62); s.go(16)
    s.arpeggio("guitar", C("Dm E7 Am"), (0, 2, 3, 4, 3, 2), 0.5, 46); s.go(3); s.play("bass", s.at, 3, 45, 56); s.play("guitar", s.at, 3, 57, 50); s.play("guitar", s.at + .06, 3, 64, 48); s.play("guitar", s.at + .12, 3, 72, 46); s.go(1)
    s.slow = 0.5; s.render()

def souvenir():
    """The same theme as a slow memory, for the title screen and letters: piano, cello and strings."""
    s, a, b = Piece("souvenir", 72, 3, 2, rubato=0.03, size=2.8), tune(MAMIE_A_TUNE, 3), tune(MAMIE_B_TUNE, 3)
    s.arpeggio("piano", C("Am Am"), (0, 2, 4), 1, 42); s.go(2)
    s.arpeggio("piano", MAMIE_A, (0, 2, 4), 1, 42); s.sing("piano", a, 60); s.go(16)
    s.arpeggio("piano", MAMIE_B, (0, 2, 3, 4, 3, 2), 0.5, 40); s.pads("strings", MAMIE_B, 40, 58); s.sing("cello", b, 62, -12); s.go(16)
    s.arpeggio("piano", MAMIE_A, (0, 2, 4), 1, 42); s.pads("strings", MAMIE_A, 38, 60); s.sing("piano", a, 62); s.go(16)
    s.play("piano", s.at, 3, 45, 40); s.play("piano", s.at + .1, 3, 60, 38); s.play("piano", s.at + .2, 3, 64, 38); s.go(1)
    s.slow = 0.6; s.render(-21)

def printemps():
    """Spring in six-eight: flute over guitar and harp."""
    s = Piece("printemps", 152, 6, 3, rubato=0.015)
    ca, cb = C("G D/F# Em C G C Am7 D7 G D/F# Em C Am7 D7 G G"), C("Em Bm C G Am7 Em A7 D7 Em Bm C G Am7 D7 G G")
    a = tune("""D5:3 B4:2 D5:1 | A5:3 F#5:3 | G5:2 F#5:1 E5:2 D5:1 | E5:6 | D5:3 B4:2 D5:1 | E5:2 G5:1 E5:3 | C5:2 D5:1 E5:3 | D5:6 |
D5:3 B4:2 D5:1 | A5:3 F#5:3 | G5:2 A5:1 B5:2 G5:1 | E5:6 | C5:2 E5:1 A5:2 G5:1 | F#5:2 E5:1 D5:2 F#5:1 | G5:6 | r:6""", 6)
    b = tune("""B5:3 G5:3 | F#5:3 D5:3 | E5:2 F#5:1 G5:3 | D5:6 | C5:2 D5:1 E5:2 G5:1 | B4:3 E5:3 | C#5:2 E5:1 A5:3 | F#5:6 |
B5:3 G5:2 B5:1 | A5:3 F#5:3 | G5:2 E5:1 C5:3 | D5:3 G5:3 | E5:2 C5:1 A4:2 C5:1 | D5:2 E5:1 F#5:3 | G5:6 | r:6""", 6)
    pick = (0, 2, 3, 4, 3, 2)
    s.arpeggio("guitar", C("G C G D7"), pick, 1, 52); s.go(4)
    s.arpeggio("guitar", ca, pick, 1, 52, bass="pizz"); s.sing("flute", a, 66); s.go(16)
    s.arpeggio("guitar", cb, pick, 1, 50, bass="pizz"); s.arpeggio("harp", cb, (None, None, None, 5, 6, 7), 1, 40); s.sing("flute", b, 68); s.go(16)
    s.arpeggio("guitar", ca, pick, 1, 50, bass="pizz"); s.pads("strings", ca, 34); s.sing("clarinet", a, 64); s.go(16)
    s.arpeggio("guitar", cb, pick, 1, 50, bass="pizz"); s.pads("strings", cb, 36); s.sing("violin", b, 60); s.sing("flute", b, 60); s.go(16)
    s.arpeggio("guitar", ca[:8], pick, 1, 46); s.sing("harp", [n for n in a if n[0] < 48], 58); s.go(8)
    s.arpeggio("guitar", C("G C D7"), pick, 1, 44); s.go(3); s.arpeggio("harp", C("G"), (0, 2, 3, 4, 5, 6), 0.5, 48, ring=6); s.go(1)
    s.slow = 0.5; s.render()

def ete():
    """Summer afternoon: an easy swing for clarinet, violin and guitar."""
    s = Piece("ete", 116, 4, 4, swing=0.13, rubato=0.0, size=1.5)
    def bars(t): return [[chord(x) for x in w.split(",")] for w in t.split()]
    ca, cb = bars("F6 D7 Gm7 C7 Am7 D7 Gm7,C7 F6"), bars("Bb6 Bbm6 F6 D7 G7 G7 C7 C7")
    a = tune("""A4:1 C5:1 D5:1.5 C5:.5 | C5:1 A4:1 F#4:2 | G4:1 Bb4:1 D5:1.5 C5:.5 | Bb4:1 G4:1 E4:2 | C5:1 E5:1 G5:1.5 E5:.5 | F#5:1 D5:1 C5:2 | Bb4:1 A4:.5 G4:.5 E4:1 G4:1 | F4:3 r:1""", 4)
    b = tune("""D5:1.5 F5:.5 G5:1 F5:1 | Db5:1.5 F5:.5 G5:1 F5:1 | C5:1 A4:1 C5:2 | D5:1 C5:1 A4:2 | B4:1 D5:1 F5:1.5 D5:.5 | E5:1 D5:1 B4:2 | C5:1 D5:1 E5:1 G5:1 | Bb5:1 G5:1 E5:1 C5:1""", 4)
    solo = tune("""r:.5 C5:.5 D5:.5 F5:.5 A5:1 G5:.5 F5:.5 | F#5:.5 D5:.5 C5:.5 A4:.5 F#4:1 A4:1 | Bb4:.5 D5:.5 F5:.5 D5:.5 G5:2 | E5:.5 G5:.5 E5:.5 C5:.5 Bb4:1 r:1 |
C5:.5 E5:.5 G5:.5 A5:.5 G5:1 E5:1 | F#5:.5 E5:.5 D5:.5 C5:.5 A4:2 | Bb4:.5 D5:.5 G5:.5 F5:.5 E5:.5 D5:.5 C5:.5 Bb4:.5 | A4:1 C5:1 F5:1 r:1""", 4)
    s.swingtime(bars("F6 D7 Gm7 C7")); s.go(4)
    for who, line, ch in (("clarinet", a, ca), ("clarinet", a, ca), ("violin", b, cb), ("clarinet", a, ca), ("guitar2", solo, ca), ("guitar2", solo, ca), ("violin", b, cb), ("violin", a, ca)):
        s.swingtime(ch); s.sing(who, line, 70 if who != "guitar2" else 78, legato=0.9); s.go(8)
    s.swingtime(bars("Gm7,C7 F6")); s.go(2)
    for k, p in enumerate((41, 53, 57, 60, 62, 67)): s.play("guitar", s.at + k * 0.05, 3.5, p, 54)
    s.go(1); s.slow = 0.25; s.render()

def vendange():
    """Harvest: a warm, slow waltz for cello, piano and accordion."""
    s = Piece("vendange", 88, 3, 5, rubato=0.02)
    ca, cb = C("F C/E Dm Dm Bb F/A Gm7 C7 F C/E Dm Am Bb C7 F F"), C("Dm Am Bb F Gm Dm A7 A7 Dm Am Bb F Gm7 C7 F F")
    a = tune("""C4:2 F4:1 | G4:2 E4:1 | F4:1 E4:1 D4:1 | A4:3 | Bb4:2 A4:1 | A4:1 G4:1 F4:1 | G4:2 Bb4:1 | G4:3 | C4:2 F4:1 | G4:2 C5:1 | A4:1 G4:1 F4:1 | E4:3 | D4:1 F4:1 Bb4:1 | G4:1 Bb4:1 E4:1 | F4:3 | F4:2 r:1""", 3)
    b = tune("""F4:1 A4:1 D5:1 | C5:2 A4:1 | Bb4:1 C5:1 D5:1 | C5:3 | Bb4:1 A4:1 G4:1 | A4:2 F4:1 | E4:1 G4:1 C#5:1 | A4:3 | F4:1 A4:1 D5:1 | E5:2 C5:1 | D5:1 C5:1 Bb4:1 | A4:2 F4:1 | G4:1 Bb4:1 D5:1 | C5:1 Bb4:1 G4:1 | F4:3 | r:3""", 3)
    roll = (0, 2, 3, 4, 3, 2)
    s.arpeggio("piano", C("F Bb F C7"), roll, 0.5, 44); s.go(4)
    s.arpeggio("piano", ca, roll, 0.5, 44); s.sing("cello", a, 66); s.go(16)
    s.arpeggio("piano", cb, roll, 0.5, 44, bass="bass"); s.sing("accordion", b, 60); s.go(16)
    s.waltz("guitar", ca, 46); s.arpeggio("piano", ca, (None, None, 5, 6, 7, 6), 0.5, 34); s.sing("cello", a, 66); s.sing("violin", a, 52, 12); s.go(16)
    s.waltz("guitar", cb, 46); s.pads("strings", cb, 34, 58); s.sing("accordion", b, 62, third=cb); s.go(16)
    s.arpeggio("piano", C("Bb C7 F"), roll, 0.5, 40); s.go(3); s.arpeggio("piano", C("F"), (0, 2, 3, 4), 0.25, 40, ring=3); s.go(1)
    s.slow = 0.55; s.render()

def hiver():
    """Winter: a sparse piano piece with a far string choir and a little celesta."""
    s = Piece("hiver", 74, 3, 6, rubato=0.03, size=3.0)
    ca, cb = C("Bbmaj7 Am7 Dm9 Dm9 Gm7 Am7 Dm Dm Bbmaj7 Am7 Dm9 Bbmaj7 Gm7 A7 Dm9 Dm9"), C("Fmaj7 Cadd9 Gm7 Dm9 Bbmaj7 Fmaj7 Em7b5 A7")
    a = tune("""r:1 A4:1 C5:1 | E5:2 C5:1 | D5:3 | r:1 A4:1 F4:1 | Bb4:2 A4:1 | G4:1 E4:1 G4:1 | A4:3 | r:3 | r:1 A4:1 C5:1 | E5:2 G5:1 | F5:3 | r:1 D5:1 F5:1 | D5:1 Bb4:1 G4:1 | A4:1 C#5:1 E5:1 | D5:3 | r:3""", 3)
    b = tune("""A5:2 G5:1 | E5:3 | F5:2 D5:1 | E5:1 D5:1 A4:1 | D5:2 F5:1 | E5:1 C5:1 A4:1 | Bb4:1 G4:1 E4:1 | A4:3""", 3)
    def left(chords):
        for n, (root, tones) in enumerate(chords):
            t = s.at + n * 3
            s.play("piano", t, 3, near(root, 40), 46)
            for k, x in enumerate(sorted(near(y, 58) for y in tones[1:4])): s.play("piano", t + 1 + k * 0.015, 2, x, 34)
    left(C("Dm9 Bbmaj7")); s.go(2)
    left(ca); s.sing("piano", a, 56); s.go(16)
    left(cb); s.pads("strings", cb, 34); s.sing("piano", b, 58); s.go(8)
    left(ca); s.pads("strings", ca, 36); s.sing("piano", a, 56); s.sing("celesta", a, 40, 12); s.go(16)
    left(C("Bbmaj7 A7 Dm9")); s.go(3); s.play("piano", s.at, 3, 38, 40); s.play("piano", s.at, 3, 69, 34); s.go(1)
    s.slow = 0.6; s.render(-22)

def soir():
    """Evening on the courtyard: guitar and bandoneon."""
    s = Piece("soir", 78, 4, 7, rubato=0.02, size=2.6)
    ca = C("D Bm G A D F#m G A7 Bm F#m G D Em7 A7 D D")
    a = tune("""F#4:3 A4:1 | D5:3 C#5:1 | B4:2 D5:2 | C#5:4 | A4:3 F#4:1 | A4:2 C#5:2 | B4:3 G4:1 | A4:4 | D5:3 B4:1 | C#5:2 A4:2 | B4:2 G4:2 | F#4:4 | G4:2 B4:2 | A4:2 C#5:1 E5:1 | D5:4 | r:4""", 4)
    pick = (0, 2, 3, 4, 5, 4, 3, 2)
    s.arpeggio("guitar", C("D G"), pick, 0.5, 46, 41); s.go(2)
    s.arpeggio("guitar", ca, pick, 0.5, 48, 41); s.sing("bandoneon", a, 56); s.go(16)
    s.arpeggio("guitar", ca, pick, 0.5, 46, 41); s.pads("strings", ca, 32, 57); s.sing("clarinet", a, 58); s.go(16)
    s.arpeggio("guitar", ca[8:], pick, 0.5, 44, 41); s.sing("bandoneon", [(t - 32, d, p) for t, d, p in a if t >= 32], 54); s.go(8)
    s.arpeggio("guitar", C("D"), (0, 2, 3, 4, 5), 0.25, 44, 41, ring=5); s.go(1)
    s.slow = 0.6; s.render(-22)

def jardin():
    """The cute one: ukulele, whistle and glockenspiel among the flower pots."""
    s = Piece("jardin", 114, 4, 12, swing=0.09, rubato=0.0, size=1.4)
    ca, cb = C("C Am F G7 Em Am Dm7 G7 C Am F G7 C F G7 C"), C("F G Em Am F G C G7")
    a = tune("""E5:1 G5:.5 E5:.5 C5:1 D5:1 | E5:1.5 D5:.5 C5:1 A4:1 | A4:1 C5:.5 D5:.5 F5:1 E5:1 | D5:3 r:1 | G5:1 E5:.5 G5:.5 B5:1 G5:1 | A5:1.5 G5:.5 E5:1 C5:1 | D5:1 F5:.5 E5:.5 D5:1 C5:1 | B4:3 r:1 |
E5:1 G5:.5 E5:.5 C5:1 D5:1 | E5:1.5 D5:.5 C5:1 A4:1 | A4:1 C5:.5 D5:.5 F5:1 E5:1 | D5:2 B4:1 G4:1 | C5:1 E5:.5 G5:.5 C6:1 G5:1 | A5:1 F5:.5 A5:.5 G5:1 F5:1 | F5:1 D5:1 B4:1 D5:1 | C5:3 r:1""", 4)
    b = tune("""A5:2 F5:1 A5:1 | B5:2 G5:2 | G5:1 E5:1 B4:2 | C5:1 E5:1 A5:2 | A5:1 G5:.5 F5:.5 E5:1 F5:1 | G5:1 F5:.5 E5:.5 D5:1 G5:1 | E5:2 C5:2 | D5:2 B4:1 G4:1""", 4)
    s.strum("ukulele", C("C F C G7")); s.go(4)
    s.strum("ukulele", ca); s.sing("whistle", a, 68, legato=0.88); s.go(16)
    s.strum("ukulele", cb); s.sing("accordion", b, 64); s.arpeggio("marimba", cb, (None, 3, None, 4, None, 5, None, 4), 0.5, 48, 48, ring=0.6); s.go(8)
    s.strum("ukulele", ca); s.sing("recorder", a, 66, legato=0.85); s.sing("glock", [n for i, n in enumerate(a) if n[0] % 2 == 0], 50, 12); s.go(16)
    s.strum("ukulele", cb); s.sing("violin", b, 62); s.arpeggio("marimba", cb, (None, 3, None, 4, None, 5, None, 4), 0.5, 48, 48, ring=0.6); s.go(8)
    s.strum("ukulele", ca[8:]); s.sing("whistle", [(t - 32, d, p) for t, d, p in a if t >= 32], 68, legato=0.88); s.sing("glock", [(t - 32, d, p) for t, d, p in a if t >= 32 and t % 1 == 0], 46, 12); s.go(8)
    s.strum("ukulele", C("F G7")); s.go(2)
    for k, p in enumerate((60, 64, 67, 72)): s.play("ukulele", s.at + k * 0.05, 3.5, p, 60)
    s.play("bass", s.at, 3, 36, 60); s.play("glock", s.at + 0.3, 2, 96, 44); s.go(1)
    s.slow = 0.15; s.render()

def cave():
    """Inside the winery: tiptoeing between the barrels with a low clarinet, plucked strings and marimba."""
    s = Piece("cave", 98, 4, 13, swing=0.1, rubato=0.0, size=2.4)
    ca, cb = C("Gm D7 Gm Cm Gm Eb D7 Gm"), C("Bb F Gm Eb Bb F D7 Gm")
    a = tune("""G4:.5 r:.5 Bb4:.5 r:.5 D5:1 C5:.5 Bb4:.5 | A4:1 F#4:1 D4:2 | G4:.5 r:.5 Bb4:.5 r:.5 D5:1 G5:1 | Eb5:2 C5:2 | D5:1 Bb4:1 G4:1 Bb4:1 | G4:1 Bb4:1 Eb5:2 | D5:1 C5:.5 Bb4:.5 A4:1 F#4:1 | G4:3 r:1""", 4)
    b = tune("""D5:1.5 Eb5:.5 F5:2 | C5:1 A4:1 F4:2 | Bb4:1 D5:1 G5:2 | G5:1 F5:.5 Eb5:.5 Bb4:2 | D5:1 F5:1 Bb5:2 | A5:1 G5:.5 F5:.5 C5:2 | D5:1 F#5:1 A5:1 C5:1 | Bb4:1 A4:1 G4:2""", 4)
    def steps(chords):
        s.arpeggio("pizz", chords, (0, None, 3, None, 2, None, 3, None), 0.5, 62, 43, ring=0.5)
        s.arpeggio("marimba", chords, (None, None, 4, 5, None, None, 6, 5), 0.5, 48, 48, ring=0.5)
    steps(ca[:2] + ca[6:8]); s.go(4)
    for who, line, ch, extra in (("clarinet", a, ca, 0), ("clarinet", a, ca, 1), ("accordion", b, cb, 0), ("cello", a, ca, 1), ("clarinet", b, cb, 1), ("clarinet", a, ca, 1)):
        steps(ch); s.sing(who, line, 64, legato=0.82)
        if extra: s.sing("glock", [n for n in line if n[0] % 4 == 0], 42, 12); s.pads("strings", ch, 34, 57)
        s.go(8)
    steps(C("D7")); s.go(1); s.play("pizz", s.at, 1, 43, 64); s.play("marimba", s.at + 1, 1, 67, 50); s.play("glock", s.at + 2, 1, 91, 40); s.go(1)
    s.slow = 0.2; s.render(-21)

def stings():
    """Short answers to big moments."""
    s = Piece("sting_goal", 120, 3, 8, size=1.6)
    s.waltz("guitar", C("C G7"), 56); s.sing("accordion", tune("G4:.5 A4:.5 B4:.5 C5:.5 D5:.5 E5:.5 | F5:1 D5:1 B4:1", 3), 78, third=C("C G7")); s.go(2)
    for k, p in enumerate((48, 55, 60, 64, 72)): s.play("guitar", s.at + k * 0.04, 2.8, p, 62)
    s.sing("accordion", tune("C5:.5 E5:.5 G5:2", 3), 78, third=C("C")); s.go(1); s.render(-18)
    s = Piece("sting_level", 132, 4, 14, size=1.6)              # a level gained: up the stairs and a little bow
    s.strum("ukulele", C("C F G7 C"), 60); s.sing("accordion", tune("C5:.5 E5:.5 G5:.5 E5:.5 C5:.5 E5:.5 G5:1 | F5:.5 A5:.5 C6:1 A5:2 | G5:.5 B5:.5 D6:1 B5:1 G5:1 | C6:3 r:1", 4), 78, third=C("C F G7 C"), legato=0.85)
    s.arpeggio("glock", C("C F G7 C"), (0, 2, 3, 4, 5, 4, 3, 2), 0.5, 52, 72, ring=0.8); s.go(4); s.render(-18)
    s = Piece("sting_medal", 126, 4, 9, size=2.4)
    s.pads("strings", C("F Bb C7 F"), 62); s.arpeggio("harp", C("F Bb C7 F"), (0, 2, 3, 4, 5, 6, 7, 8), 0.5, 62)
    s.sing("violin", tune("C5:1 F5:1 A5:2 | G5:1 F5:1 D5:2 | E5:1 G5:1 Bb5:2 | A5:4", 4), 80); s.sing("accordion", tune("C5:1 F5:1 A5:2 | G5:1 F5:1 D5:2 | E5:1 G5:1 Bb5:2 | A5:4", 4), 66, third=C("F Bb C7 F")); s.go(4); s.render(-18)
    s = Piece("sting_bad", 84, 3, 10, size=2.0)
    s.pads("strings", C("Dm A7 Dm"), 48, 55); s.sing("cello", tune("A4:1 F4:1 D4:1 | E4:1 C#4:2 | D4:3", 3), 68); s.go(3); s.render(-20)
    for name, ch, t in (("spring", "G D7 G", "B4:.5 D5:.5 G5:1 A5:1 | F#5:1 A5:1 D5:1 | G5:3"), ("summer", "F C7 F", "A4:1 C5:1 F5:1 | E5:1 G5:1 Bb5:1 | A5:3"),
                        ("autumn", "Dm Gm A7 Dm", "D5:1 F5:1 A5:1 | G5:1 D5:1 Bb4:1 | A4:1 C#5:1 E5:1 | D5:3"), ("winter", "Am Em Am", "E5:1 C5:1 A4:1 | B4:1 G4:1 E4:1 | A4:3")):
        c, who = C(ch), {"spring": "flute", "summer": "guitar2", "autumn": "cello", "winter": "celesta"}[name]
        s = Piece("season_" + name, 108, 3, 11, size=2.6)
        s.arpeggio("harp", c, (0, 2, 3, 4, 5, 4), 0.5, 50); s.pads("strings", c, 34)
        s.sing(who, tune(t, 3), 72, 0 if who != "cello" else -12); s.go(len(c)); s.slow = 0.4; s.render(-20)


if __name__ == "__main__":
    pieces = [mamie, souvenir, printemps, ete, vendange, hiver, soir, jardin, cave, stings]
    wanted = [p for p in pieces if not sys.argv[1:] or p.__name__ in sys.argv[1:]]
    with ThreadPoolExecutor(4) as pool:
        for job in [pool.submit(p) for p in wanted]: job.result()
