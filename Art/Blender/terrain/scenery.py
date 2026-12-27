"""Trees, bushes, flowers, rocks, piers, boats and bridges of the miniature world.

    python Art/Blender/terrain/scenery.py
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import Mesh, rot, norm

def ico(levels):
    t = (1 + 5 ** 0.5) / 2
    V = [norm(v) for v in ([-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1])]
    F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
    for _ in range(levels):
        mid, G = {}, []
        def half(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid: mid[k] = len(V); V.append(norm(V[a] + V[b]))
            return mid[k]
        for a, b, c in F:
            x, y, z = half(a, b), half(b, c), half(c, a); G += [[a, x, z], [b, y, x], [c, z, y], [x, y, z]]
        F = G
    return np.array(V), np.array(F)

BLOB, FINE = ico(2), ico(1)

def blob(M, c, size, mat, r, rough=0.09, shape=BLOB, smooth=False):
    """Soft, slightly dented ball with visible facets."""
    V, F = shape; k = 1 + rough * r.normal(0, 1, len(V)).clip(-1.6, 1.6)
    M.add(V * k[:, None] * np.asarray(size) + c, F, mat, None, smooth)

def trunk(M, h, r0, r1, mat, bend=0.0, seg=7):
    z = np.linspace(-0.15, h, 5); M.tube(np.column_stack([bend * np.sin(z / h * 1.6), 0 * z, z]), np.array([1.45, 1.05, 0.95, 0.9, 0.85]) * np.linspace(r0, r1, 5), mat, seg)

def pine(name, seed, h, w, tiers):
    """Stacked skirts with a scalloped hem, as in a toy set."""
    M, r = Mesh(name), np.random.default_rng(seed); trunk(M, h * 0.3, 0.27, 0.22, "ToyBark")
    n = 14
    for i in range(tiers):
        f = i / tiers; z0 = h * (0.17 + 0.62 * f); hh = h * (0.40 - 0.05 * i); w0 = w * (1 - f) ** 0.85 * (1 if i else 1.0)
        a = np.linspace(0, 2 * np.pi, n, endpoint=False) + i * 0.4; hem = 1 + 0.10 * (np.arange(n) % 2 * 2 - 1) + r.normal(0, 0.03, n)
        ring = lambda k, z, dz=0: np.column_stack([np.cos(a) * w0 * k * hem, np.sin(a) * w0 * k * hem, z + dz * (np.arange(n) % 2) + r.normal(0, 0.02, n)])
        under, low, mid = ring(0.35, z0 + 0.35 * hh * 0.5), ring(1.0, z0, 0.12), ring(0.56, z0 + hh * 0.46)
        top = np.array([[r.normal(0, 0.04), r.normal(0, 0.04), z0 + hh]])
        j = np.arange(n); k = (j + 1) % n
        for p, q in ((under, low), (low, mid)): M.add(np.concatenate([p, q]), np.column_stack([j, k, n + k, n + j]), "PineGreen" if i < tiers - 1 else "PineTip")
        M.add(np.concatenate([mid, top]), np.column_stack([j, k, np.full(n, n)]), "PineGreen" if i < tiers - 1 else "PineTip")
    return M

def round_tree(name, seed, h, size, puffs):
    M, r = Mesh(name), np.random.default_rng(seed); trunk(M, h * 0.62, 0.30, 0.20, "ToyBark", 0.12)
    for a in (0.6, 2.9, 4.8): M.tube([[0.05, 0, h * 0.36], [math.cos(a) * size * 0.45, math.sin(a) * size * 0.45, h * 0.56]], [0.12, 0.07], "ToyBark", 5)
    blob(M, (0.05, 0, h * 0.68), (size, size, size * 0.86), "CrownLeaf", r, 0.045)
    for i in range(puffs):
        a = i * 2 * math.pi / puffs + r.normal(0, 0.2); q = size * r.uniform(0.55, 0.72); s = size * r.uniform(0.50, 0.64)
        blob(M, (math.cos(a) * q, math.sin(a) * q, h * 0.60 + r.uniform(-0.15, 0.3)), (s, s, s * 0.85), "CrownLeaf", r, 0.05)
    for a, z in ((0.8, 0.86), (3.6, 0.90)):
        s = size * 0.55; blob(M, (math.cos(a) * size * 0.35, math.sin(a) * size * 0.35, h * z), (s, s, s * 0.8), "CrownLight", r, 0.05)
    return M

def birch():
    M, r = Mesh("SM_Birch"), np.random.default_rng(5); trunk(M, 3.6, 0.15, 0.09, "BirchBark", 0.15)
    for z, a in ((0.6, 0), (1.1, 2.2), (1.7, 4.0), (2.2, 1.0)): M.box((math.cos(a) * 0.13 + 0.06, math.sin(a) * 0.13, z), (0.07, 0.10, 0.05), "SeedBrown", rot(0, 0, math.degrees(a)), 0.01)
    for x, y, z, s in ((0.1, 0, 3.1, 0.95), (0.45, 0.35, 2.55, 0.66), (-0.45, 0.2, 2.7, 0.64), (0.05, -0.5, 2.5, 0.62), (0.15, 0.05, 3.9, 0.62)): blob(M, (x, y, z), (s, s, s * 1.12), "BirchLeaf", r, 0.055)
    return M

def cypress():
    M, r = Mesh("SM_CypressSmall"), np.random.default_rng(6); trunk(M, 0.8, 0.14, 0.12, "ToyBark")
    n = 9; pr = [(0.12, 0.30), (0.52, 0.55), (0.66, 1.2), (0.60, 2.2), (0.42, 3.4), (0.20, 4.4), (0.02, 5.0)]
    P = np.concatenate([np.column_stack([np.cos(t := np.linspace(0, 2 * np.pi, n, endpoint=False) + i * 0.35) * q * (1 + r.normal(0, 0.05, n)), np.sin(t) * q * (1 + r.normal(0, 0.05, n)), np.full(n, z) + r.normal(0, 0.05, n)]) for i, (q, z) in enumerate(pr)])
    j = np.arange(n); k = (j + 1) % n
    for i in range(len(pr) - 1): M.add(P, np.concatenate([np.column_stack([i * n + j, i * n + k, (i + 1) * n + j]), np.column_stack([i * n + k, (i + 1) * n + k, (i + 1) * n + j])]), "CypressGreen")
    return M

def bush(name, seed, berries):
    M, r = Mesh(name), np.random.default_rng(seed)
    for x, y, s in ((0, 0, 0.62), (0.48, 0.12, 0.44), (-0.40, 0.26, 0.46), (0.02, -0.44, 0.42)): blob(M, (x, y, s * 0.62), (s, s, s * 0.86), "BushGreen", r, 0.05, BLOB if s > 0.5 else FINE)
    if berries:
        for _ in range(26):
            d = norm(r.normal(0, 1, 3) * [1, 1, 0.7] + [0, 0, 0.6]); c = np.array([0, 0, 0.38]) + d * [0.72, 0.66, 0.56]
            blob(M, c, 0.075, "PetalPink", r, 0.0, (FINE[0][:12], ico(0)[1]))
    return M

def blade(M, x, y, h, w, a, lean, mat):
    d, s = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0]); b = np.array([x, y, -0.03]); up = np.array([0, 0, 1.0])
    V = [b - s * w, b + s * w, b + d * lean * 0.35 + up * h * 0.55 + s * w * 0.8, b + d * lean * 0.35 + up * h * 0.55 - s * w * 0.8, b + d * lean + up * h]
    M.add(V, [[0, 1, 2, 3]], mat); M.add(V, [[3, 2, 4]], mat)

def flowers(name, seed, petals, count=15):
    M, r = Mesh(name), np.random.default_rng(seed)
    for _ in range(26): a, q = r.uniform(0, 6.283), r.random() ** 0.5 * 0.75; blade(M, math.cos(a) * q, math.sin(a) * q, r.uniform(0.16, 0.34), 0.035, r.uniform(0, 6.283), 0.12, "Tuft")
    for i in range(count):
        a, q = i * 2.4, math.sqrt((i + 0.5) / count) * 0.78; p = np.array([math.cos(a) * q, math.sin(a) * q, r.uniform(0.28, 0.46)]); M.tube([[p[0], p[1], 0], p], 0.014, "Tuft", 4, False)
        s, t = r.uniform(0.10, 0.14), r.uniform(0, 6); tilt = rot(r.normal(0, 14), r.normal(0, 14), 0)
        for k in range(5):
            b = t + k * 1.2566; c = tilt @ np.array([math.cos(b) * s * 0.75, math.sin(b) * s * 0.75, 0]) + p
            V, F = ico(0); M.add((V * [s * 0.62, s * 0.44, s * 0.18]) @ rot(0, -14, math.degrees(b)).T @ tilt.T + c, F, petals[i % len(petals)], None, True)
        V, F = ico(0); M.add(V * s * 0.36 + p + [0, 0, 0.02], F, "PetalYellow" if petals[0] != "PetalYellow" else "SeedBrown", None, True)
    return M

def sunflowers():
    M, r = Mesh("SM_Sunflowers"), np.random.default_rng(14)
    for i in range(6):
        a, q = i * 2.4, 0.18 + 0.12 * i; x, y, h = math.cos(a) * q, math.sin(a) * q, r.uniform(1.15, 1.75); M.tube([[x, y, 0], [x + 0.03, y, h * 0.6], [x + 0.10, y, h]], 0.035, "Tuft", 5)
        for k in range(3): blade(M, x, y, 0.35 + 0.2 * k, 0.10, k * 2.1 + i, 0.34, "Tuft")
        R = rot(0, 62, r.normal(0, 14)); c = np.array([x + 0.14, y, h])
        t = np.linspace(0, 2 * np.pi, 13)[:-1]
        for u in t: V = np.array([[0.13, -0.05, 0], [0.13, 0.05, 0], [0.32, 0, 0.03]]); M.add(V @ rot(0, 0, math.degrees(u)).T @ R.T + c, [[0, 1, 2]], "PetalYellow"); M.add(V @ rot(0, 0, math.degrees(u)).T @ R.T + c, [[2, 1, 0]], "PetalYellow")
        M.lathe([(0.17, -0.03), (0.17, 0.03), (0.10, 0.06), (0, 0.065)], "SeedBrown", 10, c, R)
    return M

def lavender():
    M, r = Mesh("SM_LavenderBed"), np.random.default_rng(15)
    for i in range(3):
        cx, cy = (i - 1) * 0.55, r.normal(0, 0.1); blob(M, (cx, cy, 0.14), (0.30, 0.30, 0.22), "BushGreen", r, 0.06, FINE)
        for k in range(15):
            a, q = k * 2.4, math.sqrt(k / 15) ; d = np.array([math.cos(a) * q * 0.55, math.sin(a) * q * 0.55, 1.0]); b = np.array([cx, cy, 0.18]); t = b + d * r.uniform(0.36, 0.48)
            M.tube([b, t], 0.012, "Tuft", 3, False); M.tube([t - d * 0.12, t - d * 0.03, t + d * 0.10], [0.022, 0.045, 0.012], "PetalLilac", 5)
    return M

def clump():
    M, r = Mesh("SM_GrassClump"), np.random.default_rng(16)
    for k in range(9): a = k * 0.7 + r.normal(0, 0.2); blade(M, math.cos(a) * 0.08, math.sin(a) * 0.08, r.uniform(0.22, 0.42), 0.045, a, r.uniform(0.08, 0.2), "Tuft")
    return M

def rock(name, seed, parts):
    M, r = Mesh(name), np.random.default_rng(seed)
    for x, y, s, h in parts:
        V, F = BLOB; P = V.copy()
        for _ in range(9): d = norm(r.normal(0, 1, 3)); over = P @ d - r.uniform(0.6, 0.8); P -= np.where(over > 0, over, 0)[:, None] * d
        M.add(P * [s, s * 0.85, h] @ rot(0, 0, r.uniform(0, 360)).T + [x, y, h * 0.42], F, "HexStone" if s > 0.4 else "HexStoneCap")
    return M

def stump():
    M = Mesh("SM_Stump"); M.lathe([(0.62, -0.05), (0.44, 0.12), (0.38, 0.45), (0.35, 0.47)], "ToyBark", 10, smooth=False); M.lathe([(0.35, 0.47), (0.22, 0.475), (0, 0.475)], "LandWoodLight", 10)
    M.box((0.08, 0.02, 0.72), (0.05, 0.62, 0.06), "LandWoodLight", rot(52, 0, 20), 0.015); M.box((0.02, -0.02, 0.50), (0.06, 0.24, 0.20), "HexStoneCap", rot(52, 0, 20), 0.02); return M

def logs():
    M = Mesh("SM_LogPile")
    for x, z in ((-0.36, 0.17), (0, 0.17), (0.36, 0.17), (-0.18, 0.47), (0.18, 0.47), (0, 0.77)):
        M.tube([[x, -0.9, z], [x, 0.9, z]], 0.172, "ToyBark", 9, False)
        for s in (-1, 1): M.lathe([(0.168, 0), (0, 0.004)], "LandWoodLight", 9, (x, s * 0.9, z), rot(-90 * s, 0, 0))
    return M

def mushrooms():
    M = Mesh("SM_Mushrooms")
    for x, y, s in ((0, 0, 1), (0.26, 0.10, 0.65), (-0.08, 0.26, 0.5)):
        M.lathe([(0.065 * s, 0), (0.05 * s, 0.24 * s)], "PetalWhite", 8, (x, y, 0)); M.lathe([(0.04 * s, 0.22 * s), (0.20 * s, 0.22 * s), (0.17 * s, 0.33 * s), (0.08 * s, 0.41 * s), (0, 0.42 * s)], "PetalRed", 10, (x, y, 0))
        for k in range(5): a = k * 1.3; M.ball((x + math.cos(a) * 0.125 * s, y + math.sin(a) * 0.125 * s, 0.355 * s), 0.028 * s, "PetalWhite", 6, 4)
    return M

def planks(M, x0, x1, w, z, r, lift=lambda x: 0.0):
    x = x0
    while x < x1 - 0.05:
        d = min(r.uniform(0.30, 0.40), x1 - x); M.box((x + d / 2, r.normal(0, 0.02), z + lift(x + d / 2)), (d - 0.035, w + r.normal(0, 0.05), 0.09), "LandWood" if r.random() < 0.7 else "LandWoodLight", rot(0, 0, r.normal(0, 1)), 0.02); x += d

def pier():
    """Starts at the wall, x = 0, and runs 6.6 m into the water."""
    M, r = Mesh("SM_Pier"), np.random.default_rng(20); planks(M, -0.5, 6.6, 1.7, 0.06, r)
    for s in (-1, 1):
        M.beam((-0.4, s * 0.6, -0.08), (6.5, s * 0.6, -0.08), 0.14, 0.16, "LandWoodDark")
        for x in (1.4, 3.8, 6.3): M.tube([[x, s * 0.88, -2.3], [x, s * 0.88, 0.62 if x > 2 else 0.35]], 0.13, "LandWoodDark", 8)
    M.tube([[3.8, 0.88, 0.5], [5.05, 0.90, 0.26], [6.3, 0.88, 0.5]], 0.035, "Rope", 5); return M

def posts():
    M = Mesh("SM_MooringPosts")
    for x, y, h, t in ((0, 0, 1.0, 5), (0.42, 0.24, 0.62, -7), (-0.16, 0.5, 0.80, 3)): d = rot(t, -t * 0.7, 0) @ [0, 0, 1]; M.tube([d * -1.2 + [x, y, 0], d * h + [x, y, 0]], [0.13, 0.12], "LandWoodDark", 7)
    return M

def boat():
    """Rowing boat, bow to +X, z = 0 is the waterline."""
    M = Mesh("SM_RowBoat"); n = 13; t = np.linspace(-1, 1, n)
    half = 0.78 * np.clip(1 - np.clip(t, 0, 1) ** 2.4, 0, 1) * (0.82 + 0.18 * np.clip(t + 1, 0, 1)); x = t * 1.75; sheer = 0.40 + 0.20 * np.clip(t, 0, 1) ** 2 + 0.06 * np.clip(-t, 0, 1) ** 2
    def shell(k, dz, mat, flip):
        P = np.stack([np.column_stack([x, s * half * k * w, z0 + dz + (sheer - z0) * q]) for s, w, q, z0 in ((-1, 1, 1, -.25), (-1, .72, .35, -.25), (-1, .25, 0, -.25), (1, .25, 0, -.25), (1, .72, .35, -.25), (1, 1, 1, -.25))], 1)
        F = np.array([[i * 6 + j, i * 6 + j + 1, (i + 1) * 6 + j + 1, (i + 1) * 6 + j] for i in range(n - 1) for j in range(5)]); M.add(P.reshape(-1, 3), F if flip else F[:, ::-1], mat); return P
    P = shell(1, 0, "BoatRed", True); Q = shell(0.88, 0.05, "LandWoodLight", False)
    for e in (P,): V = e[0]; M.add(V, np.array([[0, 1, 2, 3, 4, 5]])[:, ::-1], "BoatRed"); M.add(Q[0], np.array([[0, 1, 2, 3, 4, 5]]), "LandWoodLight")
    for s in (0, 5): M.tube(P[:, s] + [0, 0, 0.02], 0.055, "BoatWhite", 6)
    for q in (-0.85, 0.35): M.box((q, 0, 0.26), (0.32, 1.32, 0.07), "LandWood", None, 0.02)
    for s in (-1, 1): M.tube([[0.2, s * 0.25, 0.36], [-1.3, s * 0.55, 0.44]], 0.035, "LandWoodLight", 6); M.box((-1.45, s * 0.58, 0.45), (0.5, 0.17, 0.04), "LandWoodLight", rot(0, 0, s * -11), 0.015)
    return M

def bridge():
    """Spans one river tile along X, from bank to bank."""
    M, r = Mesh("SM_WoodBridge"), np.random.default_rng(22); half = 10.4 + 0.5; lift = lambda x: 1.15 * (1 - (x / half) ** 2)
    planks(M, -half, half, 2.7, 0.06, r, lift); u = np.linspace(-half, half, 25)
    for s in (-1, 1):
        M.tube(np.column_stack([u, np.full(25, s * 1.05), lift(u) - 0.12]), 0.16, "LandWoodDark", 8); M.tube(np.column_stack([u, np.full(25, s * 1.36), lift(u) + 0.98]), 0.075, "LandWood", 7); M.tube(np.column_stack([u, np.full(25, s * 1.36), lift(u) + 0.55]), 0.05, "LandWood", 6)
        for x in np.linspace(-half + 0.25, half - 0.25, 11): M.box((x, s * 1.36, lift(x) + 0.5), (0.16, 0.16, 1.25), "LandWoodDark", None, 0.03)
        for x in (-4.4, 4.4):
            for z in range(6): M.box((x, s * 0.70, -2.0 + z * 0.46), (1.5 - 0.03 * z, 1.36, 0.44), "HexStone" if z % 2 else "HexStoneDark", None, 0.05)
    return M

def reeds():
    M, r = Mesh("SM_ReedClump"), np.random.default_rng(23)
    for k in range(20): a, q = r.uniform(0, 6.283), r.random() ** 0.5 * 0.45; blade(M, math.cos(a) * q, math.sin(a) * q, r.uniform(0.9, 1.5), 0.05, a, r.uniform(0.1, 0.4), "ReedGreen")
    for k in range(5): a, q = k * 1.3, 0.25; x, y, h = math.cos(a) * q, math.sin(a) * q, r.uniform(1.4, 1.8); M.tube([[x, y, 0], [x, y, h]], 0.018, "ReedGreen", 4, False); M.tube([[x, y, h - 0.32], [x, y, h - 0.28], [x, y, h - 0.04], [x, y, h]], [0.03, 0.065, 0.065, 0.02], "SeedBrown", 7)
    return M

def lilies():
    M, r = Mesh("SM_WaterLilies"), np.random.default_rng(24)
    for i in range(7):
        a, q = i * 2.4, 0.42 * math.sqrt(i + 0.3) ; s = r.uniform(0.24, 0.36); t = np.linspace(0.25, 6.03, 11) + r.uniform(0, 6); c = np.array([math.cos(a) * q * 1.5, math.sin(a) * q * 1.5, 0.05])
        V = np.concatenate([[c], np.column_stack([np.cos(t) * s, np.sin(t) * s, np.full(11, 0.012)]) + c]); M.add(V, [[0, k + 1, k + 2] for k in range(10)], "BushGreen")
        if i % 3 == 0:
            for u in range(7): d = rot(0, 0, u * 51.4); M.add(np.array([[0.02, -0.05, 0.02], [0.02, 0.05, 0.02], [0.17, 0, 0.13]]) @ d.T + c, [[0, 1, 2]], "PetalPink"); M.add(np.array([[0.02, -0.05, 0.02], [0.02, 0.05, 0.02], [0.17, 0, 0.13]]) @ d.T + c, [[2, 1, 0]], "PetalWhite")
            M.ball(c + [0, 0, 0.05], 0.045, "PetalYellow", 6, 4)
    return M

def everything():
    yield pine("SM_PineA", 1, 6.4, 1.95, 4); yield pine("SM_PineB", 2, 4.7, 1.55, 3)
    yield round_tree("SM_RoundTreeA", 3, 4.6, 1.45, 5); yield round_tree("SM_RoundTreeB", 4, 3.5, 1.12, 4); yield birch(); yield cypress()
    yield bush("SM_BushA", 7, False); yield bush("SM_BushB", 8, True)
    yield flowers("SM_FlowersRed", 11, ["PetalRed"]); yield flowers("SM_FlowersWhite", 12, ["PetalWhite", "PetalPink"]); yield flowers("SM_FlowersBlue", 13, ["PetalBlue", "PetalLilac"])
    yield sunflowers(); yield lavender(); yield clump()
    yield rock("SM_CuteRockA", 17, [(0, 0, 1.15, 0.95), (1.0, 0.5, 0.55, 0.45), (0.5, -0.9, 0.36, 0.3)]); yield rock("SM_CuteRockB", 18, [(0, 0, 0.48, 0.40), (0.5, 0.2, 0.27, 0.22)])
    yield stump(); yield logs(); yield mushrooms(); yield pier(); yield posts(); yield boat(); yield bridge(); yield reeds(); yield lilies()

if __name__ == "__main__":
    for m in everything(): m.export("Terrain")
