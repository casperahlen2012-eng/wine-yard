"""Toy vines in every season, their trellis, and the weeds of a neglected field.

A vine stands at the origin with its arms along X. It stays under 0.9 m wide and 1.75 m high, so that the
harvester can drive over it. The stages of one letter share their wood: Wood + Canes + (Spring | Half | Leaves) + Grapes.
"""
import math, sys
import numpy as np
from kit import Mesh, rot, norm, render
from toy import bush, flower, tuft, wobble

def leaf_shape():
    """Broad toy leaf with five points, folded along the middle. The stalk is at the origin and the tip at +Y."""
    half = [(0, -0.02), (0.30, -0.16), (0.36, 0.12), (0.56, 0.34), (0.30, 0.50), (0.0, 0.92)]
    o = np.array(half + [(-x, y) for x, y in half[-2:0:-1]])
    V = np.concatenate([[[0, 0.25]], o]); V = np.column_stack([V, -0.42 * np.abs(V[:, 0]) - 0.20 * np.clip(V[:, 1], 0, 1) ** 2 + 0.05])
    n = len(o); F = np.array([[0, 1 + i, 1 + (i + 1) % n] for i in range(n)])
    return V, F, V[F][..., :2]

def leaves(M, P, N, size, r, mat="VineLeaf"):
    """Leaves at P whose upper sides look along N, hanging down a little."""
    P, N = np.asarray(P, float), norm(np.asarray(N, float) + r.normal(0, 0.25, (len(P), 3)))
    d = norm(np.array([0, 0, -1.0]) + r.normal(0, 0.45, N.shape)); y = norm(d - N * np.sum(d * N, 1, keepdims=True)); x = np.cross(y, N)
    return M.scatter(*leaf_shape(), mat, P, np.stack([x, y, N], -1), size * r.uniform(0.8, 1.2, len(P)))

def arms(seed):
    r = np.random.default_rng(seed); q = np.linspace(0, 1, 6)
    lean = r.uniform(-0.12, 0.12)
    trunk = [(lean * math.sin(a * 5 + seed) + 0.02, 0.05 * math.sin(a * 6 + 2 * seed), a * 0.80) for a in q]
    top = np.array(trunk[-1])
    return r, trunk, [[top + [s * 0.88 * a, 0.03 * math.sin(a * 5), 0.10 * math.sin(a * 2.4)] for a in q] for s in (-1, 1)]

def canes(seed):
    r, _, two = arms(seed); out = []
    for arm in two:
        for k in (1, 2, 3, 4, 5):
            b = arm[k]; t = np.array([r.uniform(-0.10, 0.10), r.uniform(-0.12, 0.12), r.uniform(0.55, 0.72)])
            out.append([b, b + t * [1, 1, 0.5] + [0.02, 0, 0], b + t])
    return out

def wood(name, seed, thick=1.0):
    M = Mesh(name); _, trunk, two = arms(seed)
    M.tube(trunk, np.array([0.13, 0.10, 0.085, 0.09, 0.085, 0.11]) * thick, "Bark", 8)
    for a in two: M.tube(a, np.linspace(0.075, 0.035, 6) * thick, "Bark", 7)
    if thick > 1:
        for k in range(4): M.ball(np.array(trunk[k + 1]) + [0.05 * (-1) ** k, 0.05 * (-1) ** (k // 2), 0], 0.10, "Bark", 7, 5)
    return M

def cane_mesh(name, seed):
    M = Mesh(name)
    for c in canes(seed): M.tube(c, [0.026, 0.02, 0.012], "Cane", 5)
    return M

def canopy(name, seed, stage):
    """stage 0: young shoots, 1: half grown, 2: a full summer hedge."""
    M = Mesh(name); r = np.random.default_rng(seed + 40)
    if stage == 0:
        P, N = [], []
        for c in canes(seed):
            for a in (0.35, 0.7, 1.0): P.append(np.array(c[0]) + (np.array(c[2]) - c[0]) * a); N.append([r.normal(0, 0.6), r.choice([-1, 1]), 0.9])
        return leaves(M, P, N, 0.20, r)
    n, high, wide, size = ((60, 0.30, 0.24, 0.27), (112, 0.42, 0.33, 0.33))[stage - 1]
    for k in range(6):                                        # soft green inside, so that no gaps show
        s = wide * r.uniform(0.75, 0.9); M.ball((-0.78 + k * 0.31, r.uniform(-0.03, 0.03), 1.18 + r.uniform(-0.04, 0.04)), (0.27, s, high * r.uniform(0.8, 0.95)), "VineLeaf", 8, 6)
    P, N = [], []
    for k in range(n):                                        # spread evenly around the hedge
        a = (k * 2.39996) % (2 * math.pi); x = -0.96 + 1.92 * ((k + 0.5) / n); e = 1 - 0.35 * abs(x) ** 4
        if math.sin(a) < -0.75: a = -a
        P.append([x + r.normal(0, 0.05), math.cos(a) * wide * e, 1.20 + math.sin(a) * high * e]); N.append([x * 0.5, math.cos(a), 0.55 + math.sin(a) * 0.9])
    return leaves(M, P, N, size, r)

def grapes(name, seed):
    M = Mesh(name); r = np.random.default_rng(seed + 90)
    for k in range(8):
        s = 1 if k % 2 else -1
        top = np.array([-0.80 + k * 0.23 + r.uniform(-0.04, 0.04), s * r.uniform(0.24, 0.31), r.uniform(0.90, 1.02)])
        for level, (n, d) in enumerate(((4, 0.075), (5, 0.085), (3, 0.052), (1, 0.0))):
            for j in range(n):
                a = 2 * math.pi * j / n + level
                M.ball(top + [math.cos(a) * d, math.sin(a) * d, -level * 0.075], 0.052, "GrapeRed", 7, 5)
        M.tube([top + [0, 0, 0.18], top], 0.012, "Cane", 4, False)
    return M

def young():
    W, L = Mesh("SM_VineYoung_Wood"), Mesh("SM_VineYoung_Leaves"); r = np.random.default_rng(3)
    W.tube([(0, 0, 0), (0.03, 0.01, 0.25), (0, 0, 0.55)], [0.035, 0.026, 0.015], "Cane", 6); W.box((0.10, 0, 0.38), (0.05, 0.05, 0.85), "Wood", None, 0.012)
    P = [(0.12 * math.cos(k * 2.4), 0.12 * math.sin(k * 2.4), 0.20 + 0.05 * k) for k in range(9)]
    return [W, leaves(L, P, [(p[0] * 6, p[1] * 6, 0.9) for p in P], 0.21, r)]

def trellis():
    P, W = Mesh("SM_TrellisPost"), Mesh("SM_TrellisWire")
    P.box((0, 0, 0.70), (0.10, 0.10, 1.60), "Wood", None, 0.025)
    P.lathe([(0.075, 1.48), (0.02, 1.58)], "Wood", 4, (0, 0, 0), rot(0, 0, 45), False)
    for z in (0.86, 1.38): W.cyl((-0.5, 0, z), (0.5, 0, z), 0.012, 0.012, "Iron", 4, False)
    return [P, W]

def wild():
    out = []
    for k, (n, size) in enumerate(((9, 0.85), (6, 0.62))):
        M = Mesh("SM_Bramble_" + "AB"[k]); r = np.random.default_rng(k)
        bush(M, (0, 0, 0), size, "BrambleLeaf", k + 3, n)
        for j in range(5):                                    # arching thorny canes
            a = j * 1.26 + k; d = np.array([math.cos(a), math.sin(a), 0]); q = np.linspace(0, 1, 5)
            M.tube([d * size * (0.5 + t) + [0, 0, size * (0.8 + 1.1 * t - 1.7 * t * t)] for t in q], np.linspace(0.03, 0.012, 5), "Cane", 5, False)
            for t in (0.45,): M.ball(d * size * (0.5 + t) + [0, 0, size * (0.8 + 1.1 * t - 1.7 * t * t)], size * 0.17, "BrambleLeaf", 7, 5)
        for j in range(12):
            a, b = r.uniform(0, 6.28), r.uniform(0.2, 1.2)
            M.ball((math.cos(a) * math.cos(b) * size, math.sin(a) * math.cos(b) * size, size * 0.42 + math.sin(b) * size * 0.75), 0.05, "GrapeBerry", 6, 4)
        out.append(M)
    out.append(tuft(Mesh("SM_GrassTuft"), (0, 0, 0), 0.38, "GrassBlade", 4, 8))
    M = Mesh("SM_Poppy")
    for k, (x, y, h) in enumerate(((0, 0, 0.5), (0.16, 0.08, 0.40), (-0.1, 0.15, 0.34))):
        M.tube([(x, y, 0), (x + 0.03, y, h)], 0.012, "GrassBlade", 4, False); flower(M, (x + 0.03, y, h), "Poppy", 0.10); M.ball((x + 0.03, y, h + 0.06), 0.035, "Iron", 6, 4)
    out.append(tuft(M, (0, 0, 0), 0.2, "GrassBlade", 2, 5))
    M = Mesh("SM_Weed"); r = np.random.default_rng(8)         # a dandelion
    P = [(0.05 * math.cos(k), 0.05 * math.sin(k), 0.05) for k in range(8)]
    for k in range(8):
        a = k * 0.785; d = np.array([math.cos(a), math.sin(a), 0]); w = np.array([-d[1], d[0], 0]) * 0.06
        V = [d * 0.02, d * 0.2 + w + [0, 0, 0.10], d * 0.36 + [0, 0, 0.04], d * 0.2 - w + [0, 0, 0.10]]; M.add(V, [[0, 3, 2, 1], [0, 1, 2, 3]], "GrassBlade")
    for x, y, h in ((0.03, 0, 0.30), (-0.06, 0.05, 0.22)): M.tube([(x, y, 0), (x, y, h)], 0.012, "GrassBlade", 4, False); flower(M, (x, y, h), "Dandelion", 0.075)
    out.append(M)
    return out

def everything():
    out = [wood("SM_Vine_Old_Wood", 1, 1.35)] + young() + trellis() + wild()
    for k, c in enumerate("ABC"):
        s = k + 1
        out += [wood("SM_Vine_Wood_" + c, s), cane_mesh("SM_Vine_Canes_" + c, s), grapes("SM_Vine_Grapes_" + c, s)]
        out += [canopy(f"SM_Vine_{n}_{c}", s, i) for i, n in enumerate(("Spring", "Half", "Leaves"))]
    return out

if __name__ == "__main__":
    all_of = {m.name: m for m in everything()}
    if len(sys.argv) < 2:
        for m in all_of.values(): m.export("Vineyard")
        sys.exit()
    S = Mesh("show")
    for row, parts in enumerate((["Canes"], ["Canes", "Spring"], ["Canes", "Half"], ["Canes", "Leaves", "Grapes"])):
        for v in range(4):
            c = "ABC"[(v + row) % 3]; at = (v * 2.0 - 3, row * 2.0 - 3, 0)
            S.merge(all_of["SM_Vine_Wood_" + c if v else "SM_Vine_Old_Wood"], at)
            for p in parts: S.merge(all_of[f"SM_Vine_{p}_{c if v or p != 'Canes' else 'A'}"], at)
            S.merge(all_of["SM_TrellisPost"], (at[0] - 1, at[1], 0))
            S.merge(all_of["SM_TrellisWire"], at); S.merge(all_of["SM_TrellisWire"], (at[0] + 1, at[1], 0))
    for k, n in enumerate(("SM_Bramble_A", "SM_Bramble_B", "SM_GrassTuft", "SM_Poppy", "SM_Weed", "SM_VineYoung_Wood")): S.merge(all_of[n], (-5.2, -4 + k * 1.6, 0))
    S.merge(all_of["SM_VineYoung_Leaves"], (-5.2, 4, 0))
    render([S.build(), Mesh("g").box((0, 0, -0.05), (40, 40, 0.1), "Ground").build()], sys.argv[1], (-1, 0, 0.6), 17, 30, 33, (1300, 850), 16)
