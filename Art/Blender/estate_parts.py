"""Shared parts of the estate buildings and the yard, on top of kit.py and masonry.py.

Buildings are drawn with their front on -X and turned at the end. A Wall frame has u running along the wall
(to the left when you stand in front of it), z up and `out` metres in front of the wall.
"""
import math
import numpy as np
from kit import Mesh, rot, norm, box_uv
from masonry import *
from plants import simple_leaf, frames, vine_leaf, blades

# ------------------------------------------------------------------ walls
def shell(M, hx, hy, eave, mat, ops=None, depth=0.38, base=True, corners=True):
    """Four walls around the origin. ops: side -> openings (left u, bottom, right u, top). Returns the Wall frames."""
    ops = ops or {}
    sides = {"front": ((-hx, hy, 0), (0, -1, 0), (-1, 0, 0), 2 * hy), "back": ((hx, -hy, 0), (0, 1, 0), (1, 0, 0), 2 * hy),
             "left": ((-hx, -hy, 0), (1, 0, 0), (0, -1, 0), 2 * hx), "right": ((hx, hy, 0), (-1, 0, 0), (0, 1, 0), 2 * hx)}
    out = {}
    for s, (o, u, n, w) in sides.items():
        W = out[s] = Wall(M, o, u, n, w, eave, mat, depth, ops.get(s, ()))
        if base:
            gaps = sorted((a, b) for a, c, b, d in ops.get(s, ()) if c < 0.3)
            at = -0.05
            for a, b in gaps + [(w + 0.05, 0)]:
                if a - 0.2 > at: W.box((at + a - 0.2) / 2, 0.2, 0.03, a - 0.2 - at, 0.4, 0.12, "Limestone", 0.03)
                at = b + 0.2
    if corners:
        for sx in (-1, 1):
            for sy in (-1, 1): quoins(M, sx * hx, sy * hy, sx, sy, eave - 0.05)
    return out

def gables(W, eave, rise, mat):
    """Triangles on the left and right walls of a shell whose ridge runs along Y."""
    for s in ("left", "right"):
        w = W[s].w
        W[s].quad([(0, eave), (w, eave), (w / 2, eave + rise)], mat)

def arc(a, spring, b, rise, n=16):
    t = np.linspace(0, math.pi, n + 1)
    return [((a + b) / 2 + math.cos(q) * (b - a) / 2, spring + math.sin(q) * rise) for q in t]

def arch_fill(W, a, spring, b, rise, mat=None, depth=None):
    """Closes the corners above an arch in a rectangular opening that ends at spring + rise."""
    P = arc(a, spring, b, rise); top = spring + rise; d = W.depth if depth is None else depth
    for (u0, z0), (u1, z1) in zip(P, P[1:]):
        W.quad([(u0, z0), (u0, top), (u1, top), (u1, z1)], mat)
        A, B = W.at(u0, z0), W.at(u1, z1); back = -W.n * d
        mid = ((u0 + u1) / 2 - (a + b) / 2, (z0 + z1) / 2 - spring)
        W.face([A, B, B + back, A + back], -(W.u * mid[0] + Z * mid[1]), "Stone")

def arch_stones(W, a, c, b, spring, rise, tall=0.30, proud=0.02, jambs=True, key=True, n=None):
    """Cut stone around an arched opening: long and short jamb blocks, wedge stones and a keystone."""
    if jambs:
        z, k = c, 0
        while z < spring - 0.05:
            h = min(0.34, spring - z)
            for u, s in ((a, -1), (b, 1)):
                w = 0.36 if k % 2 else 0.24
                W.box(u + s * w / 2, z + h / 2, proud - 0.01, w, h - 0.012, 0.09, "Limestone")
            z += h; k += 1
    r, L = (b - a) / 2, math.pi * ((b - a) / 2 + rise) / 2
    n = n or max(5, int(L / 0.30)); n += 1 - n % 2
    for i in range(n):
        q = math.pi * (i + 0.5) / n; nu, nz = norm([math.cos(q) / r, math.sin(q) / rise])
        k = key and i == n // 2; h = tall + (0.12 if k else 0)
        u, z = (a + b) / 2 + math.cos(q) * r + nu * h / 2, spring + math.sin(q) * rise + nz * h / 2
        W.m.box(W.at(u, z, proud + 0.02 * k), (L / n * (1 + h / 2 / max(r, rise)) - 0.012, 0.10, h), "Limestone", W.R @ rot(0, math.degrees(math.atan2(nu, nz)), 0), 0.014)

def arch_window(W, a, c, b, spring, rise, cols=2, rows=3, frame="Paint", sill=True, curtain=False):
    top = spring + rise
    window(W, a, c, b, top, cols, rows, frame, curtain, trim=False)
    arch_fill(W, a, spring, b, rise); arch_stones(W, a, c, b, spring, rise)
    P = arc(a + 0.03, spring, b - 0.03, rise - 0.03, 12); back = -W.depth * 0.62 + 0.025
    for p, q in zip(P, P[1:]):
        W.m.beam(W.at(*p, back), W.at(*q, back), 0.055, 0.06, frame, 0.004)
    W.box((a + b) / 2, spring, back, b - a, 0.05, 0.06, frame, 0.005)
    if sill: W.box((a + b) / 2, c - 0.06, 0.06, b - a + 0.4, 0.13, 0.28, "Limestone", 0.02)

def oculus(W, u, z, r, bars=True, frame="Paint"):
    """Round window laid on the wall: stone ring, dark glass a little back, cross bars."""
    R = W.R @ rot(90, 0, 0) if np.linalg.det(W.R) > 0 else W.R @ rot(-90, 0, 0)
    n = 14
    for i in range(n):
        q = 2 * math.pi * (i + 0.5) / n
        W.m.box(W.at(u + math.cos(q) * (r + 0.12), z + math.sin(q) * (r + 0.12), 0.05), (2 * math.pi * (r + 0.12) / n - 0.01, 0.12, 0.24), "Limestone", W.R @ rot(0, 90 - math.degrees(q), 0), 0.014)
    ring = [W.at(u + math.cos(q) * (r + 0.02), z + math.sin(q) * (r + 0.02), 0.012) for q in np.linspace(0, 2 * math.pi, 25)[:-1]]
    W.face(ring, W.n, "Glass")
    if bars:
        W.box(u, z, 0.03, 0.04, 2 * r, 0.03, frame, 0.004); W.box(u, z, 0.03, 2 * r, 0.04, 0.03, frame, 0.004)

def plank_leaf(M, hinge, R, w, h, mat, side=1, rise=0.0, both=0.0, nails=True):
    """Plank door leaf from its hinge. x runs along the leaf, -y is outside. rise is the height of the quarter arch at the far edge."""
    n = max(3, round(w / 0.17)); s = w / n
    for k in range(n):
        x = (k + 0.5) * s; t = 1 - (x / w) if rise else 0
        H = h + (rise * math.sqrt(max(0, 1 - t * t)) if rise else 0)
        M.box(hinge + R @ np.array([side * x, 0, H / 2 + 0.02]), (s - 0.007, 0.05, H - 0.03), mat, R, 0.006, True)
    for z in (h * 0.16, h * 0.84):
        M.box(hinge + R @ np.array([side * w * 0.5, 0.045, z]), (w * 0.94, 0.04, 0.15), mat, R, 0.008, True)
        M.box(hinge + R @ np.array([side * w * 0.42, -0.031, z]), (w * 0.84, 0.012, 0.06), "Iron", R, 0.003)
        if nails:
            for x in np.linspace(0.1, 0.8, 5): M.ball(hinge + R @ np.array([side * w * x, -0.038, z]), 0.016, "Iron", 6, 4)

def double_door(W, a, b, h, mat, rise=0.0, open_deg=(0, 0), set_back=0.22):
    """Two plank leaves in an opening from a to b. Angles swing them outwards."""
    w = (b - a) / 2 - 0.01
    for u, s, deg in ((a, 1, open_deg[0]), (b, -1, open_deg[1])):
        H = W.at(u + s * 0.01, 0, -set_back if deg == 0 else 0.03)
        # Leaf frame: x to the middle of the door, -y outside.
        F = np.stack([W.u, -W.n, Z], 1)
        plank_leaf(W.m, H, F @ rot(0, 0, -s * deg * (1 if np.linalg.det(F) > 0 else 1)), w, h, mat, s, rise)
        ring = W.at((a + b) / 2 - s * 0.14, h * 0.45, -set_back + 0.05)
        if deg == 0: W.m.tube([ring + W.u * math.cos(q) * 0.06 + Z * math.sin(q) * 0.06 for q in np.linspace(0, 2 * math.pi, 11)], 0.009, "Iron", 5, False)

def room(M, x0, x1, y0, y1, h, wall="Mortar", floor="Mortar", drop=0.03):
    """The inside of a building behind an open door: only faces that look inwards."""
    P = lambda *q: np.array(q, float)
    quads = [(P(x0, y0, 0), P(x1, y0, 0), P(x1, y0, h), P(x0, y0, h), (0, 1, 0)), (P(x0, y1, 0), P(x1, y1, 0), P(x1, y1, h), P(x0, y1, h), (0, -1, 0)),
             (P(x1, y0, 0), P(x1, y1, 0), P(x1, y1, h), P(x1, y0, h), (-1, 0, 0)), (P(x0, y0, h), P(x1, y0, h), P(x1, y1, h), P(x0, y1, h), (0, 0, -1)),
             (P(x0, y0, drop), P(x1, y0, drop), P(x1, y1, drop), P(x0, y1, drop), (0, 0, 1))]
    for a, b, c, d, n in quads:
        F = np.array([[0, 1, 2, 3]]); V = np.array([a, b, c, d])
        if np.dot(np.cross(b - a, c - a), n) < 0: F = F[:, ::-1]
        M.add(V, F, floor if n == (0, 0, 1) else "WoodDark" if n == (0, 0, -1) else wall)

def cornice(M, W, eave, depth=0.2):
    for s in W.values():
        s.box(s.w / 2, eave - 0.27, 0.07, s.w + 0.26, 0.16, depth, "Limestone", 0.03); s.box(s.w / 2, eave - 0.41, 0.035, s.w + 0.14, 0.11, depth * 0.6, "Limestone", 0.02)

def gutters(M, hx, hy, eave, rise, over, gable_over=0.3, sides=(-1, 1), mat="ZincRoof"):
    """Half-round gutters on the long eaves of a roof with its ridge along Y, with a downpipe at one end."""
    X = hx + over; z = eave - over * rise / hx + 0.02
    for s in sides:
        x = s * (X + 0.07); t = np.linspace(math.pi, 2 * math.pi, 8); Y = hy + gable_over
        ring = np.column_stack([np.cos(t) * 0.075, np.sin(t) * 0.075]); n = len(ring)
        for rr, flip in ((1.0, False), (0.88, True)):
            V = np.concatenate([np.column_stack([x + ring[:, 0] * rr, np.full(n, y), z + ring[:, 1] * rr]) for y in (-Y, Y)])
            F = np.array([[i, i + 1, i + 1 + n, i + n] for i in range(n - 1)])
            if face_normals_down(V, F) == flip: F = F[:, ::-1]
            M.add(V, F, mat, None, True)
        for y in np.arange(-Y + 0.3, Y, 0.9): M.box((x, y, z - 0.03), (0.17, 0.02, 0.10), mat, None, 0.0)
        for k in (-1, 1):
            y = k * (hy - 0.28)
            M.tube([[x, y, z - 0.05], [x, y, z - 0.18], [s * (hx + 0.09), y, z - 0.55], [s * (hx + 0.09), y, 0.25], [s * (hx + 0.17), y, 0.12]], 0.045, mat, 9)
            for q in (1.0, 2.6): M.lathe([(0.05, -0.02), (0.058, -0.02), (0.058, 0.02), (0.05, 0.02)], mat, 9, (s * (hx + 0.09), y, q))

def face_normals_down(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    return np.cross(b - a, c - a)[:, 2].mean() < 0

def rafters(M, hx, hy, eave, rise, over, step=0.7, mat="WoodDark"):
    pitch = math.degrees(math.atan2(rise, hx))
    for y in np.arange(-hy + 0.25, hy, step):
        for s in (-1, 1): M.box((s * (hx + over * 0.45), y, eave - over * 0.45 * rise / hx - 0.13), (over * 1.05, 0.09, 0.13), mat, rot(0, s * pitch, 0), 0.01, True)

def barge(M, hx, hy, eave, rise, over, gable_over, mat="WoodDark"):
    """Boards along the sloping edges of both gables."""
    X = hx + over; e = eave - over * rise / hx
    for sy in (-1, 1):
        y = sy * (hy + gable_over + 0.02)
        for s in (-1, 1): M.beam((s * X, y, e - 0.06), (0, y, eave + rise - 0.06), 0.045, 0.24, mat)

# ------------------------------------------------------------------ roofs
SHADES = ("RoofTile", "RoofPale", "RoofRed", "RoofBrown", "RoofGrey", "RoofMoss")

def weathered(M, seed=0, age=0.5, moss=0.3):
    """Gives every clay tile its own shade, in patches like a real old roof. Works on any finished Mesh."""
    r = np.random.default_rng(seed); parts, M.parts = M.parts, []
    if "RoofTile" not in M.mats: M.parts = parts; return M
    clay = M.mats.index("RoofTile")
    ph = r.uniform(0, 6.28, 9)
    for V, F, uv, m, s in parts:
        if m != clay or not s: M.parts.append((V, F, uv, m, s)); continue
        per = 10 if len(F) % 10 == 0 and len(V) == len(F) // 10 * 18 else 12 if len(V) == len(F) // 12 * 21 else 0
        if not per: M.parts.append((V, F, uv, m, s)); continue
        n = len(F) // per; k = len(V) // n; C = V.reshape(n, k, 3).mean(1)
        p = sum(np.sin(C @ d + ph[i]) for i, d in enumerate(np.array([[0.9, 0.5, 1.2], [-0.6, 1.3, 0.7], [1.9, -1.1, 0.4], [0.4, 2.6, -1.7]]))) / 4
        x = r.random(n)
        w = np.column_stack([np.full(n, 1.0), np.full(n, 0.55 + 0.5 * age), np.full(n, 0.55), 0.20 + 1.1 * age * np.clip(p + 0.35, 0, 1),
                             0.9 * age * np.clip(-p + 0.1, 0, 1), 3.0 * moss * np.clip(p - 0.22, 0, 1)])
        w = np.cumsum(w / w.sum(1, keepdims=True), 1); pick = (x[:, None] > w).sum(1)
        for j in range(6):
            keep = np.flatnonzero(pick == j)
            if len(keep) == 0: continue
            f = (keep[:, None] * per + np.arange(per)).ravel(); v = (keep[:, None] * k + np.arange(k)).ravel()
            G = F[f] - np.repeat(keep * k, per)[:, None] + np.repeat(np.arange(len(keep)) * k, per)[:, None]
            M.add(V[v], G, SHADES[j], uv[f], True)
    return M

def verge(M, hx, hy, eave, rise, over, gable_over, seed=0):
    """Row of tiles laid over the sloping gable edges."""
    X = hx + over; e = eave - over * rise / hx
    for sy in (-1, 1):
        for s in (-1, 1): ridge(M, (s * X, sy * (hy + gable_over - 0.06), e + 0.09), (0, sy * (hy + gable_over - 0.06), eave + rise + 0.09), seed + s + 3 * sy, r=0.115)

def roof(M, hx, hy, eave, rise, over=0.45, gable_over=0.3, seed=0, wild=1.0, trim="verge"):
    """Gabled clay roof with its ridge along Y, with rafters, edge tiles and a mortared ridge."""
    X, Y = hx + over, hy + gable_over; e = eave - over * rise / hx; top = eave + rise; L = math.hypot(X, top - e)
    for s in (-1, 1):
        a, b = np.array([s * X, -Y, e]), np.array([s * X, Y, e])
        under(M, [a, b, [0, Y, top], [0, -Y, top]])
        tiled_slope(M, a, [0, 1, 0], norm(np.array([-s * X, 0, top - e])), 2 * Y, L, lambda q, t: t < L - 0.1, seed + s + 1, wild)
    ridge(M, [0, -Y, top + 0.12], [0, Y, top + 0.12], seed, r=0.16)
    if trim == "verge": verge(M, hx, hy, eave, rise, over, gable_over, seed)
    elif trim == "barge": barge(M, hx, hy, eave, rise, over, gable_over)
    rafters(M, hx, hy, eave, rise, over)
    return top

def shed_roof(M, x0, x1, y0, y1, low, high, seed=0, wild=1.0):
    """Single slope of tiles that rises from x0 to x1."""
    L = math.hypot(x1 - x0, high - low); a = np.array([x0, y0, low])
    under(M, [[x0, y0, low], [x0, y1, low], [x1, y1, high], [x1, y0, high]])
    tiled_slope(M, a, [0, 1, 0], norm(np.array([x1 - x0, 0, high - low])), y1 - y0, L, lambda q, t: t < L - 0.05, seed, wild)

def flashing(M, x, y, z, w, d, pitch):
    M.box((x, y, z), (w + 0.16, d + 0.16, 0.05), "Lead", rot(0, pitch, 0), 0.01)

def stack(M, x, y, z0, z1, w=0.62, d=0.95, pots=2, mat="WallHouse"):
    """Chimney with a dripstone and clay pots."""
    M.box((x, y, (z0 + z1) / 2), (w, d, z1 - z0), mat, None, 0.02)
    for z, g, h in ((z1 - 0.35, 0.10, 0.07), (z1 + 0.05, 0.20, 0.13), (z1 + 0.16, 0.06, 0.10)): M.box((x, y, z), (w + g, d + g, h), "Limestone", None, 0.02)
    for k in (np.arange(pots) - (pots - 1) / 2) * 0.42: M.lathe([(0.10, 0), (0.13, 0.05), (0.11, 0.36), (0.14, 0.41), (0.14, 0.44), (0.10, 0.44), (0.09, 0.1), (0, 0.1)], "Clay", 14, (x, y + k, z1 + 0.2))

# ------------------------------------------------------------------ green
def climber(M, W, u0, height, width, n, seed, avoid=(), base=0.0, rose=False):
    """Ivy, or a climbing rose, that grows up from (u0, base) and leaves windows and doors free."""
    r = np.random.default_rng(seed); t = r.random(n) ** 0.72
    spread = width * (0.25 + 0.75 * np.sin(np.pi * np.clip(t * 0.75 + 0.2, 0, 1))) * 0.42
    u = u0 + r.normal(0, 1, n) * spread + 0.4 * np.sin(t * 6 + seed); z = base + t * height * (1 + 0.06 * np.sin(u * 3))
    ok = (u > 0.02) & (u < W.w - 0.02)
    for a, c, b, d in avoid: ok &= ~((u > a + 0.05) & (u < b - 0.05) & (z > c) & (z < d))
    ok &= np.sin(u * 2.3 + seed) + np.sin(z * 2.9 + seed * 2) + r.normal(0, 0.7, n) > -0.75
    u, z = u[ok], z[ok]; n = len(u)
    P = W.o + W.u * u[:, None] + Z * z[:, None] + W.n * r.uniform(0.05, 0.24, n)[:, None]
    y = norm(np.tile(W.n * 0.4 - Z * 0.8, (n, 1)) + r.normal(0, 0.38, (n, 3)))
    q = norm(np.tile(W.n + Z * 0.5, (n, 1)) + r.normal(0, 0.38, (n, 3))); x = norm(np.cross(y, q)); q = np.cross(x, y)
    R = np.stack([x, y, q], -1); V, F, uv = simple_leaf(0.5, 0.07); size = (0.10 if rose else 0.15) * r.uniform(0.6, 1.25, n)
    k = r.random(n) < 0.6
    for sel, mat in ((k, "IvyDark"), (~k, "IvyLight")):
        if sel.any(): M.scatter(V, F, uv, mat, P[sel], R[sel], size[sel])
    if rose:
        for i in r.choice(n, min(n, n // 14), False): blossom(M, P[i] + W.n * 0.06, r, "FlowerWhite" if seed % 2 else "Geranium", 0.055)
    for j in range(5):
        q = np.linspace(0, 1, 9); uu = np.clip(u0 + (j - 2) * width * 0.15 * q + 0.10 * np.sin(q * 7 + j), 0.05, W.w - 0.05)
        M.tube([W.at(a, base + b * height * 0.85, 0.04) for a, b in zip(uu, q)], np.linspace(0.035, 0.006, 9), "Bark", 6, False)

def blossom(M, p, r, mat, size):
    V, F, uv = simple_leaf(0.55, 0.1); a = np.linspace(0, 2 * math.pi, 6)[:-1] + r.uniform(0, 1)
    d = np.column_stack([np.cos(a), np.sin(a), np.full(5, 0.45)]); M.scatter(V, F, uv, mat, np.tile(p, (5, 1)), frames(d, 0.25, r, 5), size)

def flower_bed(M, c, size, r, n=60, flower="Geranium", leaf="IvyLight", height=0.22):
    """A mound of leaves and flowers in a box, pot or bed: c is the middle of the soil, size its (x, y) half size."""
    V, F, uv = simple_leaf(0.55, 0.08); P = np.column_stack([r.uniform(-1, 1, n) * size[0], r.uniform(-1, 1, n) * size[1], r.uniform(0, height, n)]) + c
    d = P - np.asarray(c) + r.normal(0, 0.06, (n, 3)); M.scatter(V, F, uv, leaf, P, frames(d, 0.5, r, n), 0.085 * r.uniform(0.7, 1.3, n))
    for i in range(n // 4):
        p = np.array([r.uniform(-1.1, 1.1) * size[0], r.uniform(-1.1, 1.1) * size[1], height * r.uniform(0.75, 1.3)]) + c
        if flower == "Lavender": M.tube([p - [0, 0, 0.10], p + [0, 0, 0.06]], [0.008, 0.013], flower, 5)
        else: blossom(M, p, r, flower, 0.055)

def window_box(M, W, u, z, w, r, flower="Geranium"):
    W.box(u, z, 0.17, w, 0.17, 0.2, "Clay", 0.015); c = W.at(u, z + 0.07, 0.19); h = abs(W.u) * w * 0.46 + abs(W.n) * 0.09
    flower_bed(M, c, h, r, int(60 * w), flower)

def pot(M, at, s=1.0, r=None, plant="Geranium"):
    r = r or np.random.default_rng(int(abs(at[0] * 97 + at[1] * 31) * 10)); at = np.asarray(at, float)
    M.lathe([(0, 0), (0.19 * s, 0), (0.27 * s, 0.38 * s), (0.31 * s, 0.39 * s), (0.31 * s, 0.47 * s), (0.27 * s, 0.47 * s), (0.25 * s, 0.41 * s), (0, 0.41 * s)], "Clay", 20, at)
    c = at + [0, 0, 0.42 * s]
    if plant == "Olive": small_tree(M, c, 1.5 * s, 0.5 * s, r, "OliveLeaf")
    elif plant == "Box": topiary(M, c + [0, 0, 0.32 * s], 0.36 * s, r)
    else: flower_bed(M, c, (0.22 * s, 0.22 * s), r, 60, plant, height=0.25 * s)

def topiary(M, c, rad, r):
    M.ball(c, rad * 0.9, "IvyDark", 14, 10); n = 500; d = norm(r.normal(0, 1, (n, 3))); V, F, uv = simple_leaf(0.5)
    M.scatter(V, F, uv, "CypressLeaf", c + d * rad * r.uniform(0.86, 1, (n, 1)), frames(d + r.normal(0, 0.4, (n, 3)), 0.5, r, n), 0.055)

def small_tree(M, c, h, rad, r, leaf="OliveLeaf", n=900):
    c = np.asarray(c, float); top = c + [0, 0, h * 0.62]
    M.tube([c, c + [0.03, 0.02, h * 0.3], top], [0.035, 0.028, 0.018], "Bark", 7, False)
    for a in np.linspace(0, 6.28, 7)[:-1]: M.tube([top - [0, 0, 0.15], top + [math.cos(a) * rad * 0.5, math.sin(a) * rad * 0.5, rad * 0.45]], [0.014, 0.005], "Bark", 5, False)
    d = norm(r.normal(0, 1, (n, 3))); P = top + [0, 0, rad * 0.35] + d * rad * (r.random((n, 1)) ** 0.4) * [1, 1, 0.85] * (1 + 0.2 * np.sin(d[:, :1] * 7))
    V, F, uv = simple_leaf(0.2, 0.03); M.scatter(V, F, uv, leaf, P, frames(d + r.normal(0, 0.7, (n, 3)), 0.6, r, n), 0.10 * r.uniform(0.7, 1.3, n))

def weeds(M, pts, r, n=16, h=0.3, dry=0.35):
    for p in pts: blades(M, "GrassGold" if r.random() < dry else "GrassBlade", n, 0.16, h * r.uniform(0.5, 1.2), 0.005, r, centre=p)

def around(hx, hy, step, r, gap=0.1, skip=lambda x, y: False):
    """Points along the foot of a building, for weeds."""
    out = []
    for y in np.arange(-hy, hy, step): out += [(-hx - gap - r.uniform(0, .15), y + r.uniform(0, step)), (hx + gap + r.uniform(0, .15), y + r.uniform(0, step))]
    for x in np.arange(-hx, hx, step): out += [(x + r.uniform(0, step), -hy - gap - r.uniform(0, .15)), (x + r.uniform(0, step), hy + gap + r.uniform(0, .15))]
    return [p for p in out if r.random() < 0.7 and not skip(*p)]

# ------------------------------------------------------------------ yard details
def paving(M, x0, x1, y0, y1, r, mat="Limestone", z=0.05, size=0.62):
    """Worn flagstones with open joints."""
    M.box(((x0 + x1) / 2, (y0 + y1) / 2, z / 2 - 0.04), (x1 - x0, y1 - y0, z + 0.02), "Mortar")
    x = x0
    while x < x1 - 0.05:
        w = min(size * r.uniform(0.75, 1.15), x1 - x); w = x1 - x if x1 - x - w < 0.2 else w; y = y0
        while y < y1 - 0.05:
            d = min(size * r.uniform(0.8, 1.8), y1 - y); d = y1 - y if y1 - y - d < 0.25 else d
            M.box((x + w / 2, y + d / 2, z / 2 + r.normal(0, 0.004)), (w - 0.022, d - 0.022, z), mat, rot(r.normal(0, .3), r.normal(0, .3), 0), 0.012); y += d
        x += w

def lettering(M, W, text, u, z, size, mat="Lettering", out=0.03):
    """Raised letters on a wall. Text reads against u, because u runs to the left."""
    import bpy
    c = bpy.data.curves.new("t", "FONT"); c.body = text; c.size = size * 1.4; c.align_x = "CENTER"; c.extrude = 0.012; c.resolution_u = 3
    o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o)
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles()
    V = np.array([v.co[:] for v in me.vertices]); F = np.array([t.vertices[:] for t in me.loop_triangles])
    bpy.data.objects.remove(o); bpy.data.curves.remove(c)
    P = W.at(u, z, out) - np.outer(V[:, 0], W.u) + np.outer(V[:, 1], Z) + np.outer(V[:, 2], W.n)
    # The letters are drawn in a right-handed frame, the wall may not be.
    M.add(P, F if np.dot(np.cross(-W.u, Z), W.n) > 0 else F[:, ::-1], mat)

def string_lights(M, a, b, sag=0.35, n=10):
    a, b = np.asarray(a, float), np.asarray(b, float); t = np.linspace(0, 1, 2 * n + 1)
    P = a + (b - a) * t[:, None] - Z * (sag * 4 * t * (1 - t))[:, None]; M.tube(P, 0.006, "Rubber", 4, False)
    for p in P[1::2]: M.cyl(p, p - [0, 0, 0.05], 0.014, 0.014, "Iron", 6); M.ball(p - [0, 0, 0.085], (0.032, 0.032, 0.042), "Lamp", 8, 6)

def turned(name, T, deg):
    return Mesh(name).merge(T, (0, 0, 0), rot(0, 0, deg))
