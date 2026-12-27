"""Buildings of the estate, one per hexagonal tile, in the cute style of cute.py.

Every model has its front on -X, its origin in the middle of the tile on the ground, and stays within 9.5 m of it.
python buildings.py                      export all models to Art/Models/Estate
python buildings.py SM_Bees --shots      only pictures, to /tmp/shots
"""
import math, sys
import numpy as np
from cute import *

R = np.random.default_rng

SCALE = 1.15                                                            # drawn a little small, enlarged at the end

def on_tile(name, core, at, turn=0, **k):
    """Starts a model with a building core that is bent a little and put at its place on the tile."""
    M = Mesh(name); charm(core, **k); place(M, core, at, turn); return M

def corner_fence(M, r, sides=(0, 1, 5), inset=1.7, gaps=()):
    for i in sides: a, b = hex_edge(i, inset); fence(M, a, b, r, gaps if i == sides[-1] else ())

def round_tree(M, at, r, s=1.0, fruit=None):
    p = np.array([*at, 0.0][:3]); M.cyl(p - [0, 0, .1], p + [0.05, 0, 1.5 * s], 0.17 * s, 0.12 * s, "TimberB", 7)
    for d, q, m in (((0, 0, 2.3), 1.1, "BushB"), ((0.55, 0.3, 1.95), 0.75, "BushA"), ((-0.5, -0.35, 2.05), 0.8, "BushC"), ((0.1, -0.1, 3.0), 0.72, "BushA")): blob(M, p + np.array(d) * s, q * s, m, r)
    if fruit: [M.ball(p + np.array([0, 0, 2.3 * s]) + norm(r.normal(0, 1, 3)) * 1.12 * s, 0.09 * s, fruit, 6, 4) for _ in range(12)]

def pine(M, at, r, s=1.0):
    p = np.array([*at, 0.0][:3]); M.cyl(p, p + [0, 0, 0.8 * s], 0.15 * s, 0.13 * s, "TimberB", 6)
    for i, (z, q, h) in enumerate(((0.6, 1.0, 1.5), (1.45, 0.78, 1.35), (2.25, 0.52, 1.2))): M.lathe([(0, z * s), (q * s, (z + 0.12) * s), (0.10 * s, (z + h) * s), (0, (z + h) * s)], "Bush" + "BAC"[i], 8, p, rot(0, 0, r.uniform(0, 40)), False)

def tank_hall():
    r = R(1); B = Mesh("b"); F = body(B, 3.2, 4.2, 3.3, "WallCream", r, 2.5, timber="TimberA")
    big_doors(B, F["front"], 0, 2.6, 2.7, "DoorWine", "TrimWhite", 125)
    for s in (-1, 1): window(F["front"], s * 3.0, 1.25, 0.9, 1.1, None, r, ["PetalPink", "PetalWhite"]); lamp(F["front"], s * 1.95, 2.55)
    for k in ("left", "right"): window(F[k], 0, 3.6, 0.9, 1.1, None, r, None, True); [window(F[k], u, 1.2, 0.9, 1.1, "DoorWine", r) for u in (-1.6, 1.6)]
    [window(F["back"], u, 1.2, 0.9, 1.1) for u in (-2.4, 0, 2.4)]
    gable(B, 3.2, 4.2, 3.3, 2.5, "Honey", r); chimney(B, 1.3, 2.6, 4.2, 6.6, r)
    T = Mesh("d"); f = Face(T, (0, 0, 0), 180); f.plate([(-0.85, 0), (0.85, 0), (0.85, 1.1), (0, 1.8), (-0.85, 1.1)], -1.9, 0, "WallCream"); f.plate(arch_pts(1.0, 1.15, 0.4, 0, 0.12), 0, 0.09, "TimberA"); grapes_sign(f, 0, 0.75, r)
    G = Mesh("g"); gable(G, 0.85, 1.1, 1.1, 0.7, "Honey", r, 0.28, 0.15, 0.02, 0.05); T.merge(G, (0.75, 0, 0), rot(0, 0, 90)); B.merge(T, (-2.75, 0, 3.55))
    M = on_tile("SM_TankHall", B, (1.6, 0.6), seed=1)
    for i, y in enumerate((-5.9, -7.6)): tank(M, (1.7 + i * 0.1 - 1.6 * i, y), 3.6 - 0.9 * i, 0.95 - 0.1 * i)
    M.tube([(1.7, -5.9, 3.4), (1.7, -5.0, 3.4), (1.7, -4.4, 2.9), (1.7, -3.5, 2.9)], 0.08, "Copper", 7)
    stones_path(M, (-7.9, 0.6), (-1.9, 0.6), r, 1.9); [barrel(M, p, s=0.95) for p in ((-2.4, 3.4), (-3.3, 3.9), (-2.4, 4.4))]; barrel(M, (-2.55, 3.95, 0.95), lying=True, s=0.9, turn=80)
    crate(M, (-2.7, -2.6), r, "GrapeCute", 12); crate(M, (-3.5, -3.1), r, "GrapeCute", -20); crate(M, (-2.75, -2.65, 0.42), r, "GrapeCute", 30)
    round_tree(M, (5.0, 5.8), r, 0.95); bush(M, (6.2, -3.0), 0.9, r, "PetalWhite"); bush(M, (-1.8, 5.8), 0.7, r, "PetalPink"); return M

def grapes_sign(f, u, z, r):
    for i, n in enumerate((4, 3, 2, 1)): [f.M.ball(f.at(u + (k - (n - 1) / 2) * 0.17, z + 0.15 - i * 0.15, 0.14), 0.095, "GrapeCute", 8, 5) for k in range(n)]
    f.box(u, z + 0.33, 0.12, 0.05, 0.18, 0.05, "TimberB", 0.01); [f.box(u + s * 0.14, z + 0.32, 0.14, 0.24, 0.15, 0.04, "BushA", 0.015, s * 20) for s in (-1, 1)]

def tank(M, at, h, rad):
    p = np.array([*at, 0.0]); [M.cyl(p + [math.cos(a) * rad * .7, math.sin(a) * rad * .7, 0], p + [math.cos(a) * rad * .7, math.sin(a) * rad * .7, 0.6], 0.08, 0.08, "MetalDark", 6) for a in (0.8, 2.4, 3.9, 5.5)]
    M.lathe([(0, 0.45), (rad * 0.6, 0.5), (rad, 0.75), (rad, h - 0.35), (rad * 0.62, h - 0.05), (0.2, h), (0.2, h + 0.14), (0, h + 0.14)], "MetalLight", 20, p); [M.lathe([(rad, z - 0.06), (rad + 0.05, z - 0.04), (rad + 0.05, z + 0.04), (rad, z + 0.06)], "Copper", 20, p) for z in (0.9, h * 0.52, h - 0.5)]
    f = Face(M, p + [-rad, 0, 0], 180); f.plate(arch_pts(0.55, 0.7, 0.27, 0, 1.0), -0.1, 0.07, "MetalDark"); f.plate(arch_pts(0.42, 0.57, 0.2, 0, 1.06), 0, 0.10, "MetalLight"); M.ball(f.at(0.17, 1.35, 0.13), 0.05, "Copper", 7, 5)

def barrel_cellar():
    r = R(2); M = Mesh("SM_BarrelCellar"); V = Mesh("v")
    for c, q, m, k in (((2.6, 0, 0.0), 5.2, "GrassCute", .78), ((3.6, -3.4, 0), 3.0, "BushC", .62), ((3.4, 3.7, 0), 3.1, "BushC", .60)): blob(V, np.array(c), q, m, r, 18, 10, k)
    keep = Mesh("k")
    for v, f, uv, m, s in V.parts: v = v.copy(); v[:, 2] = np.maximum(v[:, 2], -0.1); v[:, 0] = np.maximum(v[:, 0], -1.9); keep.add(v, f, V.mats[m], uv, s)
    M.merge(keep); B = Mesh("b"); f = Face(B, (0, 0, 0), 180)
    out = [(-3.3, 0), (3.3, 0), (3.3, 2.0)] + [(3.0 * math.cos(t), 2.0 + 2.0 * math.sin(t)) for t in np.linspace(0.25, math.pi - 0.25, 11)] + [(-3.3, 2.0)]
    f.plate(out, -0.9, 0, "StoneB", "StoneDark")
    for z in np.arange(0.22, 4.0, 0.40):                              # laid stones on the front, around the door
        half = 3.3 if z < 2.0 else 3.0 * math.sqrt(max(0, 1 - ((z + 0.1 - 2.0) / 2.05) ** 2)); u = -half
        while u < half - 0.1:
            w = min(r.uniform(0.45, 0.85), half - u); c = u + w / 2; u += w
            if abs(c) < 1.45 + w / 2 - 0.1 and z < 2.75: continue
            f.box(c, z, 0.0, w - 0.05, 0.36, 0.22, "Stone" + "ABC"[r.integers(3)], 0.06, r.normal(0, 0.8))
    for t in np.linspace(0, math.pi, 13): B.box(f.at(1.42 * math.cos(t), 1.35 + 1.42 * math.sin(t), 0.08), (0.40, 0.36, 0.33), "StoneC", f.R @ rot(0, -math.degrees(t), 0), 0.07)
    for s in (-1, 1): [f.box(s * 1.42, z, 0.08, 0.42, 0.42, 0.36, "StoneC", 0.07) for z in (0.2, 0.62, 1.04)]
    f.plate(arch_pts(2.5, 2.62, 1.25), 0, 0.10, "DoorGreen"); [f.box(u, 1.0, 0.10, 0.035, 2.0, 0.03, "Dark") for u in (-0.75, -0.38, 0, 0.38, 0.75)]
    for z in (0.55, 1.75): f.box(0, z, 0.13, 2.2, 0.13, 0.06, "MetalDark", 0.02)
    B.lathe([(0.10, 0), (0.17, 0.02), (0.17, 0.07), (0.10, 0.09)], "Gold", 12, f.at(0.3, 1.15, 0.13), rot(0, -90, 0))
    write(f, "CAVE", 0, 3.02, 0.42, 0.13, "TimberDark"); [lamp(f, s * 2.35, 2.0) for s in (-1, 1)]
    r2 = R(5); x = -3.5                                                  # coping on the arch
    while x < 3.4: q = r2.uniform(0.5, 0.8); z = 2.08 if abs(x + q / 2) > 3.05 else 2.0 + 2.0 * math.sqrt(1 - ((x + q / 2) / 3.12) ** 2); B.box((0.35, x + q / 2, z + 0.12), (1.3, q - 0.02, 0.24), "Stone" + "CAC"[r2.integers(3)], rot(-math.degrees(math.atan2(-(x + q / 2) * 1.0, 3.0)) * -1 if abs(x + q / 2) <= 3.05 else 0, 0, 0), 0.07); x += q
    charm(B, seed=2); M.merge(B, (-2.0, 0, 0))
    for s in (-1, 1):                                             # low side walls that hold the hill
        for i in range(5): M.box((-1.9 + i * 0.85, s * (3.7 + i * 0.35), 0.75 - i * 0.09), (0.9, 0.55, 1.7 - i * 0.18), "Stone" + "ABC"[i % 3], rot(0, 0, s * 22), 0.12)
    chimney(M, 3.4, 0.6, 3.6, 5.1, r, 0.7); stones_path(M, (-7.9, 0), (-2.4, 0), r, 1.9)
    for y in (4.0, 4.95, 5.9): barrel(M, (-3.6, y), lying=True, turn=0)
    for y in (4.48, 5.43): barrel(M, (-3.6, y, 0.80), lying=True)
    barrel(M, (-3.4, -3.3)); barrel(M, (-4.2, -3.9), s=0.85); pot(M, (-3.0, 2.2), r, 1.2, "Box"); pot(M, (-3.0, -2.2), r, 1.2, "Box")
    for p in ((1.0, -4.9, 1.5), (5.4, 3.2, 2.1), (1.5, 3.2, 3.2), (4.8, -2.6, 2.9)): flowers(M, p, (0.6, 0.6), r, ["PetalWhite", "PetalYellow", "PetalPink"], 7)
    pine(M, (6.3, -4.2), r, 1.1); pine(M, (7.2, -2.4), r, 0.8); round_tree(M, (4.9, 6.0), r, 0.9); return M

def worker_house():
    r = R(3); B = Mesh("b"); F = body(B, 2.5, 3.5, 2.9, "WallPeach", r, 2.4, timber="TimberB"); f = F["front"]
    door(f, -0.0, 1.15, 2.1, "DoorBlue"); [window(f, u, 1.1, 0.95, 1.05, "DoorBlue", r, ["PetalRed", "PetalWhite"]) for u in (-2.15, 2.15)]; lamp(f, 0.95, 2.05)
    for k in ("left", "right"): window(F[k], 0, 3.25, 0.8, 0.9, "DoorBlue", r); window(F[k], 0, 1.1, 0.95, 1.05, "DoorBlue", r)
    [window(F["back"], u, 1.1) for u in (-1.8, 1.8)]
    gable(B, 2.5, 3.5, 2.9, 2.4, "Rose", r); [dormer(B, -2.05, y, 3.05, "Rose", r, "WallPeach") for y in (-1.75, 1.75)]; chimney(B, 0.9, -2.5, 3.9, 6.1, r)
    M = on_tile("SM_WorkerHouse", B, (1.8, -0.8), seed=3); stones_path(M, (-7.9, -0.8), (-1.5, -0.8), r, 1.3)
    a, b = np.array([-1.6, 4.6, 0]), np.array([3.4, 6.4, 0])         # washing line
    for p, q in ((a, -1), (b, 1)): M.cyl(p, p + [0, 0, 2.1], 0.08, 0.07, "TimberA", 6); M.box(p + [0, 0, 2.0], (0.1, 0.8, 0.1), "TimberA", rot(0, 0, 20), 0.02)
    w = lambda t: a + (b - a) * t + [0, 0, 1.95 - 0.35 * 4 * t * (1 - t) * 0.6]; M.tube([w(t) for t in np.linspace(0, 1, 9)], 0.02, "Rope", 5)
    for t0, t1, d, m in ((0.08, 0.30, 1.0, "ClothCream"), (0.34, 0.44, 0.7, "ClothRed"), (0.47, 0.57, 0.6, "ClothBlue"), (0.62, 0.72, 0.75, "ClothCream"), (0.75, 0.92, 1.0, "ClothBlue")): cloth(M, w(t0), w(t1), d, m, r)
    for i in range(3):                                            # vegetable garden
        x = -5.6 + i * 1.15; M.box((x, -5.3, 0.08), (0.8, 3.0, 0.3), "Earth", None, 0.1)
        for y in np.linspace(-6.5, -4.1, 6): blob(M, np.array([x, y, 0.32]), 0.22, "BushC" if i != 1 else "BushA", r, 7, 4); i == 1 and M.ball((x - 0.16, y, 0.38), 0.10, "PetalRed", 7, 5)
    bench(M, (-1.3, 1.7), 0); round_tree(M, (5.8, -5.0), r, 1.05, "PetalRed"); bush(M, (-1.2, -4.8), 0.7, r, "PetalWhite"); bush(M, (5.2, 3.0), 0.8, r); return M

def bench(M, at, turn=0):
    T = Mesh("b"); [T.box((x, 0, 0.45), (0.17, 1.6, 0.08), "TimberLight", None, 0.025) for x in (-0.2, 0.0, 0.2)]; [T.box((0.33, 0, z), (0.07, 1.6, 0.16), "TimberLight", rot(0, 8, 0), 0.025) for z in (0.68, 0.90)]
    for y in (-0.6, 0.6): T.box((0, y, 0.21), (0.55, 0.12, 0.42), "TimberB", None, 0.03); T.box((0.36, y, 0.6), (0.08, 0.12, 0.8), "TimberB", rot(0, 8, 0), 0.02)
    M.merge(T, np.array([*at, 0.0][:3]), rot(0, 0, turn))

def table(M, at, r, para="ClothRed"):
    p = np.array([*at, 0.0]); M.lathe([(0, 0), (0.3, 0), (0.08, 0.1), (0.07, 0.7), (0.62, 0.72), (0.64, 0.8), (0, 0.8)], "TimberPale", 14, p, smooth=False)
    M.lathe([(0, 0.8), (0.06, 0.8), (0.07, 1.02), (0.025, 1.08), (0.025, 1.18), (0, 1.18)], "BushB", 8, p + [0.15, 0.2, 0]); [(M.lathe([(0, 0.8), (0.05, 0.81), (0.012, 0.83), (0.012, 0.92), (0.06, 0.98), (0.055, 1.06), (0, 0.99)], "WineCute", 8, p + [x, y, 0])) for x, y in ((-0.25, 0.1), (0.1, -0.3))]
    for a in (0.6, 2.7, 4.7): q = p + [math.cos(a) * 1.05, math.sin(a) * 1.05, 0]; M.lathe([(0, 0.40), (0.24, 0.40), (0.25, 0.50), (0, 0.50)], "TimberLight", 10, q, smooth=False); [M.cyl(q + [math.cos(b) * .2, math.sin(b) * .2, 0], q + [math.cos(b) * .13, math.sin(b) * .13, .42], 0.03, 0.03, "TimberB", 5) for b in (0, 2.1, 4.2)]
    if para:
        M.cyl(p, p + [0, 0, 2.7], 0.05, 0.05, "TimberA", 6)
        for i in range(8):
            a, b = i * math.pi / 4, (i + 1) * math.pi / 4; e = lambda t, q, z: p + [math.cos(t) * q, math.sin(t) * q, z]; V = [p + [0, 0, 2.95], e(a, 1.5, 2.3), e(b, 1.5, 2.3), e(a, 1.5, 2.1), e(b, 1.5, 2.1)]; m = para if i % 2 else "ClothCream"; V = np.array(V); W = V * [0.99, 0.99, 1] + p * [0.01, 0.01, 0] - [0, 0, 0.02]; M.add(V, [[0, 1, 2]], m); M.add(W, [[0, 2, 1]], m); M.add(V, [[1, 3, 4, 2]], m); M.add(W, [[2, 4, 3, 1]], m)
        M.ball(p + [0, 0, 3.0], 0.09, "Gold", 8, 5)

def tasting_room():
    r = R(4); B = Mesh("b"); F = body(B, 2.7, 3.7, 3.0, "WallWhite", r, 2.2, timber="TimberA"); f = F["front"]; door(f, 0, 1.7, 2.4, "DoorTeal"); [window(f, u, 0.75, 1.25, 1.75, None, r, None, True) for u in (-2.35, 2.35)]; [lamp(f, s * 1.3, 2.1) for s in (-1, 1)]
    for k in ("left", "right"): window(F[k], 0, 3.2, 0.8, 0.95, None, r, None, True); [window(F[k], u, 1.0, 0.95, 1.25, "DoorTeal", r, ["PetalPurple", "PetalPink"]) for u in (-1.2, 1.2)]
    [window(F["back"], u, 1.0, 0.95, 1.25) for u in (-1.8, 1.8)]
    gable(B, 2.7, 3.7, 3.0, 2.2, "Moss", r); f.box(0, 2.98, 0.12, 3.0, 0.52, 0.12, "TimberPale", 0.05); write(f, "Proeverij", 0, 2.86, 0.34, 0.185); vine_wall(B, f, 3.2, 1.2, 2.6, r, 18)
    M = on_tile("SM_TastingRoom", B, (2.9, 0), seed=4)
    for i in range(10): M.box((-2.2, -4.5 + i, 0.07), (4.9, 0.97, 0.18), "TimberPale" if i % 2 else "TimberLight", None, 0.03)       # deck
    P = [(-4.6, -4.8), (-4.6, 4.8), (0.1, -4.8), (0.1, 4.8)]
    for x, y in P: M.box((x, y, 1.5), (0.2, 0.2, 3.0), "TimberA", rot(0, 0, 3), 0.04)
    for a, b in ((0, 1), (0, 2), (1, 3)): p, q = np.array([*P[a], 2.95]), np.array([*P[b], 2.95]); t = np.linspace(0, 1, 13); W = p + (q - p) * t[:, None] - Z * (np.abs(np.sin(t * math.pi * 3)) * 0.4)[:, None]; M.tube(W, 0.018, "TimberDark", 5); [M.ball(w - [0, 0, 0.08], 0.085, "Lamp", 7, 5) for w in W[1:-1]]
    table(M, (-3.0, -2.9), r, "ClothRed"); table(M, (-3.0, 2.9), r, "DoorTeal"); barrel(M, (-0.75, 2.0, 0.15), s=0.9); pot(M, (-0.6, -1.5, 0.15), r, 1.2, "Tree"); pot(M, (-4.4, -1.1, 0.15), r, 1.0, "PetalPink"); pot(M, (-4.4, 1.1, 0.15), r, 1.0, "PetalPink")
    stones_path(M, (-7.9, 0), (-4.8, 0), r, 1.6); sign(M, (-6.3, 2.6), "Wijn", r, turn=-10); round_tree(M, (6.0, 4.5), r, 0.9); pine(M, (6.9, -4.2), r, 1.0); bush(M, (4.5, -5.3), 0.9, r, "PetalPurple"); return M

def water_tower():
    r = R(5); T = Mesh("t")
    for a in (45, 135, 225, 315): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); T.beam((c * 2.0, s * 2.0, 0), (c * 1.5, s * 1.5, 3.6), 0.28, 0.28, "TimberA", 0.05, False); T.box((c * 2.0, s * 2.0, 0.1), (0.7, 0.7, 0.4), "StoneB", None, 0.1)
    for i in range(4): a, b = [np.array([math.cos(math.radians(q)), math.sin(math.radians(q)), 0]) for q in (45 + 90 * i, 135 + 90 * i)]; T.beam(a * 1.95 + Z * 0.7, b * 1.6 + Z * 2.9, 0.12, 0.16, "TimberB", 0.03, False); T.beam(b * 1.95 + Z * 0.7, a * 1.6 + Z * 2.9, 0.12, 0.16, "TimberB", 0.03, False)
    T.box((0, 0, 3.7), (3.5, 3.5, 0.24), "TimberB", None, 0.05)
    for i in range(20): a = i * 18; T.box((math.cos(math.radians(a)) * 1.6, math.sin(math.radians(a)) * 1.6, 5.05), (0.16, 0.5, 2.5 + 0.04 * (i % 2)), ("TimberLight", "TimberPale", "TimberLight", "TimberA")[i % 4], rot(0, 0, a), 0.035)
    T.cyl((0, 0, 3.8), (0, 0, 6.2), 1.55, 1.55, "Dark", 16); [T.lathe([(1.66, z - .07), (1.74, z - .05), (1.74, z + .05), (1.66, z + .07)], "MetalDark", 20) for z in (4.2, 5.1, 5.95)]
    cone(T, 2.15, 6.15, 1.7, "Slate", r); [T.box((-2.0 + 0.0, 0.33 * s, 2.2), (0.08, 0.08, 4.4), "TimberB", None, 0.02) for s in (-1, 1)]; [T.box((-2.0, 0, z), (0.07, 0.66, 0.07), "TimberB", None, 0.02) for z in np.arange(0.4, 4.3, 0.42)]
    T.tube([(0, 0, 3.7), (0, 0, 0.9), (0.0, 1.4, 0.7), (0, 2.4, 0.9)], 0.10, "Copper", 7); f = Face(T, (-1.68, 0, 0), 180); f.plate([(0.22 * math.cos(t) , 5.0 + 0.3 * math.sin(t)) for t in np.linspace(-math.pi, 0, 9)] + [(0, 5.55)], 0, 0.12, "WaterCute")
    M = on_tile("SM_WaterTower", T, (1.5, 0), seed=5, taper=0.0, wobble=0.04)
    n = 16                                                         # round pond with stones
    M.lathe([(1.75, 0.13), (0, 0.13)], "WaterCute", 20, (-3.4, 3.2, 0)) ; [M.box((-3.4 + math.cos(q) * 1.9, 3.2 + math.sin(q) * 1.9, 0.12), (0.5, 0.68, 0.42 + 0.1 * (i % 3)), "Stone" + "ABC"[i % 3], rot(0, 0, math.degrees(q)), 0.11) for i, q in enumerate(np.arange(n) * 2 * math.pi / n)]
    for q in ((-3.9, 3.9), (-2.8, 2.6), (-3.6, 2.4)): M.lathe([(0, 0.15), (0.26, 0.15), (0.24, 0.18), (0, 0.18)], "BushC", 9, (*q, 0)); M.ball((q[0], q[1], 0.23), 0.09, "PetalPink", 6, 4)
    for q in (3.5, 3.9, 4.4): p = np.array([-3.4 + math.cos(q) * -2.3, 3.2 - math.sin(q) * 2.2, 0]); [M.beam(p + [k * .15, 0, 0], p + [k * .22, 0, 1.0 + k * .2], 0.05, 0.05, "BushA", 0.01, False) or M.cyl(p + [k * .22, 0, 1.0 + k * .2], p + [k * .23, 0, 1.3 + k * .2], 0.07, 0.07, "TimberB", 6) for k in (-1, 0, 1)]
    stones_path(M, (-7.9, -1.0), (-1.2, -0.3), r, 1.2); barrel(M, (0.2, -3.0)); pot(M, (-1.1, -2.6), r, 1.0, "PetalYellow"); pine(M, (5.7, 4.2), r, 1.15); pine(M, (6.6, 2.2), r, 0.85); round_tree(M, (4.8, -5.0), r, 0.95); bush(M, (-5.4, -4.3), 0.8, r, "PetalWhite"); return M

def nursery():
    r = R(6); B = Mesh("b"); hx, hy, h, up = 2.2, 4.0, 2.2, 1.7; F = body(B, hx, hy, 0.7, "WallWhite", r, 0, 0.5, stones=0)
    quadz = lambda f, a, b, c, d: f.plate([(a, c), (b, c), (b, d), (a, d)], -0.03, 0.0, "PaneCute")
    for k, f in F.items():
        w = f.w; quadz(f, -w / 2, w / 2, 0.7, h); n = round(w / 0.9)
        for i in range(n + 1): f.box(-w / 2 + w * i / n, (h + 0.7) / 2, 0.02, 0.11, h - 0.6, 0.12, "TrimWhite", 0.025)
        for z in (0.72, 1.45, h): f.box(0, z, 0.02, w + 0.12, 0.11, 0.13, "TrimWhite", 0.025)
        if k in ("left", "right"): f.plate([(-w / 2, h), (w / 2, h), (0, h + up)], -0.03, 0, "PaneCute"); f.box(0, h + up / 2, 0.02, 0.11, up, 0.11, "TrimWhite", 0.02)
    for s in (-1, 1):
        a, b = np.array([s * (hx + 0.2), 0, h - 0.12]), np.array([0, 0, h + up + 0.04]); V = np.array([a - [0, hy + .1, 0], a + [0, hy + .1, 0], b + [0, hy + .1, 0], b - [0, hy + .1, 0]]); g = np.array([[0, 1, 2, 3]]); B.add(V, g[:, ::-1] if s < 0 else g, "PaneCute"); B.add(V - [0, 0, 0.02], g if s < 0 else g[:, ::-1], "PaneCute")
        for y in np.linspace(-hy - .08, hy + .08, 10): B.beam(a + [0, y, 0], b + [0, y, 0], 0.10, 0.12, "TrimWhite", 0.02, False)
        for t in (0.03, 0.5): B.box(a + (b - a) * t, (0.12, 2 * hy + 0.3, 0.12), "TrimWhite", rot(0, s * 38, 0), 0.02)
        for y in (-2.0, 1.1): B.box((s * 1.0, y, h + up * 0.62), (1.1, 0.85, 0.08), "PaneCute", rot(0, s * 20, 0), 0.02)       # opened roof windows
    B.box((0, 0, h + up + 0.08), (0.22, 2 * hy + 0.4, 0.2), "TrimWhite", None, 0.05); f = F["front"]; f.box(0, 1.05, 0.08, 1.4, 2.1, 0.16, "TrimWhite", 0.04); f.box(0, 1.35, 0.12, 1.1, 1.2, 0.14, "PaneCute", 0.02); f.box(0, 0.42, 0.13, 1.1, 0.55, 0.14, "DoorGreen", 0.03); B.ball(f.at(0.42, 0.95, 0.25), 0.06, "Gold", 7, 5); f.box(0, 0.05, 0.5, 1.8, 0.2, 0.8, "StoneC", 0.05)
    M = on_tile("SM_Nursery", B, (2.2, 0), seed=6, wobble=0.02)
    for i in range(3):                                             # tables with young vines outside
        x, y = (-2.6, -4.6) if i == 0 else ((-3.0, 3.4) if i == 1 else (-5.0, 3.8)); M.box((x, y, 0.62), (1.0, 2.8, 0.1), "TimberLight", None, 0.03); [M.box((x + a * .4, y + b * 1.2, 0.3), (0.1, 0.1, 0.62), "TimberB", None, 0.02) for a in (-1, 1) for b in (-1, 1)]
        for a in (-0.25, 0.25):
            for b in np.linspace(-1.1, 1.1, 5): p = np.array([x + a, y + b, 0.67]); M.lathe([(0, 0), (0.10, 0), (0.15, 0.22), (0, 0.22)], "Pot", 8, p, smooth=False); blob(M, p + [0, 0, 0.36], 0.17, "Bush" + "AC"[int(b * 3) % 2], r, 6, 4)
    stones_path(M, (-7.9, 0), (-0.9, 0), r, 1.4); sign(M, (-6.0, -2.4), "Kwekerij", r, turn=12, w=1.9); crate(M, (-0.9, -2.0), r, None, 20); pot(M, (-0.6, 1.5), r, 1.1, "Tree"); [M.box((-0.8 + 0.1 * i, -3.0, 0.14 + 0.2 * i), (0.6, 0.9, 0.22), "ClothCream", rot(0, 0, 12 * i), 0.08) for i in range(3)]
    round_tree(M, (5.7, 4.9), r, 0.85, "PetalRed"); bush(M, (6.4, -4.8), 0.9, r, "PetalPink"); return M

def hive(M, at, col, r, turn=0, s=1.15):
    T = Mesh("h"); [T.box((a * .24, b * .24, 0.14), (0.08, 0.08, 0.3), "TimberB", None, 0.02) for a in (-1, 1) for b in (-1, 1)]
    for i, z in enumerate((0.45, 0.80, 1.10)): T.box((0, 0, z), (0.68 - 0.02 * i, 0.68 - 0.02 * i, 0.34 if i < 2 else 0.26), col, None, 0.035)
    [T.box((0, 0, z), (0.73, 0.73, 0.06), "TrimWhite", None, 0.02) for z in (0.28, 0.62, 0.97)]; [T.box((x * 0.21, 0, 1.36), (0.52, 0.86, 0.08), "TimberLight", rot(0, -x * -28, 0), 0.02) for x in (-1, 1)]; T.box((-0.35, 0, 0.36), (0.03, 0.3, 0.07), "Dark"); T.box((-0.42, 0, 0.30), (0.2, 0.45, 0.05), "TimberLight", None, 0.01)
    M.merge(T, np.array([*at, 0.0]), rot(0, 0, turn), s)

def bees():
    r = R(7); B = Mesh("b"); F = body(B, 1.3, 1.6, 2.0, "HiveYellow", r, 1.3, 0.35, "TimberA", 0); door(F["front"], 0, 0.95, 1.7, "DoorTeal"); window(F["left"], 0, 0.95, 0.75, 0.75, None, r, ["PetalYellow"]); window(F["right"], 0, 0.95, 0.75, 0.75); gable(B, 1.3, 1.6, 2.0, 1.3, "Honey", r, 0.4, 0.35)
    M = on_tile("SM_Bees", B, (3.6, 2.8), 12, seed=7)
    for i, (x, y, c) in enumerate(((1.9, -4.9, "HiveYellow"), (0.7, -3.3, "HiveBlue"), (1.9, -1.9, "HiveWhite"), (-0.9, -5.0, "HivePink"), (-1.1, -1.9, "HiveGreen"), (3.6, -3.4, "HiveBlue"))): hive(M, (x, y), c, r, (-1) ** i * 7)
    S = Mesh("s"); [S.lathe([(q, z), (q + 0.07, z + 0.09), (q2, z + 0.18)], "HayA" if k % 2 else "HayB", 12) for k, (q, q2, z) in enumerate(zip((.48, .5, .48, .43, .35, .22), (.5, .48, .43, .35, .22, 0), np.arange(6) * 0.18))]; S.ball((-0.5, 0, 0.12), 0.1, "Dark", 7, 5)
    for p in ((-3.4, 1.6), (-4.2, 2.8)): barrel(M, p, s=0.62); M.merge(S, (*p, 0.62))
    for x in np.linspace(-6.2, -2.0, 4):                             # rows of lavender
        for y in np.linspace(-7.0 if x > -4 else -5.6, 0.6, 11):
            if abs(y + 0.9) < 0.7: continue
            blob(M, np.array([x - 1.0 + r.normal(0, .06), y * 0.9 + 0, 0.2]), 0.33, "BushB", r, 7, 4); blob(M, np.array([x - 1.0, y * 0.9, 0.46]), 0.25, "PetalPurple", r, 7, 4)
    for i in range(9): p = np.array([r.uniform(-4, 3), r.uniform(-5, 1), r.uniform(1.8, 2.8)]); M.ball(p, (0.13, 0.09, 0.09), "HiveYellow", 7, 5); M.ball(p + [-0.02, 0, 0], (0.045, 0.098, 0.098), "Dark", 7, 5); [M.ball(p + [0.02, s * .08, .1], (0.06, 0.09, 0.02), "TrimWhite", 6, 3) for s in (-1, 1)]
    sign(M, (-5.6, 4.4), "Honing", r, turn=-16); round_tree(M, (0.6, 6.1), r, 1.0, "PetalWhite"); bush(M, (6.4, -1.0), 0.9, r, "PetalYellow"); flowers(M, (-1.5, 4.6, 0), (1.3, 1.0), r, ["PetalRed", "PetalYellow", "PetalWhite"], 16, 0.35); return M

def sheep_pen():
    r = R(8); B = Mesh("b"); hx, hy = 1.9, 2.8; F = body(B, hx, hy, 2.0, "TimberLight", r, 1.7, 0.4, "TimberB", 0); planks(B, F, 2.0, 1.7, "TimberLight", "TimberPale", r); f = F["front"]
    for u in (-1.3, 1.3): f.plate(arch_pts(1.5, 1.6, 0.6, u), 0, 0.16, "TimberB"); f.plate(arch_pts(1.2, 1.45, 0.5, u), 0, 0.18, "Dark"); f.box(u, 0.16, 0.2, 1.1, 0.25, 0.12, "HayA", 0.05)
    [window(F[k], 0, 1.5, 0.7, 0.7) for k in ("left", "right")]; gable(B, hx, hy, 2.0, 1.7, "Clay", r)
    M = on_tile("SM_SheepPen", B, (3.4, 1.2), seed=8); corner_fence(M, r, range(6), 3.4)
    T = Mesh("t"); T.box((0, 0, 0.42), (0.75, 2.2, 0.12), "TimberB", None, 0.03); [T.box((s * 0.36, 0, 0.58), (0.09, 2.2, 0.36), "TimberLight", None, 0.03) for s in (-1, 1)]; [T.box((0, s * 0.8, 0.2), (0.7, 0.13, 0.42), "TimberB", None, 0.03) for s in (-1, 1)]; T.box((0, 0, 0.62), (0.6, 2.0, 0.3), "HayA", None, 0.1); M.merge(T, (-1.6, -4.2, 0), rot(0, 0, 15))
    W = Mesh("w"); W.box((0, 0, 0.3), (0.9, 1.8, 0.55), "StoneB", None, 0.10); W.box((0, 0, 0.565), (0.66, 1.56, 0.04), "WaterCute"); M.merge(W, (-3.6, 4.4, 0), rot(0, 0, -20))
    hay(M, (1.0, -2.6), r, 10); hay(M, (1.9, -3.1), r, 70); hay(M, (1.4, -2.8, 0.52), r, 30); hay_roll(M, (4.6, -4.2), 25); round_tree(M, (-0.2, 6.2), r, 0.95); flowers(M, (-5.0, -1.0, 0), (1.2, 2.0), r, ["PetalWhite", "PetalYellow"], 14, 0.25); return M

def planks(B, F, h, rise, a, b, r, step=0.36):
    """Upright boards over a body, in two shades."""
    for k, f in F.items():
        n = round(f.w / step); w = f.w / n
        for i in range(n): u = -f.w / 2 + w * (i + 0.5); top = h + (rise * (1 - abs(u) / (f.w / 2)) - 0.12 if k in ("left", "right") and rise else 0); f.box(u, (top + 0.25) / 2, 0.03, w - 0.03, top - 0.25, 0.08, a if r.random() < 0.6 else b, 0.02)

def weather_station():
    r = R(9); B = Mesh("b"); F = body(B, 1.5, 1.5, 2.6, "WallWhite", r, 0, 0.45, "DoorBlue", 6); door(F["front"], 0, 0.95, 1.8, "DoorBlue"); [window(F[k], 0, 1.05, 0.85, 0.9, "DoorBlue", r) for k in ("left", "right", "back")]
    hip(B, 1.5, 1.5, 2.6, 2.0, "Slate", r, 0.45); B.cyl((0, 0, 4.4), (0, 0, 6.1), 0.05, 0.04, "MetalDark", 6)
    c = np.array([0, 0, 5.5]); [B.beam(c - d * 0.55, c + d * 0.55, 0.05, 0.05, "MetalDark", 0.01, False) for d in (np.array([1, 0, 0]), np.array([0, 1, 0]))]
    K = Face(B, (0, 0, 0), 180); K.plate([(-0.55, 5.95), (-0.2, 5.90), (0.12, 5.95), (0.3, 6.25), (0.42, 6.22), (0.55, 6.32), (0.42, 6.55), (0.26, 6.52), (0.1, 6.25), (-0.25, 6.2), (-0.55, 6.5), (-0.7, 6.25)], -0.05, 0.05, "Gold")   # rooster
    M = on_tile("SM_WeatherStation", B, (2.2, 1.0), seed=9); p = np.array([-1.6, -3.4, 0]); M.cyl(p, p + [0, 0, 4.2], 0.09, 0.06, "TrimWhite", 7)
    for a in range(3): q = p + [math.cos(a * 2.09) * .65, math.sin(a * 2.09) * .65, 4.2]; M.beam(p + [0, 0, 4.2], q, 0.05, 0.05, "MetalDark", 0.01, False); M.ball(q, 0.18, "ClothRed", 8, 6)
    S = Mesh("s"); [S.box((a * .4, b * .4, 0.5), (0.09, 0.09, 1.0), "TrimWhite", None, 0.02) for a in (-1, 1) for b in (-1, 1)]; [S.box((0, 0, 1.05 + i * 0.13), (1.0, 1.0, 0.07), "TrimWhite", None, 0.02) for i in range(6)]; S.box((0, 0, 1.4), (0.8, 0.8, 0.7), "DoorBlue"); S.box((0, 0, 1.86), (1.25, 1.25, 0.12), "RoofSlateA", rot(0, -6, 0), 0.04); M.merge(S, (-3.4, 3.2, 0), rot(0, 0, -12))
    g = np.array([-3.8, -2.0, 0]); M.cyl(g, g + [0, 0, 0.9], 0.05, 0.05, "TimberB", 6); M.cyl(g + [0, 0, 0.8], g + [0, 0, 1.3], 0.13, 0.17, "PaneCute", 9); w = np.array([-0.6, 5.2, 0]); M.cyl(w, w + [0, 0, 3.4], 0.07, 0.05, "TimberA", 6)
    for i, m in enumerate(("ClothRed", "ClothCream", "ClothRed", "ClothCream")): M.cyl(w + [0.05 + i * .42, 0.0, 3.25 - i * .07], w + [0.47 + i * .42, 0.0, 3.18 - i * .07], 0.27 - i * .04, 0.23 - i * .04, m, 9)      # windsock
    stones_path(M, (-7.9, 0.4), (0.4, 1.0), r, 1.2); pine(M, (6.2, -2.8), r, 1.1); pine(M, (5.2, -4.8), r, 0.8); bush(M, (4.8, 4.0), 0.9, r, "PetalWhite"); bush(M, (0.5, -1.2), 0.6, r, "PetalPurple"); return M

FAN_AT = (0.05, 0.4, 7.35)                                               # hub of SM_WindMachine_Sails on SM_WindMachine before SCALE, turning around X

def wind_machine():
    r = R(10); T = Mesh("t"); prof = [(1.9, -0.1), (1.75, 0.6), (1.35, 5.6), (1.45, 5.75), (1.45, 5.95), (0, 5.95)]; T.lathe(prof, "WallWhite", 14, smooth=False)
    for _ in range(46): a, z = r.uniform(0, 6.28), r.uniform(0.3, 5.4); q = 1.84 - 0.088 * z; T.box((math.cos(a) * q, math.sin(a) * q, z), (0.09, 0.4, 0.22), "Stone" + "ABC"[r.integers(3)], rot(0, 0, math.degrees(a)), 0.03)
    for i in range(15): a = i * 24; T.box((math.cos(math.radians(a)) * 1.88, math.sin(math.radians(a)) * 1.88, 0.2), (0.35, 0.74, 0.6), "Stone" + "ABC"[i % 3], rot(0, 0, a), 0.09)
    f = Face(T, (-1.78, 0, 0), 180); door(f, 0, 1.0, 1.9, "DoorTeal"); window(Face(T, (-1.50, 0, 0), 180), 0, 3.3, 0.7, 0.85, None, r, ["PetalRed"]); window(Face(T, (0, -1.55, 0), -90), 0, 2.4, 0.7, 0.85); G = Mesh("c"); cone(G, 1.9, 0, 2.2, "Plum", r); T.merge(G, (0, 0, 5.85))
    T.box((-1.35, 0, 7.35), (1.5, 0.3, 0.3), "TimberA", None, 0.06); charm(T, 0, 0.02, 10); M = Mesh("SM_WindMachine"); place(M, T, (FAN_AT[0] + 2.2, FAN_AT[1]))
    for x, y in ((-4.6, -4.2), (-5.2, 3.6), (1.0, 6.6), (1.6, -6.4)):                     # little stoves against the cold
        M.lathe([(0, 0), (0.34, 0), (0.38, 0.5), (0.2, 0.75), (0.13, 1.35), (0.19, 1.4), (0.19, 1.5), (0, 1.5)], "MetalDark", 10, (x, y, 0), smooth=False); M.box((x - 0.36, y, 0.3), (0.08, 0.26, 0.24), "Lamp", None, 0.02)
    for i in range(3): [M.cyl((-1.3 + j * .32 + i * .16, -2.7, 0.17 + i * .27), (-1.3 + j * .32 + i * .16, -1.6, 0.17 + i * .27), 0.15, 0.15, "TimberB", 7) for j in range(4 - i)]
    stones_path(M, (-7.9, 0.4), (0.0, 0.4), r, 1.2); pine(M, (6.6, 2.6), r, 1.0); round_tree(M, (5.6, -4.0), r, 0.95); bush(M, (0.2, 3.4), 0.8, r, "PetalYellow"); return M

def sails():
    """Sails; origin on the shaft, turns around X."""
    M = Mesh("SM_WindMachine_Sails"); M.lathe([(0, -0.25), (0.32, -0.2), (0.32, 0.15), (0.1, 0.35), (0, 0.36)], "Gold", 10, (0, 0, 0), rot(0, -90, 0), False)
    for k in range(4):
        T = Mesh("s"); T.box((0, 0, 1.7), (0.13, 0.16, 3.4), "TimberB", None, 0.03); T.box((-0.02, 0.42, 1.95), (0.05, 0.72, 2.6), "ClothCream", rot(0, 0, 10), 0.015)
        for z in np.linspace(0.75, 3.15, 6): T.box((-0.05, 0.40, z), (0.08, 0.86, 0.08), "TimberLight", rot(0, 0, 10), 0.02)
        T.box((-0.10, 0.80, 1.95), (0.08, 0.08, 2.65), "TimberLight", None, 0.02); M.merge(T, (0, 0, 0), rot(90 * k, 0, 0))
    return M

def solar():
    r = R(11); B = Mesh("b"); F = body(B, 1.4, 1.7, 2.1, "WallCream", r, 1.4, 0.4, "TimberA", 6); door(F["front"], 0, 0.95, 1.75, "DoorGreen"); [window(F[k], 0, 1.0, 0.75, 0.8) for k in ("left", "right")]; gable(B, 1.4, 1.7, 2.1, 1.4, "Clay", r, 0.4, 0.35); f = Face(B, (-1.5, 1.05, 0), 180); f.box(0, 1.3, 0.1, 0.5, 0.75, 0.25, "MetalLight", 0.05); f.plate([(0.03, 1.55), (-0.13, 1.28), (0.0, 1.28), (-0.04, 1.05), (0.13, 1.36), (0.0, 1.36)], 0.1, 0.25, "Gold")
    M = on_tile("SM_Solar", B, (4.8, 0), seed=11)
    for x, y in ((-4.4, -3.2), (-4.4, 3.2), (-0.6, -4.2), (-0.6, 4.2), (-0.6, 0)):
        T = Mesh("p"); T.box((0, 0, 0), (2.4, 3.6, 0.12), "TrimWhite", None, 0.04)
        for i in range(3): [T.box((-0.77 + i * .77, -1.32 + j * .88, 0.045), (0.71, 0.82, 0.08), "SolarCute", None, 0.02) for j in range(4)]
        M.merge(T, (x, y, 1.15), rot(0, -32, 0)); [M.cyl((x + dx, y + s * 1.2, 0), (x + dx, y + s * 1.2, 1.1 + dx * 0.6), 0.08, 0.08, "TimberB", 6) for s in (-1, 1) for dx in (-0.7, 0.7)]
        flowers(M, (x + 0.2, y, 0), (1.0, 1.6), r, ["PetalYellow", "PetalWhite"], 8, 0.3)
    M.tube([(0.6, 0, 0.9), (1.6, 0.3, 0.15), (2.6, 0.6, 0.12), (3.2, 1.0, 0.8)], 0.05, "MetalDark", 5); round_tree(M, (4.6, 5.6), r, 0.8); bush(M, (4.9, -4.0), 0.9, r, "PetalYellow"); return M

def tractor_barn():
    r = R(12); B = Mesh("b"); hy, hx, h = 3.1, 3.6, 2.9; prof = [(hy, h), (hy * 0.66, h + 1.75), (0, h + 2.65)]             # gambrel, ridge along X
    f = Face(B, (-hx, 0, 0), 180); g = Face(B, (hx, 0, 0), 0); sides = [Face(B, (0, -hy, 0), -90), Face(B, (0, hy, 0), 90)]; out = [(-hy, 0), (hy, 0), prof[0], prof[1], prof[2], (-prof[1][0], prof[1][1]), (-hy, h)]
    top = lambda u: float(np.interp(abs(u), [0, prof[1][0], hy], [prof[2][1], prof[1][1], h]))
    for F, w in ((f, 2 * hy), (g, 2 * hy), (sides[0], 2 * hx), (sides[1], 2 * hx)):
        end = F in (f, g); F.w = w; F.plate(out if end else [(-hx, 0), (hx, 0), (hx, h), (-hx, h)], -0.08, 0, "WallBarnDark"); n = round(w / 0.36)
        for i in range(n):
            u = -w / 2 + w * (i + 0.5) / n; t = (top(abs(u) + 0.1) if end else h) - 0.05; z0 = 2.95 if F is f and abs(u) < 1.75 else 0.3; F.box(u, (t + z0) / 2, 0.03, w / n - 0.025, t - z0, 0.09, "WallBarn" if r.random() < 0.65 else "WallBarnDark", 0.02)
        for u in (-w / 2 + 0.08, w / 2 - 0.08): F.box(u, h / 2, 0.07, 0.26, h, 0.18, "TrimWhite", 0.03)
        s = -w / 2
        while s < w / 2 - 0.1:
            q = min(r.uniform(0.5, 0.85), w / 2 - s); not (F is f and abs(s + q / 2) < 1.9) and F.box(s + q / 2, 0.16, 0.05, q - 0.02, 0.5, 0.28, "Stone" + "ABC"[r.integers(3)], 0.07); s += q
    big_doors(B, f, 0, 3.4, 2.8, "WallBarn", "TrimWhite", 118); f.box(0, 0.03, 0.4, 3.5, 0.1, 0.9, "StoneC", 0.03)
    f.box(0, 4.05, 0.08, 1.25, 1.25, 0.14, "TrimWhite", 0.03); f.box(0, 4.05, 0.13, 0.95, 0.95, 0.10, "Dark"); f.box(0, 3.75, 0.16, 0.9, 0.36, 0.2, "HayA", 0.08); B.box((-hx - 0.7, 0, 5.05), (1.5, 0.2, 0.22), "TimberB", None, 0.04); B.tube([(-hx - 1.2, 0, 4.95), (-hx - 1.2, 0, 4.2)], 0.03, "Rope", 5); B.ball((-hx - 1.2, 0, 4.1), 0.12, "MetalDark", 8, 5)
    for F in sides: [window(F, u, 1.2, 0.95, 0.95) for u in (-1.8, 0, 1.8)]
    window(g, 0, 1.2, 0.95, 0.95); X = hx + 0.6; under = "TimberB"
    for s in (-1, 1):                                              # two breaks on each side
        for (y0, z0), (y1, z1), fl in (((hy + 0.5, h - 0.45), (prof[1][0] + 0.06, prof[1][1] + 0.08), 0.22), ((prof[1][0] + 0.32, prof[1][1] + 0.05), (0, prof[2][1] + 0.12), 0.05)):
            d = np.array([0, s * (y1 - y0), z1 - z0]); L = np.linalg.norm(d); q = surface((-X, s * y0, z0), (1, 0, 0), d / L, L, 2 * X, 0.10, fl); bent(B, grid(2 * X, L, 8, 4, under), q); shingles(B, 0, 2 * X, L, q, "Slate", r)
            for e in (0.05, 2 * X - 0.05): W = q(np.array([[e, L * t, -0.05] for t in np.linspace(0, 1, 5)])); [B.beam(a, b, 0.13, 0.3, "TrimWhite", 0.025, False) for a, b in zip(W, W[1:])]
    ridge_caps(B, [[x, 0, prof[2][1] + 0.28 - 0.10 * (1 - (x / X) ** 2)] for x in np.linspace(-X, X, 7)], "Slate", r)
    B.lathe([(0.55, 0), (0.5, 0.7), (0.62, 0.72), (0, 1.35)], "TrimWhite", 6, (0.8, 0, prof[2][1] + 0.05), smooth=False); B.ball((0.8, 0, prof[2][1] + 1.45), 0.1, "Gold", 8, 5)
    M = on_tile("SM_TractorBarn", B, (2.6, 0.4), seed=12, wobble=0.02); stones_path(M, (-7.9, 0.4), (-1.6, 0.4), r, 3.0)
    P = np.array([-1.9, 5.0, 0]); M.box(P + [0, 0, 0.6], (0.75, 0.75, 1.2), "ClothRed", None, 0.12); M.box(P + [0, 0, 1.35], (0.8, 0.8, 0.35), "TrimWhite", None, 0.12); M.tube([P + [0, 0.35, 0.8], P + [-.1, 0.75, 0.4], P + [-.2, 0.65, 1.0], P + [-.2, 0.42, 1.1]], 0.04, "Rubber2", 5)  # fuel pump
    for i in range(3): M.lathe([(0.22, -0.15), (0.45, -0.17), (0.52, -0.08), (0.52, 0.08), (0.45, 0.17), (0.22, 0.15), (0.22, -0.15)], "Rubber2", 14, (-2.1, -4.0, 0.17 + 0.33 * i), rot(0, 0, 9 * i), False)
    hay(M, (0.6, -4.3), r, 5); hay(M, (1.6, -4.4), r, -4); hay(M, (1.1, -4.35, 0.52), r, 8); hay_roll(M, (4.6, -5.3), 15); barrel(M, (-1.7, 4.0), s=0.85, wood="DoorBlue"); round_tree(M, (5.2, 6.2), r, 0.85); bush(M, (-5.0, -4.6), 0.8, r, "PetalYellow"); return M

def tool_shed(level):
    r = R(20 + level); wall = ("TimberB", "TimberLight", "WallCream")[level]; col = ("Clay", "Honey", "Honey")[level]; hx, hy, h, up = ((1.4, 1.9, 1.9, 1.2), (1.7, 2.3, 2.1, 1.4), (2.0, 2.8, 2.4, 1.7))[level]
    B = Mesh("b"); F = body(B, hx, hy, h, wall, r, up, 0.4, "TimberA" if level else None, 6 if level == 2 else 0); f = F["front"]
    if level < 2: planks(B, F, h, up, wall, ("TimberA", "TimberPale")[level], r)
    f.c = f.c + f.n * 0.05; door(f, -hy * 0.42, 1.05, 1.75, ("TimberLight", "DoorGreen", "DoorTeal")[level], level > 0); window(f, hy * 0.45, 0.95, 0.85, 0.85, "DoorGreen" if level == 1 else ("DoorTeal" if level else None), r, ["PetalRed", "PetalWhite"] if level else None); window(F["left"], 0, 0.95, 0.75, 0.75); window(F["right"], 0, 0.95, 0.75, 0.75)
    gable(B, hx, hy, h, up, col, r, 0.42, 0.4, 0.22 if level == 0 else 0.1)
    if level == 0: [B.box((-0.75, y, h + 0.72), (0.9, 0.24, 0.07), "TimberPale", rot(6, -40, 0), 0.02) for y in (-0.7, -0.4)]; [f.box(hy * 0.45, 1.35, 0.2, 1.3, 0.16, 0.06, "TimberPale", 0.02, a) for a in (24, -20)]
    if level == 2: chimney(B, 0.7, 1.7, 3.0, 4.9, r, 0.6); lamp(f, 0.0, 1.75)
    M = on_tile(f"SM_ToolShed_{'ABC'[level]}", B, (2.6, 0), seed=20 + level, wobble=0.09 if level == 0 else 0.03, taper=0.05 if level == 0 else 0.02); stones_path(M, (-7.9, -hy * 0.42), (0.6, -hy * 0.42), r, 1.2)
    rack = Mesh("k"); g = Face(rack, (0, 0, 0), 180); [g.box(0, z, 0, 2.2, 0.12, 0.1, "TimberA", 0.03) for z in (0.6, 1.25)]; [g.box(u, 0.7, 0, 0.12, 1.4, 0.12, "TimberB", 0.03) for u in (-1, 1)]
    for i, u in enumerate((-0.7, -0.25, 0.2, 0.65)):
        rack.cyl(g.at(u, 0.05, 0.16), g.at(u + 0.05, 1.75, 0.09), 0.035, 0.035, "TimberPale", 6); q = g.at(u + 0.05, 1.8, 0.09)
        if i % 2: rack.box(q, (0.05, 0.5, 0.06), "MetalDark", None, 0.015); [rack.box(q + [0, k * .1, .1], (0.04, 0.04, 0.2), "MetalDark") for k in (-2, -1, 0, 1, 2)]
        else: rack.box(q + [0, 0, 0.12], (0.05, 0.28, 0.38), "MetalLight", None, 0.02)
    M.merge(rack, (0.6, -hy - 1.7, 0)); wheelbarrow(M, (-2.2, 2.6), 200 + 20 * level); [barrel(M, (1.2, hy + 1.0 + i * 0.95), s=0.9) for i in range(1 + (level > 0))]; crate(M, (-1.4, -hy - 1.2), r, None, 20)
    for i in range(3): [M.cyl((3.2 + j * .3 + i * .15, -hy - 0.65, 0.16 + i * .25), (3.2 + j * .3 + i * .15, -hy - 1.6, 0.16 + i * .25), 0.14, 0.14, "TimberB" if (i + j) % 2 else "TimberA", 7) for j in range(5 - i)]
    if level: pot(M, (0.2, 0.3), r, 1.0, "PetalYellow")
    round_tree(M, (6.0, 4.6), r, 0.95); bush(M, (6.0, -4.4), 0.9, r, "PetalWhite" if level else None); level == 2 and bush(M, (-5.6, 4.0), 0.8, r, "PetalPink"); return M

def wheelbarrow(M, at, turn=0):
    T = Mesh("w"); T.box((0, 0, 0.52), (1.0, 0.62, 0.08), "DoorGreen", None, 0.03); [T.box((0, s * .34, 0.68), (1.05, 0.07, 0.34), "DoorGreen", rot(s * -12, 0, 0), 0.03) for s in (-1, 1)]; [T.box((s * .52, 0, 0.68), (0.07, 0.66, 0.34), "DoorGreen", rot(0, s * 14, 0), 0.03) for s in (-1, 1)]
    T.lathe([(0, -0.06), (0.26, -0.07), (0.3, 0), (0.26, 0.07), (0, 0.06)], "Rubber2", 12, (0.75, 0, 0.3), rot(90, 0, 0), False); [T.beam((0.75, s * .12, 0.3), (-1.2, s * .30, 0.72), 0.07, 0.07, "TimberLight", 0.02, False) for s in (-1, 1)]; [T.box((-0.4, s * .27, 0.24), (0.07, 0.07, 0.48), "TimberB", None, 0.02) for s in (-1, 1)]; T.ball((0, 0, 0.66), (0.45, 0.28, 0.2), "Earth", 9, 5); M.merge(T, (*at, 0), rot(0, 0, turn))

def market():
    r = R(32); M = Mesh("SM_Market")
    for i, (x, y, turn, a, stuff) in enumerate(((1.2, -4.6, 18, "ClothRed", "wine"), (2.6, 0.2, 0, "DoorTeal", "fruit"), (1.2, 5.0, -18, "RoofHoneyA", "flowers"))):
        T = Mesh("s"); f = Face(T, (-0.95, 0, 0), 180); T.box((-0.5, 0, 0.5), (0.9, 3.4, 1.0), "TimberLight", None, 0.05); [f.box(u, 0.5, 0.03, 0.38, 0.86, 0.08, "TimberPale" if k % 2 else "TimberLight", 0.02) for k, u in enumerate(np.linspace(-1.45, 1.45, 8))]; T.box((-0.5, 0, 1.03), (1.1, 3.6, 0.1), "TimberA", None, 0.03)
        [T.box((px, s * 1.75, h / 2), (0.14, 0.14, h), "TimberA", None, 0.03) for px, h in ((-1.0, 2.35), (1.0, 3.0)) for s in (-1, 1)]
        for k in range(8):                                          # striped awning with a scalloped edge
            y0 = -2.0 + k * 0.5; m = a if k % 2 else "ClothCream"; T.box((-0.15, y0 + 0.25, 2.72), (2.75, 0.5, 0.07), m, rot(0, -18, 0), 0.015); T.lathe([(0, -0.035), (0.25, -0.035), (0.25, 0.035), (0, 0.035)], m, 10, (-1.45, y0 + 0.25, 2.27), rot(0, 90, 0), False); T.box((-1.45, y0 + 0.25, 2.37), (0.07, 0.5, 0.2), m)
        if stuff == "wine": [T.lathe([(0, 0), (0.09, 0), (0.09, 0.32), (0.035, 0.42), (0.035, 0.56), (0, 0.56)], "DoorGreen" if k % 3 else "WineCute", 8, (-0.75 + 0.3 * (k % 2), -1.4 + k * 0.28, 1.08)) for k in range(11)]; barrel(T, (0.4, 1.2), s=0.9)
        elif stuff == "fruit": [crate(T, (-0.55, y, 1.06), r, m, 90, 0.95) for y, m in ((-1.2, "GrapeCute"), (-0.4, "PetalRed"), (0.4, "BushC"), (1.2, "HiveYellow"))]
        else: [flowers(T, (-0.55, y, 1.12), (0.25, 0.3), r, m, 9, 0.35) for y, m in ((-1.2, "PetalPink"), (-0.4, "PetalYellow"), (0.4, "PetalPurple"), (1.2, "PetalWhite"))]
        charm(T, 0.01, 0.02, i); M.merge(T, (x, y, 0), rot(0, 0, turn))
    for x in np.arange(-6.6, -1.4, 0.62):                           # little square in front
        for y in np.arange(-3.6 - x * 0.2, 3.7 + x * 0.2 + 1.2, 0.8): M.box((x + r.normal(0, .02), y - 0.6, 0.0), (0.55, 0.72, 0.12), "Stone" + "ACB"[r.integers(3)], rot(0, 0, r.normal(0, 2)), 0.05)
    cart = Mesh("c"); [cart.lathe([(0.42, -.05), (0.5, -.05), (0.5, .05), (0.42, .05), (0.42, -.05)], "TimberB", 14, (0, s * .55, 0.5), rot(90, 0, 0), False) for s in (-1, 1)]; [cart.beam((0, s * .55, 0.5), (math.cos(a) * .45, s * .55, 0.5 + math.sin(a) * .45), 0.05, 0.05, "TimberLight", 0, False) for s in (-1, 1) for a in np.arange(6) * math.pi / 3]; cart.box((0, 0, 0.75), (1.7, 0.9, 0.1), "TimberLight", None, 0.02); [cart.box((0, s * .45, 0.92), (1.7, 0.06, 0.3), "DoorGreen", None, 0.02) for s in (-1, 1)]; [cart.beam((-0.8, s * .4, 0.72), (-2.0, s * .35, 0.15), 0.07, 0.07, "TimberLight", 0.02, False) for s in (-1, 1)]; [barrel(cart, (x, 0, 0.8), s=0.62) for x in (-0.35, 0.35)]
    M.merge(cart, (-3.0, -5.2, 0), rot(0, 0, 35)); sign(M, (-5.8, 4.0), "Markt", r, turn=-18); round_tree(M, (5.9, -3.6), r, 1.0); round_tree(M, (6.0, 3.9), r, 0.9, "PetalRed"); pot(M, (-1.0, -2.2), r, 1.1, "PetalPink"); pot(M, (-1.0, 2.7), r, 1.1, "PetalYellow"); crate(M, (0.0, 7.2), r, "PetalRed", 15); return M

def orchard():
    r = R(33); M = Mesh("SM_Orchard"); k = 0
    for x in (-4.4, -0.6, 3.2, 6.4):
        for y in (-5.6, -1.9, 1.8, 5.5):
            if abs(y) + abs(x) * 0.62 > 8.0: continue
            k += 1; round_tree(M, (x + r.normal(0, .15), y + r.normal(0, .15)), r, 0.98 + r.uniform(-.08, .1), ("PetalRed", "PetalYellow", "PetalRed")[k % 3])
            [M.ball((x + r.uniform(-1.1, 1.1), y + r.uniform(-1.1, 1.1), 0.08), 0.09, "PetalRed", 6, 4) for _ in range(3)]
    for s in (-0.28, 0.28): M.beam((-6.5, 0.4 + s, 0), (-5.35, 0.4 + s * 0.6, 2.5), 0.09, 0.09, "TimberPale", 0.02, False)
    [M.beam((-6.5 + 1.15 * t, 0.12 + .11 * t, 2.5 * t), (-6.5 + 1.15 * t, 0.68 - .11 * t, 2.5 * t), 0.06, 0.06, "TimberPale", 0.01, False) for t in np.linspace(0.12, 0.92, 7)]; M.beam((-4.5, 0.4, 0), (-5.35, 0.4, 2.5), 0.09, 0.09, "TimberPale", 0.02, False)
    crate(M, (-6.2, -1.6), r, "PetalRed", 20); crate(M, (-6.9, -2.2), r, "PetalRed", -15); crate(M, (-6.3, -1.7, 0.42), r, "PetalYellow", 40); wheelbarrow(M, (-2.4, 3.8), 200); flowers(M, (1.3, 0.0, 0), (1.0, 2.6), r, ["PetalWhite", "PetalYellow"], 16, .28); return M

def castle():
    r = R(34); B = Mesh("b"); F = body(B, 2.4, 3.5, 4.3, "WallWhite", r, 0, 0.6, "TimberPale", 12); f = F["front"]; door(f, 0, 1.5, 2.3, "DoorTeal"); hip(B, 2.4, 3.5, 4.3, 2.5, "Slate", r, 0.45)
    [window(f, u, z, 0.85, 1.15, None, r, ["PetalPink", "PetalWhite"] if z < 2 else None, True) for u in (-2.1, 2.1) for z in (1.1, 2.75)]; window(f, 0, 2.8, 0.9, 1.1, None, r, None, True); [dormer(B, -1.9, y, 4.5, "Slate", r, "WallWhite", 0.9) for y in (-1.2, 1.2)]; [chimney(B, 0.8, y, 5.4, 7.2, r, 0.6) for y in (-2.0, 2.0)]
    [window(F["back"], u, z, 0.85, 1.1) for u in (-1.9, 0, 1.9) for z in (1.1, 2.75)]
    for i, (x, y, h, q) in enumerate(((-2.2, -3.9, 6.0, 1.15), (-2.2, 3.9, 6.0, 1.15), (2.2, -3.7, 5.0, 1.0), (2.2, 3.7, 5.0, 1.0))):          # corner towers
        T = Mesh("t"); T.lathe([(q * 1.1, -0.1), (q * 1.05, 0.6), (q, 0.65), (q, h - 0.45), (q * 1.12, h - 0.3), (q * 1.12, h)], "WallWhite", 14, smooth=False); [T.box((math.cos(a) * q * 1.08, math.sin(a) * q * 1.08, 0.25), (0.25, 0.52, 0.6), "Stone" + "ABC"[j % 3], rot(0, 0, math.degrees(a)), 0.08) for j, a in enumerate(np.arange(13) * 2 * math.pi / 13)]
        for _ in range(12): a, z = r.uniform(0, 6.28), r.uniform(0.9, h - 0.7); T.box((math.cos(a) * q, math.sin(a) * q, z), (0.08, 0.34, 0.2), "Stone" + "ABC"[r.integers(3)], rot(0, 0, math.degrees(a)), 0.025)
        g = Face(T, (-q - 0.0, 0, 0), 180); [window(g, 0, z, 0.55, 0.85, None, r, None, True) for z in (1.5, h - 1.9)]; g = Face(T, (0, math.copysign(q, y), 0), math.copysign(90, y)); window(g, 0, h - 1.9, 0.55, 0.85, None, r, None, True)
        G = Mesh("c"); cone(G, q * 1.45, 0, 2.7, "Slate", r); T.merge(G, (0, 0, h - 0.05)); T.cyl((0, 0, h + 3.0), (0, 0, h + 4.1), 0.035, 0.035, "MetalDark", 5); T.box((0, 0.36, h + 3.85), (0.03, 0.7, 0.4), "ClothRed" if i % 2 else "DoorTeal", rot(4, 0, 0)); B.merge(T, (x, y, 0))
    M = on_tile("SM_Castle", B, (2.2, 0), seed=34, taper=0.006, wobble=0.03); stones_path(M, (-7.9, 0), (-0.8, 0), r, 2.0)
    for s in (-1, 1):                                               # clipped garden
        for x0, x1, y0, y1 in ((-6.0, -2.2, 1.6, 1.6), (-6.0, -2.2, 4.4, 4.4), (-6.0, -6.0, 1.6, 4.4), (-2.2, -2.2, 1.6, 4.4)): M.box(((x0 + x1) / 2, s * (y0 + y1) / 2, 0.24), (abs(x1 - x0) + .42 * (y1 > y0) - .40 * (x1 > x0), abs(y1 - y0) + .42, 0.55), "BushB", None, 0.10)
        flowers(M, (-4.1, s * 3.0, 0), (1.5, 1.0), r, ["PetalPink", "PetalPurple", "PetalWhite"], 26, .35); M.cyl((-4.1, s * 3.0, 0), (-4.1, s * 3.0, 0.6), 0.1, 0.1, "TimberB", 6); blob(M, np.array([-4.1, s * 3.0, 0.95]), 0.55, "BushA", r, 10, 7, 1.0); blob(M, np.array([-4.1, s * 3.0, 1.65]), 0.34, "BushA", r, 10, 7, 1.0); [pine(M, (x, s * 6.0), r, 0.95) for x in (0.2, 4.4)]
    return M

def chapel():
    r = R(30); B = Mesh("b"); F = body(B, 2.9, 1.9, 2.7, "WallWhite", r, 0, 0.45, "TimberPale", 8); g = Mesh("g"); gable(g, 1.9, 2.9, 2.7, 2.3, "Plum", r, 0.45, 0.35); B.merge(g, (0, 0, 0), rot(0, 0, 90)); F["back"].plate([(-1.9, 2.7), (1.9, 2.7), (0, 5.0)], -0.05, 0, "WallWhite"); F["front"].plate([(-1.9, 2.7), (1.9, 2.7), (0, 5.0)], -0.05, 0, "WallWhite")
    for k in ("left", "right"): [window(F[k], u, 1.05, 0.65, 1.3, None, r, None, True) for u in (-1.3, 0.2, 1.7)]
    T = Mesh("t"); G = body(T, 1.1, 1.1, 5.6, "WallWhite", r, 0, 0.5, "TimberPale", 8); door(G["front"], 0, 1.1, 2.0, "DoorBlue")
    for f in G.values(): f.plate(arch_pts(0.8, 1.15, 0.4, 0, 4.0), 0, 0.08, "TimberPale"); f.plate(arch_pts(0.6, 1.0, 0.3, 0, 4.06), 0, 0.10, "Dark")
    G["front"].plate([(0.42 * math.cos(t), 3.2 + 0.42 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]], 0, 0.1, "Gold"); G["front"].plate([(0.33 * math.cos(t), 3.2 + 0.33 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]], 0, 0.12, "TrimWhite"); G["front"].box(0.0, 3.3, 0.12, 0.05, 0.22, 0.03, "Dark"); G["front"].box(0.08, 3.2, 0.12, 0.18, 0.05, 0.03, "Dark")
    hip(T, 1.1, 1.1, 5.6, 3.0, "Plum", r, 0.35, 0.05, 0.3); T.box((0, 0, 9.0), (0.09, 0.09, 0.9), "Gold", None, 0.02); T.box((0, 0, 9.12), (0.09, 0.5, 0.09), "Gold", None, 0.02); B.merge(T, (-3.4, 0, 0))
    M = on_tile("SM_Chapel", B, (2.6, 0), seed=30, taper=0.008); stones_path(M, (-7.9, 0), (-2.4, 0), r, 1.6); bench(M, (-3.0, 3.0), 180); bench(M, (-3.0, -3.0), 180); [pine(M, (x, s * 4.6), r, 1.0 + 0.1 * (x > 2)) for x in (0.4, 3.0, 5.6) for s in (-1, 1)]; [pot(M, (-2.5, s * 1.4), r, 1.0, "PetalWhite") for s in (-1, 1)]; flowers(M, (-5.6, 3.6, 0), (0.8, 1.2), r, ["PetalPurple", "PetalWhite"], 14, .3); flowers(M, (-5.6, -3.6, 0), (0.8, 1.2), r, ["PetalPurple", "PetalWhite"], 14, .3); return M

def fountain():
    r = R(31); M = Mesh("SM_Fountain"); M.lathe([(2.45, 0), (2.5, 0.55), (2.35, 0.65), (2.1, 0.65), (2.05, 0.35)], "StoneB", 16, smooth=False); M.lathe([(2.08, 0.45), (0, 0.45)], "WaterCute", 20); M.lathe([(0.55, 0.1), (0.4, 0.4), (0.3, 1.3), (0.45, 1.5), (1.2, 1.75), (1.25, 1.9), (1.08, 1.9), (1.06, 1.78)], "StoneC", 14, smooth=False); M.lathe([(1.1, 1.82), (0, 1.82)], "WaterCute", 16); M.lathe([(0.2, 1.8), (0.16, 2.5), (0.55, 2.7), (0.58, 2.8), (0.45, 2.8), (0, 2.76)], "StoneC", 12, smooth=False)
    for i, n in enumerate((1, 5, 6, 5, 3)): [M.ball((math.cos(a) * q, math.sin(a) * q, 2.85 + i * 0.19), 0.16, "GrapeCute", 8, 6) for q in [(0.0, .2, .28, .24, .13)[i]] for a in np.arange(n) * 2 * math.pi / n + i]
    M.box((0, 0.12, 3.85), (0.05, 0.36, 0.26), "BushA", rot(25, 0, 0), 0.02)
    for a in np.arange(6) * math.pi / 3: d = np.array([math.cos(a), math.sin(a), 0]); M.tube([d * q + [0, 0, z] for q, z in ((1.15, 1.9), (1.45, 1.92), (1.65, 1.5), (1.72, 0.45))], 0.05, "WaterCute", 5)
    for i in range(6): a = 30 + 60 * i; d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]); bench(M, d * 4.6, a) if i % 3 else None; pot(M, d * 4.4 + np.array([-d[1], d[0], 0]) * 1.5, r, 1.2, "Tree" if i % 2 else "PetalPink")
    for q in np.arange(3.0, 8.0, 0.62):                                  # round paving
        n = round(2 * math.pi * q / 0.85)
        for j in range(n):
            a = (j + r.uniform(-.1, .1) + .5 * (round(q / .62) % 2)) * 2 * math.pi / n; M.box((math.cos(a) * q, math.sin(a) * q, 0.0), (0.54, 0.76, 0.12 + r.uniform(0, .02)), "Stone" + "ACB"[r.integers(3)], rot(0, 0, math.degrees(a)), 0.05)
    P = [np.array([math.cos(a), math.sin(a), 0]) * 7.3 for a in np.radians(np.arange(6) * 60)]
    for p, q in zip(P, P[1:] + P[:1]): M.cyl(p, p + [0, 0, 3.3], 0.09, 0.07, "TimberA", 7); M.box(p + [0, 0, 0.15], (0.4, 0.4, 0.3), "StoneB", None, 0.08); t = np.linspace(0, 1, 9); W = p + (q - p) * t[:, None] + Z * (3.25 - 0.9 * 4 * t * (1 - t) * .6)[:, None]; M.tube(W, 0.02, "TimberDark", 5); [M.ball(w - [0, 0, .09], 0.09, "Lamp", 7, 5) for w in W[1:-1]]
    return M

BUILDINGS = {"SM_TankHall": tank_hall, "SM_BarrelCellar": barrel_cellar, "SM_WorkerHouse": worker_house, "SM_TastingRoom": tasting_room, "SM_WaterTower": water_tower, "SM_Nursery": nursery, "SM_Bees": bees,
             "SM_SheepPen": sheep_pen, "SM_WeatherStation": weather_station, "SM_WindMachine": wind_machine, "SM_WindMachine_Sails": sails, "SM_Solar": solar, "SM_TractorBarn": tractor_barn,
             "SM_Chapel": chapel, "SM_Market": market, "SM_Orchard": orchard, "SM_Castle": castle, "SM_Fountain": fountain,
             "SM_ToolShed_A": lambda: tool_shed(0), "SM_ToolShed_B": lambda: tool_shed(1), "SM_ToolShed_C": lambda: tool_shed(2)}

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a in BUILDINGS] or list(BUILDINGS)
    for n in names:
        m = Mesh(n).merge(BUILDINGS[n](), scale=SCALE); print(n, m.triangles(), "triangles", flush=True)
        if "--shots" in sys.argv:
            from preview import shoot
            if n == "SM_WindMachine_Sails": continue
            if n == "SM_WindMachine": m.merge(sails(), np.array(FAN_AT) * SCALE, rot(20, 0, 0), SCALE)
            shoot([(m, (0, 0)), (ground(), (0, 0))], f"/tmp/shots/{n}.png", (0, 0, 1.6), 38, 32, 36, (760, 640), 12, None, 250)
        else: m.export("Estate")
