"""Loose pieces for the yard: decoration the player can put down, and the building site shown while something is built.

Front on -X, origin on the ground in the middle. python yard.py [--shots]
"""
import math, sys
from cute import *
from buildings import bench, table, wheelbarrow, hive, grapes_sign, R

def piece(name, fn, seed=1):
    M = Mesh(name); fn(M, R(seed)); return M

def well(M, r):
    for k in range(3): [M.box((math.cos(a) * 0.85, math.sin(a) * 0.85, 0.15 + k * .28), (0.34, 0.56, 0.27), "Stone" + "ABC"[r.integers(3)], rot(0, 0, math.degrees(a)), 0.07) for a in (np.arange(10) + .5 * (k % 2)) * math.pi / 5]
    M.lathe([(0, 0.55), (0.75, 0.55)], "WaterCute", 14); [M.box((0, s * 0.95, 1.2), (0.17, 0.17, 2.3), "TimberA", None, 0.04) for s in (-1, 1)]; M.cyl((0, -1.1, 1.65), (0, 1.1, 1.65), 0.09, 0.09, "TimberLight", 8); M.cyl((0, 0, 1.6), (0, 0, 1.15), 0.02, 0.02, "Rope", 5); M.lathe([(0, 0), (0.17, 0), (0.22, 0.32), (0.18, 0.32), (0, 0.25)], "TimberLight", 10, (0, 0, 0.85), smooth=False)
    G = Mesh("g"); gable(G, 0.75, 0.95, 2.15, 0.75, "Clay", r, 0.25, 0.3, 0.05, 0.08); M.merge(G)

def lamp_post(M, r):
    M.box((0, 0, 0.12), (0.45, 0.45, 0.28), "StoneB", None, 0.09); M.cyl((0, 0, 0.2), (0, 0, 2.5), 0.07, 0.055, "MetalDark", 8); M.lathe([(0.10, 2.5), (0.17, 2.62), (0.22, 3.0), (0, 3.0)], "Lamp", 6, smooth=False); M.lathe([(0.32, 2.98), (0.10, 3.22), (0.06, 3.35), (0, 3.36)], "MetalDark", 6, smooth=False)

def flower_barrel(M, r):
    for z0, z1, a, b in ((0, 0.3, 0.42, 0.52), (0.3, 0.6, 0.52, 0.54)): M.lathe([(a, z0), (b, z1)], "TimberLight", 12, smooth=False)
    [M.lathe([(q, z - .05), (q + .03, z), (q, z + .05)], "MetalDark", 12) for z, q in ((0.15, 0.47), (0.48, 0.535))]; M.lathe([(0.54, 0.6), (0.46, 0.6), (0.45, 0.52), (0, 0.55)], "Earth", 12); flowers(M, (0, 0, 0.55), (0.34, 0.34), r, ["PetalPink", "PetalPurple", "PetalWhite"], 20, 0.28)

def gate(M, r):
    for s in (-1, 1): [M.box((0, s * 1.9, 0.25 + k * .5), (0.75 - .03 * k, 0.75 - .03 * k, 0.5), "Stone" + "ABC"[r.integers(3)], rot(0, 0, r.normal(0, 2)), 0.09) for k in range(4)]; M.box((0, s * 1.9, 2.1), (0.95, 0.95, 0.2), "StoneC", None, 0.07); M.ball((0, s * 1.9, 2.42), 0.27, "StoneC", 10, 7)
    [M.box((0, 0, z), (0.10, 2.9, 0.16), "TimberLight", None, 0.03) for z in (0.4, 0.8, 1.2)]; [M.box((0, y, 0.8), (0.14, 0.17, 1.15), "TimberA", None, 0.03) for y in (-1.35, 0, 1.35)]; [M.beam((-0.08, s * 1.3, 0.35), (-0.08, 0, 1.2), 0.07, 0.13, "TimberLight", 0.02, False) for s in (-1, 1)]

def arbour(M, r):
    P = [(x, y) for x in (-0.6, 0.6) for y in (-1.1, 1.1)]; [M.box((x, y, 1.2), (0.16, 0.16, 2.4), "TimberA", None, 0.04) for x, y in P]
    [M.box((x, 0, 2.45), (0.14, 3.0, 0.18), "TimberB", None, 0.04) for x in (-0.6, 0.6)]; [M.box((0, y, 2.6), (1.8, 0.12, 0.14), "TimberLight", None, 0.03) for y in np.linspace(-1.3, 1.3, 6)]
    for i in range(34): x, y = P[r.integers(4)]; top = i % 3 != 0; blob(M, np.array([r.uniform(-.7, .7), r.uniform(-1.4, 1.4), 2.72]) if top else np.array([x, y, r.uniform(0.2, 2.4)]), r.uniform(.17, .3), "Bush" + "ABC"[i % 3], r, 7, 5)
    for i in range(7): c = np.array([r.uniform(-.5, .5), r.uniform(-1.1, 1.1), 2.35]); [M.ball(c + [((k % 3) - 1) * .07 * (1 - k / 9), ((k // 3) - 1) * .06, -.05 * k], 0.065, "GrapeCute", 6, 4) for k in range(8)]
    B = Mesh("b"); bench(B, (0, 0)); M.merge(B, (0.2, 0, 0))

def swing(M, r):
    for y in (-1.2, 1.2): [M.beam((s * 0.8, y, 0), (0, y, 2.5), 0.14, 0.14, "TimberA", 0.03, False) for s in (-1, 1)]
    M.cyl((0, -1.4, 2.5), (0, 1.4, 2.5), 0.08, 0.08, "TimberB", 8); [M.cyl((0, y, 2.5), (0, y, 0.6), 0.02, 0.02, "Rope", 5) for y in (-.35, .35)]; M.box((0, 0, 0.6), (0.32, 0.9, 0.07), "DoorWine", None, 0.02)

def build_site(M, r):
    """Shown on the tile while a building is under construction."""
    [M.box((x, y, 1.6), (0.18, 0.18, 3.2), "TimberLight", None, 0.03) for x in (-2.4, 0, 2.4) for y in (-3, 0, 3)]; [M.beam((x, -3.3, z), (x, 3.3, z), 0.14, 0.14, "TimberPale", 0.02, False) for x in (-2.4, 0, 2.4) for z in (1.5, 3.1)]; [M.beam((-2.7, y, 3.25), (2.7, y, 3.25), 0.14, 0.14, "TimberPale", 0.02, False) for y in (-3, 0, 3)]
    for y in (-3, 0, 3): [M.beam((s * 2.6, y, 3.3), (0, y, 5.1), 0.15, 0.17, "TimberLight", 0.03, False) for s in (-1, 1)]
    M.beam((0, -3.2, 5.1), (0, 3.2, 5.1), 0.16, 0.18, "TimberA", 0.03, False); [M.box((-2.9, y, 1.62), (0.7, 1.5, 0.08), "TimberPale", rot(0, r.normal(0, 1), r.normal(0, 2)), 0.02) for y in (-2.2, -0.7, 0.8, 2.3)]
    n = 0
    for (x0, y0), (x1, y1) in (((-2.4, -3), (-2.4, 3)), ((-2.4, -3), (2.4, -3)), ((2.4, -3), (2.4, 3)), ((-2.4, 3), (2.4, 3))):
        for k in range(8):
            for z in range(1 + (k + n) % 3): t = (k + .5) / 8; M.box((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 0.2 + z * .4), (0.5 if x0 == x1 else abs(x1 - x0) / 8 - .03, 0.5 if y0 == y1 else abs(y1 - y0) / 8 - .03, 0.38), "Stone" + "ABC"[r.integers(3)], None, 0.06)
        n += 1
    [M.box((-3.8 + r.normal(0, .03), -4.6 + (i % 4) * .36, 0.12 + (i // 4) * .2), (2.6, 0.32, 0.16), "TimberPale", rot(0, 0, r.normal(0, 2)), 0.03) for i in range(11)]; [M.box((-4.6 + (i % 3) * .55, 3.4 + (i // 3 % 2) * .5, 0.2 + (i // 6) * .36), (0.5, 0.42, 0.34), "Stone" + "ABC"[i % 3], rot(0, 0, r.normal(0, 4)), 0.07) for i in range(10)]
    wheelbarrow(M, (-5.0, 0.6), 160); sign(M, (-6.0, -1.8), "Bouw", r, "HiveYellow", 8); [M.lathe([(0.3, 0), (0.3, 0.06), (0.2, 0.07), (0.05, 0.75), (0, 0.75)], "RoofHoneyB", 10, (x, y, 0), smooth=False) for x, y in ((-6.4, 1.8), (-6.0, 3.0))]

PIECES = {"SM_Yard_Well": well, "SM_Yard_Lamp": lamp_post, "SM_Yard_FlowerBarrel": flower_barrel, "SM_Yard_Gate": gate, "SM_Yard_Arbour": arbour, "SM_Yard_Swing": swing,
          "SM_Yard_Bench": lambda M, r: bench(M, (0, 0)), "SM_Yard_Table": lambda M, r: table(M, (0, 0), r), "SM_Yard_HayStack": lambda M, r: [hay(M, (0, -.5), r, 4), hay(M, (0.05, .15), r, -6), hay(M, (0, -.15, .52), r, 80)],
          "SM_Yard_PotTree": lambda M, r: pot(M, (0, 0), r, 1.2, "Tree"), "SM_Yard_PotFlowers": lambda M, r: pot(M, (0, 0), r, 1.2, "PetalPink"), "SM_BuildSite": build_site}

if __name__ == "__main__":
    ms = [piece(k, f, i) for i, (k, f) in enumerate(PIECES.items())]
    for m in ms: print(m.name, m.triangles(), "triangles")
    if "--shots" in sys.argv:
        from preview import shoot
        shoot([(m, (3.2 - (i // 4) * 3.4, (i % 4 - 1.5) * 4.2)) for i, m in enumerate(ms[:-1])], "/tmp/shots/yard.png", (0, 0, 0.8), 27, 14, 38, (1100, 700), 12, "PreviewGrass", 215)
        shoot([(ms[-1], (0, 0)), (ground(), (0, 0))], "/tmp/shots/SM_BuildSite.png", (0, 0, 1.6), 38, 32, 36, (760, 640), 12, None, 250)
    else: [m.export("Estate") for m in ms]
