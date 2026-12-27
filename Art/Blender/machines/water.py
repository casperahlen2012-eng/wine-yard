"""Water for the vines, from grandma's hand pump to drip lines and a spray drone."""
import math

import numpy as np

from geo import TAU, V, Model, catmull, rrect


def barrel(m, at, r=0.34, h=0.92, wood="ToyWood"):
    x, y, z = at
    prof = lambda t: r * (0.84 + 0.16 * math.sin(math.pi * t))
    n = 14
    for i in range(n):
        a0, a1 = TAU * i / n + 0.012, TAU * (i + 1) / n - 0.012
        loops = []
        for t in np.linspace(0, 1, 7):
            q = prof(t)
            loops.append([(x + k * math.cos(a), y + k * math.sin(a), z + t * h) for a, k in ((a0, q - 0.045), (a0, q), ((a0 + a1) / 2, q * 1.012), (a1, q), (a1, q - 0.045))])
        m.loft(wood if i % 3 else "ToyWoodLight", loops)
    for t in (0.12, 0.34, 0.66, 0.88):
        m.ring("ToyDark", prof(t) + 0.016, prof(t) - 0.03, 0.05, (x, y, z + t * h), "z", 28, 0.008)


def pump():
    m = Model("PumpHand", 31)
    m.cyl("ToyGrey", 0.30, 0.10, (0, 0, 0.05), "z", 20, 0.025)
    m.lathe("ToyGreen", [(0.13, 0.08), (0.09, 0.14), (0.085, 0.55), (0.12, 0.58), (0.12, 0.92), (0.14, 0.95), (0.13, 1.02), (0.05, 1.08), (0, 1.08)], seg=20)
    m.ring("ToyCream", 0.135, 0.11, 0.04, (0, 0, 0.64), "z", 20, 0.01)
    m.pipe("ToyGreen", [(0.08, 0, 0.78), (0.30, 0, 0.80), (0.33, 0, 0.62)], 0.050, 12, bend=0.10)
    m.box("ToyGreen", (0.09, 0.05, 0.22), (0, 0, 1.14), bevel=0.016)
    with m.part("Handle", (0, 0, 1.22), motion="hinge", axis="y", limits=(-25, 35)):
        m.pipe("ToyGreen", catmull([(0.12, 0, 1.18), (0, 0, 1.22), (-0.20, 0, 1.16), (-0.42, 0, 0.88), (-0.50, 0, 0.64)], 4), 0.030, 8)
        m.ball("ToyRed", 0.055, (-0.505, 0, 0.62), 12)
    with m.at((0.36, 0, 0)):
        m.lathe("ToyWoodLight", [(0, 0), (0.16, 0), (0.21, 0.28), (0.18, 0.28), (0.15, 0.06), (0, 0.06)], seg=18)
        m.ring("ToyDark", 0.186, 0.15, 0.035, (0, 0, 0.09), "z", 18, 0.006)
        m.ring("ToyDark", 0.208, 0.17, 0.035, (0, 0, 0.22), "z", 18, 0.006)
        m.cyl("ToyWater", 0.175, 0.01, (0, 0, 0.23), "z", 18, 0)
    m.tuft((-0.30, 0.20, 0), 6, 0.2, True)
    m.socket("Water", (0.34, 0, 0.60))
    return m


def rain_barrel():
    m = Model("RainBarrel", 32)
    for a in (0.5, 2.6, 4.7):
        m.box("ToyGrey", (0.22, 0.16, 0.12), (0.22 * math.cos(a), 0.22 * math.sin(a), 0.06), (0, 0, math.degrees(a)), bevel=0.03, seg=2)
    barrel(m, (0, 0, 0.12))
    m.cyl("ToyWater", 0.255, 0.02, (0, 0, 0.95), "z", 20, 0)
    m.cyl("ToyYellow", 0.028, 0.14, (0.35, 0, 0.32), "x", 10, 0.006)
    m.box("ToyYellow", (0.03, 0.10, 0.03), (0.37, 0, 0.375), bevel=0.008)
    m.pipe("ToyYellow", [(0.40, 0, 0.32), (0.43, 0, 0.32), (0.43, 0, 0.26)], 0.024, 8)
    m.ball("ToyLeaf", 0.07, (-0.08, 0.10, 0.955), 8, 0.15)
    m.socket("Water", (0.43, 0, 0.25))
    return m


def sprinkler():
    m = Model("Sprinkler", 35)
    for i in range(3):
        a = TAU * i / 3 + 0.5
        m.rod("ToyDark", (0, 0, 0.62), (0.34 * math.cos(a), 0.34 * math.sin(a), 0.02), 0.022, 8)
        m.ball("ToyDark", 0.035, (0.34 * math.cos(a), 0.34 * math.sin(a), 0.025), 8)
    m.rod("ToySteel", (0, 0, 0.45), (0, 0, 1.06), 0.028, 10)
    m.pipe("ToyGreen", catmull([(0, 0, 0.48), (0.12, 0.10, 0.22), (0.34, 0.16, 0.03), (0.62, 0.05, 0.03)], 6), 0.026, 8)
    with m.part("Head", (0, 0, 1.10), motion="spin", axis="z"):
        m.lathe("ToyRed", [(0, 0), (0.05, 0), (0.07, 0.03), (0.07, 0.08), (0.04, 0.12), (0, 0.125)], (0, 0, 1.06), "z", 14)
        for s in (1, -1):
            m.pipe("ToyYellow", [(0, 0, 1.12), (s * 0.14, 0, 1.14), (s * 0.22, s * 0.05, 1.22)], 0.024, 8, bend=0.05)
            m.socket("WaterA" if s > 0 else "WaterB", (s * 0.23, s * 0.055, 1.23), "Head")
    return m


def drip_station():
    """Opens the drip lines by itself."""
    m = Model("DripStation", 34)
    m.box("ToyGrey", (1.50, 0.80, 0.10), (0, 0, 0.05), bevel=0.03, seg=2)
    m.lathe("ToyBlue", [(0, 0), (0.24, 0), (0.28, 0.05), (0.28, 0.80), (0.22, 0.92), (0.10, 0.96), (0, 0.96)], (-0.42, 0.02, 0.10), "z", 24)
    m.ring("ToyWhite", 0.288, 0.25, 0.08, (-0.42, 0.02, 0.62), "z", 24, 0.01)
    m.cyl("ToyDark", 0.10, 0.06, (-0.42, 0.02, 1.08), "z", 14, 0.012)
    m.cyl("ToyRed", 0.13, 0.32, (0.02, 0.10, 0.27), "x", 18, 0.03)
    m.cyl("ToyDark", 0.10, 0.08, (0.20, 0.10, 0.27), "x", 18, 0.015)
    m.pipe("ToyDark", [(-0.20, 0.10, 0.27), (-0.12, 0.10, 0.27)], 0.04, 10)
    m.pipe("ToyDark", [(0.02, 0.10, 0.38), (0.02, 0.10, 0.54), (0.10, -0.12, 0.54), (0.66, -0.12, 0.54)], 0.036, 10, bend=0.07)
    for i in range(4):
        x = 0.16 + i * 0.155
        m.pipe("ToyDark", [(x, -0.12, 0.54), (x, -0.30, 0.52), (x, -0.36, 0.14), (x, -0.55, 0.03)], 0.026, 8, bend=0.08)
        m.cyl(("ToyRed", "ToyYellow", "ToyGreen", "ToyBlue")[i], 0.052, 0.06, (x, -0.14, 0.60), "z", 12, 0.012)
        m.socket(f"Zone{i + 1}", (x, -0.55, 0.03))
    for s in (-0.17, 0.17):
        m.box("ToyWoodLight", (0.07, 0.07, 1.10), (0.42 + s, 0.28, 0.60), bevel=0.012)
    m.box("ToyWhite", (0.46, 0.18, 0.42), (0.42, 0.21, 0.94), bevel=0.04, seg=2)
    m.box("ToyScreen", (0.30, 0.03, 0.18), (0.42, 0.115, 0.99), bevel=0.012)
    m.extrude("ToyEyes", [(0.06 * math.sin(t) * math.sin(t / 2) ** 1.2 * 1.4, 0.06 * math.cos(t)) for t in np.linspace(0, TAU, 13)[:-1]], 0.012, (0.42, 0.098, 0.985), bevel=0.002)
    m.pillow("ToyRed", [(1.18, 0.62, 0.42, 0.42), (1.22, 0.62, 0.42, 0.42), (1.30, 0.40, 0.10, 0.42)], 0.04)
    return m


def drip_line():
    """Two metres of drip hose along a row; place several behind each other along X."""
    m = Model("DripHose", 38)
    m.pipe("ToyDark", [(-1, 0, 0.30), (-0.5, 0, 0.285), (0, 0, 0.30), (0.5, 0, 0.285), (1, 0, 0.30)], 0.022, 7)
    for x in (-0.75, -0.25, 0.25, 0.75):
        m.cyl("ToyBlue", 0.034, 0.05, (x, 0, 0.29), "x", 8, 0.006)
        m.ball("ToyWater", 0.026, (x, 0, 0.245), 8, 1.3)
    m.rod("ToyWoodOld", (0, 0.03, 0), (0, 0.03, 0.38), 0.018, 6)
    return m


def drone():
    m = Model("SprayDrone", 37)
    m.blob("ToyWhite", [(-0.32, 0.20, 0.50, 0.66), (-0.27, 0.34, 0.44, 0.74), (0.22, 0.36, 0.43, 0.76), (0.32, 0.28, 0.46, 0.72), (0.35, 0.20, 0.50, 0.68)], 0.12, 5)
    m.blob("ToyScreen", [(0.30, 0.24, 0.51, 0.68), (0.362, 0.22, 0.52, 0.67)], 0.07, 4)
    for s in (1, -1):
        m.extrude("ToyEyes", rrect(0.036, 0.07, 0.018, 4, s * 0.052, 0.60), 0.012, (0.363, 0, 0), plane="yz", bevel=0.002)
    m.pillow("ToyWater", [(0.22, 0.22, 0.22, 0), (0.25, 0.32, 0.30, 0), (0.42, 0.34, 0.32, 0), (0.46, 0.28, 0.26, 0)], 0.10)
    for s in m.sides():
        m.pipe("ToyDark", [(0.26, 0.30, 0.03), (-0.26, 0.30, 0.03)], 0.026, 8)
        for x in (-0.14, 0.14):
            m.pipe("ToyDark", [(x, 0.30, 0.03), (x * 0.8, 0.12, 0.48)], 0.018, 7)
    for k, a in enumerate(np.radians((45, 135, 225, 315))):
        p = V(0.58 * math.cos(a), 0.58 * math.sin(a), 0.70)
        m.rod("ToyWine", (0.14 * math.cos(a), 0.14 * math.sin(a), 0.64), p, 0.034, 10, 0.026)
        m.cyl("ToyDark", 0.055, 0.11, p + V(0, 0, 0.01), "z", 14, 0.015)
        turn = 1 if k % 2 else -1
        with m.part(f"Rotor{k + 1}", tuple(p + V(0, 0, 0.09)), motion="spin", axis=(0, 0, turn)):
            q = p + V(0, 0, 0.09)
            m.ball("ToyYellow", 0.035, q, 10)
            for b in (0.4, 0.4 + math.pi):
                e, f = V(math.cos(b), math.sin(b), 0), V(-math.sin(b), math.cos(b), 0)
                m.sheet("ToyGrey", [[q + e * r + f * u * c + V(0, 0, u * c * 0.4 * turn) for u in (-0.5, 0, 0.5)] for r, c in ((0.03, 0.05), (0.14, 0.085), (0.27, 0.08), (0.32, 0.04))], 0.012)
        m.cyl("ToyYellow", 0.022, 0.07, p - V(0, 0, 0.09), "z", 8, 0.005)
        m.socket(f"Spray{k + 1}", tuple(p - V(0, 0, 0.14)))
    return m


MODELS = {"PumpHand": pump, "RainBarrel": rain_barrel, "Sprinkler": sprinkler, "DripStation": drip_station, "DripHose": drip_line, "SprayDrone": drone}
