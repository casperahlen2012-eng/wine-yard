"""Parts of old French buildings: walls with real openings, tiled roofs, windows, shutters."""
import math
import numpy as np
from kit import Mesh, rot, norm, box_uv

Z = np.array([0, 0, 1.0])

class Wall:
    """A flat wall. u runs along it, z goes up, n points outside."""
    def __init__(self, m, origin, u, n, width, height, mat, depth=0.32, openings=()):
        self.m, self.o, self.u, self.n, self.w, self.h = m, np.asarray(origin, float), np.asarray(u, float), np.asarray(n, float), width, height
        self.mat, self.depth, self.R = mat, depth, np.stack([self.u, self.n, Z], 1)
        us = sorted({0, width, *[q for o in openings for q in (o[0], o[2])]}); zs = sorted({0, height, *[q for o in openings for q in (o[1], o[3])]})
        for a, b in zip(us, us[1:]):
            for c, d in zip(zs, zs[1:]):
                if not any(o[0] <= a and b <= o[2] and o[1] <= c and d <= o[3] for o in openings):
                    self.quad([(a, c), (b, c), (b, d), (a, d)])
        for a, c, b, d in openings:
            for p, q, inside in (((a, c), (b, c), Z), ((a, d), (b, d), -Z), ((a, c), (a, d), self.u), ((b, c), (b, d), -self.u)):
                P, Q = self.at(*p), self.at(*q); back = -self.n * depth
                self.face([P, Q, Q + back, P + back], inside, "Stone")
    def at(self, u, z, out=0.0):
        return self.o + self.u * u + Z * z + self.n * out
    def face(self, V, facing, mat):
        V = np.array(V)
        F = np.array([list(range(len(V)))])
        n = np.cross(V[1] - V[0], V[2] - V[0])
        if np.dot(n, facing) < 0: F = F[:, ::-1]
        self.m.add(V, F, mat)
    def quad(self, pts, mat=None, out=0.0):
        self.face([self.at(*p, out) for p in pts], self.n, mat or self.mat)
    def box(self, u, z, out, w, h, d, mat, bevel=0.012, grain=False, turn=0.0):
        """Block centred on (u, z), its middle `out` metres in front of the wall. turn swings it around Z."""
        self.m.box(self.at(u, z, out), (w, d, h), mat, self.R @ rot(0, 0, turn), bevel, grain)

def surround(W, a, c, b, d, arch=0.0, r=None, sill=True):
    """Cut stone around an opening, in alternating long and short blocks."""
    z, k = c, 0
    while z < d - 0.05:
        h = min(0.34, d - z)
        for u, s in ((a, -1), (b, 1)):
            w = 0.34 if k % 2 else 0.22
            W.box(u + s * w / 2, z + h / 2, 0.012, w, h - 0.012, 0.09, "Limestone")
        z += h; k += 1
    n = max(3, int((b - a + 0.5) / 0.3)); n += 1 - n % 2
    for i in range(n):                                   # flat arch with a keystone
        t = (i + 0.5) / n; w = (b - a + 0.44) / n
        key = i == n // 2
        W.box(a - 0.22 + (b - a + 0.44) * t, d + 0.15 + (0.04 if key else 0) + arch * math.sin(math.pi * t), 0.02 + 0.02 * key, w - 0.01, 0.30 + 0.08 * key, 0.11, "Limestone")
    if sill:
        W.box((a + b) / 2, c - 0.06, 0.06, b - a + 0.34, 0.12, 0.26, "Limestone", 0.02)

def window(W, a, c, b, d, cols=2, rows=3, frame="Paint", curtain=True, trim=True):
    if trim: surround(W, a, c, b, d)
    back = -W.depth * 0.62
    W.quad([(a, c), (b, c), (b, d), (a, d)], "Interior", -W.depth)
    if curtain:
        w = (b - a) * 0.24
        for s, u in ((1, a), (-1, b)):
            for i in range(4): W.box(u + s * w * (i + 0.5) / 4, (c + d) / 2, back - 0.05 - 0.02 * (i % 2), w / 4 + 0.01, d - c, 0.02, "Curtain", 0.004)
    W.quad([(a, c), (b, c), (b, d), (a, d)], "Glass", back)
    t = 0.055
    for u in (a + t / 2, b - t / 2, (a + b) / 2): W.box(u, (c + d) / 2, back + 0.02, t * (1.2 if u == (a + b) / 2 else 1), d - c, 0.06, frame, 0.006)
    for z in (c + t / 2, d - t / 2): W.box((a + b) / 2, z, back + 0.02, b - a, t, 0.06, frame, 0.006)
    for i in range(1, rows): W.box((a + b) / 2, c + (d - c) * i / rows, back + 0.015, b - a, 0.022, 0.035, frame, 0.004)
    for i in range(1, cols):
        for s in (0, 1): W.box(a + (b - a) * (s + i / cols) / 2, (c + d) / 2, back + 0.015, 0.022, d - c, 0.035, frame, 0.004)

def shutter(M, W, u, c, d, w, side, mat="Shutter", swing=8, slats=True, drop=0.0):
    """One louvred shutter leaf hinged at u, folded open against the wall. side -1 lies left of the hinge."""
    R0 = W.R @ rot(0, 0, side * swing)
    hinge = W.at(u, c, 0.075)
    tilt = rot(0, drop, 0)
    def b(x, z, sx, sz, sy=0.04, R=None, y=0.0):
        L = np.array([side * x, y, z]) @ tilt.T
        M.box(hinge + R0 @ L, (sx, sy, sz), mat, R0 @ tilt if R is None else R0 @ tilt @ R, 0.005, True)
    h = d - c
    for x in (0.045, w - 0.045): b(x, h / 2, 0.08, h)
    for z in (0.06, h * 0.5, h - 0.06): b(w / 2, z, w - 0.16, 0.10)
    if slats:
        n = int(h / 0.075)
        for i in range(n):
            z = 0.11 + (h - 0.22) * (i + 0.5) / n
            if abs(z - h / 2) > 0.07: b(w / 2, z, w - 0.17, 0.062, 0.010, rot(35, 0, 0))
    else:
        for i in range(4): b(0.09 + (w - 0.18) * (i + 0.5) / 4, h / 2, (w - 0.18) / 4 - 0.006, h - 0.02, 0.025)
    for z in (h * 0.14, h * 0.86): M.box(hinge + R0 @ np.array([side * w * 0.35, 0.026, z]), (w * 0.7, 0.008, 0.035), "Iron", R0, 0.002)

def door(W, a, d, b, leaves=2, mat="Shutter", glazed=True, trim=True, plank=False):
    if trim: surround(W, a, 0, b, d, sill=False)
    back = -W.depth * 0.6
    W.quad([(a, 0), (b, 0), (b, d), (a, d)], mat, back - 0.03)
    w = (b - a) / leaves
    for i in range(leaves):
        u = a + w * (i + 0.5)
        if plank:
            n = max(4, int(w / 0.17))
            for k in range(n): W.box(a + w * i + w * (k + 0.5) / n, d / 2, back, w / n - 0.008, d - 0.02, 0.045, mat, 0.006, True)
            for z in (0.35, d - 0.4): W.box(u, z, back + 0.035, w * 0.9, 0.09, 0.02, "Iron", 0.004)
        else:
            for s in (-1, 1): W.box(u + s * (w / 2 - 0.06), d / 2, back, 0.11, d, 0.06, mat, 0.008, True)
            for z in (0.12, d * 0.42, d - 0.07): W.box(u, z, back, w - 0.2, 0.16, 0.06, mat, 0.008, True)
            W.box(u, d * 0.24, back + 0.005, w - 0.34, d * 0.24, 0.05, mat, 0.02, True)
            if glazed: W.quad([(u - w / 2 + .1, d * .46), (u + w / 2 - .1, d * .46), (u + w / 2 - .1, d - .12), (u - w / 2 + .1, d - .12)], "Glass", back + 0.005)
    W.m.ball(W.at((a + b) / 2 + 0.07, d * 0.43, back + 0.07), 0.028, "Brass", 8, 6)

def quoins(M, x, y, sx, sy, height, base=0.0):
    """Corner stones; sx and sy point away from the building."""
    z, k = base, 0
    while z < height - 0.05:
        h = min(0.40, height - z); a, b = (0.62, 0.36) if k % 2 else (0.36, 0.62)
        M.box((x - sx * (a / 2 - 0.03), y - sy * (b / 2 - 0.03), z + h / 2), (a, b, h - 0.014), "Limestone", None, 0.018)
        z += h; k += 1

# ------------------------------------------------------------------ roofs
def tile_shape(r=0.095, L=0.46, thick=0.014, seg=5, taper=0.82):
    """Half-round clay tile along +Y, rising towards +Y."""
    a = np.linspace(0, np.pi, seg + 1)
    ring = lambda q, y, z: np.column_stack([np.cos(a) * q, np.full(seg + 1, y), np.sin(a) * q + z])
    V = np.concatenate([ring(r, 0, 0), ring(r * taper, L, 0), ring(r - thick, 0, 0)])
    n = seg + 1
    F = [[i, i + n, i + n + 1, i + 1] for i in range(seg)] + [[i, i + 1, i + 1 + 2 * n, i + 2 * n] for i in range(seg)]
    F = np.array(F)
    UV = np.stack([np.stack([a[F % n] * r, V[F][..., 1]], -1)], 0)[0]
    return V, F, UV

def tiled_slope(M, p0, u, up, width, length, inside=None, seed=0, wild=1.0, gap=0.215, mat="RoofTile"):
    """Cover a roof plane. p0 is the eave corner, u runs along the eave, up goes to the ridge.
    inside(a, b) says whether a tile at a metres along and b metres up belongs to the roof."""
    r = np.random.default_rng(seed); u, up = np.asarray(u, float), np.asarray(up, float); n = norm(np.cross(u, up)); n = n if n[2] > 0 else -n
    step = 0.345
    A, B = np.meshgrid((np.arange(int(width / gap)) + 0.5) * width / int(width / gap), np.arange(int(length / step) + 1) * step - 0.06)
    A, B = A.ravel(), B.ravel()
    k = np.ones(len(A), bool) if inside is None else inside(A, B + 0.2)
    A, B = A[k], B[k]
    V, F, uv = tile_shape()
    x = u if np.dot(np.cross(u, up), n) > 0 else -u
    base = np.stack([x, up, n], 1)
    for off, flip, lift in ((0, False, 0.035), (gap / 2, True, 0.075)):
        N = len(A)
        turn = r.normal(0, 0.020 * wild, N); tip = -0.045 + r.normal(0, 0.012 * wild, N)
        c, s = np.cos(turn), np.sin(turn)
        Rz = np.zeros((N, 3, 3)); Rz[:, 0, 0] = c; Rz[:, 0, 1] = -s; Rz[:, 1, 0] = s; Rz[:, 1, 1] = c; Rz[:, 2, 2] = 1
        Rx = np.zeros((N, 3, 3)); Rx[:, 0, 0] = 1; Rx[:, 1, 1] = np.cos(tip); Rx[:, 1, 2] = -np.sin(tip); Rx[:, 2, 1] = np.sin(tip); Rx[:, 2, 2] = np.cos(tip)
        Q = np.einsum("nij,njk->nik", Rz, Rx)
        VV, FF, UU = V, F, uv
        if flip:
            VV = V * [1, 1, -1]; FF = F.copy(); UU = uv.copy(); FF[len(F) // 2:] = FF[len(F) // 2:, ::-1]; UU[len(F) // 2:] = UU[len(F) // 2:, ::-1]
            VV = VV[:, :] + [0, 0, 0]
        P = np.asarray(p0, float) + (A + off)[:, None] * u + (B + r.normal(0, 0.012 * wild, N))[:, None] * up + n * (0.045 if not flip else lift + 0.01)
        if flip: P = P - n * 0.02
        R = np.einsum("ij,njk->nik", base, Q)
        sub = Mesh("s").scatter(VV, FF, UU + 0, mat, P, R, None, True)
        W, G, U, _, _ = sub.parts[0]
        jump = np.repeat(r.random((N, 1, 2)) * 60, len(F), 0)          # every tile gets its own piece of clay
        M.add(W, G, mat, U + jump, True)

def ridge(M, a, b, seed=0, mat="RoofTile", r=0.14):
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); d = (b - a) / L
    n = max(1, int(L / 0.36)); rng = np.random.default_rng(seed)
    V, F, uv = tile_shape(r, 0.44, 0.018, 6, 0.9)
    x = norm(np.cross(d, Z)); z = np.cross(x, d)
    for i in range(n):
        M.add(V @ np.stack([x, d, z], 1).T + a + d * L * i / n + z * rng.normal(0, 0.006) - z * 0.02, F, mat, uv + rng.random(2) * 60, True)

def under(M, pts, mat="WoodDark", thick=0.07):
    """Solid roof plane under the tiles, visible from both sides."""
    P = np.array(pts, float); n = norm(np.cross(P[1] - P[0], P[2] - P[0])); n = n if n[2] > 0 else -n
    F = np.array([list(range(len(P)))])
    up = np.dot(np.cross(P[1] - P[0], P[2] - P[0]), n) > 0
    M.add(P, F if up else F[:, ::-1], mat); M.add(P - n * thick, F[:, ::-1] if up else F, mat)
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        q = np.array([a, b, b - n * thick, a - n * thick]); out = np.cross(b - a, n) * (1 if up else -1)
        G = np.array([[0, 1, 2, 3]]); M.add(q, G if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), out) > 0 else G[:, ::-1], mat)

def hip_roof(M, hx, hy, eave, rise, over=0.5, seed=0, wild=1.0):
    """Four slopes over a rectangle that is longest along Y."""
    X, Y = hx + over, hy + over; e = eave - over * rise / hx; top = eave + rise; r = Y - X
    A, B, C, D = [np.array([sx * X, sy * Y, e]) for sx, sy in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
    P, Q = np.array([0, -r, top]), np.array([0, r, top])
    L = math.hypot(X, top - e)
    for i, (a, b, ps) in enumerate(((A, B, [A, B, Q, P]), (C, D, [C, D, P, Q]))):
        under(M, ps); u = norm(b - a); up = norm(np.array([-a[0], 0, top - e])); W = 2 * Y
        tiled_slope(M, a, u, up, W, L, lambda s, t: (s > t / L * X * 0.99) & (s < W - t / L * X * 0.99) & (t < L), seed + i, wild)
    for i, (a, b, p) in enumerate(((B, C, Q), (D, A, P))):
        under(M, [a, b, p]); u = norm(b - a); up = norm(np.array([0, -np.sign(a[1]) * X, top - e])); W = 2 * X
        tiled_slope(M, a, u, up, W, L, lambda s, t: (s > t / L * X) & (s < W - t / L * X) & (t < L), seed + 5 + i, wild)
    lift = Z * 0.12
    ridge(M, P + lift, Q + lift, seed, r=0.16)
    for c, t in ((A, P), (B, Q), (C, Q), (D, P)): ridge(M, c + lift, t + lift, seed + 1)
    return top

def gable_roof(M, hx, hy, eave, rise, over=0.35, seed=0, wild=1.0, tiles=True):
    """Ridge along Y."""
    X, Y = hx + over, hy + over; e = eave - over * rise / hx; top = eave + rise; L = math.hypot(X, top - e)
    for s in (-1, 1):
        a, b = np.array([s * X, -Y, e]), np.array([s * X, Y, e])
        under(M, [a, b, [0, Y, top], [0, -Y, top]])
        if tiles: tiled_slope(M, a, [0, 1, 0], norm(np.array([-s * X, 0, top - e])), 2 * Y, L, lambda q, t: t < L - 0.1, seed + s, wild)
    if tiles: ridge(M, [0, -Y, top + 0.12], [0, Y, top + 0.12], seed, r=0.16)

def chimney(M, x, y, z0, z1, w=0.75, d=1.15):
    M.box((x, y, (z0 + z1) / 2), (w, d, z1 - z0), "WallHouse", None, 0.02)
    M.box((x, y, z1 + 0.06), (w + 0.18, d + 0.18, 0.14), "Limestone", None, 0.02); M.box((x, y, z1 + 0.18), (w + 0.06, d + 0.06, 0.10), "Limestone", None, 0.02)
    for k in (-0.28, 0.28): M.lathe([(0.10, 0), (0.13, 0.05), (0.11, 0.35), (0.14, 0.40), (0.10, 0.40), (0.09, 0.1)], "Clay", 12, (x, y + k, z1 + 0.22))

def lantern(W, u, z):
    W.box(u, z + 0.25, 0.10, 0.03, 0.03, 0.24, "Iron", 0.004)
    c = W.at(u, z, 0.22)
    W.m.lathe([(0.0, 0.24), (0.11, 0.16), (0.11, 0.15), (0.0, 0.15)][::-1], "Iron", 6, c, smooth=False)
    W.m.lathe([(0.05, -0.12), (0.09, 0.15)], "Lamp", 6, c, smooth=False)
    W.m.lathe([(0.0, -0.14), (0.06, -0.14), (0.06, -0.12), (0.0, -0.12)], "Iron", 6, c, smooth=False)
