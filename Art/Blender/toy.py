"""Chunky toy shapes on top of the kit: roofs with big shingles, arched doors, shutters, bushes and barrels.

Everything on a wall is made facing -X with the wall at x = 0, and put in place with on_wall().
"""
import math
import numpy as np
from kit import Mesh, rot, norm

def on_wall(M, part, side, at):
    """side: 0 front (-X), 1 right (+Y), 2 back, 3 left. at is the point on the wall."""
    return M.merge(part, at, rot(0, 0, -90 * side))

def wobble(M, amount=0.05, size=2.6, seed=0):
    """Bends everything a little, so that no line is quite straight."""
    p = np.random.default_rng(seed).uniform(0, 6.28, (3, 3))
    for i, (V, F, uv, m, s) in enumerate(M.parts):
        d = np.stack([np.sin(V[:, (k + 1) % 3] / size + p[k, 0]) + np.sin(V[:, (k + 2) % 3] / size * 1.3 + p[k, 1]) for k in range(3)], 1) * amount * 0.5
        d *= np.clip(V[:, 2:3] / 1.5, 0, 1)                  # the feet stay on the ground
        M.parts[i] = (V + d, F, uv, m, s)
    return M

def prism(M, outline, z0, z1, mat, bevel=0.0, at=(0, 0), top=None, smooth=False):
    """Upright block with any convex outline (counter-clockwise seen from above in x right, y up)."""
    P = np.asarray(outline, float); n = len(P)
    if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0: P = P[::-1]
    c = P.mean(0)
    def ring(z, grow): return np.column_stack([c + (P - c) * (1 - grow / (np.linalg.norm(P - c, axis=1, keepdims=True) + 1e-9)) + np.asarray(at), np.full(n, z)])
    rings = [ring(z0, 0), ring(z1 - bevel, 0)] + ([ring(z1, bevel)] if bevel else [])
    V = np.concatenate(rings)
    F = [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i] for k in range(len(rings) - 1) for i in range(n)]
    M.add(V, F, mat, None, smooth)
    M.disc(rings[-1], top or mat); M.disc(rings[0], mat, True)
    return M

def arch(w, h, steps=7):
    """Outline (y, z) of an opening with a round top; h is the full height."""
    r = w / 2
    return np.array([(-r, 0), (r, 0)] + [(r * math.cos(a), h - r + r * math.sin(a)) for a in np.linspace(0, math.pi, steps)])

def plate(M, outline, x0, x1, mat, y=0, z=0):
    """A flat piece on a wall with the outline in (y, z), from x0 at the back to x1 at the front."""
    sub = prism(Mesh("t"), outline, 0, 1, mat, 0)
    for V, F, uv, m, s in sub.parts:
        W = np.stack([x0 + (x1 - x0) * V[:, 2], V[:, 0] + y, V[:, 1] + z], 1)
        n = np.cross(W[F[:, 1]] - W[F[:, 0]], W[F[:, 2]] - W[F[:, 0]])
        out = W[F].mean(1) - W.mean(0)
        F = F.copy(); flip = np.einsum("ij,ij->i", n, out) < 0; F[flip] = F[flip][:, ::-1]
        M.add(W, F, mat)
    return M

def window(w=1.0, h=1.25, shutters="Shutter", box=False, round_top=False, seed=0, broken=0, boards=False, frame="Paint"):
    """broken: 0 sound, 1 a shutter hangs crooked, 2 one shutter is gone."""
    M = Mesh("w"); r = np.random.default_rng(seed)
    o = arch(w, h) if round_top else np.array([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)])
    big = arch(w + 0.26, h + 0.24) if round_top else np.array([(-w / 2 - 0.13, 0), (w / 2 + 0.13, 0), (w / 2 + 0.13, h + 0.24), (-w / 2 - 0.13, h + 0.24)])
    plate(M, big, 0.05, -0.09, frame, 0, -0.12)
    plate(M, o, 0.0, -0.105, "Glass")
    M.box((-0.13, 0, h / 2), (0.06, 0.08, h), frame, None, 0.015); M.box((-0.13, 0, h * 0.52), (0.06, w, 0.08), frame, None, 0.015)
    M.box((-0.14, 0, -0.14), (0.30, w + 0.42, 0.13), "Limestone", None, 0.04)
    if shutters:
        for s in (-1, 1):
            if broken == 2 and s > 0: continue
            sw = w * 0.52; tilt = -14 if broken and s < 0 else 0
            R = rot(tilt, 0, 0) @ rot(0, 0, s * 7); c = np.array([-0.12, s * (w / 2 + 0.17 + sw / 2), h / 2])
            M.box(c, (0.09, sw, h + 0.10), shutters, R, 0.03)
            for z in (-0.3, 0.3): M.box(c + R @ np.array([-0.06, 0, z * h]), (0.05, sw * 0.86, 0.13), shutters, R, 0.02)
    if boards:
        for k in range(3): M.box((-0.17, r.normal(0, 0.05), 0.2 + k * h * 0.33), (0.07, w + 0.5, 0.2), "WoodGrey", rot(r.uniform(-9, 9), 0, 0), 0.02)
    if box:
        M.box((-0.30, 0, -0.10), (0.34, w + 0.25, 0.26), "Clay", None, 0.05)
        for k in range(9): M.ball((-0.32 + r.normal(0, 0.05), -w / 2 + (k + 0.5) * w / 9, 0.10 + r.uniform(0, 0.06)), r.uniform(0.11, 0.16), "BrambleLeaf", 7, 5)
        for k in range(11): flower(M, (-0.38 + r.normal(0, 0.07), r.uniform(-w / 2, w / 2), 0.20 + r.uniform(0, 0.13)), ("Geranium", "FlowerWhite")[k % 4 == 3], 0.075)
    return M

def flower(M, at, mat, size=0.08): return M.ball(at, (size, size, size * 0.7), mat, 6, 4)

def door(w=1.15, h=2.1, mat="Shutter", planks=False, step=True):
    M = Mesh("d")
    n = 11
    for i, a in enumerate(np.linspace(0, math.pi, n)):          # arch of rounded stones
        r = w / 2 + 0.13
        M.box((-0.06, r * math.cos(a), h - w / 2 + r * math.sin(a)), (0.26, 0.24, 0.27), "Limestone", rot(math.degrees(a) - 90, 0, 0), 0.05)
    for s in (-1, 1):
        for k in range(5): M.box((-0.06, s * (w / 2 + 0.13), 0.16 + k * (h - w / 2 - 0.05) / 5), (0.26, 0.25 + 0.05 * (k % 2), (h - w / 2) / 5 - 0.02), "Limestone", None, 0.05)
    plate(M, arch(w, h), 0.02, -0.07, mat)
    for k in range(1, 4): M.box((-0.085, -w / 2 + k * w / 4, h * 0.46), (0.03, 0.025, h * 0.88), "WoodDark", None, 0)
    for z in (0.42, h * 0.66): M.box((-0.10, 0, z), (0.05, w * 0.9, 0.10), "Iron", None, 0.015)
    M.ball((-0.15, w * 0.32, h * 0.48), 0.065, "Brass", 8, 6)
    if step:
        M.box((-0.55, 0, 0.09), (1.0, w + 0.9, 0.18), "Limestone", None, 0.05)
        M.box((-1.10, 0.05, 0.04), (0.7, w + 0.5, 0.09), "Cobble", None, 0.04)
    return M

def barrel_door(w=2.0, h=2.0):
    """Wide double cellar door with iron straps."""
    M = door(w, h, "Wood", True, False)
    M.box((-0.09, 0, h * 0.46), (0.05, 0.07, h * 0.9), "WoodDark", None, 0.01)
    return M

def shingle(w, l, t):
    """Big rounded shingle: Y across, X from its upper end to the round lower end, lying on z = 0."""
    a = np.linspace(-math.pi / 2, math.pi / 2, 6); r = w / 2
    P = np.array([(0, r), (0, -r)] + [(l - r * 0.75 + r * 0.75 * math.cos(q), r * math.sin(q)) for q in a])
    M = prism(Mesh("s"), P, 0, t, "RoofTile", 0.02)
    V = np.concatenate([p[0] for p in M.parts[:2]]); out, k = [], 0
    for v, F, *_ in M.parts[:2]:                                # the bottom is never seen
        out += [f + k for f in (np.concatenate([F[:, :3], F[:, [0, 2, 3]]]) if F.shape[1] == 4 else F)]; k += len(v)
    return V, np.array(out)

def slope(M, top, down, across, length, width, seed=0, row=0.42, w=0.46, wild=1.0, mats=("RoofTile", "RoofTileB", "RoofTileC"), inside=None, holes=()):
    """Shingles on a sloping plane. top is the middle of its upper edge; holes are (from the middle, from the top, radius)."""
    r = np.random.default_rng(seed)
    down, across = norm(down), norm(across); up = norm(np.cross(down, across)); up = up if up[2] > 0 else -up
    y = np.cross(up, down)
    V, F = shingle(w * 0.97, row * 1.45, 0.075)
    rows = int(math.ceil(length / row)); cols = int(round(width / w))
    spots = {m: ([], []) for m in mats}
    for i in range(rows):
        n = cols + i % 2
        for j in range(n):
            a = (j - (n - 1) / 2) * width / cols; b = length - (rows - i) * row + row * 0.1
            if inside and not inside(a, b + row * 0.7): continue
            if any(math.hypot(a - h[0], b + 0.3 - h[1]) < h[2] for h in holes): continue
            m = mats[0] if r.random() < 0.55 else mats[1 + int(r.random() * (len(mats) - 1))]
            lift = rot(r.normal(0, 1.5) * wild, 5.5 + r.normal(0, 1.2) * wild, r.normal(0, 2.5) * wild)
            B = np.stack([down, y, up], 1) @ lift
            spots[m][0].append(np.asarray(top) + down * b + across * a + up * (0.05 + r.uniform(0, 0.015))); spots[m][1].append(B)
    uv = V[F][..., :2]
    for m, (P, R) in spots.items():
        if P: M.scatter(V, F, uv, m, P, R)
    return M

def gable(M, hx, hy, eave, rise, over=0.45, seed=0, wild=1.0, holes=(), at=(0, 0), wall=None, sag=0.0, mats=("RoofTile", "RoofTileB", "RoofTileC"), axis="y"):
    """Gable roof with its ridge along Y (or X). hx is half the depth across the ridge."""
    T = Mesh("r"); L = math.hypot(hx, rise); d = np.array([hx, 0, -rise]) / L
    if wall:
        for s in (-1, 1): T.add([(-hx, s * (hy - 0.02), eave - 0.02), (hx, s * (hy - 0.02), eave - 0.02), (0, s * (hy - 0.02), eave + rise)], [[0, 1, 2] if s < 0 else [1, 0, 2]], wall)
    for s in (-1, 1):
        D = d * [s, 1, 1]; top = np.array([0, 0, eave + rise + 0.03])
        full = L + over
        V = [top + [0, q, 0] for q in (-hy - over, hy + over)]; V += [v + D * full for v in V]
        n = norm(np.cross(D, [0, 1, 0])); n = n if n[2] > 0 else -n
        V = np.array(V + [v - n * 0.10 for v in V]); F = np.array([[0, 1, 3, 2], [5, 4, 6, 7], [2, 3, 7, 6], [0, 2, 6, 4], [3, 1, 5, 7]])
        T.add(V, Mesh._outward(V, F), "WoodDark")
        slope(T, top + n * 0.02, D, (0, 1, 0), full + 0.06, 2 * (hy + over), seed + s, wild=wild, holes=holes if s < 0 else (), mats=mats)
        for q in (-hy - over + 0.05, hy + over - 0.05): T.beam(top + [0, q, -0.05], top + D * full + [0, q, -0.05], 0.12, 0.22, "Wood", 0.03, False)
    r = np.random.default_rng(seed + 5); n = int(2 * (hy + over) / 0.42)
    for k in range(n):                                          # round ridge tiles
        y = -hy - over + (k + 0.5) * 2 * (hy + over) / n; z = eave + rise + 0.05
        T.cyl((0, y - 0.24, z), (0, y + 0.24, z + 0.03), 0.17, 0.19, mats[k % len(mats)], 8)
    if sag:
        for i, (V, F, uv, m, s) in enumerate(T.parts):
            h = np.clip((V[:, 2] - eave + 0.3) / rise, 0, 1); V = V.copy(); V[:, 2] -= sag * h * (1 - (V[:, 1] / (hy + over)) ** 2); T.parts[i] = (V, F, uv, m, s)
    return M.merge(T, (at[0], at[1], 0), rot(0, 0, 90) if axis == "x" else None)

def cone_roof(M, at, radius, z, height, seed=0, mats=("RoofTile", "RoofTileB", "RoofTileC"), sides=12):
    r = np.random.default_rng(seed); L = math.hypot(radius, height); rows = int(L / 0.36)
    M.lathe([(radius, z - 0.05), (0.02, z + height)], "WoodDark", sides, (at[0], at[1], 0)); M.lathe([(0.02, z - 0.05), (radius, z - 0.05)], "WoodDark", sides, (at[0], at[1], 0))
    V, F = shingle(0.44, 0.55, 0.07); uv = V[F][..., :2]
    for i in range(rows):
        q = i * 0.36 + 0.05; rr = q / L * radius; n = max(5, int(2 * math.pi * (rr + 0.2) / 0.40))
        for j in range(n):
            a = 2 * math.pi * (j + 0.5 * (i % 2)) / n; o = np.array([math.cos(a), math.sin(a), 0])
            d = norm(o * radius + np.array([0, 0, -height])); y = np.array([-math.sin(a), math.cos(a), 0]); u = np.cross(d, y)
            s = min(1, 2 * math.pi * (rr + 0.45) / n / 0.44 * 1.08)
            M.scatter(V, F, uv, mats[int(r.random() ** 1.6 * len(mats))], [np.array([at[0], at[1], z + height]) + d * q + u * 0.05], [np.stack([d, y, u], 1) @ rot(0, 5, 0)], [[1, s, 1]])
    M.ball((at[0], at[1], z + height + 0.12), 0.16, "Brass", 8, 6)
    return M

def walls(M, hx, hy, h, mat="Plaster", at=(0, 0), base=0.55, seed=0, corners=True, stones=9):
    """Plastered block on a foot of field stones, with stones showing through."""
    r = np.random.default_rng(seed); x0, y0 = at
    M.box((x0, y0, h / 2), (2 * hx, 2 * hy, h), mat, None, 0.10)
    for side, (n, wide) in enumerate(((hx, hy), (hy, hx), (hx, hy), (hy, hx))):
        S = Mesh("s"); u = -wide - 0.05
        while u < wide:
            w = min(r.uniform(0.38, 0.72), wide + 0.1 - u); z = 0
            while z < base:
                t = r.uniform(0.26, 0.36); S.box((-0.02, u + w / 2, z + t / 2), (0.24, w - 0.03, t - 0.02), ("WallStone", "Stone", "Limestone")[int(r.random() * 2.3)], None, 0.07); z += t
            u += w
        for _ in range(stones if wide > 2 else stones // 2):
            S.box((-0.005, r.uniform(-wide + 0.5, wide - 0.5), r.uniform(base + 0.3, h - 0.3)), (0.07, r.uniform(0.28, 0.5), r.uniform(0.18, 0.26)), ("WallStone", "Limestone")[int(r.random() * 2)], None, 0.03)
        c = {0: (-n, 0), 1: (0, n), 2: (n, 0), 3: (0, -n)}[side]
        on_wall(M, S, side, (x0 + c[0], y0 + c[1], 0))
    if corners:
        for sx in (-1, 1):
            for sy in (-1, 1):
                z, k = base * 0.9, 0
                while z < h - 0.2:
                    a, b = (0.55, 0.36) if k % 2 else (0.36, 0.55)
                    M.box((x0 + sx * (hx - a / 2 + 0.05), y0 + sy * (hy - b / 2 + 0.05), z + 0.16), (a, b, 0.30), "Limestone", None, 0.06); z += 0.33; k += 1
    return M

def chimney(M, x, y, z0, z1, w=0.7):
    z, k = z0, 0
    while z < z1: M.box((x, y, z + 0.15), (w + 0.04 * (k % 2), w * 1.15 - 0.05 * (k % 2), 0.31), ("WallStone", "Stone", "Limestone")[k % 3], None, 0.06); z += 0.29; k += 1
    M.box((x, y, z + 0.08), (w + 0.24, w * 1.15 + 0.24, 0.18), "Limestone", None, 0.05)
    M.lathe([(0.16, z + 0.15), (0.21, z + 0.35), (0.17, z + 0.62), (0.22, z + 0.66), (0.13, z + 0.66), (0.12, z + 0.2)], "Clay", 10, (x, y, 0))
    return M

def bush(M, at, size=0.6, mat="BrambleLeaf", seed=0, n=7, flowers=None):
    """A cloud of soft balls."""
    r = np.random.default_rng(seed); at = np.asarray(at, float)
    for k in range(n):
        a = k * 2.4; d = size * 0.55 * math.sqrt(k / n); s = size * r.uniform(0.42, 0.62)
        M.ball(at + [math.cos(a) * d, math.sin(a) * d, size * 0.35 + (size * 0.35 if k < 3 else 0) + r.uniform(-0.05, 0.05)], (s, s, s * 0.9), mat, 8, 6)
    if flowers:
        for k in range(n * 2):
            a, b = r.uniform(0, 6.28), r.uniform(0.2, 1.3)
            flower(M, at + [math.cos(a) * math.cos(b) * size * 0.92, math.sin(a) * math.cos(b) * size * 0.92, size * 0.4 + math.sin(b) * size * 0.72], flowers, 0.07)
    return M

def tuft(M, at, size=0.4, mat="GrassBlade", seed=0, n=7):
    r = np.random.default_rng(seed); at = np.asarray(at, float)
    for k in range(n):
        a = r.uniform(0, 6.28); d = np.array([math.cos(a), math.sin(a), 0]); w = np.array([-d[1], d[0], 0]) * size * 0.13; h = size * r.uniform(0.6, 1.1)
        p = at + d * size * 0.12; q = p + d * size * 0.35 + [0, 0, h]
        M.add([p - w, p + w, p + d * size * 0.1, q], [[0, 1, 3], [1, 2, 3], [2, 0, 3]] if np.cross(w, q - p) @ d < 0 else [[1, 0, 3], [2, 1, 3], [0, 2, 3]], mat, None, False)
    return M

def barrel(M, at, r=0.42, h=1.0, lying=0, mat="Oak"):
    B = Mesh("b"); z = np.linspace(0, 1, 7); p = r * (0.80 + 0.20 * np.sin(np.pi * z))
    B.lathe([(0.02, 0.05)] + [(a, b * h) for a, b in zip(p, z)] + [(p[-1] - 0.06, h), (p[-1] - 0.07, h - 0.05), (0.02, h - 0.05)], mat, 12)
    for q in (0.10, 0.32, 0.68, 0.90): rr = r * (0.80 + 0.20 * math.sin(math.pi * q)) + 0.012; B.lathe([(rr, q * h - 0.04), (rr + 0.012, q * h), (rr, q * h + 0.04)], "Iron", 12)
    if lying: return M.merge(B, np.asarray(at, float) + [h / 2, 0, r], rot(0, -90, 0))
    return M.merge(B, at)

def pot(M, at, size=0.35, plant="Lavender", seed=0):
    M.lathe([(size * 0.6, 0), (size * 0.95, size * 1.2), (size * 1.1, size * 1.25), (size * 1.1, size * 1.5), (size * 0.9, size * 1.5), (0.01, size * 1.35)], "Clay", 10, at)
    at = np.asarray(at, float)
    return bush(M, at + [0, 0, size * 1.35], size * 1.1, "BrambleLeaf", seed, 5, plant)
def lantern(z=0.0):
    M = Mesh("l")
    M.tube([(0, 0, z + 0.3), (-0.22, 0, z + 0.36), (-0.32, 0, z + 0.25)], 0.03, "Iron", 6)
    M.lathe([(0.10, z - 0.12), (0.13, z + 0.12)], "Lamp", 6, (-0.32, 0, 0), None, False); M.lathe([(0.17, z + 0.11), (0.02, z + 0.27)], "Iron", 6, (-0.32, 0, 0), None, False); M.lathe([(0.02, z - 0.17), (0.13, z - 0.11)], "Iron", 6, (-0.32, 0, 0), None, False)
    return M
