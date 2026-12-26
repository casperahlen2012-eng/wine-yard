"""Grandmother's wine house, its barn, and the dressing for each stage of the restoration."""
import sys, math
import numpy as np
from kit import Mesh, rot, norm, render
from masonry import *
from plants import simple_leaf, frames, blades

HX, HY, EAVE = 5.5, 12.0, 6.9
BAYS = [2.0, 5.35, 8.7, 12.0, 15.3, 18.65, 22.0]        # centres of the seven bays along the front
SIDES = {  # origin, u, n, width
    "front": ((-HX, HY, 0), (0, -1, 0), (-1, 0, 0), 2 * HY), "back": ((HX, -HY, 0), (0, 1, 0), (1, 0, 0), 2 * HY),
    "left": ((-HX, -HY, 0), (1, 0, 0), (0, -1, 0), 2 * HX), "right": ((HX, HY, 0), (-1, 0, 0), (0, 1, 0), 2 * HX)}

def openings(side):
    if side in ("front", "back"):
        o = []
        for i, u in enumerate(BAYS):
            if i == 3: o.append((u - 0.85, 0.0, u + 0.85, 2.75))
            else: o.append((u - 0.6, 0.95, u + 0.6, 2.85))
            o.append((u - 0.55, 4.25, u + 0.55, 6.0))
        return o
    return [(u - 0.55, z, u + 0.55, z + 1.75) for u in (2.9, 8.1) for z in (1.0, 4.25)]

def walls(M):
    out = {}
    for s, (o, u, n, w) in SIDES.items():
        W = out[s] = Wall(M, o, u, n, w, EAVE, "WallHouse", openings=openings(s))
        for a in openings(s):
            if a[1] == 0: door(W, a[0], a[3], a[2])
            else: window(W, *a)
        W.box(w / 2, 0.22, 0.03, w + 0.12, 0.44, 0.12, "Limestone", 0.03)
        W.box(w / 2, 3.62, 0.04, w + 0.10, 0.16, 0.12, "Limestone", 0.02)
        W.box(w / 2, EAVE - 0.50, 0.08, w + 0.3, 0.18, 0.24, "Limestone", 0.03); W.box(w / 2, EAVE - 0.65, 0.04, w + 0.14, 0.12, 0.14, "Limestone", 0.02)
    for sx in (-1, 1):
        for sy in (-1, 1): quoins(M, sx * HX, sy * HY, sx, sy, EAVE - 0.75)
    return out

def dormer(M, y, side=-1):
    x0, z0 = side * 4.25, 8.05
    o = (x0, y + 0.75, z0) if side < 0 else (x0, y - 0.75, z0)
    W = Wall(M, o, (0, side, 0), (side, 0, 0), 1.5, 1.55, "Limestone", 0.15, [(0.3, 0.2, 1.2, 1.35)])
    window(W, 0.3, 0.2, 1.2, 1.35, 2, 2, trim=False)
    deep = 2.4
    for s in (-1, 1): M.box((x0 - side * deep / 2, y + s * 0.71, z0 + 0.75), (deep, 0.08, 1.5), "Slate", None, 0.0)
    V = [(x0 + side * 0.02, y - 0.75, z0 + 1.55), (x0 + side * 0.02, y + 0.75, z0 + 1.55), (x0 + side * 0.02, y, z0 + 2.15)]
    W.face(V, (side, 0, 0), "Limestone")
    for s in (-1, 1):
        a = np.array([x0 + side * 0.22, y + s * 0.95, z0 + 1.38]); t = np.array([x0 + side * 0.22, y, z0 + 2.15]); b = np.array([-side * deep - side * 0.2, 0, 0])
        under(M, [a, a + b, t + b, t], thick=0.05)
        L = np.linalg.norm(t - a)
        tiled_slope(M, a, (-side, 0, 0), norm(t - a), deep + 0.2, L, lambda q, r: r < L - 0.05, int(y * 3) + 90)
    ridge(M, (x0 + side * 0.22, y, z0 + 2.25), (x0 - side * deep, y, z0 + 2.25), 3)

def base():
    M = Mesh("SM_House"); W = walls(M)
    hip_roof(M, HX, HY, EAVE, 4.5, 0.5, 11, 1.0)
    for y in (-6.7, 0, 6.7): dormer(M, y)
    chimney(M, 1.2, -7.6, 8.5, 12.9); chimney(M, 1.2, 7.6, 8.5, 12.9)
    for i, w in enumerate((3.4, 2.9, 2.4)):                 # steps to the front door
        M.box((-HX - 0.95 + i * 0.33, 0, 0.08 + i * 0.16), (1.9 - 0.66 * i, w, 0.17), "Limestone", None, 0.025)
    for s in (-1, 1):                                        # gutters and downpipes
        x = s * (HX + 0.58)
        M.tube([[x, -HY - 0.4, 6.52], [x, HY + 0.4, 6.52]], 0.07, "Iron", 8)
        for y in (-HY + 0.35, HY - 0.35): M.tube([[x, y, 6.5], [s * (HX + 0.12), y, 6.1], [s * (HX + 0.12), y, 0.15]], 0.05, "Iron", 8)
    return M

def shutters(M, broken):
    r = np.random.default_rng(6)
    for s, (o, u, n, w) in SIDES.items():
        W = Wall(Mesh("x"), o, u, n, w, EAVE, "WallHouse")
        for a, c, b, d in openings(s):
            if c == 0: continue
            for hinge, side in ((a, -1), (b, 1)):
                q = r.random()
                if broken and q < 0.24: continue
                loose = broken and q < 0.45
                shutter(M, W, hinge + side * 0.02, c, d, (b - a) / 2 + 0.02, side, "Planks" if broken else "Shutter", -r.uniform(15, 65) if loose else -r.uniform(3, 9) , drop=r.uniform(3, 9) * side if loose else 0)
    return M

def ivy(M, W, u0, height, width, n, seed):
    r = np.random.default_rng(seed)
    t = r.random(n) ** 0.7
    u = u0 + r.normal(0, 1, n) * width * (0.35 + 0.65 * np.sin(np.pi * np.clip(t * 0.8 + 0.15, 0, 1))) * 0.45 + 0.5 * np.sin(t * 6 + seed)
    keep = (u > 0.05) & (u < W.w - 0.05); u, t = u[keep], t[keep]; n = len(u)
    P = np.array([W.at(a, b * height, r.uniform(0.03, 0.20)) for a, b in zip(u, t)])
    D = np.tile(W.n * 0.35 - Z * 0.8, (n, 1)) + r.normal(0, 0.35, (n, 3))
    V, F, uv = simple_leaf(0.48, 0.06)
    y = norm(D); z = norm(np.tile(W.n + Z * 0.4, (n, 1)) + r.normal(0, 0.35, (n, 3))); x = norm(np.cross(y, z)); z = np.cross(x, y)
    M.scatter(V, F, uv, "BrambleLeaf", P, np.stack([x, y, z], -1), 0.15 * r.uniform(0.6, 1.2, n))
    for k in range(5):
        q = np.linspace(0, 1, 8)
        M.tube([W.at(np.clip(u0 + (k - 2) * width * 0.16 * a + 0.12 * math.sin(a * 7 + k), 0.05, W.w - 0.05), a * height * 0.9, 0.03) for a in q], np.linspace(0.03, 0.006, 8), "Bark", 5, False)

def side_wall(side):
    o, u, n, w = SIDES[side]
    return Wall(Mesh("x"), o, u, n, w, EAVE, "WallHouse")

def decay():
    """Shown until the first restoration."""
    M = shutters(Mesh("SM_House_Decay"), True); r = np.random.default_rng(2)
    front = side_wall("front")
    for i, up in ((1, 1), (5, 0), (6, 1)):                   # boarded windows
        u = BAYS[i]; z = 5.1 if up else 1.9
        for k in range(4): front.box(u + r.normal(0, 0.04), z - 0.7 + k * 0.42, 0.09, 1.5, 0.19, 0.03, "Planks", 0.004, True)
    ivy(M, front, 21.3, 6.6, 4.2, 5200, 1); ivy(M, front, 9.2, 3.6, 2.0, 1300, 2); ivy(M, side_wall("left"), 6, 6.2, 5, 4200, 3); ivy(M, side_wall("right"), 3, 5, 4, 2600, 4)
    pitch = math.degrees(math.atan2(4.5, HX))
    for y, d in ((-3.4, 0.45), (4.6, 0.55), (-9.0, 0.30)):    # patched holes in the roof
        x = -HX * (1 - d); z = EAVE + 4.5 * d + 0.17
        M.box((x, y, z), (1.9, 2.3, 0.03), "Rust", rot(0, -pitch, 0) @ rot(0, 0, r.uniform(-9, 9)), 0.004)
        for k in (-0.7, 0.6): M.box((x, y + k, z + 0.04), (2.2, 0.11, 0.05), "Planks", rot(0, -pitch, 0), 0.004, True)
    V, F, _ = tile_shape()
    for k in range(46):                                      # fallen tiles in the grass
        p = [-HX - r.uniform(0.7, 2.4), r.uniform(-HY, HY), 0.03]
        M.add(V @ (rot(r.uniform(-20, 20), r.uniform(-30, 30), r.uniform(0, 360))).T + p, F, "RoofTile", None, True)
    for k in range(150):
        blades(M, "GrassGold" if k % 3 else "GrassBlade", 30, 0.35, r.uniform(0.35, 0.9), 0.005, r, centre=(-HX - r.uniform(0.2, 1.7), r.choice([-1, 1]) * r.uniform(1.9, HY + 1)))
    return M

def planter(M, W, u, z, w=1.15):
    W.box(u, z, 0.22, w, 0.20, 0.22, "Clay", 0.02)
    r = np.random.default_rng(int(u * 100 + z)); V, F, uv = simple_leaf(0.45); n = 220
    P = np.array([W.at(u + r.uniform(-w / 2, w / 2), z + 0.1 + abs(r.normal(0, 0.13)), 0.22 + r.normal(0, 0.09)) for _ in range(n)])
    D = r.normal(0, 1, (n, 3)) + [0, 0, 0.4]
    M.scatter(V, F, uv, "BrambleLeaf", P, frames(D, 0.5, r, n), 0.075)
    M.scatter(V, F, uv, "Geranium", P[:110] + [0, 0, 0.06], frames(D[:110], 0.6, r, 110), 0.055)

def restored():
    M = shutters(Mesh("SM_House_Shutters"), False); W = side_wall("front")
    W.m = M
    for s in (-1, 1): lantern(W, 12.0 + s * 1.5, 2.3)
    return M

def flowers():
    M = Mesh("SM_House_Flowers"); W = side_wall("front"); W.m = M
    for i, u in enumerate(BAYS):
        if i != 3: planter(M, W, u, 0.72)
        planter(M, W, u, 4.02)
    r = np.random.default_rng(1)
    for s in (-1, 1):
        for y in (2.1, 11.2):                               # clipped trees in pots
            p = np.array([-HX - 1.0, s * y, 0])
            M.lathe([(0.0, 0), (0.24, 0), (0.33, 0.5), (0.37, 0.5), (0.37, 0.58), (0.30, 0.58), (0.0, 0.5)], "Clay", 20, p)
            M.tube([p + [0, 0, 0.5], p + [0, 0, 1.4]], 0.03, "BarkTree", 7)
            n = 2600; d = norm(r.normal(0, 1, (n, 3))); V, F, uv = simple_leaf(0.42)
            M.scatter(V, F, uv, "CypressLeaf", p + [0, 0, 1.75] + d * 0.46 * r.uniform(0.8, 1, (n, 1)), frames(d + [0, 0, 0.2], 0.4, r, n), 0.06)
    return M

def grand():
    """Fountain, clipped hedges and gilded touches for the finished estate. Placed in front of the house."""
    M = Mesh("SM_Grand_Garden")
    M.lathe([(2.1, 0), (2.2, 0.05), (2.2, 0.42), (2.32, 0.46), (2.32, 0.56), (1.95, 0.56), (1.95, 0.12), (0, 0.12)], "Limestone", 40)
    M.lathe([(1.95, 0.44), (0, 0.44)], "Water", 40)
    M.lathe([(0.34, 0.1), (0.36, 0.5), (0.18, 0.6), (0.15, 1.2), (0.24, 1.3), (0.95, 1.55), (1.0, 1.62), (0.9, 1.62), (0.2, 1.48), (0.12, 1.5), (0.10, 1.9), (0.14, 2.0), (0.48, 2.16), (0.5, 2.2), (0.42, 2.2), (0.08, 2.1), (0.0, 2.35)], "Limestone", 32)
    M.lathe([(0.88, 1.58), (0, 1.58)], "Water", 32)
    r = np.random.default_rng(3); V, F, uv = simple_leaf(0.42)
    for a in range(4):
        q = np.radians(np.linspace(a * 90 + 14, a * 90 + 76, 1500)); n = len(q)
        rad = 4.0 + r.uniform(-0.3, 0.3, n); z = r.uniform(0.05, 0.6, n); edge = r.random(n) < 0.5
        rad = np.where(edge, 4.0 + np.sign(rad - 4.0) * 0.3, rad); z = np.where(edge, z, 0.6)
        P = np.column_stack([np.cos(q) * rad, np.sin(q) * rad, z]) + r.normal(0, 0.02, (n, 3))
        M.scatter(V, F, uv, "CypressLeaf", P, frames(r.normal(0, 1, (n, 3)) + [0, 0, 0.4], 0.6, r, n), 0.09)
        M.tube([[math.cos(t) * 4, math.sin(t) * 4, 0.3] for t in np.radians(np.linspace(a * 90 + 14, a * 90 + 76, 12))], 0.26, "CypressLeaf", 6)
    return M

def barn():
    """The old press barn, long side along X; its doors look at the courtyard (+Y)."""
    M = Mesh("SM_Barn"); bx, by, e, rise = 8.5, 5.0, 4.2, 3.4
    # Built with the ridge along Y, then turned.
    T = Mesh("t")
    door_o = [(2.6, 0, 5.8, 3.3), (10.2, 0, 11.6, 2.3), (13.4, 1.3, 14.4, 2.4)]
    W = Wall(T, (by, -bx, 0), (0, 1, 0), (1, 0, 0), 2 * bx, e, "WallRustic", 0.45, door_o)
    door(W, 2.6, 3.3, 5.8, 2, "Planks", plank=True); door(W, 10.2, 2.3, 11.6, 1, "Planks", plank=True); window(W, 13.4, 1.3, 14.4, 2.4, 1, 2, "WoodGrey", False)
    Wall(T, (-by, bx, 0), (0, -1, 0), (-1, 0, 0), 2 * bx, e, "WallRustic")
    for s in (-1, 1):
        o = (-by, -bx, 0) if s < 0 else (by, bx, 0)
        op = [(4.3, 4.3 - 1.9, 5.7, 3.9)]
        G = Wall(T, o, (-s, 0, 0), (0, s, 0), 2 * by, e, "WallRustic", 0.45, op)
        window(G, *op[0], 1, 1, "WoodGrey", False)
        G.quad([(0, e), (2 * by, e), (by, e + rise)])
        G.box(by, e + 1.2, -0.05, 1.1, 1.4, 0.2, "Planks", 0.01, True)
        for k in (-1, 1):
            quoins(T, k * by, s * bx, k, s, e)
    gable_roof(T, by, bx, e, rise, 0.45, 31, 2.2)
    for y in np.linspace(-bx + 0.6, bx - 0.6, 12):
        for s in (-1, 1): T.box((s * (by + 0.18), y, e - 0.12), (0.7, 0.11, 0.14), "WoodDark", rot(0, s * 34, 0), 0.01, True)
    return M.merge(T, (0, 0, 0), rot(0, 0, 90))

def everything():
    yield base(); yield decay(); yield restored(); yield flowers(); yield grand(); yield barn()
    yield Mesh("SM_AxisCheck").box((1.5, 1, 0.5), (3, 2, 1), "Stone")     # lets the importer check the directions

if __name__ == "__main__":
    if "--preview" in sys.argv:
        old = "--old" in sys.argv
        base().build()
        if old: decay().build(); M = Mesh("b"); M.merge(barn(), (-18, -29, 0)); M.build()
        else: restored().build(); flowers().build(); M = Mesh("g"); M.merge(grand(), (-17, 0, 0)); M.build()
        Mesh("gnd").add([[-60, -60, 0], [60, -60, 0], [60, 60, 0], [-60, 60, 0]], [[0, 1, 2, 3]], "Ground").build()
        render([], "/tmp/house_old.png" if old else "/tmp/house_new.png", (-3 if not old else -8, 0 if not old else -11, 4), 36 if not old else 52, 22, 27, samples=20)
    else:
        for m in everything(): m.export("House")
