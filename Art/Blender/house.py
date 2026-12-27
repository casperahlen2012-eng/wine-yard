"""Grandmother's small wine house in four stages: SM_House_0 (run down) to SM_House_3 (grand domaine)."""
import sys, os
import numpy as np
from kit import Mesh, rot, render, HERE
from toy import *

HX, HY, EAVE, RISE = 2.5, 3.5, 2.75, 3.0

def ivy(M, side, at, height, width, seed, mat="BrambleLeaf"):
    r = np.random.default_rng(seed); I = Mesh("i")
    for k in range(int(height * width * 5)):
        t = r.random() ** 1.3; s = r.uniform(0.15, 0.27)
        I.ball((-0.05, r.normal(0, 0.32) * width * (1.15 - 0.6 * t), t * height), (s * 0.5, s, s), mat, 7, 5)
    return on_wall(M, I, side, at)

def dormer(M, y, z, seed, worn, mats):
    D = Mesh("d")
    D.box((0.75, 0, 0.35), (1.5, 1.25, 1.3), "Plaster", None, 0.05)
    gable(D, 0.62, 0.72, 0.98, 0.62, 0.20, seed, worn, (), (0.70, 0), "Plaster", 0, mats, "x")
    D.merge(window(0.62, 0.72, None), (0.0, 0, 0.22))
    return M.merge(D, (-1.72, y, z))

def house(stage):
    M = Mesh(f"SM_House_{stage}"); r = np.random.default_rng(3)
    worn = (2.0, 1.0, 0.8, 0.6)[stage]
    paint = ("WoodGrey", "Shutter", "Shutter", "Shutter")[stage]
    walls(M, HX, HY, EAVE, "Plaster", (0, 0), 0.55, 4, True, (12, 8, 6, 5)[stage])
    holes = ((-1.9, 2.5, 0.62), (2.7, 1.1, 0.42)) if stage == 0 else ()
    gable(M, HX, HY, EAVE, RISE, 0.5, 8, worn, holes, (0, 0), "Plaster", 0.22 if stage == 0 else 0.12)
    # The press shed leans against the right side; its wide door leads to the winery.
    walls(M, 1.9, 1.5, 2.1, "WallHouse", (0.35, HY + 1.35), 0.4, 7, False, 4)
    slope_top = np.array([0.35, HY + 0.02, 3.05]); D = norm([0, 3.0, -0.95])
    V = [slope_top + [s * 2.3, 0, 0] + D * q for q in (0, 3.45) for s in (-1, 1)]; V = np.array(V + [v - [0, 0, 0.12] for v in V])
    M.add(V, Mesh._outward(V, np.array([[0, 1, 3, 2], [4, 5, 7, 6], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]])), "WoodDark")
    slope(M, slope_top + [0, 0, 0.02], D, (1, 0, 0), 3.5, 4.6, 21, wild=worn, holes=((0.9, 2.2, 0.5),) if stage == 0 else ())
    for x in (-1.5, 2.2): M.add([(x, HY, 2.05), (x, HY + 2.8, 2.05), (x, HY, 2.95)], [[0, 1, 2], [2, 1, 0]], "WallHouse")
    on_wall(M, barrel_door(1.7, 1.85), 0, (-1.55, HY + 1.45, 0))
    # Front
    on_wall(M, door(1.1, 2.0, "WoodGrey" if stage == 0 else "Shutter"), 0, (-HX, 0.0, 0.16))
    boxes = stage >= 2
    on_wall(M, window(0.95, 1.1, paint, boxes, seed=1, broken=1 if stage == 0 else 0), 0, (-HX, -2.15, 1.0))
    on_wall(M, window(0.95, 1.1, paint, boxes, seed=2, broken=2 if stage == 0 else 0, boards=stage == 0), 0, (-HX, 2.15, 1.0))
    on_wall(M, window(0.9, 1.05, paint, boxes, seed=3), 3, (0, -HY, 1.0))
    on_wall(M, window(0.62, 0.8, None, False, True, seed=4), 3, (0, -HY, 3.35))
    for y in (-1.8, 1.8): on_wall(M, window(0.95, 1.1, paint), 2, (HX, y, 1.0))
    mats = ("RoofTile", "RoofTileB", "RoofTileC")
    for y in ((0.0,) if stage < 3 else (-1.7, 1.7)): dormer(M, y, 3.62, 31, worn, mats)
    chimney(M, 0.9, -2.35, 4.3, 6.1)
    if stage == 0:
        ivy(M, 3, (0.4, -HY, 0), 3.6, 2.0, 1); ivy(M, 0, (-HX, -3.2, 0), 2.6, 0.8, 2)
        for k in range(30):
            a = r.uniform(0, 6.28); p = (math.cos(a) * r.uniform(3.6, 4.6) - 0.2, math.sin(a) * r.uniform(5.0, 6.6) + 0.6, 0)
            if not (-0.9 < p[1] < 0.9 and p[0] < 0): tuft(M, p, r.uniform(0.35, 0.7), ("GrassBlade", "GrassGold")[k % 3 == 0], k)
        S, F = shingle(0.45, 0.6, 0.075)
        for k in range(7): M.scatter(S, F, S[F][..., :2], "RoofTileC", [(-HX - r.uniform(0.7, 1.7), r.uniform(1.2, 3.3), 0.03)], [rot(r.uniform(-12, 12), r.uniform(-10, 10), r.uniform(0, 360))])
        for k in range(4): M.box((-1.42 + 0.02 * k, -2.55 + k * 0.33, 4.5), (1.5 - 0.15 * (k % 2), 0.29, 0.08), ("Planks", "WoodGrey")[k % 2], rot(0, -50, 0) @ rot(0, 0, r.uniform(-5, 5)), 0.02, True)
        barrel(M, (-3.6, 3.0, 0), 0.42, 0.95, 1, "WoodGrey")
        for k in range(3): M.box((-3.15, 4.15 + k * 0.05, 0.09 + 0.13 * k), (0.25, 1.7 - 0.3 * k, 0.11), "Planks", rot(0, 0, 4 - 7 * k), 0.02)
    else:
        for s in (-1, 1): on_wall(M, lantern(1.95), 0, (-HX, s * 1.02, 0))
        barrel(M, (-2.35, HY + 2.65, 0)); barrel(M, (-2.55, HY + 0.18, 0), 0.36, 0.8)
        for k, y in enumerate((-3.2, -1.15, 1.2, 3.1)): bush(M, (-3.0, y, 0), 0.38, "BrambleLeaf", k, 6, ("Lavender", "FlowerWhite")[k % 2])
    if stage >= 2:
        ivy(M, 0, (-HX, -3.25, 0.2), 2.5, 0.7, 5, "VineLeaf")
        for s in (-1, 1): pot(M, (-3.35, s * 1.05, 0), 0.30, "Geranium", 5 + s)
        # A small terrace under a vine-covered pergola.
        P = Mesh("p")
        for x in (-1.3, 1.3):
            for y in (-1.1, 1.1): P.box((x, y, 1.15), (0.16, 0.16, 2.3), "Wood", None, 0.03)
        for y in (-1.1, 1.1): P.box((0, y, 2.36), (3.1, 0.16, 0.18), "Wood", None, 0.03)
        for k in range(6): P.box((-1.35 + k * 0.54, 0, 2.52), (0.12, 2.8, 0.13), "Wood", None, 0.02)
        for k in range(34): s = r.uniform(0.18, 0.32); P.ball((r.uniform(-1.5, 1.5), r.uniform(-1.3, 1.3), 2.66), (s, s, s * 0.55), "VineLeaf", 7, 5)
        P.lathe([(0.02, 0.72), (0.55, 0.72), (0.55, 0.79), (0.02, 0.79)], "Paint", 12); P.cyl((0, 0, 0), (0, 0, 0.75), 0.07, 0.07, "Iron", 6)
        for s in (-1, 1): P.lathe([(0.24, 0.0), (0.24, 0.45), (0.02, 0.45)], "Shutter", 8, (0, s * 0.85, 0))
        P.cyl((0.1, 0.1, 0.79), (0.1, 0.1, 1.02), 0.05, 0.045, "BottleGlass", 6)
        M.merge(P, (0.2, -HY - 2.0, 0))
    if stage == 3:
        T = (1.0, -HY + 0.1)                                    # a little round tower
        M.merge(Mesh("t").lathe([(1.35, 0), (1.35, 6.0)], "Plaster", 16), (2.0, T[1], 0))
        for z in (0.12, 0.40): M.lathe([(1.36, z - 0.13), (1.46, z), (1.36, z + 0.13)], "WallStone", 16, (2.0, T[1], 0))
        M.lathe([(1.36, 5.6), (1.5, 5.75), (1.36, 5.9)], "Limestone", 16, (2.0, T[1], 0))
        cone_roof(M, (2.0, T[1]), 1.75, 5.9, 2.6, 5)
        for z in (2.0, 4.1): M.merge(window(0.55, 0.85, None, False, True), (2.0 - 0.95, T[1] - 0.95, z), rot(0, 0, 45))
        M.merge(window(0.55, 0.85, None, False, True), (2.0 - 1.33, T[1], 4.1))
        M.tube([(2.0, T[1], 8.5), (2.0, T[1], 9.5)], 0.035, "Iron", 6)
        V = np.array([(2.0, T[1], 9.45), (2.0, T[1], 8.95), (2.0, T[1] + 0.95, 9.2)]); M.add(V, [[0, 1, 2], [2, 1, 0]], "PaintRed")
        for s in (-1, 1):
            for k in range(4): M.box((-4.3 - k * 0.95, s * 1.45, 0.3), (0.85, 0.5, 0.6), "BrambleLeaf", None, 0.14)
            M.ball((-4.0, s * 1.45, 1.0), 0.42, "BrambleLeaf", 10, 8); pot(M, (-7.9, s * 1.45, 0), 0.36, "Geranium", 9 + s)
    return wobble(M, 0.06, 2.4, 2)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else None
    stages = [int(a) for a in sys.argv[2:]] or range(4)
    for s in stages:
        m = house(s)
        if out:
            obs = [m.build(), Mesh("g").lathe([(0.01, 0), (11, 0)][::-1], "Ground", 6).build()]
            render(obs, f"{out}/house{s}.png", (0, 0.4, 2.2), 25, 28, 32, (900, 700), 16)
            import bpy
            for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        else: m.export("House")
