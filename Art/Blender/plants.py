"""Vines in every season, trees, grass and flowers."""
import math, sys
import numpy as np
from kit import Mesh, rot, norm, TEXTURES, render, HERE

SPACING, ROW = 16.4 / 14, 16.4          # metres between two vines, and the length of a row

# ------------------------------------------------------------------ leaf shapes
def vine_outline(n=1.0):
    """Five-lobed vine leaf in the XY plane; the stalk joins at the origin and the tip points to +Y."""
    half = [(0.0, -0.02), (0.13, -0.20), (0.30, -0.17), (0.40, 0.02), (0.31, 0.10), (0.50, 0.30), (0.45, 0.44), (0.24, 0.40), (0.24, 0.58), (0.10, 0.72), (0.0, 0.84)]
    return np.array(half + [(-x, y) for x, y in half[-2:0:-1]])

def vine_leaf():
    o = vine_outline()
    V = np.concatenate([[[0, 0.18]], o])
    z = -0.30 * np.abs(V[:, 0]) ** 1.3 - 0.16 * np.clip(V[:, 1], 0, 1) ** 2      # folded and hanging a little
    V3 = np.column_stack([V, z])
    n = len(o)
    F = np.array([[0, 1 + i, 1 + (i + 1) % n] for i in range(n)])
    F = F[:, ::-1] if np.cross(V3[F[0, 1]] - V3[F[0, 0]], V3[F[0, 2]] - V3[F[0, 0]])[2] < 0 else F
    uv = np.column_stack([V[:, 0] + 0.5, V[:, 1] + 0.18])[F]
    return V3, F, uv

def simple_leaf(w=0.35, fold=0.12):
    V = np.array([[0, 0, 0], [w, 0.38, fold], [0, 1, -0.12], [-w, 0.38, fold]], float)
    F = np.array([[0, 1, 2], [0, 2, 3]])
    return V, F, V[F][..., :2]

def leaf_texture():
    from PIL import Image, ImageDraw, ImageFilter
    S = 1024
    rng = np.random.default_rng(4)
    im = Image.new("L", (S, S), 0); d = ImageDraw.Draw(im)
    def px(x, y): return ((x + 0.5) * S, S - (y + 0.18) * S)
    tips = [(0, 0.84), (0.47, 0.40), (-0.47, 0.40), (0.36, -0.10), (-0.36, -0.10)]
    for tx, ty in tips:
        d.line([px(0, 0), px(tx, ty)], fill=255, width=9)
        L = math.hypot(tx, ty); ux, uy = tx / L, ty / L
        for k in np.linspace(0.18, 0.9, 8):
            for s in (-1, 1):
                l = 0.26 * (1 - k) + 0.05
                a = math.atan2(uy, ux) + s * 0.75
                p, q = (ux * k * L, uy * k * L), (ux * k * L + math.cos(a) * l, uy * k * L + math.sin(a) * l)
                d.line([px(*p), px(*q)], fill=190, width=4)
                for m in np.linspace(0.25, 0.9, 4):
                    r = (p[0] + (q[0] - p[0]) * m, p[1] + (q[1] - p[1]) * m)
                    b = a - s * 0.9
                    d.line([px(*r), px(r[0] + math.cos(b) * 0.05, r[1] + math.sin(b) * 0.05)], fill=110, width=2)
    vein = np.asarray(im.filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255
    soft = np.asarray(im.filter(ImageFilter.GaussianBlur(26)), np.float32) / 255
    noise = np.asarray(Image.fromarray((rng.random((64, 64)) * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC), np.float32) / 255
    fine = np.asarray(Image.fromarray((rng.random((400, 400)) * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC), np.float32) / 255
    base = np.array([0.085, 0.17, 0.035]) * (0.75 + 0.35 * noise + 0.18 * fine)[..., None]
    col = base * (1 + 0.5 * soft)[..., None]
    col = col * (1 - 0.6 * vein[..., None]) + np.array([0.24, 0.34, 0.11]) * 0.6 * vein[..., None]
    Image.fromarray((np.clip(col, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(TEXTURES + "/T_VineLeaf.png")

def frames(direction, up_jitter, rng, n):
    """Leaf orientations: +Y along direction, facing roughly up."""
    y = norm(direction)
    z = norm(np.array([0, 0, 1.0]) + rng.normal(0, up_jitter, (n, 3)))
    x = norm(np.cross(y, z)); z = np.cross(x, y)
    return np.stack([x, y, z], -1)

# ------------------------------------------------------------------ the vine
def vine_skeleton(seed, age=1.0):
    """Trunk, two arms along the wire (X) and the canes that grow up from them."""
    r = np.random.default_rng(seed)
    n = 9
    z = np.linspace(-0.12, 0.70, n)
    sway = np.cumsum(r.normal(0, 0.022, (n, 2)), 0)
    trunk = np.column_stack([sway[:, 0], sway[:, 1] * 0.7, z])
    trunk_r = (0.050 - 0.016 * np.linspace(0, 1, n)) * (0.55 + 0.6 * age) * (1 + r.normal(0, 0.14, n)); trunk_r[0] *= 1.5; trunk_r[-1] *= 1.3
    arms, canes = [], []
    for s in (-1, 1):
        t = np.linspace(0, 1, 7)
        arm = trunk[-1] + np.column_stack([s * t * SPACING * 0.47, r.normal(0, 0.012, 7) - trunk[-1][1] * t, 0.05 * np.sin(t * 2.2) + r.normal(0, 0.008, 7)])
        arm[0] = trunk[-1]
        arms.append((arm, np.linspace(0.026, 0.013, 7) * (0.7 + 0.5 * age)))
        for k in np.linspace(0.14, 0.98, 5):
            base = arm[0] + (arm[-1] - arm[0]) * k
            q = np.linspace(0, 1, 7)
            h = r.uniform(0.85, 1.22)
            lean = r.normal(0, [0.09, 0.10])
            c = base + np.column_stack([lean[0] * q + 0.03 * np.sin(q * 5 + r.random() * 6), lean[1] * q + 0.09 * r.normal() * q ** 3 + 0.03 * np.sin(q * 4 + r.random() * 6), h * q - 0.10 * q ** 4])
            canes.append(c)
    return trunk, trunk_r, arms, canes

def vine_wood(name, seed, age=1.0):
    m = Mesh(name)
    trunk, tr, arms, canes = vine_skeleton(seed, age)
    m.tube(trunk, tr, "Bark", 9)
    r = np.random.default_rng(seed + 50)
    for i in range(int(4 * age)):                       # old pruning knots
        p = trunk[r.integers(3, len(trunk))]; m.ball(p + r.normal(0, 0.02, 3), r.uniform(0.024, 0.042), "Bark", 7, 5)
    for a, ar in arms:
        m.tube(a, ar, "Bark", 7)
    return m

def vine_canes(name, seed, age=1.0):
    """The shoots of this year; pruning takes them away."""
    m = Mesh(name)
    for c in vine_skeleton(seed, age)[3]:
        m.tube(c, np.linspace(0.0058, 0.0025, len(c)), "Cane", 4, False)
    return m

def vine_leaves(name, seed, per_cane, size, spread=0.17, age=1.0):
    m = Mesh(name); r = np.random.default_rng(seed + 9)
    canes = vine_skeleton(seed, age)[3]
    P, D = [], []
    for c in canes:
        t = np.sort(r.uniform(0.03, 1.0, per_cane)) * (len(c) - 1)
        i = np.minimum(t.astype(int), len(c) - 2); f = (t - i)[:, None]
        p = c[i] * (1 - f) + c[i + 1] * f
        a = r.uniform(0, 2 * np.pi, per_cane)
        d = np.column_stack([np.cos(a) * 0.8, np.sin(a), r.uniform(-0.55, 0.15, per_cane)])
        P.append(p + d * r.uniform(0.2, 1, (per_cane, 1)) * spread * [0.7, 1, 0.4]); D.append(d)
    P, D = np.concatenate(P), np.concatenate(D)
    V, F, uv = vine_leaf()
    s = size * r.uniform(0.6, 1.15, len(P))
    return m.scatter(V, F, uv, "VineLeaf", P, frames(D, 0.45, r, len(P)), s)

def grapes(name, seed, clusters=11):
    m = Mesh(name); r = np.random.default_rng(seed + 77)
    _, _, arms, _ = vine_skeleton(seed)
    t = (1 + 5 ** 0.5) / 2
    ico = norm(np.array([[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]]))
    IF = np.array([[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]])
    vs, fs, mid = list(ico), [], {}
    def half(a, b):
        k = (min(a, b), max(a, b))
        if k not in mid: mid[k] = len(vs); vs.append(norm(vs[a] + vs[b]))
        return mid[k]
    for a, b, c in IF:
        x, y, z = half(a, b), half(b, c), half(c, a); fs += [[a, x, z], [b, y, x], [c, z, y], [x, y, z]]
    V, F = np.array(vs), np.array(fs)
    uv = np.zeros((len(F), 3, 2))
    P, S = [], []
    for k in range(clusters):
        arm = arms[k % 2][0]; f = r.uniform(0.1, 1)
        top = arm[0] + (arm[-1] - arm[0]) * f + np.array([0, r.choice([-1, 1]) * r.uniform(0.05, 0.12), r.uniform(0.0, 0.10)])
        L = r.uniform(0.13, 0.19); n = 42
        q = r.random(n) ** 0.8
        wide = 0.050 * (1 - q) ** 0.7 + 0.010
        a = np.arange(n) * 2.39996 + r.random()
        P.append(top + np.column_stack([np.cos(a) * wide, np.sin(a) * wide, -0.03 - q * L])); S.append(r.uniform(0.0085, 0.0115, n))
        m.tube([top + [0, 0, 0.05], top - [0, 0, 0.05]], 0.0025, "Cane", 4, False)
    P = np.concatenate(P)
    return m.scatter(V, F, uv, "GrapeRed", P, np.broadcast_to(np.eye(3), (len(P), 3, 3)), np.concatenate(S), True)

def trellis():
    m = Mesh("SM_Trellis"); r = np.random.default_rng(3); H = ROW / 2
    for x in np.linspace(-H, H, 5):
        end = abs(x) > H - 0.1
        lean = -np.sign(x) * 0.10 if end else 0
        m.tube([[x + lean * -1.5, 0, -0.3], [x, r.normal(0, 0.012), 1.86]], [0.045 if end else 0.034] * 2, "WoodGrey", 8)
        if end:
            m.tube([[x, 0, 1.7], [x + np.sign(x) * 0.65, 0, -0.02]], 0.004, "Iron", 4, False)
    for z, off in ((0.72, 0), (1.10, 0.035), (1.10, -0.035), (1.48, 0.035), (1.48, -0.035), (1.80, 0)):
        x = np.linspace(-H, H, 9)
        m.tube(np.column_stack([x, np.full(9, off), z - 0.012 * np.sin((x + H) / ROW * 4 * np.pi) ** 2]), 0.0035, "Steel", 3, False)
    return m

def drip():
    x = np.linspace(-ROW / 2, ROW / 2, 15)
    return Mesh("SM_DripLine").tube(np.column_stack([x, 0.05 + 0.02 * np.sin(x * 2), 0.42 - 0.02 * np.cos(x * 5)]), 0.012, "Rubber", 5, False)

def young():
    w, l, r = Mesh("SM_VineYoung_Wood"), Mesh("SM_VineYoung_Leaves"), np.random.default_rng(8)
    w.tube([[0.03, 0, -0.1], [0.03, 0, 1.0]], 0.009, "Wood", 5)
    c = np.column_stack([0.02 * np.sin(np.linspace(0, 5, 8)), 0.02 * np.cos(np.linspace(0, 5, 8)) - 0.02, np.linspace(-0.05, 0.62, 8)])
    w.tube(c, np.linspace(0.009, 0.003, 8), "Cane", 5)
    P = c[r.integers(2, 8, 20)]; a = r.uniform(0, 6.28, 20)
    D = np.column_stack([np.cos(a), np.sin(a), r.uniform(-0.3, 0.3, 20)])
    V, F, uv = vine_leaf()
    l.scatter(V, F, uv, "VineLeaf", P + D * 0.05, frames(D, 0.4, r, 20), 0.12 * r.uniform(0.6, 1.2, 20))
    return w, l

# ------------------------------------------------------------------ trees
def tree(name, seed, height, trunk_h, crown, leaf, leaf_size, n_leaves, bark="BarkTree", levels=4, trunk_r=0.24, clump=0.55, wleaf=0.35):
    """Branching skeleton pulled towards an ellipsoid crown, leaves in clumps at the twig ends."""
    m = Mesh(name); r = np.random.default_rng(seed)
    centre = np.array([0, 0, trunk_h + crown[2] * 0.75]); tips = []
    def grow(p, d, length, rad, lv):
        n = 6; pts = [np.array(p)]
        for i in range(n):
            d = norm(d + r.normal(0, 0.16, 3) + np.array([0, 0, 0.05]))
            pts.append(pts[-1] + d * length / n)
        e = rad * (0.62 if lv else 0.7)
        m.tube(pts, np.linspace(rad, e, n + 1), bark, 10 if lv == 0 else 6 if lv < 3 else 4, False)
        if lv >= 2: tips.extend(pts[3:])
        if lv >= levels: return
        kids = r.integers(3, 5) if lv < 2 else r.integers(2, 4)
        turn = r.random() * 6.28
        for k in range(kids):
            a = turn + k * 6.28 / kids + r.normal(0, 0.3)
            side = np.array([math.cos(a), math.sin(a), 0]) * crown[:1].repeat(3) / max(crown)
            nd = norm(d * r.uniform(0.35, 0.8) + side * r.uniform(0.7, 1.1) + [0, 0, 0.12])
            start = pts[-1] if k < 2 else pts[r.integers(3, n)]
            q = (start + nd * length - centre) / crown
            if (q ** 2).sum() > 1.15: nd = norm(nd + norm(centre - start) * 0.7)
            grow(start, nd, length * r.uniform(0.60, 0.80), e * r.uniform(0.55, 0.75), lv + 1)
    crown = np.array(crown, float)
    grow([0, 0, -0.3], [0, 0, 1], trunk_h + 0.3, trunk_r, 0)
    T = np.array(tips)
    k = r.integers(0, len(T), n_leaves)
    off = r.normal(0, 1, (n_leaves, 3)); off = norm(off) * r.random((n_leaves, 1)) ** 0.4 * clump * [1, 1, 0.65]
    D = norm(off + r.normal(0, 0.25, off.shape) + [0, 0, -0.1])
    V, F, uv = simple_leaf(wleaf)
    m.scatter(V, F, uv, leaf, T[k] + off, frames(D, 0.5, r, n_leaves), leaf_size * r.uniform(0.6, 1.3, n_leaves))
    return m

def cypress(name, seed, h=11.0, w=1.05):
    m = Mesh(name); r = np.random.default_rng(seed)
    m.tube([[0, 0, -0.3], [0, 0, h * 0.5], [0, 0, h * 0.93]], [0.2, 0.12, 0.02], "BarkTree", 8, False)
    n = 24000
    t = r.random(n) ** 0.85; z = 0.45 + t * (h - 0.5)
    a = r.uniform(0, 6.283, n)
    prof = w * np.minimum(1, (t / 0.10) ** 0.5) * np.clip(1 - t ** 2.3, 0.02, 1) ** 0.8
    lump = 1 + 0.10 * np.sin(a * 5 + z * 2.1) + 0.07 * np.sin(a * 9 - z * 4)
    rad = prof * lump * r.uniform(0.72, 1.0, n)
    P = np.column_stack([np.cos(a) * rad, np.sin(a) * rad, z])
    D = np.column_stack([np.cos(a) * 0.35, np.sin(a) * 0.35, np.ones(n)]) + r.normal(0, 0.16, (n, 3))
    y = norm(D); out = np.column_stack([np.cos(a), np.sin(a), np.zeros(n)]) + r.normal(0, 0.4, (n, 3))
    x = norm(np.cross(y, out)); zz = np.cross(x, y)
    V, F, uv = simple_leaf(0.16, 0.05)
    return m.scatter(V, F, uv, "CypressLeaf", P, np.stack([x, y, zz], -1), r.uniform(0.2, 0.4, n))

# ------------------------------------------------------------------ low plants
def blades(m, mat, n, radius, height, width, r, lean=0.35, centre=(0, 0)):
    """Curved grass blades made of three pieces."""
    a, q = r.uniform(0, 6.283, n), np.sqrt(r.random(n)) * radius
    base = np.column_stack([np.cos(a) * q + centre[0], np.sin(a) * q + centre[1], np.full(n, -0.02)])
    b = a + r.normal(0, 0.9, n); d = np.column_stack([np.cos(b), np.sin(b), np.zeros(n)]); s = np.column_stack([-np.sin(b), np.cos(b), np.zeros(n)])
    h = height * r.uniform(0.45, 1.15, n)[:, None]; l = lean * r.uniform(0.2, 1.3, n)[:, None] * h; w = width * r.uniform(0.7, 1.3, n)[:, None]
    up = np.array([0, 0, 1.0])
    rows = [base - s * w, base + s * w, base + d * l * 0.25 + up * h * 0.5 - s * w * 0.8, base + d * l * 0.25 + up * h * 0.5 + s * w * 0.8, base + d * l + up * h]
    V = np.stack(rows, 1).reshape(-1, 3)
    o = (np.arange(n) * 5)[:, None]
    m.add(V, np.array([[0, 1, 3, 2]]) + o, mat); m.add(V, np.array([[2, 3, 4]]) + o, mat)
    return m

def low_plants():
    out = []
    for i, (h, n, rad) in enumerate(((0.16, 110, 0.36), (0.26, 90, 0.34), (0.42, 80, 0.30))):
        out.append(blades(Mesh(f"SM_Grass_{'ABC'[i]}"), "GrassBlade", n, rad, h, 0.0045 + 0.0015 * i, np.random.default_rng(i)))
    r = np.random.default_rng(10)
    out.append(blades(blades(Mesh("SM_GrassTall"), "GrassGold", 60, 0.32, 0.85, 0.005, r, 0.3), "GrassBlade", 50, 0.3, 0.5, 0.006, r))
    V, F, uv = simple_leaf(0.42)
    # Field weeds
    m = Mesh("SM_Weed"); n = 46; a = r.uniform(0, 6.283, n); z = r.uniform(0.03, 0.42, n)
    D = np.column_stack([np.cos(a), np.sin(a), r.uniform(0.0, 0.7, n)])
    for k in range(5):
        m.tube([[0, 0, 0], [math.cos(k * 1.3) * 0.1, math.sin(k * 1.3) * 0.1, 0.45]], [0.005, 0.002], "BrambleLeaf", 3, False)
    m.scatter(V, F, uv, "BrambleLeaf", D * [0.10, 0.10, 0] + np.column_stack([np.zeros((n, 2)), z]), frames(D, 0.3, r, n), 0.17 * r.uniform(0.5, 1.2, n))
    out.append(blades(m, "GrassBlade", 40, 0.3, 0.4, 0.006, r))
    for name, mat, count in (("SM_Poppies", "Poppy", 9), ("SM_Daisies", "FlowerWhite", 16)):
        m = blades(Mesh(name), "GrassBlade", 46, 0.34, 0.26, 0.004, r)
        for k in range(count):
            p = np.append(r.uniform(-0.32, 0.32, 2), r.uniform(0.3, 0.5))
            m.tube([[p[0], p[1], 0], p], 0.0025, "GrassBlade", 3, False)
            b = np.linspace(0, 6.283, 7)[:-1]
            D = np.column_stack([np.cos(b), np.sin(b), np.full(6, 0.5)])
            m.scatter(V, F, uv, mat, np.repeat(p[None], 6, 0), frames(D, 0.05, r, 6), 0.045 if mat == "Poppy" else 0.028)
        out.append(m)
    m = Mesh("SM_Lavender")
    for k in range(150):
        a, q = r.random() * 6.283, r.random() ** 0.5
        d = np.array([math.cos(a) * q * 0.75, math.sin(a) * q * 0.75, 1.0]); b = d * [0.14, 0.14, 0]; t = b + d * r.uniform(0.36, 0.5)
        m.tube([b, t], 0.002, "OliveLeaf", 3, False); u = norm(d)
        m.tube([t - u * 0.02, t + u * 0.03, t + u * 0.09], [0.008, 0.011, 0.004], "Lavender", 5, False)
    out.append(blades(m, "OliveLeaf", 130, 0.2, 0.26, 0.004, r, 0.9))
    # Brambles that cover the neglected fields
    for s in range(2):
        m = Mesh(f"SM_Bramble_{'AB'[s]}"); P, DD = [], []
        for k in range(26):
            a = r.random() * 6.283; L = r.uniform(0.8, 1.7); H = r.uniform(0.6, 1.35); t = np.linspace(0, 1, 9)
            c = np.column_stack([np.cos(a) * L * t, np.sin(a) * L * t, 4 * H * t * (1 - t * 0.86) * 0.75]) + np.append(r.normal(0, 0.35, 2), 0)
            m.tube(c, np.linspace(0.009, 0.003, 9), "Cane", 4, False)
            i = r.integers(1, 9, 44); b = r.uniform(0, 6.283, 44)
            D = np.column_stack([np.cos(b), np.sin(b), r.uniform(-0.2, 0.5, 44)])
            P.append(c[i] + D * 0.06 + r.normal(0, 0.05, (44, 3))); DD.append(D)
        P, DD = np.concatenate(P), np.concatenate(DD)
        m.scatter(V, F, uv, "BrambleLeaf", P, frames(DD, 0.35, r, len(P)), 0.12 * r.uniform(0.6, 1.3, len(P)))
        out.append(blades(m, "GrassGold", 160, 1.2, 0.75, 0.005, r))
    # Rounded garden bush
    m = Mesh("SM_Bush"); n = 5200; d = norm(r.normal(0, 1, (n, 3))); d[:, 2] = np.abs(d[:, 2])
    lump = 1 + 0.12 * np.sin(d[:, 0] * 7) * np.cos(d[:, 1] * 6)
    m.scatter(V, F, uv, "TreeLeaf", d * [0.75, 0.75, 0.95] * (lump * r.uniform(0.75, 1, n))[:, None], frames(d + [0, 0, 0.2], 0.4, r, n), 0.075 * r.uniform(0.6, 1.3, n))
    out.append(m)
    return out

def all_plants():
    for i in range(3):
        yield vine_wood(f"SM_Vine_Wood_{'ABC'[i]}", i, 1.0)
        yield vine_leaves(f"SM_Vine_Leaves_{'ABC'[i]}", i, 34, 0.15)
        yield vine_canes(f"SM_Vine_Canes_{'ABC'[i]}", i)
        yield vine_leaves(f"SM_Vine_Half_{'ABC'[i]}", i, 21, 0.118, 0.12)
        yield vine_leaves(f"SM_Vine_Spring_{'ABC'[i]}", i, 9, 0.085, 0.07)
        yield grapes(f"SM_Vine_Grapes_{'ABC'[i]}", i)
    yield vine_wood("SM_Vine_Old_Wood", 21, 1.9)
    yield trellis(); yield drip(); yield from young()
    yield tree("SM_Oak_A", 1, 9, 2.6, (4.2, 4.2, 3.4), "TreeLeaf", 0.15, 44000)
    yield tree("SM_Oak_B", 5, 7, 2.0, (3.2, 3.2, 2.9), "TreeLeaf", 0.14, 34000, trunk_r=0.19)
    yield tree("SM_Olive", 9, 4.5, 1.25, (2.1, 2.1, 1.7), "OliveLeaf", 0.125, 17000, trunk_r=0.20, clump=0.34, wleaf=0.17)
    yield cypress("SM_Cypress_A", 1); yield cypress("SM_Cypress_B", 2, 8.0, 0.85)
    yield from low_plants()

if __name__ == "__main__":
    leaf_texture()
    if "--preview" in sys.argv:
        for i in range(-3, 4):
            for k in range(2):
                for nm in (vine_wood("w", i % 3), vine_canes("c", i % 3), vine_leaves("l", i % 3, 27, .155), grapes("g", i % 3)):
                    M = Mesh("x"); M.merge(nm, (i * SPACING, k * 2.05, 0)); M.build()
            blades(Mesh("gr"), "GrassBlade", 300, .5, .2, .005, np.random.default_rng(i + 5), centre=(i, 1)).build()
        for k in range(2):
            M = Mesh("t"); M.merge(trellis(), (0, k * 2.05, 0)); M.build()
        Mesh("gnd").add([[-9, -9, 0], [9, -9, 0], [9, 9, 0], [-9, 9, 0]], [[0, 1, 2, 3]], "Ground").build()
        render([], "/tmp/vine.png", (0, 1, .9), 7, 60, 25)
    elif "--trees" in sys.argv:
        x = 0
        for m, dx in ((tree("SM_Oak_A", 1, 9, 2.6, (4.2, 4.2, 3.4), "TreeLeaf", 0.15, 44000), 0), (cypress("c", 1), 7), (tree("SM_Olive", 9, 4.5, 1.25, (2.1, 2.1, 1.7), "OliveLeaf", 0.125, 17000, trunk_r=0.2, clump=.34, wleaf=.17), 11)):
            M = Mesh("x"); M.merge(m, (0, dx, 0)); M.build()
        for i, m in enumerate(low_plants()):
            M = Mesh("x"); M.merge(m, (-6, i * 1.7 - 3, 0)); M.build()
        Mesh("gnd").add([[-19, -19, 0], [29, -19, 0], [29, 29, 0], [-19, 29, 0]], [[0, 1, 2, 3]], "Ground").build()
        render([], "/tmp/trees.png", (-2, 4.5, 2.6), 24, 0, 22)
    else:
        for m in all_plants():
            m.export("Vineyard")
