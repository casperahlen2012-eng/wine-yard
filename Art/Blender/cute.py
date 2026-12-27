"""Building blocks of the cute tile world: chunky, a little crooked, soft edges, flat colours.

Everything is drawn in game space with the front on -X. Bodies get `charm()` at the end, which widens them
towards the top and bends them a little, so that nothing looks machine made.
"""
import math
import numpy as np
from kit import Mesh, rot, norm

HEX = 12.0                                                  # centre to corner of a tile, corners on +X and -X
Z = np.array([0, 0, 1.0])

def hex_edge(i, inset=0.0):
    """Both ends of side i of the tile, pulled in by inset metres. Side i runs from corner 60 i to 60 (i + 1) degrees."""
    R = HEX - inset / math.cos(math.pi / 6)
    return [np.array([R * math.cos(math.radians(60 * k)), R * math.sin(math.radians(60 * k)), 0]) for k in (i, i + 1)]

class Face:
    """Frame of a wall: u to the right for somebody who looks at it, z up, out towards that person."""
    def __init__(self, M, centre, facing):
        a = math.radians(facing); self.M, self.c = M, np.asarray(centre, float)
        self.n = np.array([math.cos(a), math.sin(a), 0]); self.u = np.array([self.n[1], -self.n[0], 0])   # facing -X gives u = +Y
        self.R = np.stack([self.u, self.n, Z], 1)
    def at(self, u, z, out=0.0): return self.c + self.u * u + Z * z + self.n * out
    def box(self, u, z, out, w, h, d, mat, bevel=0.03, tilt=0.0): self.M.box(self.at(u, z, out), (w, d, h), mat, self.R @ rot(0, tilt, 0), bevel)
    def plate(self, pts, back, front, mat, edge=None):
        """Flat shape from (u, z) points, with thickness."""
        P = np.array([self.at(u, z, front) for u, z in pts]); B = np.array([self.at(u, z, back) for u, z in pts]); n = len(pts); V = np.concatenate([P, B]); mid = V.mean(0)
        F = np.array([list(range(n))]); nrm = sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, n - 1))
        self.M.add(V, F if np.dot(nrm, self.n) > 0 else F[:, ::-1], mat)
        for i in range(n):
            j = (i + 1) % n; q = np.array([[i, j, j + n, i + n]]); m = V[q[0]]
            self.M.add(V, q if np.dot(np.cross(m[1] - m[0], m[2] - m[0]), m.mean(0) - mid) > 0 else q[:, ::-1], edge or mat)

def arch_pts(w, h, rise=None, u=0.0, z=0.0, n=8):
    r = w / 2 if rise is None else rise
    return [(u - w / 2, z), (u + w / 2, z)] + [(u + math.cos(t) * w / 2, z + h - r + math.sin(t) * r) for t in np.linspace(0, math.pi, n + 1)]

def charm(M, taper=0.02, wobble=0.03, seed=0, bow=0.0):
    r = np.random.default_rng(seed); p = r.uniform(0, 6.28, 6)
    def f(V):
        x, y, z = V.T; k = 1 + taper * z
        return np.column_stack([x * k + wobble * np.sin(y * 0.8 + p[0] + z * 0.5) * np.minimum(z, 1), y * k + wobble * np.sin(x * 0.9 + p[1] + z * 0.6) * np.minimum(z, 1), z + wobble * 0.8 * np.sin(x * 0.7 + y * 0.6 + p[2]) * np.minimum(z, 1)])
    M.parts = [(f(V), F, uv, m, s) for V, F, uv, m, s in M.parts]; return M

def place(M, T, at, turn=0, scale=1.0): return M.merge(T, (*at, 0)[:3], rot(0, 0, turn), scale)

# ------------------------------------------------------------------ roofs
def bent(M, T, f):
    """Adds T after moving every point through f, and keeps the outside out where f mirrors."""
    o, x, y, z = f(np.array([[0.5, 0.5, 0], [0.51, 0.5, 0], [0.5, 0.51, 0], [0.5, 0.5, 0.01]])); back = np.dot(np.cross(x - o, y - o), z - o) < 0
    for V, F, uv, m, s in T.parts: M.add(f(V), F[:, ::-1] if back else F, T.mats[m], uv[:, ::-1] if back else uv, s)

def shingle(T, c, size, mat, R):
    """One tile: the visible sides only, with a soft edge. Local Y runs up the roof."""
    w, l, h = np.asarray(size) / 2; e = 0.035; V = np.array([[-w, -l, -h], [w, -l, -h], [w, l, -h], [-w, l, -h], [-w, -l, h - e], [w, -l, h - e], [w, l, h - e], [-w, l, h - e], [e - w, e - l, h], [w - e, e - l, h], [w - e, l, h], [e - w, l, h]])
    T.add(V @ R.T + c, [[0, 1, 5, 4], [1, 2, 6, 5], [3, 0, 4, 7], [4, 5, 9, 8], [5, 6, 10, 9], [7, 4, 8, 11], [8, 9, 10, 11]], mat)

def shingles(M, a0, width, length, f, colour, r, step=0.52, wide=0.62, thick=0.13, cut=None):
    """Rows of fat tiles on a surface f(along, up, height). cut(up) gives the (left, right) limits of a hipped side."""
    T = Mesh("s"); n = max(2, round(length / step)); step = length / n
    for i in range(n):
        lo, hi = (0, width) if cut is None else cut((i + 0.45) * step); x = lo - (0.5 * wide * (i % 2) if cut is None else 0)
        while x < hi - 0.04:
            w = wide * r.uniform(0.82, 1.18); a, b = max(x, lo), min(x + w, hi); x += w
            if hi - b < wide * 0.35: b = hi; x = hi
            if b - a < 0.08: continue
            k = r.choice(3, p=[0.5, 0.27, 0.23]); L = step * 1.28 + r.uniform(-0.02, 0.05)
            shingle(T, ((a + b) / 2, i * step + L / 2 - 0.10, thick / 2 + 0.03 + r.uniform(0, 0.02)), (b - a - 0.025, L, thick), f"Roof{colour}{'ABC'[k]}", rot(-5.5 + r.normal(0, 0.5), 0, r.normal(0, 0.7)))
    bent(M, T, f)

def surface(p0, along, up_dir, L, W, sag=0.12, flare=0.22):
    """Curved roof plane: hangs a little in the middle and kicks up at the eave."""
    p0, u, d = np.asarray(p0, float), np.asarray(along, float), np.asarray(up_dir, float); n = np.cross(u, d); n = n if n[2] > 0 else -n; n = norm(n)
    def f(V):
        a, s, h = V.T; t = np.clip(s / L, -0.1, 1.05)
        return p0 + a[:, None] * u + s[:, None] * d + h[:, None] * n + Z * (flare * (1 - t) ** 3 - sag * (1 - (2 * a / W - 1) ** 2))[:, None]
    return f

def ridge_caps(M, P, colour, r, w=0.42):
    P = np.asarray(P, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = max(2, round(L[-1] / 0.55)); at = lambda s: np.array([np.interp(s, L, P[:, k]) for k in range(3)])
    for i in range(n):
        a, b = at(L[-1] * i / n - 0.03), at(L[-1] * (i + 1) / n + 0.04); M.beam(a + Z * 0.02 * (i % 2), b + Z * 0.02 * (i % 2), w * r.uniform(0.95, 1.05), 0.22, f"Roof{colour}{'BAC'[r.integers(3)]}", 0.05)

def gable(M, hx, hy, eave, rise, colour, r, over=0.55, ends=0.5, sag=0.14, flare=0.2, under="TimberA"):
    """Roof with its ridge along Y, over a body of 2hx by 2hy."""
    X, Y = hx + over, hy + ends; e = eave - over * rise / hx; L = math.hypot(X, eave + rise - e)
    for s in (-1, 1):
        f = surface((s * X, -Y, e), (0, 1, 0), norm(np.array([-s * X, 0, eave + rise - e])), L, 2 * Y, sag, flare)
        bent(M, grid(2 * Y, L, 8, 5, under), f); shingles(M, 0, 2 * Y, L, f, colour, r)
        for y in (0.06, 2 * Y - 0.06):                          # fat boards along the gable edge
            q = f(np.array([[y, L * t, -0.06] for t in np.linspace(-0.02, 1, 6)])); [M.beam(a, b, 0.13, 0.30, "TimberLight" if under == "TimberA" else under, 0.025) for a, b in zip(q, q[1:])]
    top = eave + rise + 0.16; ys = np.linspace(0, 2 * Y, 9); ridge_caps(M, [[0, y - Y, top - sag * (1 - (y / Y - 1) ** 2)] for y in ys], colour, r)

def grid(w, l, n, m, mat, z0=-0.11, z1=0.03):
    """Slab in roof coordinates with enough points to bend."""
    T = Mesh("g"); a, s = np.meshgrid(np.linspace(0, w, n + 1), np.linspace(0, l, m + 1)); k = n + 1
    F = np.array([[j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i] for j in range(m) for i in range(n)])
    for z, G in ((z1, F), (z0, F[:, ::-1])): T.add(np.column_stack([a.ravel(), s.ravel(), np.full(a.size, z)]), G, mat)
    V = np.array([[w * i / n, 0, z] for z in (z0, z1) for i in range(n + 1)]); T.add(V, [[i, i + 1, i + 1 + k, i + k] for i in range(n)], mat)
    return T

def hip(M, hx, hy, eave, rise, colour, r, over=0.55, sag=0.08, flare=0.25, under="TimberA"):
    """Four slopes; the ridge runs along Y (or meets in a point when hx equals hy)."""
    X, Y = hx + over, hy + over; e = eave - over * rise / hx; k = max(Y - X, 0.0); top = eave + rise
    for (p0, u, W, run, end) in (((-X, -Y, e), (0, 1, 0), 2 * Y, X, k), ((X, -Y, e), (0, 1, 0), 2 * Y, X, k), ((-X, -Y, e), (1, 0, 0), 2 * X, Y - k, 0), ((-X, Y, e), (1, 0, 0), 2 * X, Y - k, 0)):
        inward = norm(np.array([-p0[0], 0, 0]) if u[1] else np.array([0, -p0[1], 0])); d = norm(inward * run + Z * (top - e)); L = math.hypot(run, top - e); f = surface(p0, u, d, L, W, sag, flare)
        narrow = (W / 2 - end) / L; shingles(M, 0, W, L, f, colour, r, cut=lambda s: (min(s * narrow, W / 2 - 0.05), max(W - s * narrow, W / 2 + 0.05)))
        T = Mesh("t"); n = 6
        for i in range(n):
            s0, s1 = L * i / n, L * (i + 1) / n; q = [[s0 * narrow, s0, -.04], [W - s0 * narrow, s0, -.04], [W - s1 * narrow, s1, -.04], [s1 * narrow, s1, -.04]]; T.add(q, [[0, 1, 2, 3]], under); T.add(np.array(q) - [0, 0, 0.08], [[3, 2, 1, 0]], under)
        bent(M, T, f)
    for sx in (-1, 1):
        for sy in (-1, 1): ts = np.linspace(0, 1, 7); ridge_caps(M, [[sx * X * (1 - t), sy * (Y + (k - Y) * t), e + (top - e) * t + 0.14 + flare * (1 - t) ** 3] for t in ts], colour, r, 0.34)
    if k > 0.1: ridge_caps(M, [[0, -k - .1, top + 0.16], [0, 0, top + 0.13 - sag], [0, k + .1, top + 0.16]], colour, r)

def lean(M, x0, x1, y0, y1, lo, hi, colour, r):
    """One slope that rises from x0 (front) to x1."""
    L = math.hypot(x1 - x0, hi - lo); f = surface((x0, y0, lo), (0, 1, 0), norm(np.array([x1 - x0, 0, hi - lo])), L, y1 - y0, 0.05, 0.1); bent(M, grid(y1 - y0, L, 6, 3, "TimberA"), f); shingles(M, 0, y1 - y0, L, f, colour, r)

def cone(M, rad, z0, h, colour, r, flare=0.3, sides=14):
    n = max(3, round(math.hypot(rad, h) / 0.52)); M.lathe([(0, z0 - 0.02), (rad * 0.97, z0 + flare * 0.9), (rad, z0 + flare + 0.05), (0, z0 + flare + 0.05)], "TimberA", sides, smooth=False)
    for i in range(n):
        t = i / n; q = rad * (1 - t); m = max(5, round(2 * math.pi * q / 0.6)); L = math.hypot(rad, h) / n * 1.35; sl = math.degrees(math.atan2(h - flare, rad)) - 7
        for j in range(m):
            a = (j + 0.5 * (i % 2)) * 2 * math.pi / m; c = q - L * 0.42 * math.cos(math.radians(sl)); w = 2 * math.pi * q / m
            M.box((math.cos(a) * c, math.sin(a) * c, z0 + (h - flare) * (1 - c / rad) + flare * (1 + 0 * t) + 0.12), (L, w * 0.97, 0.13), f"Roof{colour}{'ABC'[r.integers(3)]}", rot(0, 0, math.degrees(a)) @ rot(0, sl, 0), 0.035)
    M.lathe([(0.24, 0), (0.20, 0.16), (0.09, 0.28), (0.13, 0.42), (0, 0.62)], "Gold", 10, (0, 0, z0 + h - 0.12))

# ------------------------------------------------------------------ bodies
def body(M, hx, hy, h, mat, r, rise=0.0, plinth=0.45, timber=None, stones=14, sides=(1, 1, 1, 1)):
    """Plastered block on a stone foot. Returns the frames front, back, left, right. rise closes the gables on left and right."""
    F = {"front": Face(M, (-hx, 0, 0), 180), "back": Face(M, (hx, 0, 0), 0), "left": Face(M, (0, -hy, 0), -90), "right": Face(M, (0, hy, 0), 90)}; W = {"front": 2 * hy, "back": 2 * hy, "left": 2 * hx, "right": 2 * hx}
    for i, (k, f) in enumerate(F.items()):
        w = W[k]; n = 5; f.w = w
        if not sides[i]: continue
        for a in range(n):
            for b in range(3): u0, u1 = -w / 2 + w * a / n, -w / 2 + w * (a + 1) / n; quad(f, u0, u1, h * b / 3, h * (b + 1) / 3, mat)
        if rise and k in ("left", "right"): f.plate([(-w / 2, h), (w / 2, h), (0, h + rise)], -0.05, 0.0, mat)
        s = -w / 2 - 0.06                                         # foot of big rounded stones
        while plinth and s < w / 2 + 0.04:
            q = min(r.uniform(0.45, 0.85), w / 2 + 0.06 - s); q = w / 2 + 0.06 - s if w / 2 - s - q < 0.25 else q
            f.box(s + q / 2, plinth / 2 - 0.05, 0.0, q - 0.02, plinth + 0.1 + r.uniform(-.05, .06), 0.24, "Stone" + "ABC"[r.integers(3)], 0.06); s += q
        for _ in range(stones if k in ("front", "back") else stones // 2):   # a few stones showing through the plaster
            u, z = r.uniform(-w / 2 + 0.3, w / 2 - 0.3), r.uniform(plinth + 0.2, h - 0.15); f.box(u, z, 0.0, r.uniform(0.25, 0.42), r.uniform(0.14, 0.22), 0.05, "Stone" + "ABC"[r.integers(3)], 0.022, r.uniform(-4, 4))
        if timber: [f.box(u, h / 2, 0.02, 0.2, h, 0.14, timber, 0.03) for u in (-w / 2 + 0.05, w / 2 - 0.05)]; f.box(0, h - 0.08, 0.03, w + 0.1, 0.2, 0.16, timber, 0.03)
    return F

def quad(f, u0, u1, z0, z1, mat):
    V = np.array([f.at(u0, z0), f.at(u1, z0), f.at(u1, z1), f.at(u0, z1)]); G = np.array([[0, 1, 2, 3]]); f.M.add(V, G if np.dot(np.cross(V[1] - V[0], V[2] - V[0]), f.n) > 0 else G[:, ::-1], mat)

def window(f, u, z, w=0.95, h=1.1, shutter=None, r=None, box=None, arch=False, glass="WindowWarm", frame="TrimWhite"):
    """Fat little window. z is the sill."""
    if arch: f.plate(arch_pts(w + 0.24, h + 0.24, None, u, z - 0.12), 0, 0.10, frame); f.plate(arch_pts(w, h, None, u, z), 0, 0.115, glass)
    else: f.box(u, z + h / 2, 0.05, w + 0.24, h + 0.24, 0.12, frame, 0.03); f.box(u, z + h / 2, 0.06, w, h, 0.115, glass, 0.01)
    f.box(u, z + h / 2, 0.11, 0.08, h - 0.02, 0.06, frame, 0.015); f.box(u, z + h * 0.52, 0.11, w - 0.02, 0.08, 0.06, frame, 0.015); f.box(u, z - 0.14, 0.13, w + 0.42, 0.13, 0.28, "TimberLight", 0.035)
    if shutter:
        for s in (-1, 1):
            c = u + s * (w * 0.75 + 0.16); f.box(c, z + h / 2, 0.06, w * 0.5, h + 0.12, 0.08, shutter, 0.025, r.uniform(-2, 2) if r is not None else 0); [f.box(c, z + h * q, 0.105, w * 0.5 - 0.1, 0.09, 0.04, shutter, 0.012) for q in (0.22, 0.78)]
    if box: f.box(u, z - 0.12, 0.24, w + 0.1, 0.24, 0.28, "Pot", 0.04); flowers(f.M, f.at(u, z + 0.02, 0.26), abs(f.u) * w * 0.48 + abs(f.n) * 0.1, r, box, int(9 * w) + 3)

def door(f, u, w=1.15, h=2.1, mat="DoorTeal", arch=True, step=True, frame="StoneB"):
    P = lambda a, b: arch_pts(a, b, a * 0.42 if arch else 0.02, u)
    f.plate(P(w + 0.42, h + 0.21), 0, 0.12, frame); f.plate(P(w, h), 0, 0.15, mat); n = max(3, round(w / 0.3))
    for i in range(1, n): f.box(u - w / 2 + w * i / n, h * 0.44, 0.15, 0.028, h * 0.84, 0.02, "Dark", 0.0)
    for z in (0.45, h * 0.62): f.box(u, z, 0.165, w * 0.9, 0.09, 0.04, "MetalDark", 0.015)
    f.M.ball(f.at(u + w * 0.33, h * 0.46, 0.21), 0.065, "Gold", 8, 6)
    if step: f.box(u, 0.07, 0.42, w + 0.7, 0.2, 0.7, "StoneC", 0.06)

def big_doors(M, f, u, w, h, mat, trim, swing=115):
    """Open barn doors with a white cross, and the dark behind them."""
    f.box(u, h / 2, 0.0, w, h, 0.06, "Dark", 0.0)
    for s in (-1, 1): f.box(u + s * (w / 2 + 0.1), h / 2, 0.06, 0.22, h + 0.1, 0.2, trim, 0.03)
    f.box(u, h + 0.12, 0.07, w + 0.6, 0.26, 0.24, trim, 0.04)
    for s in (-1, 1):
        T = Mesh("d"); L = w / 2; g = Face(T, (0, 0, 0), 180)
        g.box(L / 2, h / 2, 0, L - 0.03, h - 0.08, 0.10, mat, 0.03)
        for z in (0.14, h - 0.18): g.box(L / 2, z, 0.0, L - 0.05, 0.16, 0.16, trim, 0.025)
        for q in (0.1, L - 0.13): g.box(q, h / 2, 0.0, 0.16, h - 0.2, 0.15, trim, 0.025)
        a = math.degrees(math.atan2(h - 0.4, L - 0.2)); g.box(L / 2, h / 2, 0.0, math.hypot(h - 0.5, L - 0.25), 0.14, 0.14, trim, 0.02, -a)
        o = math.radians(swing); d = -s * f.u * math.cos(o) + f.n * math.sin(o)       # from the hinge along the open leaf
        M.merge(T, f.at(u + s * w / 2, 0.04, 0.12), rot(0, 0, math.degrees(math.atan2(d[1], d[0])) - 90))

def chimney(M, x, y, z0, z1, r, w=0.75):
    n = max(2, round((z1 - z0) / 0.42))
    for i in range(n): M.box((x, y, z0 + (i + 0.5) * (z1 - z0) / n), (w - 0.03 * (i % 2), w - 0.03 * ((i + 1) % 2), (z1 - z0) / n - 0.01), "Stone" + "BAC"[r.integers(3)], rot(0, 0, r.normal(0, 1.5)), 0.05)
    M.box((x, y, z1 + 0.09), (w + 0.24, w + 0.24, 0.2), "StoneC", None, 0.06); M.lathe([(0.19, 0), (0.15, 0.38), (0.20, 0.42), (0.20, 0.5), (0.13, 0.5), (0.12, 0.2), (0, 0.2)], "Pot", 10, (x, y, z1 + 0.16))

def dormer(M, x, y, z, colour, r, wall="WallCream", s=1.0):
    T = Mesh("d"); f = Face(T, (0, 0, 0), 180); f.plate([(-0.62, 0), (0.62, 0), (0.62, 0.95), (0, 1.5), (-0.62, 0.95)], -1.6, 0, wall); window(f, 0, 0.25, 0.62, 0.68)
    G = Mesh("g"); gable(G, 0.62, 0.8, 0.95, 0.58, colour, r, 0.24, 0.12, 0.02, 0.05); T.merge(G, (0.65, 0, 0), rot(0, 0, 90)); M.merge(T, (x, y, z), None, s)

# ------------------------------------------------------------------ small things
def lamp(f, u, z):
    f.box(u, z + 0.22, 0.12, 0.07, 0.07, 0.28, "MetalDark", 0.015); c = f.at(u, z, 0.26); f.M.lathe([(0, -0.16), (0.10, -0.15), (0.14, 0.12), (0, 0.12)], "Lamp", 6, c, smooth=False); f.M.lathe([(0.19, 0.11), (0.06, 0.25), (0, 0.28)], "MetalDark", 6, c, smooth=False)

def blob(M, c, rad, mat, r, seg=9, rings=6, squash=0.85):
    """Lumpy ball for bushes and trees, flat shaded."""
    t = np.linspace(-math.pi / 2, math.pi / 2, rings + 1); V = [[0, 0, -1]] + [[math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)] for i, b in enumerate(t[1:-1]) for a in np.linspace(0, 2 * math.pi, seg + 1)[:-1] + (i % 2) * math.pi / seg] + [[0, 0, 1]]
    V = np.array(V) * (1 + r.uniform(-0.09, 0.09, (len(V), 1))); T = []; n = len(V) - 1
    for a in range(seg):
        b = (a + 1) % seg; T += [[0, 1 + b, 1 + a], [n, n - seg + a, n - seg + b]]
        for i in range(rings - 2): p, q = 1 + i * seg, 1 + (i + 1) * seg; k = (i % 2); T += [[p + a, p + b, q + (b if k else a)], [q + a, p + (a if k else b), q + b]] if not k else [[p + a, p + b, q + b], [p + a, q + b, q + a]]
    T = np.array(T); W = V * rad * [1, 1, squash]; nn = np.cross(W[T[:, 1]] - W[T[:, 0]], W[T[:, 2]] - W[T[:, 0]]); bad = (nn * W[T].mean(1)).sum(1) < 0; T[bad] = T[bad][:, ::-1]; M.add(W + c, T, mat)

def bush(M, at, s, r, flower=None):
    at = np.array([*at, 0.0][:3])
    for i in range(3): a = r.uniform(0, 6.28); blob(M, at + [math.cos(a) * 0.32 * s * (i > 0), math.sin(a) * 0.32 * s * (i > 0), s * (0.42 - 0.10 * i)], s * (0.55 - 0.09 * i), "Bush" + "ABC"[r.integers(3)], r)
    if flower:
        for _ in range(9): d = norm(r.normal(0, 1, 3) + [-0.4, 0, 0.8]); M.ball(at + [0, 0, 0.42 * s] + d * [0.6, 0.6, 0.52] * s, 0.07, flower, 6, 4)

def flowers(M, c, half, r, mat, n=10, h=0.22):
    for i in range(n):
        p = np.asarray(c, float) + [r.uniform(-1, 1) * half[0], r.uniform(-1, 1) * half[1], 0]; blob(M, p + [0, 0, 0.05], 0.13, "Bush" + "AC"[i % 2], r, 6, 4)
        q = p + [r.normal(0, .03), r.normal(0, .03), h * r.uniform(0.7, 1.2)]; k = mat if isinstance(mat, str) else mat[i % len(mat)]; M.lathe([(0, -0.04), (0.10, 0.02), (0.045, 0.03), (0, 0.03)], k, 5, q, rot(r.uniform(-20, 20), r.uniform(-25, 5), 0), False); M.lathe([(0.035, 0.025), (0, 0.06)], "PetalYellow" if k != "PetalYellow" else "PetalWhite", 5, q, None, False)

def pot(M, at, r, s=1.0, plant="PetalPink"):
    at = np.array([*at, 0.0][:3]); M.lathe([(0, 0), (0.2 * s, 0), (0.28 * s, 0.34 * s), (0.34 * s, 0.35 * s), (0.34 * s, 0.47 * s), (0.27 * s, 0.47 * s), (0, 0.42 * s)], "Pot", 12, at, smooth=False)
    if plant == "Tree": M.cyl(at + [0, 0, 0.4 * s], at + [0, 0, 1.0 * s], 0.06 * s, 0.05 * s, "TimberA", 6); blob(M, at + [0, 0, 1.35 * s], 0.5 * s, "BushB", r); blob(M, at + [0, 0, 1.75 * s], 0.32 * s, "BushA", r)
    elif plant == "Box": blob(M, at + [0, 0, 0.75 * s], 0.42 * s, "BushB", r, 10, 7, 1.0)
    else: flowers(M, at + [0, 0, 0.45 * s], (0.2 * s, 0.2 * s), r, plant, 9)

def barrel(M, at, r=None, lying=False, s=1.0, turn=0, wood="TimberLight"):
    T = Mesh("b"); prof = [(0, 0), (0.36, 0), (0.45, 0.28), (0.47, 0.5), (0.45, 0.72), (0.36, 1.0), (0.31, 1.0), (0.31, 0.95), (0, 0.95)]; T.lathe(prof, wood, 14, (0, 0, -0.5), smooth=False); [T.lathe([(q, z - 0.05), (q + 0.02, z - 0.04), (q + 0.02, z + 0.04), (q - 0.01, z + 0.05)], "MetalDark", 14, (0, 0, -0.5), smooth=False) for z, q in ((0.12, 0.405), (0.36, 0.462), (0.64, 0.462), (0.88, 0.405))]
    M.merge(T, np.array([*at, 0.0][:3]) + [0, 0, 0.47 * s if lying else 0.5 * s], rot(0, 0, turn) @ (rot(0, 90, 0) if lying else np.eye(3)), s)

def crate(M, at, r, fill=None, turn=0, s=1.0):
    T = Mesh("c")
    for z in (0.10, 0.30): [T.box((q * 0.38, 0, z), (0.06, 0.62, 0.16), "TimberLight", None, 0.015) for q in (-1, 1)]; [T.box((0, q * 0.29, z), (0.76, 0.06, 0.16), "TimberPale", None, 0.015) for q in (-1, 1)]
    T.box((0, 0, 0.04), (0.74, 0.58, 0.05), "TimberA")
    if fill: T.box((0, 0, 0.2), (0.68, 0.5, 0.26), fill); [T.ball((r.uniform(-.28, .28), r.uniform(-.19, .19), 0.35 + r.uniform(0, .04)), 0.085, fill, 7, 5) for _ in range(20)]
    M.merge(T, np.array([*at, 0.0][:3]), rot(0, 0, turn), s)

def fence(M, a, b, r, gaps=()):
    a, b = np.array([*a, 0.0][:3]), np.array([*b, 0.0][:3]); L = np.linalg.norm(b - a); d = (b - a) / L; n = max(1, round(L / 1.55)); side = np.cross(Z, d) * 0.07
    for i in range(n + 1): p = a + d * L * i / n; M.box(p + [0, 0, 0.42], (0.17, 0.17, 0.95 + r.uniform(-.06, .06)), "TimberA", rot(r.normal(0, 2.5), r.normal(0, 2.5), math.degrees(math.atan2(d[1], d[0]))), 0.035)
    for i in range(n):
        if i in gaps: continue
        for z in (0.36, 0.68): M.beam(a + d * (L * i / n - 0.1) + side + [0, 0, z + r.normal(0, .035)], a + d * (L * (i + 1) / n + 0.1) + side + [0, 0, z + r.normal(0, .035)], 0.06, 0.14, "TimberLight" if (i + int(z * 9)) % 3 else "TimberB", 0.02)

def stones_path(M, a, b, r, wide=1.3):
    a, b = np.array([*a, 0.0][:3]), np.array([*b, 0.0][:3]); L = np.linalg.norm(b - a); d = (b - a) / L; side = np.cross(Z, d); s = 0.2
    while s < L:
        row = 2 + (r.random() < 0.6)
        for k in range(row):
            q = ((k + 0.5) / row - 0.5) * wide + r.normal(0, .05); rad = wide / row * r.uniform(0.40, 0.50); m = 7; t = np.linspace(0, 6.283, m + 1)[:-1] + r.uniform(0, 1); rr = rad * r.uniform(0.86, 1.1, m)
            c = a + d * (s + r.normal(0, .05)) + side * q; lo = np.column_stack([np.cos(t) * rr, np.sin(t) * rr * 0.86, np.full(m, -0.05)]) + c; hi = lo * 1; hi[:, 2] = 0.05; tp = (hi - c) * [0.82, 0.82, 1] + c; tp[:, 2] = 0.085
            V = np.concatenate([lo, hi, tp]); G = [[i + j * m, (i + 1) % m + j * m, (i + 1) % m + (j + 1) * m, i + (j + 1) * m] for j in range(2) for i in range(m)]; mat = "Stone" + "ACB"[r.integers(3)]; M.add(V, G, mat); M.add(tp, [list(range(m))], mat)
        s += wide / 2.3

def hay(M, at, r, turn=0, s=1.0):
    T = Mesh("h"); T.box((0, 0, 0.27), (0.95, 0.58, 0.52), "HayA", None, 0.08); [T.box((q, 0, 0.27), (0.06, 0.61, 0.55), "Rope", None, 0.08) for q in (-0.24, 0.24)]; M.merge(T, np.array([*at, 0.0][:3]), rot(0, 0, turn), s)
def hay_roll(M, at, turn=0, s=1.0):
    T = Mesh("h"); T.lathe([(0, -0.5), (0.55, -0.5), (0.63, -0.42), (0.63, 0.42), (0.55, 0.5), (0, 0.5)], "HayA", 14, (0, 0, 0.62), rot(90, 0, 0), False); [T.lathe([(q, 0.505), (q - 0.06, 0.52), (q - 0.12, 0.505)], "HayB", 14, (0, 0, 0.62), rot(s * 90, 0, 0), False) for q in (0.5, 0.3) for s in (-1, 1)]; M.merge(T, np.array([*at, 0.0][:3]), rot(0, 0, turn), s)

def sign(M, at, text, r, mat="TimberPale", turn=0, w=1.5):
    T = Mesh("s"); [T.box((0, q * w * 0.36, 0.55), (0.12, 0.12, 1.2), "TimberA", None, 0.03) for q in (-1, 1)]; f = Face(T, (0, 0, 0), 180); f.box(0, 1.05, 0.08, w, 0.55, 0.10, mat, 0.04); write(f, text, 0, 0.94, 0.26, 0.14); M.merge(T, np.array([*at, 0.0][:3]), rot(0, 0, turn))

def write(f, text, u, z, size, out=0.02, mat="TimberDark"):
    import bpy
    c = bpy.data.curves.new("t", "FONT"); c.body = text; c.size = size * 1.35; c.align_x = "CENTER"; c.extrude = 0.015; c.resolution_u = 2; c.offset = size * 0.018
    o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles()
    V = np.array([v.co[:] for v in me.vertices]); F = np.array([t.vertices[:] for t in me.loop_triangles]); bpy.data.objects.remove(o); bpy.data.curves.remove(c)
    f.M.add(f.at(u, z, out) + np.outer(V[:, 0], f.u) + np.outer(V[:, 1], Z) + np.outer(V[:, 2], f.n), F if np.dot(np.cross(f.u, Z), f.n) > 0 else F[:, ::-1], mat)

def vine_wall(M, f, u, w, h, r, n=26, grapes=False):
    """Leafy climber of soft lumps on a wall."""
    for i in range(n): t = r.random() ** 0.8; blob(M, f.at(u + r.normal(0, 1) * w * (0.2 + 0.25 * math.sin(t * 3)), 0.15 + t * h, 0.08), r.uniform(0.16, 0.30), "Bush" + "ABC"[r.integers(3)], r, 7, 5, 0.9)

def cloth(M, a, b, drop, mat, r):
    a, b = np.asarray(a, float), np.asarray(b, float); s = np.linspace(0, 1, 7); d = norm(np.cross(b - a, Z)); V = np.concatenate([a + (b - a) * s[:, None] + d * (0.05 * np.sin(s * 9) * k)[:, None] - Z * drop * k for k in (0, 1)]); F = np.array([[i, i + 1, i + 8, i + 7] for i in range(6)]); M.add(V, F, mat); side = np.dot(np.cross(V[1] - V[0], V[7] - V[0]), d); M.add(V - d * 0.02 * np.sign(side), F[:, ::-1], mat)

def ground(seed=0):
    """Hexagon for pictures only."""
    G = Mesh("ground"); a = np.radians(np.arange(0, 360, 60)); t = np.column_stack([np.cos(a) * HEX, np.sin(a) * HEX, np.zeros(6)]); G.add(t, [list(range(6))], "PreviewGrass"); b = t - [0, 0, 1.6]; V = np.concatenate([b, t]); G.add(V, [[i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6] for i in range(6)], "PreviewSide"); return G
