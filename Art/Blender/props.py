"""Machines, tools, courtyard dressing and people."""
import sys, math
import numpy as np
from kit import Mesh, rot, norm, render
from estate import barrel, bottle, steel_tank, cafe_table
from masonry import quoins
from plants import blades

def wheel(M, at, r, w, rim="PaintRed", lugs=0, spokes=0):
    """Wheel with its axle along Y."""
    R = rot(90, 0, 0); T = Mesh("w")
    T.lathe([(r * 0.62, -w / 2), (r * 0.94, -w / 2), (r, -w * 0.32), (r, w * 0.32), (r * 0.94, w / 2), (r * 0.62, w / 2)], "Rubber", 32)
    if spokes:
        T = Mesh("w"); T.lathe([(r * 0.86, -w / 2), (r, -w / 2), (r, w / 2), (r * 0.86, w / 2), (r * 0.86, -w / 2)], "WoodGrey", 28, smooth=False); T.lathe([(r, -w / 2), (r * 1.03, -w / 2), (r * 1.03, w / 2), (r, w / 2)], "Rust", 28, smooth=False)
        for k in range(spokes): a = k * 2 * math.pi / spokes; T.beam((0, 0, 0), (math.cos(a) * r * 0.88, math.sin(a) * r * 0.88, 0), 0.04, 0.05, "WoodGrey")
        T.lathe([(0, -w), (0.09, -w), (0.11, 0), (0.09, w), (0, w)], "WoodGrey", 14)
    else:
        T.lathe([(r * 0.62, -w * 0.4), (r * 0.58, -w * 0.1), (r * 0.2, -w * 0.05), (r * 0.18, -w * 0.3), (0, -w * 0.3)][::-1], rim, 28, smooth=False); T.lathe([(0, w * 0.3), (r * 0.18, w * 0.3), (r * 0.2, w * 0.05), (r * 0.58, w * 0.1), (r * 0.62, w * 0.4)][::-1], rim, 28, smooth=False)
    for k in range(lugs):
        a = k * 2 * math.pi / lugs
        for s in (-1, 1): T.box((math.cos(a + s * 0.03) * r * 1.0, math.sin(a + s * 0.03) * r * 1.0, s * w * 0.22), (0.05, 0.05, w * 0.55), "Rubber", rot(0, 0, math.degrees(a)) @ rot(s * 32, 0, 0), 0.006)
    return M.merge(T, at, R)

def tractor(name, paint, modern):
    """Narrow vineyard tractor, about 2.9 m long, nose towards +X."""
    M = Mesh(name)
    for s in (-1, 1): wheel(M, (-0.75, s * 0.52, 0.62), 0.62, 0.32, "PaintCream" if not modern else "Paint", 22); wheel(M, (1.0, s * 0.45, 0.38 if not modern else 0.45), 0.38 if not modern else 0.45, 0.19 if not modern else 0.26, "PaintCream" if not modern else "Paint", 0 if not modern else 20)
    M.box((0.1, 0, 0.72), (1.9, 0.34, 0.34), "Iron", None, 0.03)
    M.cyl((-0.75, -0.5, 0.62), (-0.75, 0.5, 0.62), 0.09, 0.09, "Iron", 12); M.cyl((1.0, -0.42, 0.42), (1.0, 0.42, 0.42), 0.05, 0.05, "Iron", 10)
    if modern:
        M.box((0.78, 0, 1.12), (1.15, 0.62, 0.52), paint, rot(0, 5, 0), 0.10); M.box((1.36, 0, 1.05), (0.04, 0.46, 0.34), "Iron", None, 0.01)
        for s in (-1, 1): M.box((1.37, s * 0.2, 1.23), (0.05, 0.13, 0.07), "Lamp", None, 0.01)
        M.box((-0.45, 0, 1.02), (1.2, 0.86, 0.22), paint, None, 0.05)
        for x in (-1.0, 0.12):
            for s in (-1, 1): M.beam((x, s * 0.44, 1.1), (x * 0.92, s * 0.40, 2.12), 0.055, 0.055, "Iron")
        M.box((-0.42, 0, 2.17), (1.3, 0.96, 0.09), paint, None, 0.04)
        for s in (-1, 1): M.box((-0.44, s * 0.43, 1.62), (1.0, 0.012, 0.9), "Glass", rot(s * 2.4, 0, 0))
        for x in (-0.96, 0.10): M.box((x, 0, 1.62), (0.012, 0.8, 0.9), "Glass", rot(0, -3 if x > 0 else 3, 0))
        for s in (-1, 1): M.box((-0.75, s * 0.56, 1.30), (0.9, 0.36, 0.05), paint, None, 0.02); M.ball((-0.2, s * 0.42, 2.27), 0.05, "Lamp", 8, 6)
        M.tube([[0.35, 0.36, 1.2], [0.35, 0.36, 2.0]], 0.035, "Steel", 10)
    else:
        n = 14; a = np.linspace(-0.1, np.pi + 0.1, n)
        prof = np.column_stack([np.cos(a) * 0.27, np.sin(a) * 0.20 + 1.12]); prof = np.concatenate([[[0.25, 0.82]], prof, [[-0.25, 0.82]]])
        V = np.concatenate([np.column_stack([np.full(len(prof), x), prof]) for x in (0.05, 1.28)]); k = len(prof)
        M.add(V, [[i, i + 1, i + 1 + k, i + k] for i in range(k - 1)], paint, None, True); M.add(V[k:], [list(range(k))], paint); M.add(V[:k], [list(range(k))[::-1]], paint)
        for i in range(7): M.box((1.29, 0, 0.88 + i * 0.05), (0.02, 0.36, 0.022), "Iron")
        for s in (-1, 1): M.lathe([(0, 0), (0.05, 0), (0.09, 0.09), (0.09, 0.11), (0, 0.11)], "Steel", 14, (1.18, s * 0.36, 1.12), rot(0, 90, 0)); M.lathe([(0, 0.111), (0.082, 0.111)][::-1], "Lamp", 14, (1.18, s * 0.36, 1.12), rot(0, 90, 0))
        M.tube([[0.75, 0.12, 1.25], [0.75, 0.12, 1.85], [0.72, 0.12, 1.92]], 0.03, "Rust", 8)
        q = np.radians(np.linspace(20, 150, 9))
        for s in (-1, 1):
            o = np.array([[-0.75 + math.cos(t) * 0.72, s * y, 0.62 + math.sin(t) * 0.72] for t in q for y in (0.36, 0.72)])
            f = np.array([[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(8)]); M.add(o, f, paint, None, True); M.add(o - [0, 0, 0.012], f[:, ::-1], paint, None, True)
    M.tube([[0.15, 0, 1.12 + 0.12 * modern], [-0.16, 0, 1.38]], 0.018, "Iron", 6); d = rot(0, -38, 0)
    M.tube([np.array([-0.17, 0, 1.39]) + d @ [math.cos(t) * 0.17, math.sin(t) * 0.17, 0] for t in np.linspace(0, 2 * math.pi, 20)], 0.013, "Iron", 6, False)
    M.box((-0.62, 0, 1.10), (0.40, 0.42, 0.08), "Leather", None, 0.03); M.box((-0.82, 0, 1.30), (0.07, 0.40, 0.36), "Leather", rot(0, -10, 0), 0.03)
    # Cultivator behind it
    M.box((-1.45, 0, 0.55), (0.08, 1.3, 0.08), "PaintBlue", None, 0.01); M.beam((-1.0, 0, 0.6), (-1.45, 0, 0.55), 0.08, 0.08, "PaintBlue")
    for y in np.linspace(-0.6, 0.6, 5): M.tube([[-1.45, y, 0.52], [-1.62, y, 0.36], [-1.52, y, 0.12], [-1.38, y, 0.02]], 0.018, "Rust", 6)
    return M

def press(name, grade):
    M = Mesh(name)
    if grade < 2:                                            # basket press
        w = "WoodGrey" if grade == 0 else "Oak"; iron = "Rust" if grade == 0 else "PaintRed"
        M.lathe([(0, 0.30), (0.78, 0.30), (0.86, 0.34), (0.86, 0.48), (0.80, 0.48), (0.78, 0.38), (0, 0.38)], iron, 32)
        for a in range(3): t = a * 2.094; M.box((math.cos(t) * 0.62, math.sin(t) * 0.62, 0.15), (0.13, 0.13, 0.32), iron, rot(0, 0, math.degrees(t)), 0.02)
        for k in range(34): t = k * 2 * math.pi / 34; M.box((math.cos(t) * 0.60, math.sin(t) * 0.60, 0.90), (0.035, 0.085, 1.0), w, rot(0, 0, math.degrees(t)), 0.006, True)
        for z in (0.55, 0.9, 1.25): M.lathe([(0.62, z - 0.03), (0.635, z - 0.03), (0.635, z + 0.03), (0.62, z + 0.03)], iron, 34, smooth=False)
        M.cyl((0, 0, 0.35), (0, 0, 2.15), 0.045, 0.045, "Steel" if grade else "Rust", 12); M.lathe([(0, 1.05), (0.56, 1.05), (0.56, 1.12), (0, 1.12)], w, 24, smooth=False)
        M.box((0, 0, 1.22), (0.9, 0.18, 0.18), w, None, 0.02, True); M.box((0, 0, 1.36), (0.18, 0.8, 0.14), w, None, 0.02, True); M.lathe([(0, 1.45), (0.17, 1.45), (0.14, 1.66), (0, 1.66)], iron, 16)
        M.tube([[0.1, 0, 1.58], [1.45, 0.25, 1.62]], 0.024, "Steel" if grade else "Rust", 8); M.box((-0.92, 0, 0.36), (0.22, 0.14, 0.04), iron, rot(0, -14, 0))
        barrel(M, (-1.25, 0, 0.18), None, 0.42, w)
    else:                                                    # horizontal press
        M.lathe([(0, -1.4), (0.5, -1.38), (0.75, -1.2), (0.78, -1.1), (0.78, 1.1), (0.75, 1.2), (0.5, 1.38), (0, 1.4)], "Steel", 40, (0, 0, 1.35), rot(90, 0, 0))
        for y in (-0.9, -0.3, 0.3, 0.9): M.lathe([(0.78, y - 0.03), (0.80, y - 0.03), (0.80, y + 0.03), (0.78, y + 0.03)], "Steel", 40, (0, 0, 1.35), rot(90, 0, 0), False)
        for y in (-1.45, 1.45): M.box((0, y, 0.85), (1.2, 0.12, 1.7), "Paint" if grade > 2 else "PaintBlue", None, 0.03)
        M.box((0, 0, 0.42), (1.3, 2.7, 0.10), "Steel", rot(0, 3, 0), 0.02); M.box((-0.72, 1.45, 1.3), (0.2, 0.4, 0.55), "Iron", None, 0.02); M.box((-0.83, 1.45, 1.4), (0.01, 0.26, 0.16), "Lamp")
        for x in (-0.5, 0.5):
            for y in (-1.45, 1.45): M.ball((x, y, 0.06), 0.07, "Rubber", 8, 6)
    return M

def bottling():
    M = Mesh("SM_BottlingLine"); M.box((0, 0, 0.85), (0.35, 3.6, 0.08), "Steel", None, 0.01)
    for y in (-1.6, 0, 1.6):
        for x in (-0.13, 0.13): M.box((x, y, 0.42), (0.05, 0.05, 0.84), "Steel")
    M.box((0, 0.2, 1.35), (0.8, 0.9, 0.95), "Steel", None, 0.04); M.box((-0.41, 0.2, 1.4), (0.01, 0.7, 0.6), "Glass"); M.box((0, -0.9, 1.25), (0.5, 0.5, 0.7), "PaintBlue", None, 0.04)
    for k in range(9): bottle(M, (0, 0.8 + k * 0.11, 0.89))
    for k in range(4): bottle(M, (0, -1.7 + k * 0.12, 0.89))
    return M

def crate(name, fill):
    M = Mesh(name)
    for z in (0.06, 0.155, 0.25):
        for s in (-1, 1): M.box((0, s * 0.19, z), (0.60, 0.014, 0.075), "Wood", None, 0.003, True); M.box((s * 0.295, 0, z), (0.014, 0.37, 0.075), "Wood", None, 0.003, True)
    for x in (-0.28, 0.28):
        for s in (-1, 1): M.box((x, s * 0.175, 0.15), (0.03, 0.03, 0.29), "Wood", None, 0.003, True)
    for k in range(4): M.box((0, -0.14 + k * 0.093, 0.012), (0.58, 0.08, 0.012), "Wood", None, 0.002, True)
    if fill:
        r = np.random.default_rng(3); n = 620; T = Mesh("b").ball((0, 0, 0), 1, "GrapeRed", 7, 5); V, F, uv, _, _ = T.parts[0]
        P = np.column_stack([r.uniform(-0.27, 0.27, n), r.uniform(-0.16, 0.16, n), r.uniform(0.16, 0.29, n)]); P[:, 2] += 0.035 * np.cos(P[:, 0] * 8) * np.cos(P[:, 1] * 12)
        M.scatter(V, F, uv, "GrapeRed", P, np.broadcast_to(np.eye(3), (n, 3, 3)), r.uniform(0.011, 0.016, n), True)
    return M

def cart():
    M = Mesh("SM_Cart")
    for s in (-1, 1): wheel(M, (0, s * 0.78, 0.55), 0.55, 0.07, spokes=12); M.beam((-1.1, s * 0.42, 0.72), (2.5, s * 0.36, 0.45), 0.08, 0.1, "WoodGrey")
    M.cyl((0, -0.78, 0.55), (0, 0.78, 0.55), 0.04, 0.04, "Rust", 8)
    for k in range(8): M.box((-1.0 + k * 0.29, 0, 0.80), (0.27, 1.2, 0.035), "Planks", None, 0.005, True)
    for s in (-1, 1):
        for z in (0.95, 1.15): M.box((0.02, s * 0.6, z), (2.3, 0.03, 0.16), "Planks", None, 0.005, True)
        for x in (-1.0, 0, 1.05): M.box((x, s * 0.63, 1.0), (0.06, 0.04, 0.5), "WoodGrey", None, 0.005, True)
    for x, y in ((-0.5, -0.2), (0.35, 0.15)): barrel(M, (x, y, 1.18), rot(90, 0, 20), 0.95, "WoodGrey")
    return M

def wheelbarrow():
    M = Mesh("SM_Wheelbarrow"); wheel(M, (0.72, 0, 0.2), 0.2, 0.08, "Rust")
    V = [[-0.35, -0.28, 0.5], [0.45, -0.22, 0.42], [0.45, 0.22, 0.42], [-0.35, 0.28, 0.5], [-0.5, -0.36, 0.78], [0.75, -0.33, 0.72], [0.75, 0.33, 0.72], [-0.5, 0.36, 0.78]]
    F = np.array([[0, 3, 2, 1], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]); M.add(V, F, "Rust"); M.add(V, F[:, ::-1], "Rust")
    for s in (-1, 1): M.tube([[0.72, s * 0.07, 0.2], [0.3, s * 0.18, 0.4], [-0.5, s * 0.26, 0.5], [-1.0, s * 0.28, 0.66]], 0.018, "WoodGrey", 7); M.tube([[-0.3, s * 0.24, 0.47], [-0.38, s * 0.26, 0.0]], 0.016, "Rust", 6)
    return M

def well():
    M = Mesh("SM_Well"); r = np.random.default_rng(1)
    for i in range(5):
        for k in range(16): a = (k + (i % 2) * 0.5) * 2 * math.pi / 16; M.box((math.cos(a) * 0.85, math.sin(a) * 0.85, 0.09 + i * 0.18), (0.26, 0.325, 0.17), "Limestone", rot(0, 0, math.degrees(a) + r.normal(0, 1.5)), 0.022)
    M.lathe([(0.70, 0.90), (1.04, 0.90), (1.05, 0.93), (1.04, 1.0), (0.70, 1.0), (0.70, 0.90)], "Limestone", 32); M.lathe([(0.72, 0.5), (0, 0.5)], "Water", 24)
    for s in (-1, 1): M.beam((0, s * 0.9, 0.95), (0, s * 0.9, 2.3), 0.13, 0.13, "WoodDark")
    M.cyl((0, -0.88, 1.75), (0, 0.88, 1.75), 0.09, 0.09, "Wood", 14); M.tube([[0, 0, 1.75], [0.08, 0, 1.25]], 0.012, "Straw", 5); M.lathe([(0, 0), (0.12, 0), (0.15, 0.26), (0.14, 0.26), (0.11, 0.03), (0, 0.03)], "Wood", 14, (0.08, 0, 1.0))
    M.tube([[0, 1.0, 1.75], [0, 1.15, 1.75], [0.22, 1.15, 1.6], [0.22, 1.32, 1.6]], 0.014, "Iron", 6)
    from masonry import gable_roof
    T = Mesh("t"); gable_roof(T, 0.85, 1.15, 2.25, 0.62, 0.15, 5, 1.5); return M.merge(T)

def stone_wall():
    M = Mesh("SM_StoneWall"); r = np.random.default_rng(6); M.box((0, 0, 0.42), (5.0, 0.42, 1.05), "WallRustic", None, 0.02)
    x = -2.5
    while x < 2.45: w = min(r.uniform(0.35, 0.7), 2.5 - x); M.box((x + w / 2, 0, 1.0 + r.uniform(0, 0.03)), (w - 0.015, 0.54, 0.14), "Limestone", rot(r.normal(0, 1.5), 0, 0), 0.03); x += w
    return M

def gate():
    M = Mesh("SM_Gate")
    for s in (-1, 1):
        for i in range(8): M.box((0, s * 2.9, 0.17 + i * 0.34), (0.72, 0.72, 0.33), "Limestone", None, 0.03)
        M.box((0, s * 2.9, 2.80), (0.95, 0.95, 0.15), "Limestone", None, 0.04); M.ball((0, s * 2.9, 3.12), 0.27, "Limestone", 20, 14)
        h = np.array([0, s * 2.5, 0]); d = rot(0, 0, s * 72) @ np.array([0, -s, 0])      # both leaves stand open
        for z in (0.2, 1.1, 1.75): M.tube([h + [0, 0, z], h + d * 2.3 + [0, 0, z]], 0.02, "Iron", 6)
        for k in range(17):
            p = h + d * (0.05 + k * 0.14); top = 1.8 + 0.45 * (1 - (k / 16)) ** 1.5; M.tube([p + [0, 0, 0.12], p + [0, 0, top]], 0.011, "Iron", 5); M.lathe([(0, 0), (0.025, 0.02), (0, 0.12)], "Iron", 6, p + [0, 0, top])
    return M

def fence():
    M = Mesh("SM_Fence"); r = np.random.default_rng(3)
    for x in (-2.5, 0): M.tube([[x, 0, -0.2], [x + r.normal(0, .02), r.normal(0, .02), 1.05]], 0.055, "WoodGrey", 7)
    for z in (0.45, 0.85): M.tube([[-2.5, 0.05, z + r.normal(0, .03)], [0, 0.06, z], [2.5, 0.05, z + r.normal(0, .03)]], 0.04, "WoodGrey", 6)
    return M

def sign():
    M = Mesh("SM_SaleSign")
    for s in (-1, 1): M.beam((0, s * 0.75, -0.2), (0, s * 0.75, 2.0), 0.09, 0.09, "WoodGrey")
    for k in range(3): M.box((-0.06, 0, 1.25 + k * 0.27), (0.035, 1.9, 0.26), "Paint", None, 0.006)
    return M

def yard_corner():
    """Logs, a bench, an old sink and flower pots: small things that make the yard lived in."""
    M = Mesh("SM_Logs"); r = np.random.default_rng(9)
    for i in range(6):
        for k in range(13 - i % 2): c = np.array([0, -1.7 + k * 0.28 + (i % 2) * 0.14, 0.14 + i * 0.235]); R = r.uniform(0.10, 0.14); M.tube([c - [0.45, 0, 0], c + [0.45 + r.normal(0, .02), 0, 0]], R, "BarkTree", 9, False); [M.disc([c + [s * 0.45, math.cos(a) * R, math.sin(a) * R] for a in np.linspace(0, 6.283, 10)[:-1]], "Straw", s < 0) for s in (-1, 1)]
    B = Mesh("SM_Bench"); B.box((0, 0, 0.46), (0.42, 1.7, 0.07), "Limestone", None, 0.02)
    for s in (-1, 1): B.box((0, s * 0.62, 0.21), (0.34, 0.2, 0.42), "Limestone", None, 0.03)
    P = Mesh("SM_Pots")
    for i, (x, y, s) in enumerate(((0, 0, 1), (0.5, 0.35, 0.7), (-0.1, 0.72, 0.8), (0.55, -0.35, 0.55))):
        P.lathe([(0, 0), (0.2 * s, 0), (0.28 * s, 0.4 * s), (0.31 * s, 0.4 * s), (0.31 * s, 0.47 * s), (0.25 * s, 0.47 * s), (0, 0.4 * s)], "Clay", 18, (x, y, 0)); blades(P, "OliveLeaf" if i % 2 else "BrambleLeaf", 90, 0.18 * s, 0.4 * s, 0.012, r, 0.8, (x, y)); 
        q = P.parts[-2:]; [p[0].__iadd__([0, 0, 0.42 * s]) for p in q]
    return M, B, P

def van():
    """Corrugated delivery van of the kind every French village once had. Nose towards +X."""
    M = Mesh("SM_Van")
    for s in (-1, 1): wheel(M, (1.25, s * 0.78, 0.34), 0.34, 0.17, "PaintCream"); wheel(M, (-1.25, s * 0.78, 0.34), 0.34, 0.17, "PaintCream")
    def shell(xs, prof, mat):
        k = len(prof[0]); V = np.concatenate([np.column_stack([np.full(k, x), p]) for x, p in zip(xs, prof)]); n = len(xs)
        M.add(V, [[i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j] for i in range(n - 1) for j in range(k - 1)], mat, None, True); M.add(V[-k:], [list(range(k))], mat); M.add(V[:k], [list(range(k))[::-1]], mat)
    def arch(w, h, z0, q=0.0):
        a = np.linspace(0, np.pi, 13); return np.concatenate([[[w, z0]], np.column_stack([np.cos(a) * w, h - 0.28 + np.sin(a) * 0.28]), [[-w, z0]]]) * [1 + q, 1]
    xs = np.linspace(-1.95, 0.7, 107); shell(xs, [arch(0.90, 2.15, 0.42, 0.008 * math.sin(i * math.pi / 2)) for i in range(107)], "PaintCream")
    shell([0.7, 1.15, 1.5, 1.85, 2.0], [arch(0.89, 2.10, 0.42), arch(0.86, 1.98, 0.42), arch(0.82, 1.50, 0.42), arch(0.74, 1.22, 0.42), arch(0.62, 1.02, 0.46)], "PaintCream")
    M.box((1.36, 0, 1.66), (0.02, 1.25, 0.46), "Glass", rot(0, -32, 0)); 
    for s in (-1, 1):
        M.box((0.86, s * 0.89, 1.55), (0.62, 0.02, 0.42), "Glass"); M.box((0.9, s * 0.90, 1.0), (0.9, 0.015, 0.02), "Iron"); M.lathe([(0, 0), (0.05, 0), (0.10, 0.08), (0.10, 0.1), (0, 0.11)], "Steel", 16, (1.92, s * 0.5, 0.95), rot(0, 90, 0)); M.lathe([(0, 0.112), (0.09, 0.105)][::-1], "Lamp", 16, (1.92, s * 0.5, 0.95), rot(0, 90, 0))
    for k in range(8): M.box((2.0, 0, 0.62 + k * 0.045), (0.03, 0.7, 0.018), "Steel")
    M.box((2.08, 0, 0.42), (0.08, 1.6, 0.10), "Steel", None, 0.02); M.box((-2.0, 0, 0.42), (0.08, 1.7, 0.10), "Steel", None, 0.02)
    for s in (-1, 1): M.box((-1.96, s * 0.42, 1.75), (0.02, 0.5, 0.35), "Glass"); M.box((-1.97, s * 0.8, 0.8), (0.02, 0.09, 0.14), "PaintRed")
    M.box((0, 0, 0.45), (3.8, 1.5, 0.1), "Iron")
    return M

# ------------------------------------------------------------------ people, in parts that the game moves
def limb(name, pts, rad, mat, seg=12):
    return Mesh(name).tube(pts, rad, mat, seg)
def people():
    """Joints sit at each part's origin; the body looks towards +X. Adult of 1.75 m."""
    T = Mesh("SM_Body_Torso"); r = 16
    rings = [(0.00, 0.115, 0.165), (0.10, 0.115, 0.155), (0.24, 0.115, 0.165), (0.38, 0.125, 0.195), (0.47, 0.110, 0.200), (0.52, 0.075, 0.120), (0.56, 0.052, 0.056)]
    a = np.linspace(0, 2 * np.pi, r, endpoint=False)
    V = np.concatenate([np.column_stack([np.cos(a) * rx, np.sin(a) * ry, np.full(r, z)]) for z, rx, ry in rings])
    F = [[i * r + j, i * r + (j + 1) % r, (i + 1) * r + (j + 1) % r, (i + 1) * r + j] for i in range(len(rings) - 1) for j in range(r)]
    T.add(V, F, "Fabric", None, True); T.lathe([(0.118, -0.02), (0.12, 0.02)], "Leather", 16, R=np.diag([1, 1.38, 1])); T.tube([[0, 0, 0.54], [0.012, 0, 0.64]], [0.05, 0.047], "Skin", 12)
    for s in (-1, 1): T.tube([[0.105, s * 0.07, 0.02], [0.135, s * 0.09, 0.30], [0.05, s * 0.11, 0.50], [-0.08, s * 0.09, 0.44], [-0.125, s * 0.04, 0.02]], 0.014, "Leather", 5)
    yield T
    P = Mesh("SM_Body_Hips"); P.ball((0, 0, -0.03), (0.125, 0.170, 0.125), "Denim", 16, 10); yield P
    H = Mesh("SM_Body_Head"); H.ball((0.015, 0, 0.115), (0.092, 0.075, 0.118), "Skin", 20, 14); H.ball((0.045, 0, 0.055), (0.058, 0.050, 0.055), "Skin", 14, 10); H.ball((0.108, 0, 0.105), (0.018, 0.014, 0.026), "Skin", 8, 6)
    H.ball((-0.012, 0, 0.140), (0.092, 0.083, 0.108), "Hair", 18, 12)
    for s in (-1, 1): H.ball((0.0, s * 0.078, 0.105), (0.018, 0.012, 0.03), "Skin", 8, 6); H.ball((0.092, s * 0.030, 0.128), (0.010, 0.012, 0.008), "Hair", 6, 5)
    yield H
    S = Mesh("SM_Body_HatStraw"); S.lathe([(0.235, 0.165), (0.24, 0.172), (0.17, 0.182), (0.100, 0.178), (0.098, 0.25), (0.075, 0.285), (0, 0.292)], "Straw", 28); S.lathe([(0.095, 0.17), (0.17, 0.176), (0.235, 0.165)][::-1], "Straw", 28); S.lathe([(0.102, 0.18), (0.102, 0.205)], "Leather", 28); yield S
    C = Mesh("SM_Body_Cap"); C.ball((0.0, 0, 0.17), (0.115, 0.10, 0.075), "Fabric", 18, 10, rot(0, 8, 0)); C.ball((0.10, 0, 0.165), (0.065, 0.07, 0.014), "Fabric", 14, 6, rot(0, 12, 0)); yield C
    U = Mesh("SM_Body_UpperArm"); U.ball((0, 0, 0), 0.058, "Fabric", 12, 8); U.tube([[0, 0, 0], [0, 0, -0.14], [0, 0, -0.27]], [0.054, 0.047, 0.044], "Fabric", 12); yield U
    L = Mesh("SM_Body_LowerArm"); L.ball((0, 0, 0), 0.041, "Skin", 10, 8); L.tube([[0, 0, 0], [0, 0, -0.08], [0, 0, -0.24]], [0.040, 0.041, 0.027], "Skin", 12); L.tube([[0, 0, 0.02], [0, 0, -0.06]], [0.047, 0.05], "Fabric", 12); L.ball((0.008, 0, -0.29), (0.038, 0.020, 0.055), "Skin", 10, 8); L.ball((0.035, 0.0, -0.27), (0.014, 0.013, 0.032), "Skin", 8, 6, rot(0, -30, 0)); yield L
    G = Mesh("SM_Body_UpperLeg"); G.ball((0, 0, 0), (0.083, 0.083, 0.085), "Denim", 14, 8); G.tube([[0, 0, 0], [0, 0, -0.2], [0, 0, -0.42]], [0.083, 0.073, 0.058], "Denim", 14); yield G
    K = Mesh("SM_Body_LowerLeg"); K.ball((0, 0, 0), 0.058, "Denim", 12, 8); K.tube([[0, 0, 0], [-0.012, 0, -0.12], [0, 0, -0.30]], [0.057, 0.060, 0.052], "Denim", 14); K.tube([[0, 0, -0.22], [0, 0, -0.42]], [0.060, 0.052], "Rubber", 12); K.ball((0.045, 0, -0.405), (0.125, 0.05, 0.045), "Rubber", 14, 8); yield K
    # Tools, held in the right hand with the grip at the origin
    O = Mesh("SM_Tool_Hoe"); O.tube([[0, 0, 0.5], [0, 0, -0.75]], 0.014, "Wood", 7); O.box((0.07, 0, -0.76), (0.17, 0.13, 0.008), "Rust", rot(0, 20, 0)); yield O
    N = Mesh("SM_Tool_Can"); N.lathe([(0, 0), (0.11, 0), (0.11, 0.24), (0.07, 0.28), (0, 0.28)], "Steel", 20, (0.05, 0, -0.36)); N.tube([[0.14, 0, -0.30], [0.30, 0, -0.16], [0.42, 0, -0.05]], [0.022, 0.016, 0.013], "Steel", 8); N.lathe([(0.012, 0), (0.05, 0.05), (0, 0.055)], "Brass", 12, (0.42, 0, -0.05), rot(0, 50, 0)); N.tube([[0.0, 0, -0.10], [0.0, 0, 0.0], [0.09, 0, 0.0], [0.12, 0, -0.10]], 0.009, "Steel", 6); yield N
    B = Mesh("SM_Tool_Basket"); B.lathe([(0, 0), (0.15, 0), (0.21, 0.24), (0.225, 0.25), (0.20, 0.25), (0.14, 0.03), (0, 0.03)], "Straw", 22, (0.12, 0, -0.34)); B.tube([[0.12 + math.cos(t) * 0.2, 0, -0.10 + math.sin(t) * 0.14] for t in np.linspace(0, math.pi, 10)], 0.011, "Straw", 6)
    q = np.random.default_rng(1); T2 = Mesh("b").ball((0, 0, 0), 1, "GrapeRed", 7, 5); V, F, uv, _, _ = T2.parts[0]; n = 260; a = q.uniform(0, 6.28, n); d = np.sqrt(q.random(n)) * 0.17
    B.scatter(V, F, uv, "GrapeRed", np.column_stack([0.12 + np.cos(a) * d, np.sin(a) * d, -0.13 + 0.03 * np.cos(d * 9) + q.uniform(-.02, .02, n)]), np.broadcast_to(np.eye(3), (n, 3, 3)), 0.016, True); yield B
    X = Mesh("SM_Tool_Shears"); X.tube([[0, 0.01, 0.02], [0, -0.004, -0.10], [0.01, 0.0, -0.17]], 0.007, "PaintRed", 6); X.tube([[0, -0.01, 0.02], [0, 0.004, -0.10], [0.0, 0.0, -0.17]], 0.007, "PaintRed", 6); yield X

def everything():
    yield tractor("SM_Tractor_Old", "PaintRed", False); yield tractor("SM_Tractor_New", "PaintGreen", True)
    yield press("SM_Press_Old", 0); yield press("SM_Press_Restored", 1); yield press("SM_Press_Hydraulic", 2)
    yield bottling(); yield crate("SM_Crate", False); yield crate("SM_Crate_Grapes", True); yield barrel(Mesh("SM_Barrel"), (0, 0, 0.45))
    T = Mesh("SM_Tank"); steel_tank(T, (0, 0, 0)); yield T
    yield cart(); yield wheelbarrow(); yield well(); yield stone_wall(); yield gate(); yield fence(); yield sign(); yield van(); yield from yard_corner(); yield from people()
    yield Mesh("SM_AxisCheck").box((1.5, 1, 0.5), (3, 2, 1), "Stone")

def figure():
    p = {m.name[8:]: m for m in people() if m.name.startswith("SM_Body")}; M = Mesh("man"); hip = np.array([0, 0, 0.90])
    M.merge(p["Torso"], hip); M.merge(p["Hips"], hip); M.merge(p["Head"], hip + [0.01, 0, 0.62]); M.merge(p["HatStraw"], hip + [0.01, 0, 0.62])
    for s in (-1, 1):
        a = hip + [0, s * 0.225, 0.45]; R = rot(0, -20 * s, 0); M.merge(p["UpperArm"], a, R); b = a + R @ [0, 0, -0.27]; M.merge(p["LowerArm"], b, rot(0, -40 - 20 * s, 0))
        a = hip + [0, s * 0.09, -0.03]; R = rot(0, 18 * s, 0); M.merge(p["UpperLeg"], a, R); b = a + R @ [0, 0, -0.42]; M.merge(p["LowerLeg"], b, rot(0, 18 * s + 10, 0))
    return M

if __name__ == "__main__":
    if "--preview" in sys.argv:
        x, y = 0, 0
        for m in list(everything())[:-1]:
            if "Body" in m.name: continue
            lo, hi = np.min([p[0].min(0) for p in m.parts], 0), np.max([p[0].max(0) for p in m.parts], 0)
            M = Mesh("x"); M.merge(m, (x, y - lo[1], 0)); M.build(); y += hi[1] - lo[1] + 0.6
            if y > 13: y = 0; x -= 5
        for k in range(3): M = Mesh("m"); M.merge(figure(), (-14.5, 3 + k * 1.2, 0), rot(0, 0, 150 + 40 * k)); M.build()
        Mesh("gnd").add([[-60, -60, 0], [60, -60, 0], [60, 60, 0], [-60, 60, 0]], [[0, 1, 2, 3]], "Ground").build()
        render([], "/tmp/props.png", (-7, 6.5, 0.5), 24, 0, 34, size=(1500, 1000), samples=16)
    else:
        for m in everything(): m.export()
