"""The hexagonal tiles: grass, ploughed bed, stone edge, beach, pebble paths and fences.

    python Art/Blender/terrain/hexes.py

Sizes are those of Source/WineYard/Core/WineLand.h. Pieces that belong to a side of a tile are modelled in the tile's
own space for the side that faces +X, so the game places them on the middle of the tile and turns them by 30 + 60 * side.
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import Mesh, rot, norm

R, A, WATER = 12.0, 12.0 * math.sqrt(3) / 2, -1.0
T30 = math.tan(math.pi / 6)

def hexring(radius, z, turn=0.0):
    a = np.radians(60 * np.arange(6) + turn)
    return np.column_stack([np.cos(a) * radius, np.sin(a) * radius, np.full(6, z)])

def rings(M, list_of_rings, mats, smooth=False, cap=None):
    """Skin over rings that run from the outside bottom to the inside top."""
    for lo, hi, mat in zip(list_of_rings, list_of_rings[1:], mats):
        n = len(lo); V = np.concatenate([lo, hi]); F = np.array([[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)])
        M.add(V, F, mat, None, smooth)
    if cap:
        r = list_of_rings[-1]; n = len(r); V = np.concatenate([r, r.mean(0)[None]])
        M.add(V, np.array([[i, (i + 1) % n, n] for i in range(n)]), cap)
    return M

def bumps(x, y, s=0.0):
    return np.sin(x * 0.55 + s) * np.cos(y * 0.62 - s * 2) + 0.6 * np.sin(x * 1.13 - y * 0.87 + s * 3)

def grass(name, mat, seed, swell):
    """Top of a tile. The border is flat, so tiles join without a seam; the middle is a soft lawn."""
    M = Mesh(name); n = 12; V, ids = [], {}
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            if abs(i + j) > n: continue
            x, y = R / n * (i + j * 0.5), R / n * j * math.sqrt(3) / 2
            edge = 1 - max(abs(i), abs(j), abs(i + j)) / n
            ids[i, j] = len(V); V.append([x, y, swell * bumps(x, y, seed) * min(edge * 4, 1)])
    F = []
    for (i, j) in ids:
        a, b, c, d = (i, j), (i + 1, j), (i, j + 1), (i + 1, j - 1)
        if b in ids and c in ids: F.append([ids[a], ids[b], ids[c]])
        if b in ids and d in ids: F.append([ids[a], ids[d], ids[b]])
    V = np.array(V); F = np.array(F)
    c, s = 1, 0
    M.add(V, F, mat, None, True)
    # Earth below, seen only while a tile rises out of the water.
    lo, hi = hexring(R, -2.2), hexring(R, 0.0)
    return rings(M, [lo, hi], ["HexSoil"])

def field():
    """Ploughed bed with six ridges along X at y = -6.5, -3.9 ... 6.5. Vines grow on the ridges."""
    M = Mesh("SM_HexField"); rad = 9.75; half = rad * math.sqrt(3) / 2
    reach = lambda y: rad - abs(y) * T30                   # half length of the bed at y
    ys = np.linspace(-half, half, 79); r = np.random.default_rng(3)
    prof = lambda y: 0.07 + 0.27 * (0.5 + 0.5 * math.cos((y - 1.3) * 2 * math.pi / 2.6)) ** 0.8
    n = 45; P = []
    for y in ys:
        x = np.linspace(-1, 1, n) * reach(y); side = np.minimum((1 - np.abs(np.linspace(-1, 1, n))) * reach(y), half - abs(y))
        z = prof(y) * np.clip(side / 0.55, 0, 1) ** 0.6 + 0.022 * bumps(x * 4.1, y * 3.7) * np.clip(side / 0.6, 0, 1) - 0.03
        P.append(np.column_stack([x, np.full(n, y), z]))
    P = np.array(P).reshape(-1, 3)
    F = np.array([[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(len(ys) - 1) for j in range(n - 1)])
    low = np.array([prof(ys[f[0] // n] + 0.13) < 0.15 for f in F])
    M.add(P, F[~low], "HexSoil", None, True); M.add(P, F[low], "HexFurrow", None, True)
    for _ in range(70):                                     # clods
        y = r.uniform(-half + 0.5, half - 0.5); x = r.uniform(-1, 1) * (reach(y) - 0.5); s = r.uniform(0.06, 0.15)
        M.box((x, y, prof(y) - 0.01), (s, s * r.uniform(0.7, 1.1), s * 0.8), "HexSoil", rot(*r.uniform(0, 90, 3)), s * 0.25)
    return M

def block(M, a, b, z0, z1, inner, outer, mat, r, gap=0.02):
    """Stone in the wall between y = a and b; its ends follow the corners of the tile."""
    j = lambda: r.normal(0, 0.014)
    ends = []
    for y, s in ((a + gap, 1), (b - gap, -1)):
        ends.append([(inner, y), (outer + j(), y)])
    (p0, p1), (q0, q1) = ends; bev = 0.035
    V = []
    for z, e in ((z0 + gap, 0), (z1 - gap - bev, 0), (z1 - gap, bev)):
        V += [[p0[0], p0[1] + e, z], [p1[0] - e, p1[1] + e, z], [q1[0] - e, q1[1] - e, z], [q0[0], q0[1] - e, z]]
    F = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [4, 5, 9, 8], [5, 6, 10, 9], [6, 7, 11, 10], [8, 9, 10, 11]]
    M.add(np.array(V), np.array(F), mat)

def wall():
    """Stone edge below the grass, for a side with water in front of it."""
    M, r = Mesh("SM_HexWall"), np.random.default_rng(5); half = R / 2
    M.add([[A - 0.02, -half, -2.0], [A - 0.02, half, -2.0], [A - 0.02, half, -0.1], [A - 0.02, -half, -0.1]], [[0, 1, 2, 3]], "HexStoneDark")
    z = -1.75
    for k, h in enumerate((0.42, 0.40, 0.38, 0.36)):
        y = -half
        while y < half - 0.05:
            w = r.uniform(0.7, 1.35)
            if half - y - w < 0.5: w = half - y
            block(M, y, y + w, z, z + h, A - 0.2, A + 0.10 + 0.02 * (3 - k), "HexStoneDark" if r.random() < 0.3 else "HexStone", r)
            y += w
        z += h
    y = -half - 0.1                                         # pale cap that the grass meets
    n = 9; step = (R + 0.2) / n
    for i in range(n):
        block(M, y + i * step, y + (i + 1) * step, -0.20, 0.13, A - 0.34, A + 0.20, "HexStoneCap", r, 0.012)
    return M

def corner():
    M = Mesh("SM_HexWallCorner")                            # on the corner towards +X
    M.box((R - 0.05, 0, -0.95), (0.62, 0.62, 2.0), "HexStone", None, 0.06); M.box((R - 0.05, 0, 0.10), (0.80, 0.80, 0.26), "HexStoneCap", None, 0.06)
    return M

SAND = [(-0.2, -0.50), (0.9, -0.60), (1.9, -0.84), (2.5, -0.985), (3.2, -1.16), (4.6, -1.55), (6.2, -2.4)]      # metres from the wall, height
def beach(is_corner):
    """Sand from the wall into the water. The corner piece fills the 60 degrees between two sides."""
    M = Mesh("SM_HexBeachCorner" if is_corner else "SM_HexBeach"); n = 9 if is_corner else 25
    P = []
    for d, z in SAND:
        if is_corner:
            a = np.radians(np.linspace(-30, 30, n)); w = np.sin((a / a[-1] + 1) * np.pi / 2) ** 2 * min(max(d, 0) / 2, 1)
            q = max(d, 0) + 0.0 + 0.22 * w; P.append(np.column_stack([R + np.cos(a) * q, np.sin(a) * q, np.full(n, z)]))
        else:
            y = np.linspace(-R / 2, R / 2, n); w = np.sin((y / R + 0.5) * np.pi) ** 2 * min(max(d, 0) / 2, 1)
            P.append(np.column_stack([A + d + w * (0.35 * np.sin(y * 0.9 + 1) + 0.18 * np.sin(y * 2.1)), y, z + 0.03 * w * np.sin(y * 1.7 + d)]))
    P = np.array(P).reshape(-1, 3); k = len(SAND)
    F = np.array([[i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1] for i in range(k - 1) for j in range(n - 1)])
    band = F[:, 0] // n
    if is_corner: F, band = F[band > 0], band[band > 0]
    M.add(P, F[band < 2], "HexSand", None, True); M.add(P, F[band >= 2], "HexSandWet", None, True)
    return M

def pebble(M, x, y, s, r, mat=None):
    """Flat rounded stone, a little sunk into the grass."""
    n = 7; a = np.linspace(0, 2 * np.pi, n, endpoint=False) + r.uniform(0, 1); q = s * r.uniform(0.82, 1.12, n); e = r.uniform(0.7, 1)
    t = r.uniform(0, np.pi); c, d = math.cos(t), math.sin(t)
    base = np.column_stack([np.cos(a) * q, np.sin(a) * q * e]); base = base @ np.array([[c, d], [-d, c]])
    lo, mid, hi = (np.column_stack([base * k + [x, y], np.full(n, z)]) for k, z in ((1.0, -0.05), (0.97, 0.045), (0.70, 0.085)))
    m = mat or ("PebbleGrey" if r.random() < 0.25 else "Pebble")
    return rings(M, [lo, mid, hi], [m, m], True, m)

def path():
    """Pebbles along the side that two tiles share, 1.5 m wide. They stop short of the corner, where path_end() lies."""
    M, r = Mesh("SM_HexPath"), np.random.default_rng(8)
    for i in range(2400):
        x, y = r.uniform(-0.72, 0.72), r.uniform(-R / 2 + 0.7, R / 2 - 0.7); s = r.uniform(0.13, 0.27)
        if all(math.hypot(x - p, y - q) > (s + t) * 0.95 for p, q, t in path.done): path.done.append((x, y, s)); pebble(M, x + A, y, s, r)
    return M
path.done = []

def path_end():
    """Round place where paths meet, on the corner towards +X."""
    M, r = Mesh("SM_HexPathEnd"), np.random.default_rng(9); done = []
    for i in range(900):
        a, q = r.uniform(0, 6.283), 0.95 * math.sqrt(r.random()); x, y, s = q * math.cos(a), q * math.sin(a), r.uniform(0.13, 0.27)
        if all(math.hypot(x - p, y - w) > (s + t) * 0.95 for p, w, t in done): done.append((x, y, s)); pebble(M, x + R, y, s, r)
    return M

def fence(gate):
    """Low wooden fence just inside a side, open for 2.8 m in the middle, or closed."""
    M, r = Mesh("SM_HexFenceOpen" if gate else "SM_HexFence"), np.random.default_rng(10)
    x = A - 1.15; half = R / 2 - 1.15 * T30 - 0.05
    spans = [(-half, -1.4), (1.4, half)] if gate else [(-half, half)]
    for a, b in spans:
        n = max(2, round((b - a) / 1.75)); ys = np.linspace(a, b, n + 1)
        for y in ys:
            M.box((x, y, 0.42), (0.17, 0.17, 1.02), "ToyWoodDark", rot(r.normal(0, 2), r.normal(0, 2), r.normal(0, 4)), 0.03)
        for y0, y1 in zip(ys, ys[1:]):
            for z in (0.40, 0.74):
                M.beam((x + 0.02, y0 - 0.12, z + r.normal(0, 0.025)), (x + 0.02, y1 + 0.12, z + r.normal(0, 0.025)), 0.13, 0.07, "ToyWood", 0.02)
    if gate:
        for s in (-1, 1): M.box((x, s * 1.4, 0.55), (0.22, 0.22, 1.3), "ToyWoodDark", None, 0.04); M.box((x, s * 1.4, 1.23), (0.30, 0.30, 0.08), "ToyWood", None, 0.03)
    return M

def everything():
    yield grass("SM_HexGrass", "HexGrass", 1.0, 0.025); yield grass("SM_HexWild", "HexGrassWild", 2.0, 0.07)
    yield field(); yield wall(); yield corner(); yield beach(False); yield beach(True); yield path(); yield path_end(); yield fence(False); yield fence(True)

if __name__ == "__main__":
    for m in everything(): m.export("Terrain")
