"""Hand tools, held by the people of the estate. Grandma's old ones, and _New for what the shop sells.

Grip: the right hand is at the origin and the handle runs along Z. Long tools work toward -Z, short ones toward +Z.
Two-handed things have their origin between the hands, back items at the centre of the back panel.
Shapes are written with their front toward +X; held() turns that to game -Y, which is +Y in Blender like the skeleton.
"""
import math

import numpy as np

from geo import TAU, V, Model, catmull, rrect

OLD = dict(wood="ToyWoodOld", metal="ToyRust", paint="ToyRustLight", grip="ToyWoodOld")
NEW = dict(wood="ToyWoodLight", metal="ToySteel", paint="ToyRed", grip="ToyDark")


def held(name, make):
    def both(new):
        m = Model(f"Tool_{name}" + ("_New" if new else ""), 7, NEW if new else OLD)
        with m.at(rot=(0, 0, -90)):
            make(m, new)
        return m
    return both


def handle(m, top, bottom, new, r=0.025):
    n = 7
    bend = 0 if new else 0.006
    pts = [(bend * math.sin(i * 2.1), bend * math.cos(i * 1.7), top + (bottom - top) * i / (n - 1)) for i in range(n)]
    m.pipe("wood", pts, r, 10)
    m.ball("wood", r * 1.25, (0, 0, top), 10)
    if new:
        m.cyl("paint", r * 1.12, 0.10, (0, 0, bottom + 0.09), "z", 12, 0.004)


def secateurs(m, new):
    with m.at(scale=(1.45, 1.6, 1.3)):
        _secateurs(m, new)


def _secateurs(m, new):
    for s in (1, -1):
        m.pipe("grip" if new else "metal", [(s * 0.045, 0, -0.085), (s * 0.034, 0, -0.02), (s * 0.008, 0, 0.055)], 0.011, 8, bend=0.04)
    m.cyl("paint", 0.017, 0.022, (0, 0, 0.062), "y", 14, 0.003)
    m.extrude("metal", [(-0.012, 0.05), (0.014, 0.06), (0.034, 0.10), (0.022, 0.145), (0.002, 0.165), (0.004, 0.11)], 0.009, bevel=0.003)
    m.pipe("metal", [(0.004, 0, 0.055), (-0.026, 0, 0.10), (-0.012, 0, 0.150)], 0.0085, 8, bend=0.05, taper=lambda t: 1.2 - 0.6 * t)
    m.spring("ToySteel", (0.026, 0, -0.01), (-0.026, 0, -0.01), 0.008, 0.0025, 3, 5)


def hoe(m, new):
    handle(m, 0.55, -0.92, new)
    m.pipe("metal", [(0, 0, -0.86), (0, 0, -0.97), (0.07, 0, -0.985)], 0.017, 8, bend=0.05)
    m.box("metal", (0.030, 0.26, 0.21), (0.090, 0, -1.05), (0, -14, 0), bevel=0.007, taper=(1, 0.72))


def spade(m, new):
    handle(m, 0.16, -0.60, new, 0.027)
    m.rod("wood", (0, -0.075, 0.20), (0, 0.075, 0.20), 0.019, 10, bevel=0.006)
    for s in (1, -1):
        m.pipe("wood", [(0, 0, 0.09), (0, s * 0.06, 0.20)], 0.014, 8)
    m.cyl("metal", 0.030, 0.14, (0, 0, -0.60), "z", 12, 0.006, r2=0.025)
    m.extrude("metal", [(-0.135, -0.64), (-0.135, -0.80), (-0.095, -0.95), (0, -1.01), (0.095, -0.95), (0.135, -0.80), (0.135, -0.64)], 0.028, plane="yz", bevel=0.006)


def scythe(m, new):
    m.pipe("wood", catmull([(0, 0, 0.62), (0.03, 0, 0.30), (0, 0, 0.0), (-0.03, 0, -0.40), (0.0, 0, -0.90)], 4), 0.025, 10)
    for z in (0.45, 0.0):
        m.rod("wood", (0, 0, z), (0.12, 0, z + 0.02), 0.015, 8, bevel=0.005)
    pts = catmull([(0, 0, -0.90), (0.18, 0, -0.915), (0.42, 0, -0.90), (0.66, 0, -0.84)], 5)
    m.pipe("metal", pts, 1, section=rrect(0.14, 0.022, 0.006, 1), taper=lambda t: 1.0 - 0.86 * t ** 2, up=(0, 0, 1))
    m.cyl("paint", 0.028, 0.05, (0, 0, -0.89), "z", 12, 0.006)


def watering_can(m, new):
    c = "ToyBlue" if new else "ToyGrey"
    with m.at((0, 0, -0.27)):
        m.lathe(c, [(0, -0.12), (0.125, -0.12), (0.135, -0.105), (0.120, 0.10), (0.128, 0.115), (0.112, 0.115), (0.100, 0.08), (0, 0.08)], seg=22)
        m.cyl("ToyWater", 0.104, 0.01, (0, 0, 0.082), "z", 22, 0)
        for z in (-0.06, 0.05):
            m.ring("ToySteel" if new else "ToyRust", 0.136 - z * 0.06, 0.115, 0.018, (0, 0, z), "z", 22, 0.004)
        m.pipe(c, [(0.10, 0, -0.07), (0.22, 0, 0.02), (0.32, 0, 0.14)], 0.026, 10, bend=0.10, taper=lambda t: 1.15 - 0.4 * t)
        m.cyl("ToyYellow" if new else "ToyRust", 0.030, 0.045, (0.335, 0, 0.158), (1, 0, 1.2), 16, 0.006, r2=0.060)
        m.pipe(c, [(0.112, 0, 0.10), (0.06, 0, 0.265), (-0.06, 0, 0.265), (-0.13, 0, 0.13), (-0.125, 0, -0.04)], 0.015, 8, bend=0.10)
        m.socket("Water", (0.38, 0, 0.19))


def sprayer(m, new):
    """On the back: the panel is at the origin, the tank behind it."""
    c = "ToyWhite" if new else "ToyOrange"
    m.pillow(c, [(-0.22, 0.15, 0.25, -0.10), (-0.20, 0.19, 0.30, -0.105), (0.12, 0.19, 0.30, -0.105), (0.20, 0.14, 0.24, -0.10)], 0.06)
    m.cyl("ToyDark", 0.055, 0.035, (-0.10, 0, 0.215), "z", 18, 0.006)
    for z in (-0.10, 0.04):
        m.pipe("ToyDark" if new else "ToyRust", [(-0.105 + a, b, z) for a, b in rrect(0.205, 0.315, 0.065, 4)], 0.009, 6, closed=True)
    for s in m.sides():
        m.pipe("ToyLeather", [(0.0, 0.08, 0.16), (0.08, 0.09, 0.20), (0.15, 0.10, 0.06), (0.10, 0.11, -0.12), (0.0, 0.11, -0.16)], 1, bend=0.12, section=rrect(0.035, 0.012, 0.004, 1), up=(0, 1, 0))
    m.pipe("ToyDark", catmull([(-0.10, 0.12, -0.20), (0.0, 0.24, -0.26), (0.14, 0.26, -0.16)], 6), 0.010, 8)
    m.rod("ToySteel" if new else "ToyRust", (0.14, 0.26, -0.16), (0.60, 0.22, -0.34), 0.010, 8)
    m.cyl("ToyYellow", 0.018, 0.05, (0.61, 0.22, -0.345), (1, 0, -0.4), 10, 0.004)
    m.socket("Water", (0.64, 0.22, -0.36))


def seed_bag(m, new):
    with m.at((0, 0, -0.18)):
        m.pillow("ToySack", [(-0.15, 0.16, 0.20, 0), (-0.13, 0.21, 0.27, 0), (-0.02, 0.22, 0.29, 0), (0.08, 0.17, 0.23, 0), (0.12, 0.19, 0.25, 0), (0.125, 0.15, 0.21, 0), (0.10, 0.13, 0.18, 0)], 0.07)
        for i in range(9):
            a = TAU * i / 9
            m.ball("ToyWoodLight", 0.020, (0.045 * math.cos(a), 0.065 * math.sin(a), 0.115 + 0.006 * (i % 3)), 6)
        m.ball("ToyWoodLight", 0.024, (0, 0, 0.128), 6)
        m.cyl("ToyLeaf" if new else "ToyWoodOld", 0.055, 0.012, (0.108, 0, -0.03), "x", 16, 0.003)
        m.pipe("ToyLeather", [(0, -0.10, 0.10), (0, -0.05, 0.19), (0, 0.05, 0.19), (0, 0.10, 0.10)], 0.012, 8, bend=0.08)


def crate_shape(m, new, full, z=-0.02):
    """Carried by its two handles."""
    w = "ToyRed" if new else "ToyWoodOld"
    with m.at((0, 0, z)):
        m.box(w, (0.32, 0.50, 0.025), (0, 0, -0.185), bevel=0.006)
        for s in (1, -1):
            for k in range(3):
                m.box(w, (0.024, 0.52, 0.062), (s * 0.165, 0, -0.14 + k * 0.075), bevel=0.008, jitter=0 if new else 0.004)
            for k in range(3):
                m.box(w, (0.32, 0.024, 0.062), (0, s * 0.255, -0.14 + k * 0.075), bevel=0.008, jitter=0 if new else 0.004)
        for x in (1, -1):
            for y in (1, -1):
                m.box("ToyWine" if new else "ToyWood", (0.040, 0.040, 0.235), (x * 0.155, y * 0.24, -0.070), bevel=0.008)
        if full:
            m.grapes(-0.15, 0.15, 0.47, 0.02, 0.085, 0.040, 0.066)
            for y, a in ((-0.13, 20), (0.10, 140)):
                m.box("ToyLeaf", (0.11, 0.09, 0.012), (0.02, y, 0.125), (8, -12, a), bevel=0.005, taper=(0.6, 0.6))


def bucket(m, new):
    c = "ToyRed" if new else "ToyGrey"
    with m.at((0, 0, -0.32)):
        m.lathe(c, [(0, -0.14), (0.095, -0.14), (0.105, -0.125), (0.140, 0.11), (0.150, 0.12), (0.146, 0.135), (0.126, 0.12), (0.095, -0.10), (0, -0.10)], seg=22)
        m.pipe("ToySteel" if new else "ToyRust", [(0, 0.145 * math.cos(t), 0.11 + 0.21 * math.sin(t)) for t in np.linspace(0, math.pi, 11)], 0.008, 6)
        m.rod("wood", (0, -0.05, 0.32), (0, 0.05, 0.32), 0.016, 8, bevel=0.004)


def basket(m, new, full=False):
    """The grape picker's hotte, carried on the back."""
    c = "ToyWoodLight" if new else "ToyWood"
    rows = [(-0.28, 0.17, 0.22, -0.12), (0.22, 0.27, 0.38, -0.155)]
    n = 26
    for k in range(9):
        t = k / 8
        l, w = 0.17 + 0.10 * t, 0.22 + 0.16 * t
        z = -0.28 + 0.50 * t
        pts = [(-0.12 - 0.035 * t + a * 1.0, b, z) for a, b in rrect(l, w, 0.07, 6)]
        m.pipe(c, [(x + (0.006 if (i + k) % 2 else -0.006) * (1 if x > -0.13 else -1), y, zz) for i, (x, y, zz) in enumerate(pts)], 1, section=rrect(0.014, 0.060, 0.005, 1), closed=True, up=(0, 0, 1))
    m.pipe("ToyWoodOld", [(-0.155 + a, b, 0.245) for a, b in rrect(0.29, 0.40, 0.08, 6)], 0.017, 8, closed=True)
    m.box("ToyWoodOld", (0.16, 0.21, 0.02), (-0.12, 0, -0.29), bevel=0.005)
    for s in m.sides():
        m.pipe("ToyLeather", [(-0.03, 0.09, 0.18), (0.08, 0.10, 0.20), (0.15, 0.11, 0.04), (0.09, 0.11, -0.14), (-0.03, 0.09, -0.18)], 1, bend=0.12, section=rrect(0.035, 0.012, 0.004, 1), up=(0, 1, 0))
    if full:
        m.grapes(-0.285, -0.025, 0.36, 0.20, 0.10, 0.040, 0.068)


def wheelbarrow(m, new):
    """Origin between the handles, 0.62 m above the ground."""
    z0 = -0.62
    c = "ToyRed" if new else "ToyWoodOld"
    with m.at((0.12, 0, z0)):
        for s in m.sides():
            m.pipe("wood", [(-0.12, 0.26, 0.62), (0.28, 0.23, 0.47), (1.12, 0.09, 0.24)], 0.024, 8, bend=0.15)
            m.rod("grip", (-0.13, 0.262, 0.622), (0.02, 0.25, 0.565), 0.030, 10, bevel=0.008)
            m.pipe("wood" if not new else "ToyDark", [(0.36, 0.21, 0.46), (0.28, 0.24, 0.02)], 0.022, 8)
        k = lambda z, a, b, w: [((a + b) / 2 + p, q, z) for p, q in rrect(b - a, w, 0.07, 3)]
        m.loft(c, [k(0.40, 0.36, 0.84, 0.36), k(0.42, 0.33, 0.88, 0.40), k(0.70, 0.20, 1.10, 0.62), k(0.72, 0.21, 1.09, 0.60), k(0.70, 0.24, 1.05, 0.55), k(0.46, 0.38, 0.84, 0.36)])
        with m.part("Wheel", (1.12, 0, 0.21), motion="spin", axis="y", note=0.21):
            m.wheel(0.21, 0.11, (1.12, 0, 0.21), "ToyYellow" if new else "ToyWood", "ToyDark", 1, 0, "ToyTyre" if new else "ToyRust", 0.62)
        m.rod("ToyDark", (1.12, -0.10, 0.21), (1.12, 0.10, 0.21), 0.018, 8)
    m.socket("Load", (0.75, 0, 0.0))


def horse_plough(m, new):
    """Walking plough for the draught horse; the tow ring is at the front."""
    z0 = -0.85
    with m.at((0.15, 0, z0)):
        for s in m.sides():
            m.pipe("wood", [(-0.18, 0.24, 0.87), (0.10, 0.20, 0.72), (0.62, 0.04, 0.26)], 0.026, 8, bend=0.2, taper=lambda t: 0.9 + 0.35 * t)
        m.rod("wood", (0.14, -0.18, 0.66), (0.14, 0.18, 0.66), 0.018, 8)
        m.pipe("wood", [(0.50, 0, 0.36), (0.95, 0, 0.50), (1.50, 0, 0.46)], 1, bend=0.3, section=rrect(0.085, 0.10, 0.02, 2), up=(0, 0, 1))
        m.box("wood", (0.08, 0.07, 0.36), (0.72, 0, 0.28), (0, 12, 0), bevel=0.012)
        g = []
        for i in range(7):
            u = i / 6
            g.append([(0.98 - 0.50 * u - 0.05 * w, 0.02 + (0.24 * u ** 1.3 + 0.12 * w * w * (0.3 + u)), 0.02 + w * 0.27 + 0.03 * u) for w in np.linspace(0, 1, 6)])
        m.sheet("metal", g, 0.022)
        m.extrude("metal", [(1.10, 0), (0.80, 0.16), (0.72, 0.14), (0.80, -0.03)], 0.025, (0, 0, 0.03), plane="xy", bevel=0.006)
        m.ring("ToyDark", 0.055, 0.032, 0.022, (1.56, 0, 0.46), "y", 16, 0.006)
        with m.part("Wheel", (1.32, 0, 0.15), motion="spin", axis="y", note=0.15):
            m.wheel(0.15, 0.07, (1.32, 0, 0.15), "wood", "ToyDark", 1, 0, "ToyRust", 0.66)
        m.rod("ToyDark", (1.32, 0.05, 0.15), (1.32, 0.05, 0.46), 0.014, 8)
        m.socket("Tow", (1.60, 0, 0.46))


def rake(m, new):
    handle(m, 0.55, -0.92, new)
    m.box("metal", (0.04, 0.46, 0.04), (0.0, 0, -0.95), bevel=0.010)
    for i in range(7):
        m.rod("metal", (0.0, -0.20 + i * 0.067, -0.955), (0.07, -0.20 + i * 0.067, -1.05), 0.013, 6, 0.008)


_all = dict(Secateurs=secateurs, Hoe=hoe, Spade=spade, Scythe=scythe, Rake=rake, WateringCan=watering_can, Sprayer=sprayer, SeedBag=seed_bag, Bucket=bucket,
            Crate=lambda m, new: crate_shape(m, new, False), CrateFull=lambda m, new: crate_shape(m, new, True), Basket=basket,
            BasketFull=lambda m, new: basket(m, new, True), Wheelbarrow=wheelbarrow, HorsePlough=horse_plough)
MODELS = {}
for _name, _make in _all.items():
    for _new in (False, True):
        MODELS[f"Tool_{_name}" + ("_New" if _new else "")] = (lambda f, n: lambda: f(n))(held(_name, _make), _new)
