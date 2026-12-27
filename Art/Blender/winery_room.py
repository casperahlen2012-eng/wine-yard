"""Inside of the house: the winery that opens when the player clicks the house.

A doll's-house room. Floor from x -5 to 5 and y -8 to 8, origin on the floor in the middle, open towards -X where
the camera is. Machines come from equipment/; this file keeps the walkway (x -2 to -0.5) and their places free.
python winery_room.py [--shots]
"""
import math, sys
import numpy as np
from cute import *
from buildings import grapes_sign

R = np.random.default_rng
H = 4.0

def wall(M, f, w, r, holes=()):
    """Thick plastered wall with a stone foot, timber posts and a cap. f looks into the room."""
    f.box(0, H / 2, -0.22, w, H, 0.44, "WallCream", 0.04); s = -w / 2
    while s < w / 2 - 0.05:
        q = min(r.uniform(0.6, 1.0), w / 2 - s); q = w / 2 - s if w / 2 - s - q < 0.3 else q
        if not any(a < s + q and b > s for a, b in holes): f.box(s + q / 2, 0.27, 0.0, q - 0.03, 0.56 + r.uniform(-.06, .06), 0.18, "Stone" + "ABC"[r.integers(3)], 0.06)
        s += q
    for _ in range(int(w * 1.6)):
        u, z = r.uniform(-w / 2 + .4, w / 2 - .4), r.uniform(0.8, H - .4)
        if not any(a - .3 < u < b + .3 for a, b in holes): f.box(u, z, 0, r.uniform(.3, .5), r.uniform(.16, .24), 0.05, "Stone" + "ABC"[r.integers(3)], 0.022, r.uniform(-4, 4))
    f.box(0, H + 0.08, -0.22, w + 0.12, 0.24, 0.62, "TimberA", 0.06)

def room():
    r = R(40); M = Mesh("SM_Winery_Room")
    M.box((0, 0, -0.45), (11.2, 17.2, 0.62), "StoneB", None, 0.12); M.box((0, 0, -0.08), (10.6, 16.6, 0.12), "StoneDark", None, 0.02)
    x = -5.0                                                       # flagstones, terracotta in the walkway
    while x < 4.99:
        d = 1.0; y = -8.0 - r.uniform(0, .5)
        while y < 7.98:
            q = r.uniform(0.9, 1.5); a, b = max(y, -8.0), min(y + q, 8.0); b = 8.0 if 8.0 - b < .3 else b; y = b if b == 8.0 else y + q
            if b - a > 0.12: walk = -2.0 <= x < -0.5; M.box((x + d / 2, (a + b) / 2, -0.03 - r.uniform(0, .012)), (d - 0.035, b - a - 0.035, 0.1), (f"RoofClay{'ABC'[r.integers(3)]}" if walk else "Stone" + "ACC"[r.integers(3)]), None, 0.025)
        x += d
    back, left, right = Face(M, (5, 0, 0), 180), Face(M, (0, -8, 0), 90), Face(M, (0, 8, 0), -90); door_at = left.u @ np.array([-1.2, 0, 0])
    wall(M, back, 16.0, r); wall(M, left, 10.0, r, [(door_at - 1.0, door_at + 1.0)]); wall(M, right, 10.0, r)
    for y in (-8.12, 8.12): M.box((5.12, y, H / 2), (0.62, 0.62, H + 0.1), "TimberA", None, 0.07); M.box((-5.0, y, H / 2), (0.34, 0.62, H + 0.1), "TimberA", None, 0.06)
    for u in (-3.1, 3.0): back.box(u, H / 2, 0.02, 0.32, H, 0.2, "TimberA", 0.05)
    for u, z, w, h in ((-6.4, 2.55, 0.95, 1.1), (-4.5, 2.55, 0.95, 1.1), (2.35, 2.7, 0.8, 0.95)): window(back, u, z, w, h, None, r, None, True)
    door(left, door_at, 1.45, 2.5, "DoorTeal", step=False); left.box(door_at, 0.04, 0.55, 1.5, 0.05, 0.8, "ClothRed", 0.02); [left.box(door_at, 0.068, 0.55 + k * .28, 1.5, 0.012, 0.1, "ClothCream") for k in (-1, 0, 1)]
    k = left.u @ np.array([1.0, 0, 0]); window(left, 2.6 * k, 1.5, 1.2, 1.35, "DoorWine", r, ["PetalRed", "PetalWhite"]); lamp(left, door_at + 1.15, 2.3)
    left.box(-3.5 * k, 1.95, 0.05, 1.5, 0.16, 0.1, "TimberLight", 0.03)       # pegs with an apron and a hat
    [M.cyl(left.at((-3.5 + d) * k, 1.95, 0.08), left.at((-3.5 + d) * k, 2.0, 0.26), 0.035, 0.045, "Gold", 7) for d in (-0.5, 0, 0.5)]
    left.plate([(-3.5 * k - .5 - .26, 0.95), (-3.5 * k - .5 + .26, 0.95), (-3.5 * k - .5 + .2, 1.65), (-3.5 * k - .5, 1.95), (-3.5 * k - .5 - .2, 1.65)], 0.12, 0.17, "ClothBlue"); M.lathe([(0, 0), (0.36, 0), (0.36, 0.03), (0.2, 0.05), (0.18, 0.2), (0, 0.22)], "HayA", 14, left.at(-3.5 * k + .5, 1.85, 0.2), left.R @ rot(-70, 0, 0))
    grape = Mesh("g"); g = Face(grape, (0, 0, 0), -90); g.plate([(0.75 * math.cos(t), 0.75 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 21)[:-1]], 0, 0.10, "TimberLight", "TimberB"); g.plate([(0.63 * math.cos(t), 0.63 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 21)[:-1]], 0, 0.12, "WallWhite"); grapes_sign(g, 0, 0.0, r); q = right.u @ np.array([1.0, 0, 0]); M.merge(grape, right.at(0.9 * q, 2.75, 0))
    for i, (u, z, c, w, h) in enumerate(((-0.9, 2.55, "DoorTeal", .7, .9), (-0.1, 2.9, "RoofPlumA", .5, .5), (-3.3, 3.0, "RoofHoneyA", .9, .65))): right.box(u * q, z, 0.04, w, h, 0.08, "TimberLight", 0.03, (2, -3, 2)[i]); right.box(u * q, z, 0.06, w - .16, h - .16, 0.08, c, 0.01, (2, -3, 2)[i]); right.box(u * q, z - h * .15, 0.10, w - .3, h * .22, 0.03, "BushC", 0.01, (2, -3, 2)[i])
    window(right, 2.9 * q, 2.6, 0.9, 1.0, None, r, None, True)
    for y in (-5.4, 0.0, 5.4):                                     # short beams out of the back wall, each with a lamp
        M.box((3.45, y, H + 0.02), (3.3, 0.28, 0.32), "TimberB", None, 0.06); M.beam((4.8, y, 3.35), (4.1, y, 3.95), 0.18, 0.18, "TimberA", 0.04, False)
        c = np.array([2.1, y, 0.0]); M.cyl(c + [0, 0, 3.35], c + [0, 0, 3.95], 0.02, 0.02, "MetalDark", 5); M.lathe([(0.34, 3.10), (0.10, 3.32), (0.05, 3.42), (0, 3.42)], "DoorGreen", 14, c, smooth=False); M.lathe([(0.05, 3.32), (0.32, 3.09)], "TrimWhite", 14, c); M.ball(c + [0, 0, 3.12], 0.12, "Lamp", 9, 6)
    P, Q = np.array([4.6, -7.9, 3.75]), np.array([4.6, 7.9, 3.75]); t = np.linspace(0, 1, 41); W = P + (Q - P) * t[:, None] - Z * (np.abs(np.sin(t * math.pi * 5)) * 0.32)[:, None]; M.tube(W, 0.02, "TimberDark", 5); [M.ball(w - [0, 0, .07], 0.07, "Lamp", 7, 5) for w in W[1:-1:2]]
    for i in range(26): t0 = i / 25; M.merge(leaf_lump(r), left.at((-4.6 + 9.2 * t0), 3.78 - 0.18 * abs(math.sin(t0 * 9)), 0.12))
    pot(M, (4.35, -7.4), r, 1.0, "Tree"); return M

def leaf_lump(r):
    T = Mesh("l"); blob(T, np.zeros(3), r.uniform(.15, .24), "Bush" + "ABC"[r.integers(3)], r, 7, 5); return T

def backdrop():
    """Quiet ground around the room, so that the camera never looks into nothing."""
    M = Mesh("SM_Winery_Backdrop"); M.lathe([(0, 0), (60, 0), (75, 25)], "RoomBackdrop", 40, (0, 0, -0.78)); return M

if __name__ == "__main__":
    ms = [room(), backdrop()]
    for m in ms: print(m.name, m.triangles(), "triangles")
    if "--shots" in sys.argv:
        from preview import shoot
        shoot([(m, (0, 0)) for m in ms], "/tmp/shots/room.png", (0.4, 0, 1.2), 25, 14, 42, (1100, 760), 16, None, 200)
    else: [m.export("Estate") for m in ms]
