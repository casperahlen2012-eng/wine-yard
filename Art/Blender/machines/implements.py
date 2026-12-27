"""What a tractor pulls or carries. The origin is on the ground under the coupling; everything trails toward -X.
The Hitch socket of the tool goes on the Hitch socket of the tractor, 0.42 m above the ground."""
import math

import numpy as np

from geo import TAU, V, Model, catmull, rrect

PIN = 0.42


def frame(m, mat, top=0.86):
    """Three-point frame."""
    for s in m.sides():
        m.beam(mat, (-0.10, 0.27, PIN), (-0.10, 0.04, top), 0.06, 0.06, 0.014)
        m.box(mat, (0.12, 0.05, 0.11), (-0.03, 0.27, PIN), bevel=0.014)
    m.beam(mat, (-0.10, -0.32, PIN), (-0.10, 0.32, PIN), 0.08, 0.08, 0.016)
    m.cyl("ToyDark", 0.035, 0.12, (-0.08, 0, top), "y", 12, 0.006)
    m.socket("Hitch", (0, 0, PIN))


def pole(m, mat, x1, y1, z1):
    """Drawbar for trailed tools."""
    for s in m.sides():
        m.beam(mat, (-0.10, 0.02, PIN), (x1, y1, z1), 0.07, 0.08, 0.014)
    m.ring("ToyDark", 0.065, 0.032, 0.04, (0, 0, PIN), "z", 16, 0.008)
    m.box(mat, (0.12, 0.10, 0.09), (-0.11, 0, PIN), bevel=0.016)
    m.socket("Hitch", (0, 0, PIN))


def pair(m, x, y, r, w, rim, hub, lugs=0):
    for s, n in ((-1, "L"), (1, "R")):
        with m.part("Wheel" + n, (x, s * y, r), motion="spin", axis="y", note=r):
            m.wheel(r, w, (x, s * y, r), rim, hub, s, lugs)
    m.rod("ToyDark", (x, -y, r), (x, y, r), 0.045, 10)


def plough():
    m = Model("Plough", 11)
    frame(m, "ToyBlue")
    m.beam("ToyBlue", (-0.08, -0.22, 0.60), (-1.25, 0.20, 0.60), 0.09, 0.11, 0.02)
    m.beam("ToyBlue", (-0.10, 0.02, 0.84), (-0.95, 0.10, 0.64), 0.05, 0.06, 0.012)
    for x, y in ((-0.38, -0.14), (-1.05, 0.12)):
        m.pipe("ToyBlue", [(x, y, 0.60), (x - 0.10, y, 0.42), (x, y, 0.12)], 1, bend=0.15, section=rrect(0.05, 0.10, 0.012, 1), up=(0, 1, 0))
        g = [[(x + 0.20 - 0.50 * u - 0.06 * w, y + 0.04 + 0.28 * u ** 1.3 + 0.14 * w * w * (0.3 + u), 0.0 + w * 0.32 + 0.04 * u) for w in np.linspace(0, 1, 6)] for u in np.linspace(0, 1, 8)]
        m.sheet("ToySteel", g, 0.028)
        m.extrude("ToySteel", [(0.34, 0), (0.0, 0.20), (-0.10, 0.17), (0.02, -0.03)], 0.03, (x, y, 0.02), plane="xy", bevel=0.008)
    with m.part("Wheel", (-0.72, -0.36, 0.19), motion="spin", axis="y", note=0.19):
        m.wheel(0.19, 0.09, (-0.72, -0.36, 0.19), "ToyYellow", "ToyBlue", -1, 0, "ToyDark", 0.66)
    m.pipe("ToyDark", [(-0.72, -0.30, 0.19), (-0.72, -0.28, 0.45), (-0.72, 0.0, 0.60)], 0.024, 8, bend=0.1)
    m.socket("Work", (-0.7, 0.1, 0))
    return m


def mower():
    m = Model("Mulcher", 14)
    frame(m, "ToyOrange")
    W = 1.24
    prof = [(-0.18, 0.12), (-0.16, 0.42), (-0.26, 0.54), (-0.66, 0.52), (-0.88, 0.34), (-0.90, 0.14)]
    m.sheet("ToyOrange", [[(x, y, z) for x, z in catmull(prof, 3)] for y in np.linspace(-W / 2, W / 2, 3)], 0.03)
    for s in m.sides():
        m.extrude("ToyOrange", [(x, z) for x, z in prof], 0.05, (0, W / 2, 0), bevel=0.015)
    m.box("ToyGrey", (0.26, 0.24, 0.18), (-0.44, 0, 0.62), bevel=0.04, seg=2)
    m.rod("ToyYellow", (0.18, 0, 0.60), (-0.32, 0, 0.62), 0.045, 12)
    for i in range(4):
        m.box("ToyDark" if i % 2 else "ToyYellow", (0.02, 0.10, 0.08), (-0.915, -0.15 + i * 0.10, 0.27), (0, 0, 0), bevel=0.004)
    with m.part("Rotor", (-0.50, 0, 0.22), motion="spin", axis="y", note=0.19):
        m.cyl("ToyDark", 0.07, W - 0.08, (-0.50, 0, 0.22), "y", 14)
        for i in range(12):
            a = i * 2.4
            m.box("ToySteel", (0.12, 0.07, 0.03), (-0.50 + math.cos(a) * 0.12, -W / 2 + 0.11 + i * 0.093, 0.22 + math.sin(a) * 0.12), (0, -math.degrees(a), 0), bevel=0.006)
    with m.part("Roller", (-0.98, 0, 0.09), motion="spin", axis="y", note=0.09):
        m.cyl("ToyGrey", 0.09, W - 0.10, (-0.98, 0, 0.09), "y", 18, 0.012)
    for s in m.sides():
        m.beam("ToyOrange", (-0.82, W / 2, 0.26), (-1.0, W / 2 - 0.01, 0.09), 0.03, 0.09, 0.008)
    m.socket("Work", (-0.5, 0, 0))
    return m


def spreader():
    m = Model("Spreader", 15)
    frame(m, "ToyGreen")
    x = -0.58
    m.lathe("ToyYellow", [(0.10, 0.44), (0.48, 0.92), (0.50, 1.10), (0.54, 1.11), (0.54, 1.16), (0.45, 1.16), (0.45, 0.94), (0.10, 0.50)], (x, 0, 0), "z", 26)
    with m.part("Load", (x, 0, 0.98), motion="slide", axis="z", limits=(-0.3, 0)):
        m.lathe("ToySoil", [(0.45, -0.02), (0.44, 0.0), (0.28, 0.10), (0.10, 0.17), (0, 0.18)], (x, 0, 0.98), "z", 18)
        for i in range(12):
            r, a = 0.12 + 0.26 * ((i * 0.37) % 1), i * 2.4
            m.ball("ToyWood", 0.045, (x + r * math.cos(a), r * math.sin(a), 1.15 - 0.30 * r), 6)
    for s in m.sides():
        m.beam("ToyGreen", (-0.10, 0.27, 0.44), (x - 0.10, 0.20, 0.36), 0.06, 0.07, 0.014)
        m.beam("ToyGreen", (-0.10, 0.10, 0.80), (x + 0.38, 0.26, 0.92), 0.05, 0.05, 0.012)
    with m.part("Disc", (x, 0, 0.30), motion="spin", axis="z"):
        m.cyl("ToySteel", 0.27, 0.03, (x, 0, 0.30), "z", 22, 0.008)
        for i in range(4):
            a = TAU * i / 4
            m.beam("ToyGreen", (x + 0.05 * math.cos(a), 0.05 * math.sin(a), 0.345), (x + 0.25 * math.cos(a), 0.25 * math.sin(a), 0.345), 0.03, 0.07, 0.008)
    m.box("ToyGrey", (0.18, 0.18, 0.16), (x, 0, 0.20), bevel=0.03, seg=2)
    m.socket("Work", (x, 0, 0.35))
    return m


def sprayer():
    """Blows a mist to both sides."""
    m = Model("Sprayer", 16)
    pole(m, "ToyGreen", -0.80, 0.24, 0.50)
    for s in (1, -1):
        m.beam("ToyGreen", (-0.70, s * 0.25, 0.50), (-2.20, s * 0.25, 0.50), 0.08, 0.10, 0.016)
        m.mudguard("ToyGreen", 0.42, 20, 160, s * 0.42, s * 0.70, (-1.35, 0, 0.36), 0.045, 9)
    m.blob("ToyWhite", [(-0.72, 0.62, 0.70, 1.20), (-0.78, 0.80, 0.60, 1.32), (-0.90, 0.86, 0.56, 1.36), (-1.60, 0.86, 0.56, 1.36), (-1.72, 0.80, 0.60, 1.32), (-1.76, 0.66, 0.66, 1.24)], 0.22, 5)
    for x in (-1.02, -1.48):
        m.pipe("ToyGreen", [(x, a, b) for a, b in rrect(0.875, 0.815, 0.225, 5, 0, 0.96)], 1, section=rrect(0.06, 0.02, 0.006, 1), closed=True)
    m.cyl("ToyDark", 0.13, 0.08, (-1.25, 0, 1.38), "z", 18, 0.015)
    m.extrude("ToyWater", [(0.16 * math.sin(t) * math.sin(t / 2) ** 1.2, 0.14 * math.cos(t)) for t in np.linspace(0, TAU, 15)[:-1]], 0.02, (-1.25, 0.432, 0.95), bevel=0.005)
    m.extrude("ToyWater", [(0.16 * math.sin(t) * math.sin(t / 2) ** 1.2, 0.14 * math.cos(t)) for t in np.linspace(0, TAU, 15)[:-1]], 0.02, (-1.25, -0.432, 0.95), bevel=0.005)
    fx, fz, R = -2.02, 0.90, 0.42
    m.lathe("ToyOrange", [(R * 0.86, -0.20), (R, -0.18), (R, 0.18), (R * 0.90, 0.22), (R * 0.86, 0.10)], (fx, 0, fz), "x", 28, close=True)
    m.cyl("ToyDark", R * 0.87, 0.03, (fx + 0.12, 0, fz), "x", 24, 0)
    with m.part("Fan", (fx - 0.04, 0, fz), motion="spin", axis="x"):
        m.ball("ToyYellow", 0.10, (fx - 0.06, 0, fz), 12)
        for i in range(6):
            a = TAU * i / 6
            c, s = math.cos(a), math.sin(a)
            m.sheet("ToySteel", [[(fx - 0.04 + u * 0.05, c * r - s * u * w, fz + s * r + c * u * w) for u in (-1, 0, 1)] for r, w in ((0.07, 0.04), (0.22, 0.08), (0.34, 0.07))], 0.016)
    for s, n in ((-1, "L"), (1, "R")):
        for a in np.radians((-15, 15, 45, 72)):
            m.cyl("ToyYellow", 0.030, 0.07, (fx + 0.02, s * math.cos(a) * (R + 0.02), fz + math.sin(a) * (R + 0.02)), (0, s * math.cos(a), math.sin(a)), 10, 0.006)
        m.socket("Spray" + n, (fx, s * (R + 0.08), fz + 0.12))
    pair(m, -1.35, 0.56, 0.36, 0.24, "ToyYellow", "ToyGreen", 0)
    return m


def trailer():
    m = Model("Trailer", 17)
    pole(m, "ToyDark", -0.62, 0.28, 0.48)
    for s in m.sides():
        m.beam("ToyDark", (-0.55, 0.28, 0.50), (-2.15, 0.28, 0.50), 0.08, 0.10, 0.016)
    with m.part("Bed", (-2.10, 0, 0.58), motion="hinge", axis="y", limits=(-50, 0)):
        for i in range(6):
            m.box("ToyWood", (1.62, 0.178, 0.05), (-1.35, -0.46 + i * 0.184, 0.61), bevel=0.012)
        for s in m.sides():
            for k in range(2):
                m.box("ToyWoodLight" if k else "ToyWood", (1.66, 0.05, 0.19), (-1.35, 0.56, 0.74 + k * 0.205), bevel=0.016)
            for x in (-0.60, -1.35, -2.10):
                m.box("ToyRed", (0.08, 0.045, 0.46), (x, 0.595, 0.83), bevel=0.012)
        for k in range(2):
            m.box("ToyWoodLight" if k else "ToyWood", (0.05, 1.08, 0.19), (-0.54, 0, 0.74 + k * 0.205), bevel=0.016)
        with m.part("Load", (-1.35, 0, 0.90), "Bed", "slide", "z", (-0.36, 0)):
            m.grapes(-2.12, -0.58, 1.06, 0.86, 0.22, 0.075, 0.125)
        with m.part("Tailgate", (-2.16, 0, 0.65), "Bed", "hinge", "y", (-110, 0)):
            for k in range(2):
                m.box("ToyWoodLight" if k else "ToyWood", (0.05, 1.08, 0.19), (-2.16, 0, 0.74 + k * 0.205), bevel=0.016)
            for y in (-0.36, 0.36):
                m.box("ToyRed", (0.045, 0.08, 0.42), (-2.19, y, 0.84), bevel=0.012)
    pair(m, -1.40, 0.72, 0.36, 0.22, "ToyRed", "ToyCream", 0)
    m.rod("ToyDark", (-0.45, 0, 0.42), (-0.45, 0, 0.04), 0.026, 8)
    return m


MODELS = {"Plough": plough, "Mulcher": mower, "Spreader": spreader, "Sprayer": sprayer, "Trailer": trailer}
