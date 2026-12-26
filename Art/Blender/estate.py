"""Buildings the player can add to the estate. Origin at the centre of the plot, front towards the courtyard."""
import sys, math
import numpy as np
from kit import Mesh, rot, norm, render
from masonry import *
from plants import simple_leaf, frames, vine_leaf, blades

def simple_house(name, hx, hy, eave, rise, wall, front, turn, back=(), ends=(), over=0.4, seed=1, extra=None):
    """Gabled building with its ridge along Y, front on -X, turned at the end so the front faces the yard."""
    T = Mesh("t")
    F = Wall(T, (-hx, hy, 0), (0, -1, 0), (-1, 0, 0), 2 * hy, eave, wall, 0.35, [o[:4] for o in front])
    B = Wall(T, (hx, -hy, 0), (0, 1, 0), (1, 0, 0), 2 * hy, eave, wall, 0.35, [o[:4] for o in back])
    for W, ops in ((F, front), (B, back)):
        for a, c, b, d, kind in ops:
            if kind == "window":
                window(W, a, c, b, d)
                for h, s in ((a, -1), (b, 1)): shutter(T, W, h + s * 0.02, c, d, (b - a) / 2, s, "Shutter", -6)
            elif kind == "barn": door(W, a, d, b, 2, "Wood", plank=True)
            else: door(W, a, d, b, 1 if b - a < 1.3 else 2)
        W.box(hy, 0.2, 0.03, 2 * hy + 0.1, 0.4, 0.1, "Limestone", 0.03)
    for s in (-1, 1):
        o = (-hx, -hy, 0) if s < 0 else (hx, hy, 0)
        G = Wall(T, o, (-s, 0, 0), (0, s, 0), 2 * hx, eave, wall, 0.35, [e[:4] for e in ends])
        for e in ends: window(G, *e[:4])
        G.quad([(0, eave), (2 * hx, eave), (hx, eave + rise)])
        T.lathe([(0, -0.03), (0.42, -0.03), (0.42, 0.05), (0.32, 0.05), (0.32, 0.0), (0, 0.0)], "Limestone", 20, (0, s * (hy + 0.02), eave + rise * 0.4), rot(-90 * s, 0, 0))
        for k in (-1, 1): quoins(T, k * hx, s * hy, k, s, eave - 0.2)
    gable_roof(T, hx, hy, eave, rise, over, seed, 0.7)
    if extra: extra(T, F)
    return Mesh(name).merge(T, (0, 0, 0), rot(0, 0, turn))

def steel_tank(M, at, r=0.9, h=3.0):
    x, y, z = at
    for a in (0.8, 2.4, 3.9, 5.5): M.cyl((x + math.cos(a) * r * 0.8, y + math.sin(a) * r * 0.8, z), (x + math.cos(a) * r * 0.8, y + math.sin(a) * r * 0.8, z + 0.5), 0.05, 0.05, "Steel", 8)
    M.lathe([(0, 0.32), (r * 0.6, 0.38), (r, 0.6), (r, h), (r * 0.7, h + 0.22), (0.24, h + 0.3), (0.24, h + 0.42), (0, h + 0.44)], "Steel", 36, at)
    for q in (0.75, h * 0.5, h - 0.15): M.lathe([(r, q - 0.03), (r + 0.018, q - 0.03), (r + 0.018, q + 0.03), (r, q + 0.03)], "Steel", 36, at, smooth=False)
    M.lathe([(0, 0), (0.24, 0), (0.24, 0.05), (0, 0.07)], "Steel", 20, (x - r - 0.01, y, z + 1.0), rot(0, -90, 0)); M.ball((x - r - 0.1, y, z + 1.0), 0.05, "Iron", 8, 6)
    M.tube([[x - r + 0.05, y + 0.3, z + 0.6], [x - r - 0.18, y + 0.3, z + 0.6], [x - r - 0.22, y + 0.3, z + 0.5]], 0.035, "Steel", 8)

def tank_hall():
    def extra(T, F):
        for y in (-5.6, 5.6): steel_tank(T, (-7.3, y, 0), 0.85, 2.7)
        for y in (-3.2, 3.2): lantern(F, 9 + y, 2.5)
    M = simple_house("SM_TankHall", 5.6, 9, 4.6, 3.6, "WallHouse", [(7.2, 0, 10.8, 3.5, "barn"), (2.5, 1.4, 3.8, 3.1, "window"), (14.2, 1.4, 15.5, 3.1, "window")], 90 + 180, ends=[(4.9, 1.6, 6.3, 3.2)], extra=extra, seed=61)
    return M

def barrel(M, at, R=None, s=1.0, wood="Oak"):
    r = lambda z: 0.29 + 0.06 * (1 - (z / 0.45) ** 2)
    zs = np.linspace(-0.45, 0.45, 9); R = np.eye(3) if R is None else R
    T = Mesh("b")
    n = 18
    for k in range(n):                                     # separate staves
        a0, a1 = 2 * math.pi * k / n + 0.008, 2 * math.pi * (k + 1) / n - 0.008; am = (a0 + a1) / 2
        V, F, UV = [], [], []
        for z in zs:
            for a in (a0, am, a1): V.append([math.cos(a) * r(z), math.sin(a) * r(z), z])
        for i in range(8):
            for j in range(2):
                q = [i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3]; F.append(q); UV.append([[k * 0.37 + (p % 3) * 0.055, zs[p // 3]] for p in q])
        T.add(V, F, wood, UV, True)
    for e in (-1, 1):
        T.lathe([(0, 0.40), (0.285, 0.40), (0.285, 0.45), (0.295, 0.45)][::-1] if e < 0 else [(0, 0.40), (0.285, 0.40), (0.285, 0.45), (0.295, 0.45)][::-1], wood, 24, (0, 0, 0), rot(180 if e < 0 else 0, 0, 0), False)
    for z in (-0.42, -0.30, -0.15, 0.15, 0.30, 0.42):
        q = r(z) + 0.004; T.lathe([(q, z - 0.022), (q + 0.004, z - 0.022), (q + 0.004, z + 0.022), (q, z + 0.022)], "Iron", 28, smooth=False)
    T.cyl((0.35, 0, 0), (0.37, 0, 0), 0.03, 0.026, "WoodDark", 8)
    return M.merge(T, at, R, s)

def barrel_cellar():
    def extra(T, F):
        for y in (-5.3, -4.55, -3.8): barrel(T, (-7.0, y, 0.35), rot(0, 90, 0))
        for y in (-4.92, -4.17): barrel(T, (-7.0, y, 0.95), rot(0, 90, 0))
        for y in (4.2, 5.1): barrel(T, (-7.1, y, 0.46))
        for s in (-1, 1): lantern(F, 7 + s * 1.9, 2.4)
        chimney(T, 1.0, 5.6, 5.5, 8.4, 0.6, 0.8)
    return simple_house("SM_BarrelCellar", 5.4, 7, 3.7, 3.4, "WallRustic", [(5.7, 0, 8.3, 2.9, "barn"), (2.2, 1.2, 3.2, 2.5, "window"), (10.8, 1.2, 11.8, 2.5, "window")], 0, ends=[(4.8, 1.3, 6.0, 2.6)], extra=extra, seed=71)

def worker_house():
    def extra(T, F):
        chimney(T, 0.8, -5.0, 6.5, 9.3, 0.6, 0.8)
        for y in (3.4, 4.6): T.box((-6.0, y, 0.45), (0.45, 1.0, 0.05), "Wood", None, 0.01, True)
        T.box((-6.6, 4.0, 0.75), (0.8, 2.2, 0.06), "Wood", None, 0.01, True)
        for y in (3.2, 4.8): T.box((-6.6, y, 0.36), (0.6, 0.08, 0.72), "Wood", None, 0.01, True)
    ups = [(u - 0.5, 3.5, u + 0.5, 4.9, "window") for u in (1.8, 5, 9, 12.2)]
    return simple_house("SM_WorkerHouse", 4.6, 7, 5.6, 2.9, "Plaster", ups + [(1.3, 0.9, 2.3, 2.4, "window"), (4.5, 0.9, 5.5, 2.4, "window"), (8.4, 0, 9.5, 2.4, "door"), (11.7, 0.9, 12.7, 2.4, "window")], 0, ends=[(4.1, 3.5, 5.1, 4.8)], extra=extra, seed=81)

def tasting_room():
    def extra(T, F):
        r = np.random.default_rng(5)
        for y in np.linspace(-4.4, 4.4, 5):                   # pergola covered with vines
            T.beam((-7.6, y, 0), (-7.6, y, 2.75), 0.15, 0.15, "Wood"); T.beam((-8.0, y, 2.9), (-3.8, y, 3.0), 0.09, 0.17, "Wood")
        T.beam((-7.6, -4.8, 2.72), (-7.6, 4.8, 2.72), 0.13, 0.16, "Wood")
        for x in np.linspace(-7.8, -4.2, 10): T.beam((x, -4.8, 3.06), (x, 4.8, 3.06), 0.05, 0.06, "Wood")
        n = 2600; P = np.column_stack([r.uniform(-8, -4, n), r.uniform(-4.9, 4.9, n), 3.12 + abs(r.normal(0, 0.10, n))])
        P = P[np.sin(P[:, 0] * 2.1 + 1) + np.cos(P[:, 1] * 1.4) + r.normal(0, 0.5, n) > -0.2]; n = len(P)
        V, L, uv = vine_leaf(); T.scatter(V, L, uv, "VineLeaf", P, frames(r.normal(0, 1, (n, 3)) * [1, 1, 0.3], 0.35, r, n), 0.17 * r.uniform(0.6, 1.2, n))
        for y in (-3.2, 0, 3.2): cafe_table(T, (-5.9, y, 0))
    return simple_house("SM_TastingRoom", 3.6, 5.4, 3.3, 2.5, "Plaster", [(4.4, 0, 6.4, 2.6, "door"), (1.5, 0.9, 2.7, 2.5, "window"), (8.1, 0.9, 9.3, 2.5, "window")], 270, extra=extra, seed=91)

def cafe_table(M, at):
    x, y, z = at
    M.lathe([(0, 0.72), (0.42, 0.72), (0.43, 0.735), (0.42, 0.75), (0, 0.75)], "Stone", 28, at); M.cyl((x, y, z), (x, y, z + 0.72), 0.03, 0.025, "Iron", 8); M.lathe([(0, 0), (0.24, 0), (0.22, 0.03), (0.03, 0.08), (0, 0.08)], "Iron", 16, at)
    bottle(M, (x + 0.1, y, z + 0.75))
    for k in (-1, 1):
        c = np.array([x, y + k * 0.75, z])
        M.box(c + [0, 0, 0.45], (0.38, 0.38, 0.03), "Oak", None, 0.01, True); M.box(c + [0, k * 0.2, 0.75], (0.36, 0.025, 0.22), "Oak", rot(k * -10), 0.008, True)
        for a in (-1, 1):
            for b in (-1, 1): M.tube([c + [a * 0.16, b * 0.16, 0.45], c + [a * 0.18, b * 0.19, 0]], 0.011, "Iron", 5)
            M.tube([c + [a * 0.16, k * 0.17, 0.45], c + [a * 0.16, k * 0.23, 0.86]], 0.011, "Iron", 5)
        M.lathe([(0, 0), (0.03, 0.002), (0.005, 0.01), (0.005, 0.08), (0.03, 0.11), (0.034, 0.15), (0.025, 0.19)], "GlassClear", 12, (x - 0.1, y + k * 0.2, z + 0.75))

def bottle(M, at, R=None):
    M.lathe([(0, 0), (0.036, 0), (0.038, 0.01), (0.038, 0.19), (0.030, 0.215), (0.0145, 0.24), (0.0135, 0.29), (0.016, 0.295), (0.015, 0.305), (0, 0.305)], "BottleGlass", 16, at, R)
    M.lathe([(0.0385, 0.06), (0.0385, 0.15)], "Label", 16, at, R)

def water_tower():
    M = Mesh("SM_WaterTower"); h = 5.4
    for a in range(4):
        c, s = math.cos(math.pi / 4 + a * math.pi / 2), math.sin(math.pi / 4 + a * math.pi / 2); c2, s2 = math.cos(math.pi / 4 + (a + 1) * math.pi / 2), math.sin(math.pi / 4 + (a + 1) * math.pi / 2)
        M.beam((c * 2.0, s * 2.0, -0.1), (c * 1.45, s * 1.45, h), 0.2, 0.2, "WoodGrey")
        M.beam((c * 1.95, s * 1.95, 0.5), (c2 * 1.72, s2 * 1.72, h / 2), 0.08, 0.1, "WoodGrey"); M.beam((c * 1.72, s * 1.72, h / 2), (c2 * 1.5, s2 * 1.5, h - 0.3), 0.08, 0.1, "WoodGrey")
        for z, q in ((0.5, 1.95), (h / 2, 1.72), (h, 1.47)): M.beam((c * q, s * q, z), (c2 * q, s2 * q, z), 0.12, 0.14, "WoodGrey")
        M.box((c * 2.0, s * 2.0, 0.05), (0.5, 0.5, 0.3), "Stone", None, 0.03)
    for i in range(9): M.box((0, -1.4 + i * 0.35, h + 0.1), (3.0, 0.32, 0.06), "WoodGrey", None, 0.008, True)
    n = 26
    for k in range(n):
        a = k * 2 * math.pi / n; M.box((math.cos(a) * 1.35, math.sin(a) * 1.35, h + 1.35), (0.06, 2 * math.pi * 1.35 / n - 0.01, 2.4), "Planks", rot(0, 0, math.degrees(a)), 0.008, True)
    for z in (0.35, 1.0, 1.7, 2.35): M.lathe([(1.385, z - 0.03), (1.4, z - 0.03), (1.4, z + 0.03), (1.385, z + 0.03)], "Rust", 40, (0, 0, h + 0.13), smooth=False)
    M.lathe([(1.62, 0), (1.62, 0.04), (0.08, 1.05), (0, 1.12)], "Rust", 18, (0, 0, h + 2.5), smooth=False); M.lathe([(0, -0.02), (1.62, 0)][::-1], "Rust", 18, (0, 0, h + 2.5), smooth=False)
    M.tube([[0, 0, h], [0, 0, 0.6], [0, 0.6, 0.35], [0, 2.2, 0.3]], 0.06, "Iron", 10); M.lathe([(0, 0), (0.12, 0), (0.12, 0.03), (0, 0.03)], "PaintRed", 12, (0, 0.6, 0.62))
    for s in (-1, 1): M.tube([[-2.0, s * 0.2, 0], [-1.52, s * 0.2, h + 0.5]], 0.025, "Iron", 6)
    for i in range(16): M.tube([[-1.98 + i * 0.03, -0.2, 0.3 + i * 0.35], [-1.98 + i * 0.03, 0.2, 0.3 + i * 0.35]], 0.014, "Iron", 5)
    return M

def nursery():
    M = Mesh("SM_Nursery"); hx, hy, e, top = 3.6, 5.6, 2.1, 3.6
    for sx in (-1, 1): M.box((sx * hx, 0, 0.3), (0.3, 2 * hy + 0.3, 0.6), "WallRustic", None, 0.02)
    for sy in (-1, 1):
        for q in (-1, 1): M.box((q * 2.2, sy * hy, 0.3), (2.8, 0.3, 0.6), "WallRustic", None, 0.02)
    ys = np.linspace(-hy, hy, 11)
    for y in ys:
        for s in (-1, 1): M.beam((s * hx, y, 0.6), (s * hx, y, e), 0.05, 0.05, "Paint"); M.beam((s * hx, y, e), (0, y, top), 0.05, 0.06, "Paint")
    for s in (-1, 1):
        for z in (0.62, 1.4, e): M.beam((s * hx, -hy, z), (s * hx, hy, z), 0.05, 0.05, "Paint")
        for t in (0.33, 0.66): M.beam((s * hx * (1 - t), -hy, e + (top - e) * t), (s * hx * (1 - t), hy, e + (top - e) * t), 0.03, 0.04, "Paint")
        for x in (-2.4, -1.2, 1.2, 2.4): M.beam((x, s * hy, 0.6), (x, s * hy, top - abs(x) / hx * (top - e)), 0.045, 0.045, "Paint")
    M.beam((0, -hy, top), (0, hy, top), 0.08, 0.1, "Paint"); 
    r = np.random.default_rng(3); V, F, uv = vine_leaf()
    for x in (-2.3, 0, 2.3):
        M.box((x, 0, 0.72), (1.3, 10, 0.06), "Wood", None, 0.01, True)
        for y in (-4.5, 0, 4.5):
            for s in (-0.55, 0.55): M.box((x + s, y, 0.35), (0.07, 0.07, 0.7), "Wood", None, 0.005, True)
        P = []
        for i in range(24):
            for j in range(3):
                p = np.array([x - 0.42 + j * 0.42, -4.7 + i * 0.41, 0.75]); M.cyl(p, p + [0, 0, 0.13], 0.055, 0.07, "Clay", 8); M.tube([p + [0, 0, 0.1], p + [0, 0, 0.42]], 0.005, "Cane", 4, False)
                for k in range(8): P.append(p + [0, 0, 0.18 + 0.035 * k])
        P = np.array(P); n = len(P); a = r.uniform(0, 6.28, n); M.scatter(V, F, uv, "VineLeaf", P, frames(np.column_stack([np.cos(a), np.sin(a), r.uniform(-.2, .4, n)]), 0.4, r, n), 0.12)
    # Glass: thin frames say it all from above, so only the lower panes are solid.
    for s in (-1, 1): M.add([[s * hx, -hy, 0.62], [s * hx, hy, 0.62], [s * hx, hy, 1.4], [s * hx, -hy, 1.4]], [[0, 1, 2, 3]] if s > 0 else [[3, 2, 1, 0]], "GlassClear")
    return M

def bees():
    M = Mesh("SM_Bees"); cols = ["PaintCream", "PaintBlue", "Paint", "PaintGreen", "PaintCream"]
    for i, y in enumerate(np.linspace(-1.7, 1.7, 5)):
        M.box((0, y, 0.2), (0.6, 0.6, 0.06), "WoodGrey", None, 0.01, True)
        for a in (-1, 1):
            for b in (-1, 1): M.box((a * 0.22, y + b * 0.22, 0.09), (0.05, 0.05, 0.2), "WoodGrey")
        for k in range(2 + i % 2): M.box((0, y, 0.38 + k * 0.29), (0.52, 0.52, 0.27), cols[(i + k) % 5], None, 0.012); 
        z = 0.38 + (1 + i % 2) * 0.29 + 0.17; M.box((0, y, z), (0.6, 0.6, 0.06), "Steel", None, 0.01); M.box((-0.27, y, 0.27), (0.03, 0.3, 0.025), "Interior")
    return M

def sheep_pen():
    M = Mesh("SM_SheepPen"); r = np.random.default_rng(2)
    for s in (-1, 1):
        for a, b in (((s * 4, -4), (s * 4, 4)), ((-4, s * 4), (4, s * 4))):
            a, b = np.array([*a, 0.0]), np.array([*b, 0.0])
            for t in np.linspace(0, 1, 5): p = a + (b - a) * t; M.tube([p - [0, 0, 0.2], p + [r.normal(0, .02), 0, 1.15]], 0.06, "WoodGrey", 7)
            if s < 0 and a[0] == b[0]: b = a + (b - a) * 0.75
            for z in (0.4, 0.75, 1.05): M.beam(a + [0, 0, z + r.normal(0, .02)], b + [0, 0, z + r.normal(0, .02)], 0.035, 0.12, "WoodGrey")
    for x in (1.2, 3.6):
        for y in (0.6, 3.6): M.beam((x, y, 0), (x, y, 2.3 if x > 2 else 1.9), 0.1, 0.1, "WoodGrey")
    for i in range(8): M.box((3.7, 0.6 + i * 0.42, 1.1), (0.03, 0.4, 2.1), "Planks", None, 0.005, True)
    M.box((2.4, 2.1, 2.2), (3.0, 3.6, 0.05), "Rust", rot(0, -9, 0), 0.005)
    M.box((-2.4, 3.2, 0.35), (0.6, 1.8, 0.3), "Wood", None, 0.02, True)
    for k in range(3): M.lathe([(0, -0.55), (0.55, -0.55), (0.6, 0), (0.55, 0.55), (0, 0.55)], "Straw", 20, (2.8, 1.3 + k * 1.15, 0.58), rot(90, 0, 0))
    return M

def sheep():
    M = Mesh("SM_Sheep"); r = np.random.default_rng(4); V, F, uv = simple_leaf(0.5, 0.05); n = 2600
    d = norm(r.normal(0, 1, (n, 3))); lump = 1 + 0.06 * np.sin(d[:, 0] * 11) * np.sin(d[:, 1] * 9 + d[:, 2] * 7)
    M.ball((0, 0, 0.62), (0.50, 0.27, 0.29), "Wool", 20, 14)
    y = norm(r.normal(0, 1, (n, 3)) - [0, 0, 0.3]); x = norm(np.cross(y, d)); y = np.cross(d, x)
    M.scatter(V, F, uv, "Wool", [0, 0, 0.62] + d * [0.52, 0.29, 0.31] * lump[:, None], np.stack([x, y, d], -1), 0.07 * r.uniform(0.6, 1.2, n))
    M.ball((0.58, 0, 0.86), (0.17, 0.085, 0.10), "WoolDark", 12, 8, rot(0, 28, 0)); M.ball((0.45, 0, 0.80), (0.16, 0.13, 0.15), "Wool", 10, 8)
    for s in (-1, 1):
        M.ball((0.50, s * 0.13, 0.91), (0.035, 0.09, 0.022), "WoolDark", 8, 6, rot(s * -20, 0, 0))
        for q in (-0.3, 0.3): M.tube([[q, s * 0.13, 0.5], [q + 0.015, s * 0.13, 0.25], [q, s * 0.13, 0.0]], [0.045, 0.028, 0.032], "WoolDark", 7)
    M.ball((-0.52, 0, 0.62), (0.06, 0.05, 0.12), "Wool", 8, 6)
    return M

def weather_station():
    M = Mesh("SM_WeatherStation")
    M.tube([[0, 0, 0], [0, 0, 5.5]], 0.045, "Steel", 10); M.box((0, 0, 0.05), (0.7, 0.7, 0.14), "Stone", None, 0.02)
    M.box((0, 0.3, 5.1), (0.03, 1.0, 0.03), "Steel")
    for a in range(3): d = rot(0, 0, a * 120) @ [0.18, 0, 0]; M.tube([[0, 0.75, 5.3], d + [0, 0.75, 5.3]], 0.008, "Iron", 5); M.ball(d + [0, 0.75, 5.3], 0.05, "Iron", 8, 6)
    M.tube([[0, 0.75, 5.1], [0, 0.75, 5.3]], 0.012, "Iron", 6)
    M.box((0, -0.18, 5.4), (0.5, 0.012, 0.03), "Iron"); M.box((-0.28, -0.18, 5.4), (0.16, 0.01, 0.16), "PaintRed")
    M.box((0.0, 0, 1.75), (0.42, 0.42, 0.5), "Paint", None, 0.02)
    for k in range(6): M.box((0, 0, 1.55 + k * 0.08), (0.48, 0.48, 0.02), "Paint")
    M.box((0, 0, 2.06), (0.56, 0.56, 0.05), "Paint", rot(0, 6, 0), 0.01); M.box((0.3, 0, 3.0), (0.6, 0.45, 0.03), "Solar", rot(0, 35, 0)); M.lathe([(0, 0), (0.12, 0), (0.12, 0.35), (0.14, 0.37), (0.10, 0.37), (0.02, 0.2)], "Steel", 14, (0.6, 0.6, 0.6)); M.cyl((0.6, 0.6, 0), (0.6, 0.6, 0.6), 0.02, 0.02, "Steel", 6)
    return M

def frost_guard():
    M = Mesh("SM_FrostGuard")
    for i in range(4):
        for j in range(3):
            for k in range(2 if i < 3 else 1): M.lathe([(0, 0), (0.15, 0), (0.17, 0.27), (0.18, 0.28), (0.15, 0.27), (0.14, 0.22), (0, 0.22)], "Steel", 16, (-1.2 + i * 0.42, -1.4 + j * 0.42, k * 0.29))
    for k in range(4): M.lathe([(0, -1.2), (0.16, -1.2), (0.16, 1.2), (0, 1.2)], "Net", 14, (1.1 + (k % 3) * 0.34 - (k // 3) * -0.17, 0.2, 0.17 + (k // 3) * 0.29), rot(90, 0, 0))
    M.box((-0.55, -0.98, -0.0), (1.9, 1.5, 0.1), "WoodGrey", None, 0.01, True)
    return M

def solar():
    M = Mesh("SM_Solar")
    for r in (-1, 1):
        c = np.array([r * 1.7, 0, 1.05]); R = rot(0, -28, 0)
        for k in range(4):
            p = c + R @ [0, (k - 1.5) * 1.35, 0]; M.box(p, (2.1, 1.3, 0.04), "Steel", R, 0.004); M.box(p + R @ [0, 0, 0.012], (2.04, 1.24, 0.03), "Solar", R, 0.0)
            for q in (-0.68, 0, 0.68): M.box(p + R @ [q, 0, 0.0285], (0.012, 1.22, 0.001), "Steel", R)
            for q in (-0.3, 0.3): M.box(p + R @ [0, q, 0.0285], (2.02, 0.006, 0.001), "Steel", R)
        for y in (-2.2, 0, 2.2): M.beam((c[0] - 0.75, y, 0), (c[0] - 0.75, y, 0.62), 0.06, 0.06, "Steel"); M.beam((c[0] + 0.75, y, 0), (c[0] + 0.75, y, 1.42), 0.06, 0.06, "Steel")
    return M

def everything():
    for f in (tank_hall, barrel_cellar, worker_house, tasting_room, water_tower, nursery, bees, sheep_pen, sheep, weather_station, frost_guard, solar): yield f()

if __name__ == "__main__":
    if "--preview" in sys.argv:
        at = {"SM_TankHall": (18, -14), "SM_BarrelCellar": (18, 6), "SM_WorkerHouse": (20, 23), "SM_TastingRoom": (0, 17), "SM_WaterTower": (0, 5), "SM_Nursery": (0, -3), "SM_Bees": (-7, -4), "SM_SheepPen": (0, -14), "SM_Sheep": (-6, -12), "SM_WeatherStation": (-7, 0), "SM_FrostGuard": (-7, 4), "SM_Solar": (-8, 10)}
        for m in everything(): M = Mesh("x"); M.merge(m, (*at[m.name], 0)); M.build()
        Mesh("gnd").add([[-60, -60, 0], [60, -60, 0], [60, 60, 0], [-60, 60, 0]], [[0, 1, 2, 3]], "Ground").build()
        render([], "/tmp/estate.png", (6, 3, 1), 48, 8, 30, size=(1500, 900), samples=16)
    else:
        for m in everything(): m.export()
