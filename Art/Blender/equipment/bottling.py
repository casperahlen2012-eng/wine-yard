"""Bottling, Upgrade::Bottling level 0 to 3: from a funnel and a hand corker to a full line."""
import math

from cellar import bottle, carton
from kit import Model
from labels import CELLS
from presses import gauge, light_tower, pi2


def table(m, w, d, h, wood, old=False):
    n = 4
    for i in range(n):
        m.box((w, d / n - 0.003, 0.035), (0, -d / 2 + d / n * (i + 0.5), h - 0.0175 + (m.rng.uniform(-0.003, 0.003) if old else 0)), wood, bow=0.004 if old else 0)
    for x in (-1, 1):
        for y in (-1, 1):
            m.beam((x * (w / 2 - 0.09), y * (d / 2 - 0.07), h - 0.03), (x * (w / 2 - 0.07), y * (d / 2 - 0.06), 0), 0.07, 0.07, wood)
        m.box((0.03, d - 0.16, 0.09), (x * (w / 2 - 0.09), 0, h - 0.085), wood)
    for y in (-1, 1):
        m.box((w - 0.18, 0.03, 0.09), (0, y * (d / 2 - 0.07), h - 0.085), wood)
    m.box((w - 0.20, 0.09, 0.03), (0, 0, 0.18), wood)


def floor_corker(m, x, y, paint, steel):
    """Three-legged corker with a long lever."""
    with m.at((x, y, 0)):
        for a in (90, 210, 330):
            k = math.radians(a)
            m.tube([(0.05 * math.cos(k), 0.05 * math.sin(k), 0.36), (0.24 * math.cos(k), 0.24 * math.sin(k), 0.012)], 0.012, paint, 10)
            m.ball(0.018, (0.24 * math.cos(k), 0.24 * math.sin(k), 0.012), "Rubber", 10, 6, 0.7)
        m.cyl(0.085, 0.03, paint, (0, 0, 0.35), segs=24, c=0.006)
        m.cyl(0.055, 0.03, steel, (0, 0, 0.38), segs=20)
        for s in (-1, 1):
            m.tube([(s * 0.075, 0.03, 0.36), (s * 0.075, 0.03, 1.16)], 0.011, paint, 10)
        m.extrude([(-0.10, -0.045), (0.10, -0.045), (0.10, 0.06), (0.045, 0.085), (-0.045, 0.085), (-0.10, 0.06)], 0.11, paint, 0.008, (0, 0.01, 0.78), (90, 0, 0), smooth=20)
        m.ring(0.018, 0.030, 0.05, "BrassOld", (0, 0, 0.70), segs=20)
        m.cyl(0.010, 0.30, steel, (0, 0, 0.84), segs=12)
        m.box((0.19, 0.05, 0.04), (0, 0.02, 1.15), paint, c=0.008)
        m.tube([(0, 0.02, 1.10), (0.0, -0.16, 1.24), (0.0, -0.52, 1.36)], 0.012, paint, 10)
        m.cyl(0.018, 0.12, "OakWorn", (0, -0.50, 1.353), (72, 0, 0), 0.006, 14)
        bottle(m, "Merlot", (0, 0, 0.41), dressed=False, corked=False)


def basket_of_corks(m, x, y, z, r=0.11):
    m.lathe([(0, 0.004), (r * 0.8, 0.004), (r, 0.10, 0.02), (r * 1.05, 0.105), (r * 0.98, 0.108), (r * 0.94, 0.10), (r * 0.92, 0.07)], "OakWorn", 28, (x, y, z))
    m.lathe([(r * 0.94, 0.080), (0, 0.092)], "Cork", 20, (x, y, z))
    for _ in range(46):
        a, d = m.rng.uniform(0, 6.28), r * 0.80 * math.sqrt(m.rng.random())
        m.cyl(0.011, 0.040, "Cork", (x + d * math.cos(a), y + d * math.sin(a), z + 0.092 + m.rng.uniform(-0.004, 0.012)), (m.rng.uniform(50, 110), 0, m.rng.uniform(0, 360)), 0.001, 8)


def demijohn(m, x, y, z, full):
    """Glass balloon in a wicker jacket."""
    with m.at((x, y, z)):
        m.lathe([(0, 0), (0.12, 0, 0.03), (0.175, 0.13, 0.08), (0.165, 0.25, 0.08), (0.055, 0.345, 0.03), (0.032, 0.37), (0.030, 0.43), (0.038, 0.432), (0.038, 0.445), (0.0, 0.447)], "GlassAntique" if full else "GlassDusty", 32)
        m.cyl(0.026, 0.035, "Cork", (0, 0, 0.435), segs=14, c=0.005)
        for i in range(11):                                         # woven rings
            h = 0.012 + i * 0.0215
            r = 0.128 + 0.052 * math.sin(min(1, h / 0.17) * 1.57)
            m.lathe([(r, h - 0.009), (r + 0.010, h - 0.004), (r + 0.010, h + 0.004), (r, h + 0.009)], "Pine", 32, crease=80)
        for i in range(22):
            a = pi2(i, 22)
            m.tube([((q + 0.012) * math.cos(a), (q + 0.012) * math.sin(a), h) for q, h in ((0.130, 0), (0.160, 0.06), (0.178, 0.13), (0.180, 0.235))], 0.005, "Pine", 5)
        for s in (-1, 1):
            m.tube([(s * 0.185, 0.04, 0.21), (s * 0.215, 0.03, 0.27), (s * 0.215, -0.03, 0.27), (s * 0.185, -0.04, 0.21)], 0.007, "Pine", 6)


def level0():
    m = Model("SM_Bottling_Old", 61)
    table(m, 1.55, 0.72, 0.80, "OakOld", True)
    demijohn(m, -0.50, 0.12, 0.80, True)
    demijohn(m, -1.02, 0.10, 0, False)
    # funnel in a bottle, an enamel jug, a candle and the corks
    bottle(m, "Merlot", (-0.10, -0.08, 0.80), dressed=False, corked=False)
    m.lathe([(0.008, 1.05), (0.009, 1.11), (0.018, 1.135, 0.01), (0.092, 1.225), (0.097, 1.226), (0.092, 1.221), (0.014, 1.135)], "Copper", 32, (-0.10, -0.08, 0))
    m.lathe([(0, 0), (0.075, 0, 0.01), (0.085, 0.02), (0.065, 0.17, 0.03), (0.075, 0.215, 0.01), (0.068, 0.215), (0.058, 0.17), (0, 0.16)], "PaintGreenOld", 32, (0.13, 0.16, 0.80))
    m.pipe([(0.20, 0.16, 0.98), (0.265, 0.16, 0.98), (0.265, 0.16, 0.85), (0.21, 0.16, 0.85)], 0.008, "PaintGreenOld", 0.03, 10)
    basket_of_corks(m, 0.36, -0.12, 0.80)
    for i in range(7):
        bottle(m, "Mamie" if i > 3 else "Merlot", (0.32 + (i % 4) * 0.105, 0.24 - (i // 4) * 0.10, 0.80), (0, 0, m.rng.uniform(-40, 40)), dressed=i in (4, 5), corked=i != 2)
    m.cyl(0.030, 0.012, "RustLight", (0.62, -0.20, 0.80), segs=20)
    m.cyl(0.013, 0.075, "PlasticWhite", (0.62, -0.20, 0.81), segs=12)
    # wooden mallet corker lying ready
    m.cyl(0.022, 0.19, "OakWorn", (0.02, -0.27, 0.823), (0, 90, 12), 0.005, 16)
    m.cyl(0.040, 0.09, "OakWorn", (-0.28, -0.26, 0.84), (0, 90, 0), 0.008, 20)
    m.cyl(0.013, 0.24, "OakOld", (-0.235, -0.26, 0.818), (90, 0, 0), 0.004, 12)
    floor_corker(m, 1.16, -0.05, "PaintRedOld", "RustLight")
    # empties below
    for i in range(9):
        bottle(m, ("Merlot", "PinotNoir", "MamieOld")[i % 3], (-0.42 + i * 0.105, 0.0 + m.rng.uniform(-0.03, 0.03), 0.195), dressed=False, corked=False, segs=12)
    return m


def level1():
    m = Model("SM_Bottling_Semi", 62)
    for x in (-0.62, 0.62):
        for y in (-0.28, 0.28):
            m.box((0.045, 0.045, 0.80), (x, y, 0.42), "SteelMatt", c=0.004)
            m.cyl(0.03, 0.02, "PlasticBlack", (x, y, 0), segs=16)
    m.box((1.36, 0.66, 0.035), (0, 0, 0.835), "Steel", c=0.006)
    m.box((1.24, 0.56, 0.02), (0, 0, 0.26), "SteelMatt", c=0.004)
    # gravity filler with six spouts
    for x in (-0.60, 0.10):
        m.box((0.04, 0.05, 0.62), (x, 0.20, 1.16), "SteelMatt", c=0.005)
    m.box((0.78, 0.26, 0.22), (-0.25, 0.10, 1.50), "Steel", c=0.018)
    m.box((0.80, 0.28, 0.02), (-0.25, 0.10, 1.62), "SteelMatt", c=0.005)
    m.box((0.74, 0.10, 0.02), (-0.25, -0.06, 0.875), "SteelMatt", c=0.004)
    for i in range(6):
        x = -0.55 + i * 0.12
        m.pipe([(x, 0.04, 1.40), (x, -0.06, 1.38), (x, -0.06, 1.16)], 0.008, "Steel", 0.04, 10)
        m.cyl(0.015, 0.03, "PlasticRed", (x, -0.06, 1.215), segs=14)
        if i != 2:
            bottle(m, "Merlot", (x, -0.06, 0.886), dressed=False, corked=False)
    m.pipe([(-0.62, 0.12, 1.50), (-0.78, 0.12, 1.50), (-0.80, 0.14, 0.95), (-0.84, 0.16, 0.05), (-1.05, 0.25, 0.03)], 0.018, "HoseRed", 0.12, 12)
    # bench label roller
    m.box((0.30, 0.22, 0.025), (0.44, -0.10, 0.866), "PaintBlue", c=0.006)
    for s in (-1, 1):
        m.extrude([(-0.09, 0), (0.09, 0), (0.06, 0.16), (-0.06, 0.16)], 0.012, "PaintBlue", 0.003, (0.44 + s * 0.13, -0.10, 0.878), (90, 0, 90))
        m.cyl(0.018, 0.25, "Rubber", (0.315, -0.10 + s * 0.045, 0.94), (0, 90, 0), segs=16)
    with m.at((0.34, -0.10, 1.00), (0, 90, 0)):
        bottle(m, "Merlot", rot=(0, 0, -90))
    m.cyl(0.075, 0.10, "PlasticWhite", (0.40, 0.08, 1.05), (0, 90, 0), 0.003, 28)
    m.wheel(0.06, 0.007, 3, "PlasticBlack", (0.60, -0.10, 0.95), (0, 90, 0))
    for i in range(8):
        bottle(m, "Merlot" if i < 5 else "Chardonnay", (0.22 + (i % 4) * 0.095, 0.27 - (i // 4) * 0.095, 0.853), (0, 0, m.rng.uniform(-15, 15)))
    basket_of_corks(m, -0.45, 0.02, 0.27, 0.13)
    floor_corker(m, 1.05, -0.05, "PaintRed", "Steel")
    return m


def conveyor(m, x0, x1, y, z, w=0.10):
    """Straight chain conveyor along X with guide rails."""
    mid, length = (x0 + x1) / 2, x1 - x0
    for s in (-1, 1):
        m.box((length, 0.008, 0.11), (mid, y + s * (w / 2 + 0.012), z - 0.055), "Steel", c=0.002)
        m.tube([(x0, y + s * (w / 2 + 0.004), z + 0.085), (x1, y + s * (w / 2 + 0.004), z + 0.085)], 0.006, "PlasticWhite", 8)
        n = max(2, round(length / 0.6))
        for i in range(n + 1):
            x = x0 + 0.05 + (length - 0.10) * i / n
            m.pipe([(x, y + s * (w / 2 + 0.016), z - 0.03), (x, y + s * (w / 2 + 0.045), z - 0.02), (x, y + s * (w / 2 + 0.045), z + 0.085), (x, y + s * (w / 2 + 0.008), z + 0.085)], 0.005, "SteelMatt", 0.02, 6)
    count = round(length / 0.042)
    for i in range(count):                                          # chain links
        m.box((length / count - 0.002, w, 0.005), (x0 + length * (i + 0.5) / count, y, z - 0.003), "PlasticGrey", c=0.001, seg=1)
    n = max(1, round(length / 1.3))
    for i in range(n + 1):
        x = x0 + 0.12 + (length - 0.24) * i / n
        m.box((0.05, 0.05, z - 0.13), (x, y, (z - 0.13) / 2 + 0.03), "SteelMatt", c=0.004)
        m.box((0.06, 0.34, 0.035), (x, y, 0.045), "SteelMatt", c=0.004)
        for s in (-1, 1):
            m.cyl(0.028, 0.028, "PlasticBlack", (x, y + s * 0.14, 0), segs=14)


def cabin(m, x, w, d, z0, z1, base="PaintGrey"):
    """Machine base with a guard frame around the works."""
    m.box((w, d, z0 - 0.12), (x, 0, 0.12 + (z0 - 0.12) / 2), base, c=0.014)
    m.box((w - 0.06, d - 0.06, 0.10), (x, 0, 0.07), "PaintDark", c=0.006)
    m.box((w + 0.02, d + 0.02, 0.02), (x, 0, z0 + 0.005), "Steel", c=0.005)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.045, 0.045, z1 - z0), (x + sx * (w / 2 - 0.0225), sy * (d / 2 - 0.0225), (z0 + z1) / 2), "SteelMatt", c=0.005)
    for sx in (-1, 1):
        m.box((0.035, d - 0.09, 0.035), (x + sx * (w / 2 - 0.0225), 0, z1 - 0.02), "SteelMatt", c=0.004)
    for sy in (-1, 1):
        m.box((w - 0.09, 0.035, 0.035), (x, sy * (d / 2 - 0.0225), z1 - 0.02), "SteelMatt", c=0.004)
        # the doors stay open frames, because the game has no see-through glass
        m.box((0.03, 0.02, z1 - z0 - 0.06), (x, sy * (d / 2 - 0.0225), (z0 + z1) / 2), "SteelMatt", c=0.003)
        for s in (-1, 1):
            m.pipe([(x + s * 0.05, sy * (d / 2 - 0.01), z0 + 0.35), (x + s * 0.05, sy * (d / 2 + 0.03), z0 + 0.35), (x + s * 0.05, sy * (d / 2 + 0.03), z0 + 0.52), (x + s * 0.05, sy * (d / 2 - 0.01), z0 + 0.52)], 0.007, "PlasticBlack", 0.02, 8)


def carousel(m, x, y, z, r, count, spouts=True, dressed=False):
    """Turning head with bottles around it."""
    m.cyl(0.07, 0.62, "Steel", (x, y, z - 0.02), segs=28)
    m.cyl(r + 0.05, 0.018, "Steel", (x, y, z - 0.018), segs=56)
    m.ring(r - 0.02, r - 0.008, 0.02, "PlasticWhite", (x, y, z + 0.10), segs=48)
    if spouts:
        m.lathe([(0, 0.44), (r + 0.03, 0.44, 0.01), (r + 0.03, 0.56, 0.02), (r * 0.6, 0.64, 0.05), (0.06, 0.66), (0.06, 0.70), (0, 0.70)], "Steel", 56, (x, y, z))
    else:
        m.cyl(r * 0.85, 0.06, "SteelMatt", (x, y, z + 0.44), segs=48, c=0.01)
    for i in range(count):
        a = pi2(i, count)
        bx, by = x + r * math.cos(a), y + r * math.sin(a)
        bottle(m, "Merlot", (bx, by, z), (0, 0, math.degrees(a) + 90), dressed=dressed, corked=False, segs=12)
        m.cyl(0.013, 0.13, "Steel", (bx, by, z + 0.31), segs=12)
        if spouts:
            m.cyl(0.021, 0.035, "PlasticBlack", (bx, by, z + 0.30), segs=12)
        else:
            m.cyl(0.024, 0.05, "PaintRed", (bx, by, z + 0.31), segs=12)


def screen_arm(m, x, y, z):
    m.pipe([(x, y, z), (x, y - 0.10, z + 0.12), (x, y - 0.22, z + 0.12)], 0.018, "SteelMatt", 0.05, 12)
    with m.at((x, y - 0.28, z + 0.14), (-12, 0, 0)):
        m.box((0.34, 0.07, 0.27), (0, 0, 0), "PaintDark", c=0.010)
        m.quad(0.29, 0.2175, (0, -0.0365, 0), (90, 0, 0), "Labels", CELLS["Panel"])


def level2():
    """Compact machine that fills and corks, with a short conveyor."""
    m = Model("SM_Bottling_Machine", 63)
    z = 0.92
    cabin(m, 0, 1.25, 0.95, 0.86, 1.92, "PaintBurgundy")
    conveyor(m, -1.75, 1.75, -0.34, z)
    for i in range(12):
        x = -1.68 + i * 0.088
        bottle(m, "Merlot", (x, -0.34, z), dressed=False, corked=False, segs=12)
    for i in range(9):
        bottle(m, "Merlot", (0.80 + i * 0.105, -0.34, z), (0, 0, m.rng.uniform(-8, 8)), dressed=False, segs=12)
    m.box((0.32, 0.36, 0.42), (0.36, 0.08, 1.66), "SteelMatt", c=0.014)          # corker head
    m.cyl(0.022, 0.34, "Steel", (0.36, -0.10, 1.22), segs=16)
    m.lathe([(0.04, 1.90), (0.05, 1.98), (0.14, 2.12), (0.14, 2.22), (0.13, 2.22), (0.13, 2.12)], "Steel", 32, (0.36, 0.08, 0))
    m.lathe([(0.13, 2.19), (0, 2.21)], "Cork", 24, (0.36, 0.08, 0))
    screen_arm(m, 0.70, -0.40, 1.42)
    light_tower(m, (-0.50, 0.40, 1.92))
    m.pipe([(-0.55, 0.47, 0.50), (-0.55, 0.62, 0.50), (-0.55, 0.62, 0.05), (-0.95, 0.75, 0.03)], 0.026, "HoseRed", 0.10, 12)
    m.quad(0.55, 0.206, (0, -0.4765, 0.62), (90, 0, 0), "Labels", CELLS["Carton"])
    gauge(m, (-0.52, -0.485, 0.70), 0.045)
    c = m.part("Carousel", "turn_z", (-0.26, 0.07, 0))
    carousel(c, -0.26, 0.07, z, 0.25, 12)
    return m


def level3():
    """Automatic line, 8.6 m long: infeed table, filler, corker, labeller and packing."""
    m = Model("SM_Bottling_Line", 64)
    z, lane = 0.95, -0.42
    conveyor(m, -3.45, 3.35, lane, z)
    # infeed: round table full of empty bottles
    tx = -3.85
    m.cyl(0.05, 0.72, "SteelMatt", (tx, 0, 0.10), segs=24)
    m.cyl(0.36, 0.10, "PaintGrey", (tx, 0, 0.0), segs=40, c=0.01)
    m.box((0.40, 0.40, 0.18), (tx, 0, 0.80), "PaintGrey", c=0.015)
    a = [math.radians(k) for k in range(-35, 296, 10)]
    m.tube([(tx + 0.60 * math.cos(k), 0.60 * math.sin(k), z + 0.09) for k in a], 0.009, "SteelMatt", 10)
    t = m.part("Turntable", "turn_z", (tx, 0, 0))
    t.cyl(0.58, 0.022, "Steel", (tx, 0, z - 0.022), segs=64, c=0.004)
    for ring, n in ((0.10, 6), (0.19, 13), (0.28, 20), (0.37, 27), (0.46, 34)):
        for i in range(n):
            if t.rng.random() < 0.80:
                k = pi2(i, n)
                bottle(t, "Merlot", (tx + ring * math.cos(k), ring * math.sin(k), z), dressed=False, corked=False, segs=8)
    # rinser and filler, corker, labeller
    cabin(m, -1.85, 1.65, 1.15, 0.90, 2.12)
    cabin(m, -0.30, 0.95, 1.05, 0.90, 2.05)
    cabin(m, 1.35, 1.45, 1.10, 0.90, 1.95)
    f = m.part("Carousel", "turn_z", (-1.85, 0.10, 0))
    carousel(f, -1.85, 0.10, z, 0.38, 20)
    m.box((1.55, 1.05, 0.12), (-1.85, 0, 2.16), "Steel", c=0.03)
    m.box((0.44, 0.50, 0.42), (-0.30, 0.10, 1.76), "SteelMatt", c=0.02)
    m.cyl(0.026, 0.36, "Steel", (-0.30, -0.12, 1.24), segs=18)
    m.lathe([(0.05, 2.02), (0.06, 2.12), (0.20, 2.30), (0.20, 2.44), (0.19, 2.44), (0.19, 2.30)], "Steel", 36, (-0.30, 0.10, 0))
    m.lathe([(0.19, 2.39), (0, 2.42)], "Cork", 28, (-0.30, 0.10, 0))
    carousel(m, 1.35, 0.08, z, 0.30, 12, spouts=False, dressed=True)
    for s in (-1, 1):                                                # label reels
        m.cyl(0.17, 0.10, "PlasticWhite", (1.35 + s * 0.48, 0.18, 1.42), c=0.003, segs=36)
        m.cyl(0.05, 0.13, "PaintDark", (1.35 + s * 0.48, 0.18, 1.405), segs=20)
        m.cyl(0.20, 0.012, "Steel", (1.35 + s * 0.48, 0.18, 1.405), segs=36)
        m.cyl(0.022, 0.46, "SteelMatt", (1.35 + s * 0.48, 0.18, 0.95), segs=16)
    m.box((0.40, 0.30, 0.30), (1.35, 0.30, 1.72), "PaintGrey", c=0.014)
    # bottles on the belt: empty, filled, corked, dressed
    x = -3.35
    while x < 3.25:
        stage = 0 if x < -1.0 else 1 if x < 0.75 else 2
        if not -2.35 < x < -1.35:
            bottle(m, "Merlot", (x, lane, z), (0, 0, m.rng.uniform(-6, 6)), dressed=stage == 2, corked=stage == 1, segs=10)
        x += 0.088 if stage == 0 else 0.13
    # packing table with cartons and a control cabinet
    m.box((1.0, 0.95, 0.04), (3.80, 0.0, 0.86), "Steel", c=0.006)
    for px in (3.36, 4.24):
        for py in (-0.42, 0.42):
            m.box((0.05, 0.05, 0.83), (px, py, 0.43), "SteelMatt", c=0.004)
            m.cyl(0.03, 0.02, "PlasticBlack", (px, py, 0), segs=16)
    for i in range(14):
        m.cyl(0.018, 0.86, "SteelMatt", (3.36 + i * 0.068, 0.43, 0.893), (90, 0, 0), segs=10)
    carton(m, 3.62, 0.18, 0.912, 4)
    carton(m, 3.98, 0.14, 0.912, -3)
    carton(m, 3.82, 0.17, 1.232, 2)
    for i in range(5):
        bottle(m, "Merlot", (3.50 + i * 0.10, -0.28 + (i % 2) * 0.05, 0.911), (0, 0, m.rng.uniform(-20, 20)), segs=10)
    m.box((0.70, 0.42, 1.70), (0.52, 0.34, 0.95), "PaintGrey", c=0.016)
    for px in (0.35, 0.69):
        m.box((0.325, 0.012, 1.58), (px, 0.126, 0.95), "PaintGrey", c=0.004)
        m.box((0.02, 0.03, 0.12), (px + (0.13 if px < 0.5 else -0.13), 0.112, 1.0), "PlasticBlack", c=0.005)
    m.quad(0.10, 0.10, (0.35, 0.119, 1.52), (90, 0, 0), "Labels", CELLS["Warning"])
    light_tower(m, (0.52, 0.34, 1.80))
    light_tower(m, (-2.55, 0.40, 2.22))
    screen_arm(m, -1.15, -0.55, 1.40)
    screen_arm(m, 1.95, -0.52, 1.40)
    for cx, w in ((-1.85, 0.72), (1.35, 0.62)):
        m.quad(w, w * 0.375, (cx, -0.5765 if cx < 0 else -0.5515, 0.60), (90, 0, 0), "Labels", CELLS["Carton"])
    # wine supply along the back
    m.pipe([(-2.40, 0.40, 2.20), (-2.40, 0.78, 2.20), (-2.40, 0.78, 0.35), (-3.20, 0.78, 0.35)], 0.032, "Steel", 0.12, 18)
    m.ring(0.03, 0.05, 0.02, "Steel", (-3.21, 0.78, 0.35), (0, 90, 0), segs=24)
    m.pipe([(0.52, 0.55, 1.6), (0.52, 0.66, 1.6), (0.52, 0.66, 0.12), (1.35, 0.66, 0.12), (1.35, 0.55, 0.12)], 0.02, "PlasticBlack", 0.06, 12)
    return m


def everything():
    yield level0()
    yield level1()
    yield level2()
    yield level3()
