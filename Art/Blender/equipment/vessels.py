"""Everything that holds wine in the cellar: open vats, steel tanks, the concrete egg and barrels."""
import math

import numpy as np

from kit import Model
from labels import CELLS
from presses import gauge, leaf_litter, pi2


# ---- open wooden vats: grandmother's and the second one ----------------------------------
def tap(m, loc, mat, r=0.022):
    """Tap that sticks out to the front (-Y)."""
    with m.at(loc):
        m.cyl(r * 1.7, 0.012, mat, (0, 0, 0), (90, 0, 0), segs=20)
        m.pipe([(0, 0, 0), (0, -0.14, 0), (0, -0.165, -0.06)], r * 0.8, mat, 0.03, 14)
        m.ball(r * 1.35, (0, -0.075, 0), mat, 14, 9)
        m.cyl(r * 0.45, 0.055, mat, (0, -0.075, 0.015), segs=10)
        m.box((0.075, 0.016, 0.012), (0, -0.075, 0.075), mat, c=0.004)


def open_vat(name, old):
    m = Model(name, 21 if old else 22)
    wood, iron = ("OakOld", "RustHeavy") if old else ("OakNew", "Galvanised")
    z0, z1 = 0.17, 1.27
    wall = lambda z: 0.66 - 0.075 * (z - z0) / (z1 - z0)
    for y in (-0.34, 0.34):
        m.box((1.28, 0.13, 0.16), (0, y, 0.08), "OakOld" if old else "OakWorn", c=0.008, bow=0.004 if old else 0)
    m.staves(wall, z0, z1, 30, wood, "OakWine", thick=0.036, steps=6, jitter=0.004 if old else 0.0005, gap=0.0025 if old else 0.0012,
             drop={13: 0.83} if old else None)
    m.disc_boards(0.615, 8, 0.03, wood, (0, 0, z0 + 0.06))
    for i, z in enumerate((0.25, 0.45, 0.70, 0.97, 1.17)):
        slipped = old and i == 3
        m.hoop(wall, z - (0.02 if slipped else 0), 0.045, iron, 0.003, 1.6 if slipped else 0, at=m.rng.uniform(100, 170) + i * 40, rivets=iron)
    tap(m, (0, -0.655, z0 + 0.13), "BrassOld" if old else "Brass")
    if old:
        m.lathe([(0.60, 0.52), (0, 0.50)], "Must", 40)                     # rainwater and leaves
        leaf_litter(m, m.rng, 26, (0.05, 0.53), 0.522)
        leaf_litter(m, m.rng, 14, (0.72, 1.0))
        for _ in range(30):
            a = m.rng.uniform(0, 6.28)
            z = m.rng.choice((0.165, z1 - 0.004))
            r = m.rng.uniform(0.60, 0.67) if z < 1 else wall(z) - 0.018
            m.ball(m.rng.uniform(0.012, 0.03), (r * math.cos(a), r * math.sin(a), z), "Moss", 7, 5, 0.4)
    else:                                                                  # must with its cap of skins
        m.lathe([(0.575, 1.02), (0, 1.04)], "Must", 40)
        def cap(rng):
            a, r = rng.uniform(0, 6.28), 0.54 * math.sqrt(rng.random())
            return r * math.cos(a), r * math.sin(a), 1.035 + rng.uniform(-0.004, 0.014)
        m.grapes(cap, 760, "GrapeRed", 0.014)
        # punching-down tool leaning on the rim
        m.beam((0.22, -0.20, 1.02), (0.62, -0.34, 1.95), 0.032, 0.032, "OakWorn", 0.012)
        with m.along((0.22, -0.20, 1.02), (0.62, -0.34, 1.95)):
            m.cyl(0.11, 0.03, "OakWorn", (0, 0, -0.02), segs=28)
        m.beam((0.555, -0.40, 1.83), (0.625, -0.24, 1.86), 0.028, 0.028, "OakWorn", 0.01)
    return m


# ---- stainless steel tanks ---------------------------------------------------------------
def weld(m, r, z):
    m.lathe([(r, z - 0.006), (r + 0.0025, z), (r, z + 0.006)], "SteelMatt", 72, crease=80)


def dimple_jacket(m, r, z0, z1, segs=96):
    """Cooling jacket: thin steel blown up between rows of spot welds."""
    pitch = 2 * math.pi * r / round(2 * math.pi * r / 0.115)
    n = round(2 * math.pi * r / pitch)
    a = np.linspace(0, 2 * math.pi, n * 6 + 1)
    z = np.linspace(z0, z1, max(2, round((z1 - z0) / pitch)) * 6 + 1)
    u, w = np.meshgrid(a * n, (z - z0) / pitch * 2 * math.pi, indexing="ij")
    k = 2 * math.pi
    u = u * 1.0
    puff = 0.0085 * (1 - ((np.cos(a * n)[:, None] + 1) / 2 * (np.cos((z - z0) / pitch * k)[None] + 1) / 2) ** 0.8)
    edge = np.minimum(1, np.minimum(z - z0, z1 - z) / 0.03)
    puff = puff * edge[None] + 0.001
    rr = r + puff
    p = np.stack([rr * np.cos(a)[:, None], rr * np.sin(a)[:, None], np.broadcast_to(z, rr.shape)], -1)
    da, dz = np.gradient(rr, a * r, axis=0), np.gradient(rr, z, axis=1)
    nrm = np.stack([np.cos(a)[:, None] + da * np.sin(a)[:, None], np.sin(a)[:, None] - da * np.cos(a)[:, None], -dz], -1)
    uv = np.stack([np.broadcast_to((a * r)[:, None], rr.shape), np.broadcast_to(z, rr.shape)], -1)
    m.grid(p, nrm / np.linalg.norm(nrm, axis=-1, keepdims=True), uv, "SteelMatt")
    weld(m, r + 0.001, z0)
    weld(m, r + 0.001, z1)


def butterfly_valve(m, loc, rot=(90, 0, 0), r=0.030):
    with m.at(loc, rot):
        m.ring(r * 0.97, r * 1.7, 0.012, "Steel", (0, 0, 0), segs=28)
        m.ring(r * 0.97, r * 1.55, 0.026, "SteelMatt", (0, 0, 0.012), segs=28)
        m.ring(r * 0.97, r * 1.7, 0.012, "Steel", (0, 0, 0.038), segs=28)
        m.cyl(0.008, r * 1.1, "Steel", (r * 1.4, 0, 0.025), (0, 90, 0), segs=10)
        m.box((0.13, 0.022, 0.008), (r * 2.4 + 0.05, 0, 0.045), "PlasticRed", (0, -14, 0), 0.003)


def manway(m, r, z, w=0.23, h=0.29):
    """Oval door on the front, with a yoke and a hand wheel."""
    oval = lambda k: [(w * k * math.cos(a), h * k * math.sin(a)) for a in [pi2(i, 32) for i in range(32)]]
    with m.at((0, -r, z), (90, 0, 0)):
        m.extrude(oval(1.0), 0.09, "SteelMatt", 0.004, (0, 0, 0.0))
        m.extrude(oval(0.88), 0.06, "Steel", 0.012, (0, 0, 0.035))
        m.box((0.035, h * 2.05, 0.03), (0, 0, 0.095), "SteelMatt", c=0.006)
        for s in (-1, 1):
            m.box((0.05, 0.03, 0.075), (0, s * h * 1.02, 0.065), "SteelMatt", c=0.005)
        m.cyl(0.013, 0.12, "Steel", (0, 0, 0.09), segs=12)
        m.wheel(0.065, 0.009, 3, "PlasticBlack", (0, 0, 0.20))
        for y in (-0.10, 0.10):
            m.cyl(0.014, 0.07, "Steel", (-w * 1.06, y - 0.035, 0.03), (-90, 0, 0), segs=12)


def tank(name, r, z0, height, seed, legs=4, jackets=(), door=True, ladder=False, plate=0.82):
    """Closed tank. z0 is the bottom of the straight wall, height its length."""
    m = Model(name, seed)
    z1, cone, top = z0 + height, r * 0.20, r * 0.24
    m.lathe([(0, z0 - cone), (r * 0.12, z0 - cone), (r - 0.05, z0 - 0.028, 0.05), (r, z0 + 0.04, 0.05), (r, z1 - 0.04, 0.05), (r - 0.05, z1 + 0.024, 0.05), (0.21, z1 + top - 0.02, 0.02), (0.21, z1 + top + 0.06), (0, z1 + top + 0.06)], "Steel", 72)
    sheets = max(1, round(height / 1.0))
    for i in range(1, sheets):
        weld(m, r, z0 + height * i / sheets)
    weld(m, r, z0 + 0.03)
    weld(m, r, z1 - 0.03)
    for i in range(sheets):                                                # upright welds, staggered
        a = math.radians(120 + i * 70)
        m.box((0.003, 0.011, height / sheets - 0.05), ((r + 0.0005) * math.cos(a), (r + 0.0005) * math.sin(a), z0 + height * (i + 0.5) / sheets), "SteelMatt", (0, 0, math.degrees(a)), 0.001, seg=1)
    for lo, hi in jackets:
        dimple_jacket(m, r, z0 + lo * height, z0 + hi * height)
    # legs with adjustable feet
    for i in range(legs):
        a = pi2(i + 0.5, legs)
        x, y = (r - 0.07) * math.cos(a), (r - 0.07) * math.sin(a)
        m.cyl(0.042, z0 - 0.05, "SteelMatt", (x, y, 0.07), segs=20)
        m.cyl(0.020, 0.07, "Galvanised", (x, y, 0.015), segs=12)
        m.lathe([(0, 0), (0.065, 0), (0.065, 0.008, 0.004), (0.025, 0.028, 0.01), (0, 0.028)], "SteelMatt", 24, (x, y, 0))
        m.extrude([(0, 0), (0.12, 0.02), (0.12, 0.10), (0, 0.16)], 0.006, "SteelMatt", 0.001, (x * 0.98, y * 0.98, z0 - 0.02), (90, 0, math.degrees(a) + 180))
    # hatch on top
    zt = z1 + top + 0.06
    m.lathe([(0.225, zt - 0.012), (0.235, zt - 0.012, 0.004), (0.235, zt + 0.014, 0.008), (0.12, zt + 0.035, 0.03), (0, zt + 0.04)], "Steel", 48)
    m.cyl(0.013, 0.06, "Steel", (0, 0, zt + 0.03), segs=12)
    m.wheel(0.07, 0.009, 4, "PlasticBlack", (0, 0, zt + 0.095))
    m.box((0.05, 0.07, 0.03), (0, 0.245, zt), "SteelMatt", c=0.004)
    m.pipe([(r * 0.45, 0.10, z1 + top * 0.55), (r * 0.45, 0.10, zt + 0.05)], 0.022, "Steel")   # airlock
    m.lathe([(0.030, 0), (0.044, 0.01), (0.044, 0.07, 0.01), (0.03, 0.09), (0, 0.09)], "GlassPale", 20, (r * 0.45, 0.10, zt + 0.05))
    # outlets, taps and instruments on the front
    m.pipe([(0, 0, z0 - cone), (0, 0, z0 - cone - 0.07), (0, -r + 0.02, z0 - cone - 0.09)], 0.030, "Steel", 0.08, 18)
    butterfly_valve(m, (0, -r + 0.02, z0 - cone - 0.09))
    m.lathe([(0, 0.0), (0.040, 0.0), (0.046, 0.012), (0.040, 0.022), (0, 0.022)], "Steel", 20, (0, -r - 0.03, z0 - cone - 0.09), (90, 0, 0))
    if door:
        manway(m, r - 0.012, z0 + 0.40)
        racking = z0 + 0.12
    else:
        racking = z0 + 0.16
    side = math.radians(-90 - 34)
    with m.at(rot=(0, 0, -34)):
        m.pipe([(0, -r + 0.02, racking), (0, -r - 0.07, racking)], 0.026, "Steel")
        butterfly_valve(m, (0, -r - 0.07, racking), r=0.026)
    with m.at(rot=(0, 0, 32)):
        zz = z0 + height * 0.30
        m.pipe([(0, -r, zz), (0, -r - 0.06, zz), (0, -r - 0.07, zz - 0.04)], 0.007, "Steel", 0.02, 8)      # tasting tap
        m.ball(0.013, (0, -r - 0.04, zz + 0.014), "PlasticBlack", 10, 7)
        gauge(m, (0, -r - 0.025, z0 + height * 0.62), 0.055)
        # level tube over the whole height
        x = 0.16
        m.cyl(0.009, height * 0.84, "GlassPale", (x, -r - 0.045, z0 + height * 0.08), segs=12)
        m.cyl(0.0065, height * 0.60, "WineRed", (x, -r - 0.045, z0 + height * 0.08), segs=8)
        for k in (0.08, 0.36, 0.64, 0.92):
            m.box((0.034, 0.06, 0.022), (x, -r - 0.030, z0 + height * k), "SteelMatt", c=0.004)
    m.quad(0.16, 0.096, (0, -r - 0.006, z0 + height * plate), (90, 0, 0), "Labels", CELLS["Plate"])
    if jackets:                                                            # cooling pipes with valves at the back
        for s in (-1, 1):
            with m.at(rot=(0, 0, 180 + s * 14)):
                zs = [z0 + (lo if s < 0 else hi) * height + (0.04 if s < 0 else -0.04) for lo, hi in jackets]
                m.tube([(0, -r - 0.11, 0.35), (0, -r - 0.11, max(zs) + 0.05)], 0.020, "PlasticBlack", 14)
                for zz in zs:
                    m.pipe([(0, -r - 0.11, zz), (0, -r, zz)], 0.013, "Steel")
                    m.box((0.05, 0.04, 0.04), (0, -r - 0.075, zz), "Brass", c=0.006)
                m.cyl(0.021, 0.10, "PaintBlue" if s < 0 else "PaintRed", (0, -r - 0.11, z0 + height * 0.5), segs=14)
        with m.at(rot=(0, 0, 50)):
            m.box((0.20, 0.10, 0.28), (0, -r - 0.05, z0 + height * 0.45), "PaintGrey", c=0.012)
            m.box((0.11, 0.006, 0.06), (0, -r - 0.101, z0 + height * 0.45 + 0.06), "Screen", c=0.002)
            m.cyl(0.010, 0.010, "LampGreen", (-0.03, -r - 0.10, z0 + height * 0.45 - 0.03), (90, 0, 0), segs=12)
            m.cyl(0.010, 0.010, "LampAmber", (0.03, -r - 0.10, z0 + height * 0.45 - 0.03), (90, 0, 0), segs=12)
    if ladder:
        with m.at(rot=(0, 0, 78)):
            y, zt = -r - 0.17, z1 + top + 0.75
            for s in (-1, 1):
                m.pipe([(s * 0.20, y, 0.02), (s * 0.20, y, zt), (s * 0.20, y + 0.35, zt), (s * 0.20, y + 0.35, z1 + 0.06)], 0.019, "SteelMatt", 0.10, 12)
                for k in (0.12, 0.88):
                    m.box((0.03, 0.17, 0.03), (s * 0.20, y + 0.085, z0 + height * k), "SteelMatt", c=0.004)
            n = int((z1 - 0.25) / 0.28)
            for i in range(n + 1):
                m.tube([(-0.20, y, 0.28 + i * 0.28), (0.20, y, 0.28 + i * 0.28)], 0.013, "SteelMatt", 8, caps=False)
        # rail around the top
        for z, q in ((z1 + top * 0.6 + 0.75, 0.017), (z1 + top * 0.6 + 0.40, 0.013)):
            a = np.radians(np.linspace(-90 + 78 + 17, 270 + 78 - 17, 40))
            m.tube([((r - 0.10) * math.cos(k), (r - 0.10) * math.sin(k), z) for k in a], q, "SteelMatt", 10)
        for i in range(9):
            a = math.radians(-90 + 78 + 17 + 326 * i / 8)
            m.tube([((r - 0.10) * math.cos(a), (r - 0.10) * math.sin(a), z1), ((r - 0.10) * math.cos(a), (r - 0.10) * math.sin(a), z1 + top * 0.6 + 0.75)], 0.016, "SteelMatt", 10)
    return m


def small_tank():
    """1000 litre tank with a floating lid that hangs on a small crane."""
    m = Model("SM_Tank_Small", 24)
    r, z0, z1 = 0.56, 0.42, 1.62
    m.lathe([(0, z0 - 0.09), (0.05, z0 - 0.09), (r - 0.02, z0 - 0.008, 0.02), (r, z0 + 0.02, 0.02), (r, z1 - 0.012), (r + 0.012, z1, 0.008), (r + 0.004, z1 + 0.012, 0.006), (r - 0.006, z1), (r - 0.006, z0 + 0.75)], "Steel", 64)
    for z in (z0 + 0.03, z0 + 0.62):
        weld(m, r, z)
    for i in range(3):
        a = math.radians(90 + 120 * i)
        x, y = (r - 0.05) * math.cos(a), (r - 0.05) * math.sin(a)
        m.box((0.05, 0.05, z0 + 0.08), (x * 1.09, y * 1.09, (z0 + 0.08) / 2 + 0.01), "SteelMatt", (0, 0, math.degrees(a)), 0.006)
        m.cyl(0.05, 0.012, "PlasticBlack", (x * 1.09, y * 1.09, 0), segs=20)
    # floating lid with its inflatable seal
    zl = z0 + 0.86
    m.lathe([(r - 0.03, zl - 0.02), (r - 0.008, zl, 0.015), (r - 0.008, zl + 0.05, 0.015), (r - 0.035, zl + 0.065)], "Rubber", 56)
    m.lathe([(r - 0.035, zl + 0.05), (r - 0.06, zl + 0.05, 0.01), (0.10, zl + 0.10, 0.03), (0, zl + 0.10)], "Steel", 56)
    m.cyl(0.03, 0.10, "PlasticWhite", (0.16, 0.10, zl + 0.08), segs=16)
    for k in range(3):
        a = math.radians(90 + 120 * k)
        m.tube([(0.30 * math.cos(a), 0.30 * math.sin(a), zl + 0.07), (0, 0, zl + 0.62)], 0.0035, "Steel", 6)
    # crane with pulley
    m.pipe([(0, r + 0.045, 0.55), (0, r + 0.045, 2.42), (0, 0, 2.42)], 0.021, "SteelMatt", 0.12, 16)
    for z in (0.75, 1.45):
        m.box((0.07, 0.07, 0.05), (0, r + 0.03, z), "SteelMatt", c=0.006)
    m.tube([(0, 0, zl + 0.62), (0, 0, 2.36)], 0.004, "Steel", 6)
    m.cyl(0.04, 0.02, "PlasticBlack", (-0.01, 0, 2.385), (0, 90, 0), segs=20)
    m.tube([(0, 0.03, 2.38), (0, r - 0.02, 2.34), (0, r - 0.01, 1.75)], 0.004, "Steel", 6)
    m.box((0.06, 0.05, 0.10), (0, r - 0.01, 1.72), "Galvanised", c=0.006)
    # front: outlet, tasting tap, thermometer and plate
    m.pipe([(0, -r + 0.02, z0 + 0.05), (0, -r - 0.06, z0 + 0.05)], 0.024, "Steel")
    butterfly_valve(m, (0, -r - 0.06, z0 + 0.05), r=0.024)
    m.pipe([(0.0, -r, z0 + 0.35), (0.0, -r - 0.06, z0 + 0.35), (0.0, -r - 0.07, z0 + 0.31)], 0.007, "Steel", 0.02, 8)
    gauge(m, (0.0, -r - 0.022, z0 + 0.52), 0.045)
    m.quad(0.15, 0.09, (0, -r - 0.004, z0 + 0.92), (90, 0, 0), "Labels", CELLS["Plate"])
    m.pipe([(0.30, -r + 0.01, z0 + 0.7), (0.30, -r - 0.02, z0 + 0.7)], 0.01, "Steel")
    return m


def concrete_egg():
    """Egg-shaped fermenter for the best wines."""
    m = Model("SM_Tank_ConcreteEgg", 27)
    pts = []
    for i in range(33):
        t = -math.pi / 2 + math.pi * i / 32
        z = 1.17 + 0.87 * math.sin(t)
        pts.append((max(0.70 * math.cos(t) * (1 - 0.20 * math.sin(t)), 0), z))
    m.lathe([p for p in pts if p[1] < 1.98] + [(0.185, 1.985), (0.185, 2.05, 0.01), (0, 2.05)], "Concrete", 64, crease=40)
    for a in (45, 135, 225, 315):
        with m.at(rot=(0, 0, a)):
            m.extrude([(0.30, 0), (0.62, 0), (0.60, 0.14), (0.66, 0.80), (0.44, 0.50), (0.32, 0.34)], 0.16, "Concrete", 0.018, rot=(90, 0, 0), smooth=50)
    m.lathe([(0.20, 2.04), (0.205, 2.07, 0.01), (0.14, 2.10, 0.02), (0, 2.105)], "Steel", 40)
    m.cyl(0.045, 0.10, "GlassPale", (0, 0, 2.10), segs=18, c=0.01)
    m.lathe([(0, 0), (0.17, 0), (0.17, 0.035, 0.01), (0.12, 0.05), (0, 0.05)], "Steel", 36, (0, -0.652, 0.75), (78, 0, 0))
    m.wheel(0.06, 0.008, 3, "PlasticBlack", (0, -0.79, 0.785), (78, 0, 0))
    m.pipe([(0, -0.30, 0.36), (0, -0.62, 0.34)], 0.024, "Steel")
    butterfly_valve(m, (0, -0.62, 0.34), r=0.024)
    m.quad(0.34, 0.255, (0, -0.79, 1.19), (90, 0, 0), "Labels", CELLS["Barrel"])
    return m


# ---- barrels -----------------------------------------------------------------------------
LENGTH, BELLY, HEAD = 0.95, 0.350, 0.285


def barrel_radius(z):
    return HEAD + (BELLY - HEAD) * (1 - (2 * z / LENGTH) ** 2)


def barrel(m, old=False, brand=True, stain=True, variant=0):
    """225 litre barrel around the origin, along local Z, with the bung towards local +X."""
    wood = "OakOld" if old else ("OakNew", "OakNew", "OakWorn")[variant % 3]
    iron = "RustHeavy" if old else "Galvanised"
    half = LENGTH / 2
    m.staves(barrel_radius, -half, half, 24, wood, None, thick=0.027, steps=8, jitter=0.0015 if old else 0.0004, gap=0.002 if old else 0.0010)
    for s in (-1, 1):
        for z, w in ((half - 0.028, 0.042), (half - 0.125, 0.036), (half - 0.27, 0.036)):
            m.hoop(barrel_radius, s * z, w, iron, 0.0022, at=m.rng.uniform(0, 360), segs=40, rivets=iron)
        with m.at(rot=(0, 0 if s > 0 else 180, m.rng.uniform(0, 180) if old else 0)):
            m.disc_boards(HEAD - 0.020, 6, 0.02, wood, (0, 0, half - 0.042))
            m.lathe([(HEAD - 0.022, half - 0.05), (HEAD - 0.027, half - 0.002)], wood, 32)
            if brand:
                m.quad(0.38, 0.285, (0, 0, half - 0.0305), (0, 0, -90 if s > 0 else 90), "Labels", CELLS["Barrel"])
    m.cyl(0.032, 0.030, "OakWorn" if old else "PlasticWhite", (BELLY - 0.004, 0, 0), (0, 90, 0), 0.008, 16)
    if stain and not old:                                                  # wine that ran from the bung
        k = [m.rng.uniform(0.75, 1.25) for _ in range(12)]
        def spot(i, scale):
            t = pi2(i, 24)
            q = scale * 0.062 * (k[i // 2 % 12] + k[(i + 1) // 2 % 12]) / 2
            turn, z = q * math.cos(t) * 1.5 / BELLY, q * math.sin(t)
            r = barrel_radius(z) + 0.0009
            return (r * math.cos(turn), r * math.sin(turn), z), (math.cos(turn), math.sin(turn), 0), (turn * BELLY, z)
        rows = [[spot(i, scale) for scale in (0, 0.33, 0.66, 1)] for i in range(25)]
        p, n, uv = (np.array([[c[j] for c in row] for row in rows]) for j in range(3))
        m.grid(p, n, uv, "OakWine", flip=True)


def lying(m, x, y, z, **kw):
    """Barrel on its side: one head to the front, bung on top."""
    with m.at((x, y, z), (90, 0, 0)):
        with m.at(rot=(0, 0, 90)):
            barrel(m, **kw)


def cradle(m, x, wood, old=False):
    """Two notched beams under one barrel."""
    for y in (-0.27, 0.27):
        r = barrel_radius(0.27) + 0.004
        notch = [(r * math.sin(a), BELLY + 0.05 - r * math.cos(a)) for a in [math.radians(k) for k in range(-38, 39, 7)]]
        m.extrude([(-0.33, 0), (0.33, 0), (0.33, 0.135), *reversed(notch), (-0.33, 0.135)], 0.07, wood, 0.004, (x, y, 0), (90, 0, 0), smooth=20)


def barrels():
    for old in (True, False):
        tag = "_Old" if old else ""
        m = Model("SM_Barrel" + tag, 31 + old)
        with m.at((0, 0, LENGTH / 2)):
            barrel(m, old)
        if old:
            leaf_litter(m, m.rng, 7, (0.02, 0.22), LENGTH - 0.028)
        yield m
        m = Model(f"SM_Barrel{tag}_Lying", 33 + old)
        lying(m, 0, 0, BELLY + 0.05, old=old)
        cradle(m, 0, "OakOld" if old else "OakWorn")
        yield m
    # steel rack for two barrels: racks stack on top of each other, 0.80 m apart
    m = Model("SM_BarrelRack", 36)
    rack(m)
    yield m
    # the classic pyramid: three below, two above, one on top
    m = Model("SM_BarrelStack", 37)
    for y in (-0.30, 0.30):
        m.box((2.35, 0.10, 0.09), (0, y, 0.045), "OakWorn", c=0.008)
    step = BELLY * 2 + 0.03
    for row, n in enumerate((3, 2, 1)):
        for i in range(n):
            lying(m, (i - (n - 1) / 2) * step, 0, 0.09 + BELLY + row * step * 0.862, variant=row * 3 + i, stain=(row + i) % 2 == 0)
    for s in (-1, 1):
        for y in (-0.30, 0.30):
            m.extrude([(0, 0), (0.17, 0), (0, 0.13)] if s > 0 else [(0, 0), (0, 0.13), (-0.17, 0)], 0.07, "OakWorn", 0.004, (s * 0.965, y, 0.09), (90, 0, 0))
    yield m


def rack(m):
    tube, w = "PaintDark", 0.045
    for y in (-0.29, 0.29):
        m.box((1.46, w, w), (0, y, 0.085), tube)
        m.box((1.46, w, w), (0, y, 0.77), tube)
        for x in (-0.71, 0.71):
            m.box((w, w, 0.74), (x, y, 0.43), tube)
            m.box((0.09, 0.09, 0.02), (x, y, 0.05), tube)
            m.extrude([(-0.045, 0), (0.045, 0), (0.02, 0.04), (-0.02, 0.04)], 0.03, tube, 0.002, (x, y, 0.0), (90, 0, 0))
        for x in (-0.36, 0.36):
            for s in (-1, 1):
                m.beam((x + s * 0.20, y, 0.10), (x + s * 0.29, y, 0.20), 0.035, 0.035, tube)
    for x in (-0.71, 0.71):
        for z in (0.085, 0.77):
            m.box((w, 0.62, w), (x, 0, z), tube)
    for x in (-0.36, 0.36):
        lying(m, x, 0, 0.112 + BELLY, variant=int(x > 0))


def everything():
    yield open_vat("SM_Vat_Old", True)
    yield open_vat("SM_Vat_Oak", False)
    yield small_tank()
    yield tank("SM_Tank_Medium", 0.74, 0.62, 1.70, 25, jackets=((0.50, 0.72),))
    yield tank("SM_Tank_Large", 0.98, 0.72, 2.45, 26, legs=5, jackets=((0.34, 0.50), (0.66, 0.90)), ladder=True, plate=0.58)
    yield concrete_egg()
    yield from barrels()
