"""Buildings the player can add to the estate. Origin at the centre of the footprint in WineData.cpp.

Every building is drawn with its front on -X and turned at the end, so that in the game the front faces the courtyard.
python estate.py writes them all; python estate.py SM_TankHall writes one; python estate.py --shots makes pictures.
"""
import sys, math
import numpy as np
from kit import Mesh, rot, norm
from masonry import *
from plants import simple_leaf, frames, vine_leaf, blades
from estate_parts import *

def steel_tank(M, at, r=0.9, h=3.0):
    x, y, z = at
    for a in (0.8, 2.4, 3.9, 5.5): M.cyl((x + math.cos(a) * r * 0.8, y + math.sin(a) * r * 0.8, z), (x + math.cos(a) * r * 0.8, y + math.sin(a) * r * 0.8, z + 0.5), 0.05, 0.05, "Steel", 8)
    M.lathe([(0, 0.32), (r * 0.6, 0.38), (r, 0.6), (r, h), (r * 0.7, h + 0.22), (0.24, h + 0.3), (0.24, h + 0.42), (0, h + 0.44)], "Steel", 36, at)
    for q in (0.75, h * 0.5, h - 0.15): M.lathe([(r, q - 0.03), (r + 0.018, q - 0.03), (r + 0.018, q + 0.03), (r, q + 0.03)], "Steel", 36, at, smooth=False)
    M.lathe([(0, 0), (0.24, 0), (0.24, 0.05), (0, 0.07)], "Steel", 20, (x - r - 0.01, y, z + 1.0), rot(0, -90, 0)); M.ball((x - r - 0.1, y, z + 1.0), 0.05, "Iron", 8, 6)
    M.tube([[x - r + 0.05, y + 0.3, z + 0.6], [x - r - 0.18, y + 0.3, z + 0.6], [x - r - 0.22, y + 0.3, z + 0.5]], 0.035, "Steel", 8)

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

def bay(T, x_front, half, eave, rise, mat, deep, op, over=0.35, seed=0):
    """Projecting gabled bay in the middle of a front. Its roof runs back into the main roof."""
    n = Mesh("bay"); hy = deep / 2                          # drawn with the ridge along Y, front on -Y
    W = shell(n, half, hy, eave, mat, {"left": [op]})
    gables(W, eave, rise, mat)
    e = eave - over * rise / half; X, Y = half + over, hy
    for s in (-1, 1):
        a = np.array([s * X, -Y - 0.32, e]); L = math.hypot(X, eave + rise - e)
        under(n, [a, [s * X, Y, e], [0, Y, eave + rise], [0, -Y - 0.32, eave + rise]])
        tiled_slope(n, a, [0, 1, 0], norm(np.array([-s * X, 0, eave + rise - e])), 2 * Y + 0.32, L, lambda q, t: t < L - 0.1, seed + s)
        ridge(n, (s * X, -Y - 0.27, e + 0.09), (0, -Y - 0.27, eave + rise + 0.09), seed + s, r=0.115)
        n.box((s * (half + 0.03), -Y - 0.02, eave - 0.12), (0.42, 0.34, 0.24), "Limestone", None, 0.03)
    ridge(n, [0, -Y - 0.32, eave + rise + 0.12], [0, Y, eave + rise + 0.12], seed, r=0.15)
    return n, W["left"], lambda: T.merge(n, (x_front + hy, 0, 0), rot(0, 0, -90))

def ridge_vent(M, y, top, r=0.55):
    """Louvred turret on the ridge that lets the fermentation gas out."""
    h = 1.15
    M.box((0, y, top + h / 2 - 0.35), (2 * r, 2 * r, h + 0.1), "WoodDark", None, 0.02)
    for s in (-1, 1):
        for k in range(6):
            z = top + 0.05 + k * 0.125
            M.box((s * (r + 0.02), y, z), (0.02, 2 * r - 0.14, 0.13), "WoodSilver", rot(0, s * 35, 0), 0.004, True); M.box((0, y + s * (r + 0.02), z), (2 * r - 0.14, 0.02, 0.13), "WoodSilver", rot(-s * 35, 0, 0), 0.004, True)
        for t in (-1, 1): M.box((s * r, y + t * r, top + 0.35), (0.12, 0.12, 1.0), "WoodSilver", None, 0.01, True)
    z = top + h - 0.32
    V = [[-r - .2, y - r - .2, z], [r + .2, y - r - .2, z], [r + .2, y + r + .2, z], [-r - .2, y + r + .2, z], [0, y, z + 0.62]]
    for f in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)): M.add(np.array([V[i] for i in f]), [[0, 1, 2]], "ZincRoof")
    M.add(np.array(V[:4]), [[3, 2, 1, 0]], "ZincRoof"); M.lathe([(0, 0), (0.05, 0), (0.09, 0.09), (0.03, 0.17), (0.02, 0.45), (0, 0.5)], "ZincRoof", 10, (0, y, z + 0.58))

def shutters(M, W, a, c, b, d, mat="Shutter", swing=-6, slats=True):
    for h, s in ((a, -1), (b, 1)): shutter(M, W, h + s * 0.02, c, d, (b - a) / 2, s, mat, swing, slats)

def tank_hall():
    """The fermenting hall: a long stone chai with a tall gateway, half open on the steel tanks."""
    T = Mesh("t"); r = np.random.default_rng(61); hx, hy, e, rise = 3.7, 6.6, 3.5, 2.6; mat = "WallHouse"
    wins = [(u - 0.55, 1.0, u + 0.55, 2.55) for u in (1.35, 3.35, 9.85, 11.85)]
    big = (2.6, 0.95, 4.8, 3.0)
    side = (5.75, 0, 6.65, 2.15)
    ops = {"front": wins + [(4.65, 0, 8.55, e)], "back": [(u - 0.4, 1.9, u + 0.4, 2.7) for u in (1.6, 4.1, 6.6, 9.1, 11.6)], "right": [big], "left": [big, side]}
    W = shell(T, hx, hy, e, mat, ops); gables(W, e, rise, mat); cornice(T, {k: W[k] for k in ("front", "back")}, e)
    for w in wins: arch_window(W["front"], w[0], w[1], w[2], 2.0, 0.55)
    for o in ops["back"]: window(W["back"], *o, 1, 1, curtain=False)
    for s in ("left", "right"):
        arch_window(W[s], big[0], big[1], big[2], 1.9, 1.1, 3, 4); oculus(W[s], hx, 4.4, 0.32)
        W[s].box(hx, e - 0.05, 0.03, 2 * hx + 0.1, 0.16, 0.12, "Limestone", 0.02)
    door(W["left"], side[0], side[3], side[2], 1, "ShutterWine", plank=True)
    roof(T, hx, hy, e, rise, 0.45, 0.28, 61, 0.9); gutters(T, hx, hy, e, rise, 0.45, sides=(1,)); 
    for y in (-3.9, 3.9): ridge_vent(T, y, e + rise + 0.12, 0.42)
    # Gateway bay
    half, be = 1.95, 3.95; b, F, done = bay(T, -hx - 0.75, half, be, 1.4, mat, 3.4, (0.55, 0, 3.35, 3.3), seed=66)
    arch_fill(F, 0.55, 1.9, 3.35, 1.4); arch_stones(F, 0.55, 0, 3.35, 1.9, 1.4, 0.30)
    double_door(F, 0.55, 3.35, 1.9, "ShutterWine", 1.35, (118, 128), 0.25)
    F.box(half, be - 0.03, 0.04, 2 * half + 0.16, 0.30, 0.16, "Limestone", 0.03); oculus(F, half, 4.62, 0.2)
    lettering(b, F, "CHAI", half, be - 0.10, 0.17, out=0.135)
    lantern(F, 0.14, 2.0); lantern(F, 3.76, 2.0); done()
    # What you see through the open gate
    room(T, -hx - 0.35, 1.2, -2.6, 2.6, 3.4)
    for x, y in ((-2.4, -1.45), (-2.4, 1.45), (-0.6, -1.45), (-0.6, 1.45)): steel_tank(T, (x, y, 0.02), 0.66, 2.15)
    T.box((-1.0, 0, 3.3), (2.6, 0.10, 0.06), "Lamp")
    for y in (-5.4, 5.4): lantern(W["front"], hy - y * 0.79, 2.0)
    # Doorstep, crates of the harvest and pots by the gate
    T.box((-hx - 0.62, 0, -0.01), (0.72, 2.76, 0.10), "Limestone", None, 0.03)
    for y, n in ((-2.55, 3), (-3.17, 2)):
        for k in range(n): slat_crate(T, (-hx - 0.52, y, k * 0.30), r)
    for y in (2.45, -6.2): pot(T, (-hx - 0.5, y, 0), 0.8, r, "Box")
    climber(T, W["front"], 12.8, 3.2, 1.9, 1100, 5, wins); climber(T, W["left"], 1.0, 3.9, 2.4, 1700, 8, [big])
    weeds(T, around(hx, hy, 0.6, r, skip=lambda x, y: x < -hx and abs(y) < 2.3), r, 14, 0.28)
    return weathered(turned("SM_TankHall", T, 90), 61, 0.45, 0.25)

def slat_crate(M, at, r, fill=None):
    x, y, z = at
    for s in (-1, 1):
        for k in range(3): M.box((x + s * 0.19, y, z + 0.05 + k * 0.09), (0.014, 0.56, 0.07), "Wood", None, 0.003, True); M.box((x, y + s * 0.28, z + 0.05 + k * 0.09), (0.38, 0.014, 0.07), "Wood", None, 0.003, True)
    M.box((x, y, z + 0.02), (0.38, 0.56, 0.02), "Wood", None, 0.0, True)
    if fill:
        for i in range(60): M.ball((x + r.uniform(-.16, .16), y + r.uniform(-.24, .24), z + 0.2 + r.uniform(0, .06)), 0.032, fill, 6, 4)

def barrel_cellar():
    """The barrel cellar: low, thick and cool, with buttresses, a hipped mossy roof and a carved gateway."""
    T = Mesh("t"); r = np.random.default_rng(71); hx, hy, e, rise = 4.2, 5.2, 2.6, 2.6; mat = "WallRustic"; cx = 1.2
    B = Mesh("b"); vents = [(u - 0.26, 1.25, u + 0.26, 1.8) for u in (1.45, 3.2, 7.2, 8.95)]
    ops = {"front": vents + [(3.75, 0, 6.65, e)], "back": [(u - 0.26, 1.25, u + 0.26, 1.8) for u in (2.1, 5.2, 8.3)], "right": [(u - 0.26, 1.25, u + 0.26, 1.8) for u in (2.5, 5.9)], "left": [(u - 0.26, 1.25, u + 0.26, 1.8) for u in (2.5, 5.9)]}
    W = shell(B, hx, hy, e, mat, ops, 0.6)
    for s, os in ops.items():
        for o in os:
            if o[1] == 0: continue
            surround(W[s], *o, sill=False); W[s].quad([(o[0], o[1]), (o[2], o[1]), (o[2], o[3]), (o[0], o[3])], "Interior", -0.4)
            for k in range(3): B.tube([W[s].at(o[0] + 0.14 + k * 0.14, o[1], -0.12), W[s].at(o[0] + 0.14 + k * 0.14, o[3], -0.12)], 0.013, "Iron", 5, False)
    cornice(B, W, e, 0.22)
    # Battered buttresses
    for s, us in (("front", (0.5, 2.35, 8.05, 9.9)), ("back", (0.5, 3.65, 6.75, 9.9)), ("left", (0.9, 4.2, 7.5)), ("right", (0.9, 4.2, 7.5))):
        for u in us:
            w = W[s]
            for k, (z, h, d) in enumerate(((0.38, 0.76, 0.56), (1.09, 0.66, 0.42), (1.72, 0.6, 0.28))): w.box(u, z, d / 2 - 0.05, 0.62 - 0.05 * k, h, d + 0.1, mat, 0.03)
            for z, d in ((0.79, 0.58), (1.45, 0.44), (2.05, 0.32)): B.box(w.at(u, z, d / 2 - 0.02), (0.66, d + 0.06, 0.09), "Limestone", w.R @ rot(-24 if np.linalg.det(w.R) > 0 else -24, 0, 0), 0.02)
    hip_roof(B, hx, hy, e, rise, 0.5, 73, 1.3)
    # Carved gateway with a pediment
    P = Mesh("p"); ph, pw = 3.15, 1.8
    F = Wall(P, (-0.55, pw, 0), (0, -1, 0), (-1, 0, 0), 2 * pw, ph, "Limestone", 0.55, [(pw - 1.1, 0, pw + 1.1, 2.6)])
    arch_fill(F, pw - 1.1, 1.5, pw + 1.1, 1.1, "Limestone"); arch_stones(F, pw - 1.1, 0, pw + 1.1, 1.5, 1.1, 0.26, 0.05)
    for s in (-1, 1):
        P.box((0.6, s * pw, ph / 2), (2.3, 0.02, ph), "Limestone"); F.box(pw + s * (pw - 0.22), 1.3, 0.05, 0.34, 2.6, 0.16, "Limestone", 0.03)
        F.box(pw + s * (pw - 0.22), 0.2, 0.08, 0.44, 0.36, 0.24, "Limestone", 0.03); F.box(pw + s * (pw - 0.22), 2.64, 0.08, 0.44, 0.12, 0.24, "Limestone", 0.02)
    F.box(pw, 2.98, 0.07, 2 * pw + 0.2, 0.36, 0.18, "Limestone", 0.02); F.box(pw, 3.22, 0.13, 2 * pw + 0.5, 0.14, 0.34, "Limestone", 0.03)
    tri = [(-0.2, 3.28), (2 * pw + 0.2, 3.28), (pw, 4.1)]; F.quad(tri, "Limestone", 0.02)
    for s in (-1, 1):
        n = math.degrees(math.atan2(0.82, pw + 0.2)); m = F.at(pw + s * (pw + 0.2) / 2, 3.74, 0.13); P.box(m, (2.26, 0.42, 0.15), "Limestone", F.R @ rot(0, s * n, 0), 0.03)
        a = np.array([-0.75, s * (pw + 0.3), 3.33]); t = np.array([-0.75, 0, 4.2]); back = np.array([3.0, 0, 0]); under(P, [a, a + back, t + back, t], "Lead", 0.05)
    lettering(P, F, "MDCCCLXXXVII", pw, 2.90, 0.18, out=0.17); oculus(F, pw, 3.62, 0.12, False)
    double_door(F, pw - 1.1, pw + 1.1, 1.5, "WoodDark", 1.05, (0, 0), 0.32)
    lantern(F, 0.17, 1.95); lantern(F, 2 * pw - 0.17, 1.95)
    for i, (d, w) in enumerate(((0.85, 2.9), (0.45, 2.5))): P.box((-0.55 - d / 2 + 0.05, 0, 0.05 + 0.1 * i), (d, w, 0.12), "Limestone", None, 0.025)
    B.merge(P, (-hx - 0.1, 0, 0)); stack(B, 1.2, -2.6, 4.0, 5.7, 0.5, 0.75, 1)
    # Barrels under a lean-to on the right hand side of the front
    T.merge(B, (cx, 0, 0)); f = cx - hx
    for y0, y1 in ((2.5, 4.95), (-4.95, -2.5)):
        for y in (y0, y1): T.beam((f - 1.95, y, 0), (f - 1.95, y, 1.85), 0.15, 0.15, "Wood", 0.012); T.beam((f - 1.95, y, 1.35), (f - 1.5, y, 1.9), 0.09, 0.10, "Wood")
        T.beam((f - 1.95, y0 - 0.15, 1.9), (f - 1.95, y1 + 0.15, 1.9), 0.14, 0.18, "Wood"); shed_roof(T, f - 2.25, f + 0.02, y0 - 0.25, y1 + 0.25, 1.88, 2.36, int(abs(y0) * 7), 1.2)
        for z in (0.07,):
            for x in (f - 1.7, f - 1.15): T.beam((x, y0 + 0.1, z), (x, y1 - 0.1, z), 0.12, 0.12, "WoodDark")
        for i in range(3): barrel(T, (f - 1.42, y0 + 0.46 + i * 0.76, 0.48), rot(0, 90, 0))
        for i in range(2): barrel(T, (f - 1.42, y0 + 0.84 + i * 0.76, 1.10), rot(0, 90, 0))
    barrel(T, (f - 1.25, 1.98, 0.45)); barrel(T, (f - 1.3, -1.98, 0.45)); pot(T, (f - 1.3, -1.98, 0.9), 0.55, r)
    M2 = Mesh("w"); WL = Wall(M2, (cx - hx, -hy, 0), (1, 0, 0), (0, -1, 0), 2 * hx, e, mat); climber(T, WL, 5.8, 2.7, 4.4, 2900, 14, ops["left"])
    WR = Wall(M2, (cx + hx, hy, 0), (-1, 0, 0), (0, 1, 0), 2 * hx, e, mat); climber(T, WR, 2.0, 2.6, 3.0, 1600, 15, ops["right"])
    weeds(T, [(x + cx, y) for x, y in around(hx, hy, 0.5, r, 0.45, lambda x, y: x < 0 and abs(y) < 5)], r, 16, 0.35)
    return weathered(Mesh("SM_BarrelCellar").merge(T), 71, 0.95, 0.75)

def worker_house():
    """A farmhouse for six: rooms under the roof, a porch, a kitchen wing, washing on the line and a kitchen garden."""
    T = Mesh("t"); r = np.random.default_rng(81); hx, hy, e, rise = 2.9, 4.2, 3.05, 2.5; mat = "FacadeCream"; H = Mesh("h"); cx, cy = 1.4, 0.95
    low = [(u - 0.45, 0.9, u + 0.45, 2.2) for u in (1.35, 5.3, 7.15)]; dr = (2.95, 0, 3.9, 2.15)
    ops = {"front": low + [dr], "back": [(u - 0.42, 0.95, u + 0.42, 2.15) for u in (1.3, 4.2, 7.1)], "right": [(1.2, 0.95, 2.1, 2.2), (3.7, 0.95, 4.6, 2.2)]}
    W = shell(H, hx, hy, e, mat, ops); gables(W, e, rise, mat); F = W["front"]
    for s, os in ops.items():
        for o in os:
            if o[1] == 0: continue
            window(W[s], *o); shutters(H, W[s], *o, "ShutterBlue", -r.uniform(3, 12))
    door(F, dr[0], dr[3], dr[2], 1, "ShutterBlue")
    cornice(H, {k: W[k] for k in ("front", "back")}, e, 0.18)
    roof(H, hx, hy, e, rise, 0.45, 0.25, 81, 1.0); gutters(H, hx, hy, e, rise, 0.45)
    for s in ("left", "right"): oculus(W[s], hx, 3.75, 0.26)
    for y in (-2.75, 0.0, 2.75): small_dormer(H, -1.95, y, 3.80)
    stack(H, 0.35, hy - 0.4, 4.6, 6.35, 0.52, 0.8)
    for o in low: window_box(H, F, (o[0] + o[2]) / 2, o[1] - 0.02, 0.9, r)
    # Porch
    y = hy - 3.42
    for s in (-1, 1): H.beam((-hx - 1.35, y + s * 1.0, 0), (-hx - 1.35, y + s * 1.0, 2.35), 0.13, 0.13, "Wood"); H.beam((-hx - 1.35, y + s * 1.0, 1.85), (-hx - 1.35, y + s * 0.6, 2.36), 0.08, 0.08, "Wood"); H.beam((-hx, y + s * 1.0, 2.45), (-hx - 1.45, y + s * 1.0, 2.36), 0.09, 0.12, "Wood")
    H.beam((-hx - 1.35, y - 1.25, 2.42), (-hx - 1.35, y + 1.25, 2.42), 0.12, 0.14, "Wood"); shed_roof(H, -hx - 1.62, -hx + 0.02, y - 1.35, y + 1.35, 2.42, 2.98, 5)
    H.box((-hx - 0.7, y, 0.06), (1.7, 2.3, 0.14), "Limestone", None, 0.03); lantern(F, 4.32, 1.8)
    T.merge(H, (cx, cy, 0)); f = cx - hx
    # Kitchen wing on the left end
    K = Mesh("k"); k_op = {"front": [(0.45, 0.85, 1.3, 1.8)], "left": [(1.6, 0, 2.45, 1.95)]}; KW = shell(K, 2.0, 0.9, 2.1, "WallHouse", k_op)
    window(KW["front"], *k_op["front"][0]); shutters(K, KW["front"], *k_op["front"][0], "ShutterBlue"); door(KW["left"], 1.6, 1.95, 2.45, 1, "ShutterBlue", plank=True)
    for s in (-1, 1): K.add([[-2.0, s * 0.9, 2.1], [2.0, s * 0.9, 2.1], [2.0, s * 0.9, 2.8]], [[0, 1, 2]] if s < 0 else [[2, 1, 0]], "WallHouse")
    K.add([[2.0, -0.9, 2.1], [2.0, 0.9, 2.1], [2.0, 0.9, 2.8], [2.0, -0.9, 2.8]], [[0, 1, 2, 3]], "WallHouse")
    shed_roof(K, -2.35, 2.2, -1.12, 0.9, 2.07, 2.87, 9); T.merge(K, (cx + 0.5, cy - hy - 0.9, 0))
    # Front garden behind a low wall
    garden_wall(T, [(-4.75, -5.3), (-4.75, 0.75)], 0.72, r); garden_wall(T, [(-4.75, 2.75), (-4.75, 5.35), (f, 5.35)], 0.72, r); garden_wall(T, [(-4.75, -5.3), (f, -5.3)], 0.72, r)
    paving(T, -4.9, f - 1.5, cy + y - 0.75, cy + y + 0.75, r, z=0.06); porch = cy + y
    for i, x in enumerate((-3.95, -2.95)):                      # kitchen garden
        T.box((x, -3.2, 0.12), (0.75, 3.2, 0.24), "WoodSilver", None, 0.01, True); T.box((x, -3.2, 0.2), (0.67, 3.12, 0.14), "BarkTree")
        for k in range(8): flower_bed(T, (x, -4.6 + k * 0.4, 0.26), (0.24, 0.12), r, 26, ("Poppy", "FlowerWhite")[i], ("IvyLight", "OliveLeaf")[k % 2], 0.24 if k % 3 else 0.42)
    for y in (2.75, 5.0): T.beam((-3.2, y, 0), (-3.2, y, 1.9), 0.08, 0.08, "WoodSilver"); T.beam((-3.55, y, 1.82), (-2.85, y, 1.82), 0.06, 0.07, "WoodSilver")
    for x in (-3.45, -2.95): T.tube([[x, 2.75, 1.83], [x, 3.9, 1.77], [x, 5.0, 1.83]], 0.006, "Linen", 4, False)
    for x, y0, w, h, mm in ((-3.45, 2.9, 1.1, 1.1, "Linen"), (-2.95, 2.95, 0.5, 0.7, "HiveBlue"), (-2.95, 3.6, 1.2, 1.05, "Canvas"), (-3.45, 4.2, 0.5, 0.6, "ShutterWine")): cloth(T, (x, y0, 1.79), w, h, mm, r)
    T.box((f - 0.32, cy - 2.85, 0.46), (0.40, 1.5, 0.05), "Wood", None, 0.01, True); T.box((f - 0.11, cy - 2.85, 0.78), (0.04, 1.5, 0.22), "Wood", None, 0.01, True)
    for s in (-1, 1): T.box((f - 0.3, cy - 2.85 + s * 0.6, 0.23), (0.34, 0.06, 0.46), "Wood", None, 0.008, True)
    for yy in (porch - 1.15, porch + 1.15): pot(T, (f - 1.7, yy, 0), 0.8, r)
    wood_pile(T, (cx + hx + 0.32, cy - 2.2, 0), 2.0, 5, r, along="y")
    climber(T, Wall(Mesh("x"), (f, cy + hy, 0), (0, -1, 0), (-1, 0, 0), 2 * hy, e, mat), 4.6, 2.7, 1.3, 520, 21, ops["front"], rose=True)
    weeds(T, [(x + cx, y + cy) for x, y in around(hx, hy, 0.6, r, skip=lambda x, y: x < -hx and -0.5 < y < 2.2)], r, 12, 0.25)
    return weathered(Mesh("SM_WorkerHouse").merge(T), 81, 0.6, 0.3)

def small_dormer(M, x, y, z0, mat="FacadeCream"):
    W = Wall(M, (x, y + 0.55, z0), (0, -1, 0), (-1, 0, 0), 1.1, 1.0, mat, 0.12, [(0.22, 0.12, 0.88, 0.92)]); window(W, 0.22, 0.12, 0.88, 0.92, 1, 2, trim=False)
    W.face([W.at(0, 1.0), W.at(1.1, 1.0), W.at(0.55, 1.42)], W.n, mat); deep = 2.2
    for s in (-1, 1):
        M.box((x + deep / 2, y + s * 0.52, z0 + 0.5), (deep, 0.06, 1.0), mat)
        a, t = np.array([x - 0.2, y + s * 0.74, z0 + 0.84]), np.array([x - 0.2, y, z0 + 1.44]); b = np.array([deep, 0, 0]); under(M, [a, a + b, t + b, t], thick=0.05)
        L = np.linalg.norm(t - a); tiled_slope(M, a, (1, 0, 0), norm(t - a), deep, L, lambda q, v: v < L - 0.05, int(y * 5) + 50 + s)
    ridge(M, (x - 0.2, y, z0 + 1.53), (x + deep, y, z0 + 1.53), 3, r=0.12)
    M.box((x - 0.05, y, z0 + 0.06), (0.16, 0.95, 0.07), "Limestone", None, 0.015)

def garden_wall(M, pts, h, r, mat="WallRustic", w=0.34):
    """Low stone wall along points, with rounded cap stones."""
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        a, b = np.array([ax, ay, 0.0]), np.array([bx, by, 0.0]); L = np.linalg.norm(b - a); d = (b - a) / L; R = np.stack([d, np.cross(Z, d), Z], 1)
        M.box((a + b) / 2 + Z * h / 2, (L + w - 0.03, w, h - 0.01 * (abs(d[0]) > 0.5)), mat, R, 0.02); s = -w / 2
        while s < L + w / 2 - 0.05:
            q = min(r.uniform(0.35, 0.65), L + w / 2 - s); M.box(a + d * (s + q / 2) + Z * (h + 0.05 + r.uniform(0, 0.02)), (q - 0.014, w + 0.10, 0.12), "Limestone", R @ rot(r.normal(0, 1.4), 0, r.normal(0, 1.2)), 0.03); s += q

def cloth(M, at, w, h, mat, r):
    """Washing on a line along Y."""
    n, m = 10, 7; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m)); ph = r.uniform(0, 6)
    x = 0.07 * v * np.sin(u * 9 + ph + v * 2) + 0.10 * v ** 2
    V = np.column_stack([(at[0] + x).ravel(), (at[1] + u * w).ravel(), (at[2] - v * h - 0.03 * np.sin(u * math.pi)).ravel()])
    F = np.array([[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(m - 1) for i in range(n - 1)])
    M.add(V, F, mat, None, True); M.add(V + [0.006, 0, 0], F[:, ::-1], mat, None, True)

def wood_pile(M, at, length, rows, r, along="y", mat="BarkTree"):
    """Split logs stacked against a wall, ends outwards."""
    T = Mesh("w")
    for i in range(rows):
        for k in range(int(length / 0.21)):
            c = np.array([0, -length / 2 + 0.12 + k * 0.21 + (i % 2) * 0.10, 0.11 + i * 0.185]); q = r.uniform(0.085, 0.112); d = r.normal(0, 0.03)
            T.tube([c - [0.24 + d, 0, 0], c + [0.24 + d, 0, 0]], q, mat, 8, False)
            for s in (-1, 1): T.disc([c + [s * 0.24 + d, math.cos(a) * q, math.sin(a) * q] for a in np.linspace(0, 2 * math.pi, 9)[:-1]], "Straw", s < 0)
    M.merge(T, at, rot(0, 0, 0 if along == "y" else 90))

def tasting_room():
    """The tasting room: tall glazed arches onto a vine-covered terrace."""
    T = Mesh("t"); r = np.random.default_rng(91); hx, hy, e, rise = 2.05, 4.5, 3.15, 1.5; mat = "FacadeRose"; cx = 2.05
    B = Mesh("b"); doors = [(u - 0.8, 0, u + 0.8, 2.55) for u in (1.8, 4.5, 7.2)]; side = (1.45, 0.85, 2.65, 2.45)
    ops = {"front": doors, "left": [side], "right": [side], "back": [(u - 0.38, 1.5, u + 0.38, 2.4) for u in (1.7, 4.5, 7.3)]}
    W = shell(B, hx, hy, e, mat, ops); F = W["front"]; cornice(B, W, e, 0.24)
    for a, c, b, d in doors:
        arch_window(F, a, 0.02, b, 1.75, 0.8, 2, 4, "ShutterWine", sill=False)
        for s in (-1, 1): F.box((a + b) / 2 + s * 0.06, 1.0, -0.17, 0.02, 0.16, 0.04, "Brass", 0.004)
    for s in ("left", "right"): arch_window(W[s], side[0], side[1], side[2], 1.85, 0.6, 2, 3, "ShutterWine")
    for o in ops["back"]: window(W["back"], *o, 1, 1, curtain=False)
    hip_roof(B, hx, hy, e, rise, 0.5, 91, 0.8); stack(B, 0.8, -3.0, 3.7, 5.4, 0.5, 0.75, 1)
    # Glazed lantern on the ridge
    main, B = B, Mesh("turret"); top = 0
    B.box((0, 0, top + 0.18), (1.3, 1.9, 0.9), "Limestone", None, 0.02); B.box((0, 0, top + 0.98), (1.12, 1.72, 0.72), "Glass")
    for x in (-0.58, 0.58):
        for y in (-0.88, -0.44, 0, 0.44, 0.88): B.box((x, y, top + 0.98), (0.07, 0.06, 0.74), "Paint", None, 0.008)
    for y in (-0.88, 0.88): B.box((0, y, top + 0.98), (0.06, 0.07, 0.74), "Paint", None, 0.008)
    q = [(-0.8, -1.1), (0.8, -1.1), (0.8, 1.1), (-0.8, 1.1)]; z = top + 1.36; pk = [(0, -0.35), (0, 0.35)]
    for f in ([q[3], q[0], pk[0], pk[1]], [q[1], q[2], pk[1], pk[0]], [q[0], q[1], pk[0]], [q[2], q[3], pk[1]]): B.add(np.array([[*p, z + (0.5 if p in pk else 0)] for p in f]), [list(range(len(f)))], "ZincRoof")
    B.add(np.array([[*p, z] for p in q]), [[3, 2, 1, 0]], "ZincRoof"); B.lathe([(0, 0), (0.04, 0), (0.08, 0.08), (0.02, 0.16), (0.015, 0.5), (0, 0.55)], "ZincRoof", 10, (0, 0, z + 0.45))
    B = main.merge(B, (0, 0, e + rise - 0.05), None, 0.72)
    for u in (3.15, 5.85): lantern(F, u, 1.9)
    T.merge(B, (cx, 0, 0)); f = cx - hx
    # Terrace with a pergola
    paving(T, -4.55, f - 0.02, -4.9, 4.9, r, z=0.10, size=0.75); x0 = -4.1
    for y in np.linspace(-4.45, 4.45, 5):
        T.box((x0, y, 0.22), (0.42, 0.42, 0.5), "Limestone", None, 0.03); T.beam((x0, y, 0.45), (x0, y, 2.40), 0.17, 0.17, "Wood", 0.014)
        T.beam((x0 - 0.4, y, 2.62), (f, y, 2.62), 0.10, 0.18, "Wood"); T.beam((x0, y, 1.85), (x0 + 0.55, y, 2.53), 0.08, 0.09, "Wood")
        if abs(y) > 0.1: T.beam((x0, y, 1.85), (x0, y - np.sign(y) * 0.55, 2.37), 0.08, 0.09, "Wood")
    T.beam((x0, -4.8, 2.44), (x0, 4.8, 2.44), 0.14, 0.17, "Wood")
    for x in np.linspace(x0 - 0.3, f - 0.65, 8): T.beam((x, -4.75, 2.76), (x, 4.75, 2.76), 0.05, 0.06, "Wood")
    n = 4000; P = np.column_stack([r.uniform(x0 - 0.5, f - 0.6, n), r.uniform(-4.85, 4.85, n), 2.79 + abs(r.normal(0, 0.10, n))])
    P = P[np.sin(P[:, 0] * 1.7 + 1) + np.cos(P[:, 1] * 1.1 + P[:, 0]) + r.normal(0, 0.5, n) > 0.15]; n = len(P)
    hang = r.random(n) < 0.10; P[hang, 2] -= r.uniform(0.1, 0.5, hang.sum()); V, L, uv = vine_leaf()
    T.scatter(V, L, uv, "VineLeaf", P, frames(r.normal(0, 1, (n, 3)) * [1, 1, 0.3], 0.35, r, n), 0.17 * r.uniform(0.6, 1.2, n))
    for y in (-4.45, 0, 4.45): T.tube([[x0 + 0.12, y + 0.05, 0.1], [x0 + 0.13, y - 0.08, 1.1], [x0 + 0.08, y + 0.1, 1.9], [x0 + 0.15, y, 2.75]], [0.045, 0.036, 0.03, 0.02], "Bark", 7, False)
    for _ in range(22):
        p = P[r.integers(n)] * [1, 1, 0] + [0, 0, 2.6]
        for k in range(16): T.ball(p + [r.normal(0, .028), r.normal(0, .028), -k * 0.013], 0.015, "GrapeRed", 5, 4)
    for y in (-3.35, -1.12, 1.12, 3.35): cafe_table(T, (-2.9 + 0.25 * math.sin(y * 3), y, 0.10)); 
    for y in (-2.3, 0.0, 2.3): cafe_table(T, (-1.35, y, 0.10))
    for x in (-3.6, -1.9): string_lights(T, (x, -4.45, 2.5), (x, 0, 2.5), 0.22); string_lights(T, (x, 0, 2.5), (x, 4.45, 2.5), 0.22)
    for y, k in ((-4.45, "Olive"), (4.45, "Olive"), (-1.35, "Lavender"), (1.35, "Lavender")): pot(T, (f - 0.45, y, 0.1), 1.0 if k == "Olive" else 0.75, r, k)
    barrel(T, (x0, -1.6, 0.55)); barrel(T, (x0, 1.6, 0.55)); bottle(T, (x0, 1.5, 1.0)); bottle(T, (x0 - 0.1, 1.7, 1.0)); pot(T, (x0, -1.6, 1.0), 0.5, r)
    climber(T, Wall(Mesh("x"), (f, hy, 0), (0, -1, 0), (-1, 0, 0), 2 * hy, e, mat), 8.7, 2.9, 1.1, 520, 31, doors, 0.1, True)
    climber(T, Wall(Mesh("x"), (f + 2 * hx, hy, 0), (-1, 0, 0), (0, 1, 0), 2 * hx, e, mat), 0.6, 3.0, 1.6, 700, 33, [side], rose=True)
    S = Wall(Mesh("x"), (x0 - 0.12, 1.3, 0), (0, -1, 0), (-1, 0, 0), 2.6, 3, "Paint"); S.m = T      # board over the entrance
    S.box(1.3, 2.62, 0.0, 2.3, 0.42, 0.05, "ShutterWine", 0.015); S.box(1.3, 2.62, 0.012, 2.18, 0.30, 0.05, "PaintCream", 0.01); lettering(T, S, "DÉGUSTATION", 1.3, 2.545, 0.19, out=0.04)
    return weathered(turned("SM_TastingRoom", T, 90), 91, 0.3, 0.1)

def water_tower():
    """Oak tub on a round stone tower, the oldest way to get pressure on a hose."""
    M = Mesh("SM_WaterTower"); r = np.random.default_rng(17); h = 3.5
    n = 24; rad = lambda z: 1.95 - 0.07 * z                                   # battered tower of dressed courses
    for i in range(12):
        z = i * h / 12; q = rad(z)
        M.lathe([(q, z), (q - 0.027, z + h / 12)], "WallHouse", 40, smooth=True)
    for z, q, t in ((0.0, 2.08, 0.4), (h - 0.22, 1.82, 0.16), (h - 0.06, 1.95, 0.14)): M.lathe([(q - 0.1, z), (q, z + 0.02), (q, z + t - 0.03), (q - 0.04, z + t), (0.5, z + t)], "Limestone", 40, smooth=False)
    # Door and slit windows on the front (-X)
    W = Wall(Mesh("x"), (-1.93, 1, 0), (0, -1, 0), (-1, 0, 0), 2, h, "WallHouse", 0.1); W.m = M
    double_door(W, 0.55, 1.45, 1.7, "ShutterBlue", 0.42, (0, 0), 0.03); arch_stones(W, 0.55, 0, 1.45, 1.72, 0.45, 0.24, 0.03)
    for a in (75, 180, 285):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); q = rad(2.35)
        M.box((c * (q + 0.005), s * (q + 0.005), 2.35), (0.06, 0.62, 1.05), "Limestone", rot(0, 0, a), 0.02); M.box((c * (q + 0.03), s * (q + 0.03), 2.35), (0.03, 0.26, 0.72), "Glass", rot(0, 0, a))
    # Tub: staves, hoops and beams
    for a in range(-3, 4): M.box((0, a * 0.5, h + 0.17), (2 * math.sqrt(1.95 ** 2 - (a * 0.5) ** 2) + 0.1, 0.16, 0.18), "WoodDark", None, 0.012, True)
    k = 34; R0 = 1.62; zb = h + 0.26; H = 2.15
    for i in range(k): a = i * 2 * math.pi / k; M.box((math.cos(a) * R0, math.sin(a) * R0, zb + H / 2), (0.07, 2 * math.pi * R0 / k - 0.008, H), "WoodSilver", rot(0, 0, math.degrees(a)), 0.01, True)
    for z in (0.18, 0.55, 1.05, 1.55, 1.95): M.lathe([(R0 + 0.036, z - 0.035), (R0 + 0.052, z - 0.035), (R0 + 0.052, z + 0.035), (R0 + 0.036, z + 0.035)], "Rust", 44, (0, 0, zb), smooth=False)
    # Shingled cone
    zt = zb + H; RR, HH = 2.0, 1.45; slope = math.degrees(math.atan2(HH, RR))
    M.lathe([(0, zt - 0.02), (RR - 0.04, zt - 0.02), (RR - 0.04, zt)], "WoodDark", 32, smooth=False); M.lathe([(RR - 0.04, zt), (0, zt + HH - 0.02)], "WoodDark", 32)
    for j in range(13):
        t = j / 13; q = RR * (1 - t) - 0.05; m = max(5, int(2 * math.pi * q / 0.21))
        for i in range(m):
            a = (i + 0.5 * (j % 2)) * 2 * math.pi / m; L = RR / 13 * 1.55
            M.box((math.cos(a) * (q - L / 2 + 0.06), math.sin(a) * (q - L / 2 + 0.06), zt + HH * (1 - (q - L / 2 + 0.06) / RR) + 0.03 + r.uniform(0, 0.008)), (L, 2 * math.pi * q / m - 0.008, 0.02), "WoodSilver", rot(0, 0, math.degrees(a)) @ rot(0, slope - 3, 0), 0.0, True)
    M.lathe([(0.17, -0.06), (0.15, 0.04), (0.05, 0.2), (0.09, 0.28), (0.02, 0.4), (0, 0.62)], "ZincRoof", 12, (0, 0, zt + HH - 0.05))
    # Pipe, valve, gauge and ladder
    M.tube([[0.4, 1.35, zb], [0.4, 2.02, zb - 0.1], [0.4, 2.08, zb - 0.5], [0.4, 2.22, 0.75], [0.4, 2.45, 0.42], [0.4, 2.85, 0.38]], 0.06, "Iron", 10)
    M.lathe([(0, 0), (0.15, 0), (0.15, 0.025), (0, 0.025)], "PaintRed", 14, (0.4, 2.38, 0.95), rot(-90, 0, 0)); M.tube([[0.4, 2.2, 0.95], [0.4, 2.4, 0.95]], 0.02, "Iron", 6)
    for s in (-1, 1): M.tube([[0.9 + 0.05, -2.02 + 0 * s, 0] if s < 0 else [1.35, -1.78, 0], [0.80, -1.55, zt + 0.1] if s < 0 else [1.16, -1.32, zt + 0.1]], 0.025, "Iron", 6)
    for i in range(20):
        t = (i + 0.7) / 20.5; a, b = np.array([0.95, -2.02, 0]) + t * np.array([-0.15, 0.47, zt]), np.array([1.35, -1.78, 0]) + t * np.array([-0.19, 0.46, zt]); M.tube([a, b], 0.014, "Iron", 5)
    M.box((1.6, 1.75, 0.28), (0.9, 0.62, 0.56), "Limestone", rot(0, 0, 40), 0.04); M.box((1.6, 1.75, 0.545), (0.72, 0.44, 0.05), "Water", rot(0, 0, 40))
    weeds(M, [(math.cos(a) * 2.25, math.sin(a) * 2.25) for a in np.linspace(0.2, 6.2, 22) if abs(a - math.pi) > 0.5], r, 16, 0.35)
    return Mesh("SM_WaterTower").merge(M, (0, 0, 0), None, 0.88)

def nursery():
    """Iron and glass greenhouse on a stone base, full of young vines."""
    T = Mesh("t"); hx, hy, e, top = 2.6, 4.2, 2.0, 3.35; base = 0.72; r = np.random.default_rng(3); fr = "Paint"
    for sx in (-1, 1): garden_wall(T, [(sx * hx, -hy), (sx * hx, hy)], base - 0.1, r, "WallHouse", 0.26)
    for sy in (-1, 1):
        for q in (-1, 1): garden_wall(T, [(q * 0.95, sy * hy), (q * hx, sy * hy)], base - 0.1, r, "WallHouse", 0.26)
    # Curved ribs, like a small palm house
    prof = lambda t: np.array([hx * (1 - t) ** 1.0, e + (top - e) * (1 - (1 - t) ** 1.7)])
    ts = np.linspace(0, 1, 7); ys = np.linspace(-hy, hy, 12)
    for i, y in enumerate(ys):
        w = 0.055 if i % 2 == 0 else 0.03
        for s in (-1, 1):
            T.beam((s * hx, y, base), (s * hx, y, e), w, 0.06, fr, 0.0); p = [np.array([s * prof(t)[0], y, prof(t)[1]]) for t in ts]
            for a, b in zip(p, p[1:]): T.beam(a, b, w, 0.06, fr, 0.0)
    for s in (-1, 1):
        for z in (base + 0.03, 1.5, e): T.beam((s * hx, -hy, z), (s * hx, hy, z), 0.05, 0.05, fr, 0.0)
        for t in ts[1:-1]: x, z = prof(t); T.beam((s * x, -hy, z), (s * x, hy, z), 0.028, 0.028, fr, 0.0)
        # panes
        V, F = [], []; zz = [(hx, base), (hx, e)] + [tuple(prof(t)) for t in ts[1:]]
        for x, z in zz: V += [[s * x, -hy, z], [s * x, hy, z]]
        for i in range(len(zz) - 1): F.append([2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] if s > 0 else [2 * i + 1, 2 * i, 2 * i + 2, 2 * i + 3])
        T.add(V, F, "GlassClear")
        # end walls
        xs = np.linspace(-hx, hx, 8)
        for x in xs:
            z0 = 2.3 if abs(x) < 0.9 else base
            t = 1 - abs(x) / hx; T.beam((x, s * hy, z0), (x, s * hy, prof(t)[1]), 0.04, 0.05, fr, 0.0)
        for z in (2.3, 1.5): 
            for q in (-1, 1): T.beam((q * 0.9, s * hy, z), (q * (hx if z < e else 2.24), s * hy, z), 0.04, 0.04, fr, 0.0)
        T.beam((-0.9, s * hy, 2.3), (0.9, s * hy, 2.3), 0.07, 0.07, fr, 0.0)
        for q in (-1, 1): T.beam((q * 0.9, s * hy, 0), (q * 0.9, s * hy, 2.3), 0.07, 0.07, fr, 0.0)
        pts = [[x, s * hy, base] for x in (hx, -hx)] + [[-prof(t)[0], s * hy, prof(t)[1]] for t in ts] + [[prof(t)[0], s * hy, prof(t)[1]] for t in ts[::-1][1:]]
        T.add(pts, [list(range(len(pts))) if s > 0 else list(range(len(pts)))[::-1]], "GlassClear")
        # doors, the front ones open
        for q in (-1, 1):
            swing = 75 if s < 0 else 0; D = Mesh("d")
            for x in (0.03, 0.85): D.box((x, 0, 1.13), (0.06, 0.045, 2.2), fr, None, 0.005)
            for z in (0.08, 0.8, 1.5, 2.2): D.box((0.44, 0, z), (0.86, 0.045, 0.07 if z > 0.1 else 0.14), fr, None, 0.005)
            D.box((0.44, 0, 0.44), (0.8, 0.02, 0.66), "ShutterBlue"); D.box((0.44, 0, 1.5), (0.8, 0.008, 1.35), "GlassClear")
            T.merge(D, (q * 0.88, s * hy, 0), rot(0, 0, (swing if q > 0 else -swing) + (180 if q > 0 else 0)) if s < 0 else rot(0, 0, 180 if q > 0 else 0))
    T.beam((0, -hy - 0.1, top + 0.03), (0, hy + 0.1, top + 0.03), 0.10, 0.12, fr, 0.01)
    for y in np.arange(-hy, hy + 0.1, 0.35): T.lathe([(0, 0), (0.02, 0), (0.035, 0.05), (0.008, 0.10), (0, 0.17)], "Iron", 6, (0, y, top + 0.09))
    for y in (-2.4, 0.0, 2.4):                                 # roof lights that stand open
        T.box((-0.85, y, prof(0.72)[1] + 0.22), (0.95, 0.75, 0.03), "GlassClear", rot(0, -8, 0)); 
        for s in (-1, 1): T.box((-0.85, y + s * 0.37, prof(0.72)[1] + 0.23), (0.95, 0.03, 0.04), fr, rot(0, -8, 0))
    paving(T, -0.75, 0.75, -hy - 0.35, hy + 0.3, r, z=0.05, size=0.5)
    V, F, uv = vine_leaf(); P, S = [], []
    for x, wide in ((-1.72, 1.35), (1.72, 1.35)):
        T.box((x, 0, 0.78), (wide, 7.8, 0.05), "WoodSilver", None, 0.008, True)
        for y in np.linspace(-3.7, 3.7, 5):
            for s in (-1, 1): T.box((x + s * (wide / 2 - 0.06), y, 0.38), (0.07, 0.07, 0.76), "WoodSilver", None, 0.005, True)
        for i in range(18):
            for j in range(3):
                p = np.array([x - 0.45 + j * 0.45, -3.6 + i * 0.42, 0.80]) + [*r.normal(0, .015, 2), 0]; hgt = r.uniform(0.25, 0.55)
                T.lathe([(0, 0), (0.06, 0), (0.082, 0.14), (0.09, 0.14), (0.09, 0.165), (0, 0.15)], "Clay", 9, p); T.tube([p + [0, 0, 0.1], p + [0, 0, 0.15 + hgt]], 0.005, "Cane", 4, False)
                for k in range(9): P.append(p + [0, 0, 0.18 + hgt * k / 9]); S.append(0.10 + 0.05 * r.random())
    P = np.array(P); n = len(P); a = r.uniform(0, 6.28, n); T.scatter(V, F, uv, "VineLeaf", P, frames(np.column_stack([np.cos(a), np.sin(a), r.uniform(-.2, .4, n)]), 0.4, r, n), np.array(S))
    pot(T, (-1.35, -4.55, 0), 0.6, r, "Lavender"); pot(T, (1.35, -4.55, 0), 0.6, r, "Lavender")
    return Mesh("SM_Nursery").merge(T)

def bees():
    """Wooden hives on a bench in a strip of lavender, sheltered by a low wall."""
    M = Mesh("SM_Bees"); r = np.random.default_rng(12); cols = ("HiveYellow", "HiveBlue", "HiveWhite", "HiveGreen")
    garden_wall(M, [(-2.8, 1.8), (2.8, 1.8)], 0.95, r)
    for i, x in enumerate((-2.2, -1.1, 0.0, 1.1, 2.2)):
        y = 0.55 + 0.12 * math.sin(i * 2.1); turn = r.normal(0, 4); H = Mesh("h")
        for s in (-1, 1):
            H.box((s * 0.2, 0, 0.30), (0.06, 0.62, 0.07), "WoodSilver", None, 0.006, True)
            for q in (-1, 1): H.box((s * 0.2, q * 0.25, 0.13), (0.06, 0.06, 0.28), "WoodSilver", None, 0.005, True)
        z = 0.34; H.box((0, -0.02, z + 0.03), (0.50, 0.62, 0.05), "WoodSilver", None, 0.006, True); H.box((0, -0.30, z + 0.075), (0.34, 0.03, 0.035), "Interior"); z += 0.06
        for k in range(2 + (i * 3) % 4 // 1 % 3):
            h = 0.25 if k == 0 else 0.17; H.box((0, 0, z + h / 2), (0.46, 0.52, h - 0.008), cols[(i + (k > 0) * 2) % 4], None, 0.012, True)
            for s in (-1, 1): H.box((s * 0.24, 0, z + h * 0.65), (0.03, 0.16, 0.03), "WoodSilver", None, 0.006, True)
            z += h
        H.box((0, 0, z + 0.03), (0.54, 0.60, 0.07), "ZincRoof", None, 0.008); H.box((0.05, 0.05, z + 0.09), (0.18, 0.13, 0.07), "Stone", rot(0, 0, 20), 0.03)
        M.merge(H, (x, y, 0), rot(0, 0, turn))
    for x in np.arange(-2.75, 2.8, 0.42): flower_bed(M, (x, -1.35 + r.normal(0, .06), 0.02), (0.20, 0.22), r, 90, "Lavender", "OliveLeaf", 0.36); lavender(M, (x, -1.35), r)
    # Old straw skep on a post, and the smoker
    M.beam((-2.6, -0.45, 0), (-2.6, -0.45, 0.8), 0.12, 0.12, "WoodSilver"); M.box((-2.6, -0.45, 0.82), (0.5, 0.5, 0.05), "WoodSilver", None, 0.01, True)
    for k in range(9): q = 0.21 * math.sqrt(max(0.03, 1 - (k / 9.0) ** 2.4)); M.lathe([(q + 0.026 * math.cos(a), 0.87 + k * 0.045 + 0.026 * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 5)], "Straw", 18, (-2.6, -0.45, 0))
    weeds(M, [(r.uniform(-2.8, 2.8), r.uniform(-0.8, 1.5)) for _ in range(40)], r, 14, 0.25, 0.2)
    return M

def lavender(M, c, r, n=46):
    a = r.uniform(0, 6.283, n); l = r.uniform(0.05, 0.30, n)
    for i in range(n):
        b = np.array([c[0] + math.cos(a[i]) * l[i] * 0.5, c[1] + math.sin(a[i]) * l[i] * 0.5, 0.15]); t = b + [math.cos(a[i]) * l[i] * 0.6, math.sin(a[i]) * l[i] * 0.6, r.uniform(0.30, 0.45)]
        M.tube([b, t], 0.003, "OliveLeaf", 3, False); M.tube([t, t + (t - b) * 0.12, t + (t - b) * 0.28], [0.008, 0.014, 0.004], "Lavender", 5, False)

def sheep_pen():
    """Stone and timber fold with a tiled shelter, hay rack, trough and split-rail fence."""
    M = Mesh("SM_SheepPen"); r = np.random.default_rng(2); h = 3.75
    def rail(a, b):
        a, b = np.array([*a, 0.0]), np.array([*b, 0.0]); n = max(1, round(np.linalg.norm(b - a) / 1.9)); d = b - a; side = norm(np.cross(Z, d)) * 0.05
        for t in np.linspace(0, 1, n + 1): p = a + d * t; M.tube([p - [0, 0, .2], p + [r.normal(0, .02), r.normal(0, .02), 1.2 + r.normal(0, .03)]], [0.065, 0.055], "WoodSilver", 7)
        for i in range(n):
            for z in (0.38, 0.72, 1.05): M.beam(a + d * (i / n - 0.01) + side + [0, 0, z + r.normal(0, .025)], a + d * ((i + 1) / n + 0.01) + side + [0, 0, z + r.normal(0, .025)], 0.045, 0.11, "WoodSilver")
    rail((-h, -h), (-h, 0.6)); rail((-h, 2.4), (-h, h)); rail((-h, -h), (0.7, -h)); rail((-h, h), (0.7, h))
    G = Mesh("g")                                              # field gate, a little open
    for z in (0.25, 0.5, 0.75, 1.02): G.box((0, 0.85, z), (0.04, 1.7, 0.09), "Wood", None, 0.005, True)
    for y in (0.05, 0.85, 1.65): G.box((0.035, y, 0.63), (0.035, 0.09, 0.95), "Wood", None, 0.005, True)
    G.beam((0.035, 0.1, 0.22), (0.035, 1.6, 1.0), 0.03, 0.08, "Wood"); M.merge(G, (-h, 0.65, 0.05), rot(0, 0, 38))
    # Shelter: open to the front (-X)
    x0, x1, e0, e1 = 0.7, h, 2.05, 2.05
    S = Mesh("s"); W = Wall(S, (x1, -h, 0), (0, 1, 0), (1, 0, 0), 2 * h, 2.0, "WallRustic", 0.4); Wall(S, (x1 - 0.4, h, 0), (0, -1, 0), (-1, 0, 0), 2 * h, 2.0, "WallRustic", 0.4)
    for s in (-1, 1):
        S.box(((x0 + x1) / 2 + 0.05, s * (h - 0.18), 1.0), (x1 - x0 - 0.1, 0.40, 2.0), "WallRustic", None, 0.02)
        S.add([[x0 + 0.05, s * (h + 0.021), 2.0], [x1, s * (h + 0.021), 2.0], [(x0 + x1) / 2, s * (h + 0.021), 3.05]], [[0, 1, 2]] if s < 0 else [[2, 1, 0]], "Planks")
        quoins(S, x0 + 0.05, s * (h + 0.02), -1, s, 2.0); quoins(S, x1, s * (h + 0.02), 1, s, 2.0)
    M.merge(S); cx, hx = (x0 + x1) / 2, (x1 - x0) / 2; R = Mesh("r"); roof(R, hx, h, 2.05, 1.15, 0.35, 0.25, 23, 1.7); M.merge(R, (cx, 0, 0))
    for y in np.linspace(-h + 0.4, h - 0.4, 4): M.beam((x0 + 0.12, y, 0), (x0 + 0.12, y, 2.05), 0.16, 0.16, "Wood", 0.014)
    M.beam((x0 + 0.12, -h, 2.05), (x0 + 0.12, h, 2.05), 0.16, 0.18, "Wood", 0.014)
    # Straw on the floor, hay rack, bales, trough
    straw(M, (cx, 0), (hx - 0.4, h - 0.6), 900, r); straw(M, (-1.0, -1.4), (1.1, 0.9), 260, r)
    for y, z in ((-3.0, 0.2), (-2.3, 0.2), (-2.65, 0.6)): bale(M, (2.75, y, z), r)
    for s in (-1, 1): M.beam((-1.4 + s * 0.35, -2.3, 1.0), (-1.4, -2.3, 0.35), 0.05, 0.05, "Wood"); M.beam((-1.4 + s * 0.35, -0.7, 1.0), (-1.4, -0.7, 0.35), 0.05, 0.05, "Wood"); M.beam((-1.4 + s * 0.36, -2.4, 1.0), (-1.4 + s * 0.36, -0.6, 1.0), 0.05, 0.05, "Wood")
    for y in np.linspace(-2.2, -0.8, 8):
        for s in (-1, 1): M.beam((-1.4 + s * 0.35, y, 1.0), (-1.4, y, 0.4), 0.02, 0.02, "Wood", 0.0)
    for y in (-2.3, -0.7): M.beam((-1.4, y, 0), (-1.4, y, 0.42), 0.08, 0.08, "Wood")
    straw(M, (-1.4, -1.5), (0.30, 0.75), 420, r, 0.8, 0.32)
    M.box((-1.6, 2.9, 0.24), (1.6, 0.6, 0.48), "Limestone", None, 0.04); M.box((-1.6, 2.9, 0.455), (1.36, 0.36, 0.06), "Water")
    weeds(M, [(r.choice([-1, 1]) * (h + r.uniform(0, .15)), r.uniform(-h, h)) for _ in range(26)] + [(r.uniform(-h, h), r.choice([-1, 1]) * (h + r.uniform(.05, .2))) for _ in range(26)], r, 16, 0.4)
    return weathered(M, 23, 1.0, 0.7)

def straw(M, c, half, n, r, z=0.02, up=0.05):
    P = np.column_stack([r.uniform(-1, 1, n) * half[0] + c[0], r.uniform(-1, 1, n) * half[1] + c[1], z + r.uniform(0, up, n)]); V, F, uv = simple_leaf(0.03, 0.01)
    M.scatter(V, F, uv, "Straw", P, frames(r.normal(0, 1, (n, 3)) * [1, 1, 0.25], 0.5, r, n), 0.32 * r.uniform(0.5, 1.3, n))

def bale(M, at, r):
    x, y, z = at; t = r.normal(0, 5); M.box(at, (0.9, 0.46, 0.38), "Straw", rot(0, 0, t), 0.05, True)
    for s in (-0.22, 0.22): M.box(np.array(at) + rot(0, 0, t) @ [s, 0, 0], (0.012, 0.468, 0.388), "WoodDark", rot(0, 0, t), 0.05)
    straw(M, (x, y), (0.42, 0.2), 40, r, z + 0.17, 0.05)

def weather_station():
    """Slim mast with a wind vane, cups, screen, rain gauge and a small solar panel."""
    M = Mesh("SM_WeatherStation"); r = np.random.default_rng(4); top = 6.2
    M.box((0, 0, 0.06), (0.9, 0.9, 0.18), "Limestone", None, 0.03); M.tube([[0, 0, 0.1], [0, 0, 2.6], [0, 0, top]], [0.06, 0.05, 0.035], "SteelDull", 12)
    for a in (30, 150, 270): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); M.tube([[c * 1.25, s * 1.25, 0.05], [c * 0.03, s * 0.03, 4.4]], 0.006, "SteelDull", 4, False); M.box((c * 1.25, s * 1.25, 0.05), (0.14, 0.14, 0.16), "Stone", rot(0, 0, a), 0.02)
    M.beam((0, -0.72, top - 0.35), (0, 0.72, top - 0.35), 0.035, 0.035, "SteelDull", 0.004)
    M.tube([[0, 0.7, top - 0.35], [0, 0.7, top - 0.05]], 0.012, "Iron", 6); M.lathe([(0, 0), (0.03, 0), (0.03, 0.06), (0, 0.075)], "Iron", 10, (0, 0.7, top - 0.08))
    for a in range(3):
        R = rot(0, 0, a * 120); d = R @ [0.21, 0, 0]; M.tube([[0, 0.7, top - 0.04], d + [0, 0.7, top - 0.04]], 0.006, "Iron", 5)
        M.lathe([(0, -0.05), (0.035, -0.036), (0.05, 0), (0.046, 0), (0.03, -0.032), (0, -0.044)], "Iron", 10, d + [0, 0.7, top - 0.04], R @ rot(90, 0, 0))
    M.tube([[0, -0.7, top - 0.35], [0, -0.7, top - 0.02]], 0.012, "Iron", 6); M.beam((-0.32, -0.7, top), (0.36, -0.7, top), 0.012, 0.02, "Iron", 0.0); M.box((-0.30, -0.7, top + 0.02), (0.17, 0.008, 0.2), "PaintRed", None, 0.002); M.lathe([(0, 0), (0.022, 0), (0, 0.10)], "Iron", 8, (0.36, -0.7, top), rot(0, 90, 0))
    # Louvred screen
    z = 1.75
    for k in range(7): M.lathe([(0.08, 0.02), (0.20, -0.02), (0.205, -0.01), (0.09, 0.05)], "Paint", 22, (-0.30, 0, z + k * 0.065), smooth=False)
    M.lathe([(0, 0.09), (0.12, 0.08), (0.2, 0.0), (0, 0.0)][::-1], "Paint", 22, (-0.30, 0, z + 0.46)); M.beam((-0.3, 0, z - 0.03), (0, 0, z - 0.03), 0.03, 0.03, "SteelDull", 0.0)
    M.box((-0.30, 0, 3.3), (0.62, 0.52, 0.03), "Solar", rot(0, -42, 0)); M.box((-0.295, 0, 3.285), (0.66, 0.56, 0.03), "SteelDull", rot(0, -42, 0), 0.004); M.beam((0, 0, 3.15), (-0.3, 0, 3.28), 0.03, 0.03, "SteelDull", 0.0)
    M.box((-0.10, 0, 1.15), (0.16, 0.30, 0.42), "Paint", None, 0.012); M.box((-0.185, 0, 1.24), (0.01, 0.2, 0.12), "Glass"); 
    M.tube([[0.85, -0.75, 0], [0.85, -0.75, 1.0]], 0.022, "WoodSilver", 7); M.lathe([(0, 0), (0.09, 0), (0.09, 0.3), (0.105, 0.32), (0.105, 0.34), (0.08, 0.34), (0.02, 0.16)], "Brass", 18, (0.85, -0.75, 0.98))
    weeds(M, [(r.uniform(-1.3, 1.3), r.uniform(-1.3, 1.3)) for _ in range(16)], r, 12, 0.25)
    return M

def frost_guard():
    """Frost candles, rolls of hail net and a wind machine that pulls warm air down."""
    M = Mesh("SM_FrostGuard"); r = np.random.default_rng(6)
    for i in range(5):
        for j in range(3):
            for k in range(2 if (i + j) % 4 else 1): M.lathe([(0, 0), (0.13, 0), (0.155, 0.27), (0.165, 0.275), (0.155, 0.285), (0.14, 0.265), (0.137, 0.24), (0, 0.24)], "SteelDull", 14, (-1.55 + j * 0.36, -1.55 + i * 0.36, 0.13 + k * 0.29))
    for i in range(5):
        for j in range(3): M.lathe([(0, 0.24), (0.136, 0.24)][::-1], "Wax", 12, (-1.55 + j * 0.36, -1.55 + i * 0.36, 0.135 + (0.29 if (i + j) % 4 else 0)))
    for s in (-1, 0, 1): M.box((-1.19 + s * 0.46, -0.83, 0.05), (0.1, 1.9, 0.09), "WoodSilver", None, 0.008, True)
    for k in range(7): M.box((-1.19, -1.70 + k * 0.29, 0.11), (1.15, 0.12, 0.025), "WoodSilver", None, 0.004, True)
    for k, (x, z) in enumerate(((-1.45, 0.19), (-1.08, 0.19), (-0.71, 0.19), (-1.26, 0.51), (-0.90, 0.51))):
        M.lathe([(0, -0.72), (0.185, -0.72), (0.19, -0.4), (0.182, 0), (0.19, 0.4), (0.185, 0.72), (0, 0.72)], "Net", 16, (x, 0.98, z), rot(90, 0, 0))
        for q in (-0.45, 0.45): M.lathe([(0.19, -0.015), (0.197, -0.015), (0.197, 0.015), (0.19, 0.015)], "Rubber", 16, (x, 0.98 + q, z), rot(90, 0, 0), False)
    # Wind machine: mast, engine; the propeller is its own model
    M.box((0.9, 0, 0.12), (1.3, 1.3, 0.26), "Mortar", None, 0.03); M.tube([[0.9, 0, 0.2], [0.9, 0, 6.2]], [0.16, 0.10], "SteelDull", 14)
    for z in (0.26, 2.3, 4.3): M.lathe([(0, 0), (0.24, 0), (0.24, 0.05), (0, 0.05)], "SteelDull", 14, (0.9, 0, z))
    M.box((0.9, -0.42, 0.72), (0.62, 0.5, 0.75), "PaintCream", None, 0.03); [M.box((0.585, -0.42, 0.6 + k * 0.07), (0.01, 0.36, 0.025), "Interior") for k in range(6)]; M.tube([[1.1, -0.42, 1.05], [1.1, -0.42, 1.4], [1.18, -0.5, 1.5]], 0.03, "Rust", 7)
    M.ball((0.86, 0, 6.32), (0.32, 0.15, 0.16), "PaintCream", 14, 8, rot(0, -6, 0))
    for i in range(16): M.tube([[1.05, -0.12, 0.5 + i * 0.33], [1.05, 0.12, 0.5 + i * 0.33]], 0.01, "Iron", 4)
    for s in (-1, 1): M.tube([[1.05, s * 0.12, 0.3], [1.02, s * 0.12, 5.7]], 0.014, "Iron", 5)
    weeds(M, [(r.uniform(-1.9, 1.9), r.choice([-1, 1]) * r.uniform(1.75, 1.95)) for _ in range(18)], r, 12, 0.25)
    return M

FAN_AT = (0.53, 0.0, 6.35)
def frost_fan():
    """Propeller of the wind machine: spins round X, placed at FAN_AT in SM_FrostGuard."""
    M = Mesh("SM_FrostGuard_Fan"); M.ball((0, 0, 0), (0.14, 0.12, 0.12), "PaintRed", 12, 8)
    for s in (-1, 1):
        V, n = [], 9
        for t in np.linspace(0, 1, n):
            w = 0.13 + 0.10 * math.sin(math.pi * min(1, t * 1.1 + 0.1)) - 0.05 * t; tw = math.radians(38 - 26 * t); y = s * (0.08 + 2.2 * t)
            for q, th in ((-w / 2, 0), (0, 0.018), (w / 2, 0), (0, -0.012)): V.append([math.sin(tw) * q * s + math.cos(tw) * th, y, math.cos(tw) * q - math.sin(tw) * th * s])
        F = []
        for i in range(n - 1):
            for k in range(4): j = (k + 1) % 4; F.append([i * 4 + k, i * 4 + j, i * 4 + 4 + j, i * 4 + 4 + k])
        V, F = np.array(V), np.array(F); T = Mesh("x").add(V, F, "Paint"); 
        from kit import face_normals
        c = V.reshape(n, 4, 3).mean(1)[np.repeat(np.arange(n - 1), 4)]; out = ((V[F].mean(1) - c) * face_normals(V, F)).sum(1).mean() > 0
        M.add(V, F if out else F[:, ::-1], "Paint", None, True); M.add(V[-4:], [[0, 1, 2, 3], [3, 2, 1, 0]], "PaintRed")
    return M

def solar():
    """Two rows of panels tilted to the front, with an inverter and flowers growing under them."""
    M = Mesh("SM_Solar"); r = np.random.default_rng(8)
    for row in (-1, 1):
        c = np.array([row * 1.75 + 0.1, 0, 1.12]); R = rot(0, -30, 0)
        for k in range(5):
            p = c + R @ [0, (k - 2) * 1.09, 0]; M.box(p, (1.90, 1.06, 0.045), "SteelDull", R, 0.004); M.box(p + R @ [0, 0, 0.0125], (1.84, 1.0, 0.03), "Solar", R)
            for q in np.linspace(-0.92, 0.92, 11)[1:-1]: M.box(p + R @ [q, 0, 0.028], (0.008, 1.0, 0.001), "SteelDull", R)
            for q in np.linspace(-0.5, 0.5, 7)[1:-1]: M.box(p + R @ [0, q, 0.028], (1.84, 0.006, 0.001), "SteelDull", R)
        for s in (-0.55, 0.55): q = c + R @ [s, 0, -0.06]; M.beam(q - [0, 2.7, 0], q + [0, 2.7, 0], 0.05, 0.06, "SteelDull", 0.0)
        for y in (-2.4, -0.8, 0.8, 2.4):
            a, b = c + R @ [-0.55, y, -0.08], c + R @ [0.55, y, -0.08]; M.beam([a[0], y, -0.1], a, 0.06, 0.06, "SteelDull", 0.0); M.beam([b[0], y, -0.1], b, 0.06, 0.06, "SteelDull", 0.0); M.beam([a[0], y, 0.12], b - [0, 0, 0.15], 0.035, 0.035, "SteelDull", 0.0)
    M.box((3.35, 2.3, 0.75), (0.3, 0.7, 0.9), "Paint", None, 0.02); M.box((3.35, 2.3, 0.15), (0.2, 0.5, 0.32), "Mortar"); M.box((3.19, 2.3, 0.95), (0.01, 0.3, 0.14), "Glass"); M.tube([[3.35, 1.95, 0.5], [3.3, 1.7, 0.1], [2.6, 1.6, 0.08]], 0.02, "Rubber", 5)
    weeds(M, [(r.uniform(-3, 3.4), r.uniform(-2.8, 2.8)) for _ in range(110)], r, 14, 0.24, 0.15)
    for _ in range(70): p = np.array([r.uniform(-3, 3.2), r.uniform(-2.8, 2.8), r.uniform(0.15, 0.3)]); blossom(M, p, r, r.choice(["Poppy", "FlowerWhite"]), 0.03)
    return M

BUILDINGS = {"SM_TankHall": tank_hall, "SM_BarrelCellar": barrel_cellar, "SM_WorkerHouse": worker_house, "SM_TastingRoom": tasting_room, "SM_WaterTower": water_tower, "SM_Nursery": nursery,
             "SM_Bees": bees, "SM_SheepPen": sheep_pen, "SM_Sheep": sheep, "SM_WeatherStation": weather_station, "SM_FrostGuard": frost_guard, "SM_FrostGuard_Fan": frost_fan, "SM_Solar": solar}
# Distance and direction of the picture of each building.
SHOTS = {"SM_TankHall": (26, 58, 32, 1.8), "SM_BarrelCellar": (22, 28, 32, 1.5), "SM_WorkerHouse": (21, 28, 32, 1.4), "SM_TastingRoom": (21, 60, 32, 1.2), "SM_WaterTower": (17, 30, 22, 3.2), "SM_Nursery": (17, 60, 35, 1.0),
         "SM_Bees": (10, 65, 32, 0.6), "SM_SheepPen": (17, 30, 36, 0.8), "SM_Sheep": (3, 60, 20, .5), "SM_WeatherStation": (12, 30, 15, 3), "SM_FrostGuard": (15, 30, 18, 3.2), "SM_FrostGuard_Fan": (7, 30, 10, 0), "SM_Solar": (14, 25, 33, 0.8)}

def everything():
    for make in BUILDINGS.values(): yield make()

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a.startswith("SM_")] or list(BUILDINGS)
    for name in names:
        m = BUILDINGS[name]()
        if "--shots" in sys.argv:
            from preview import shoot
            d, yaw, pitch, z = SHOTS[name]; print(name, m.triangles(), flush=True)
            shoot([(m, (0, 0))] + ([(frost_fan(), FAN_AT)] if name == "SM_FrostGuard" else []), f"/tmp/shots/{name}.png", (0, 0, z), d, yaw, pitch)
        else: m.export("Estate")
