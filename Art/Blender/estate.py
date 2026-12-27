"""Helpers of the first drafts that props.py still imports. The buildings are in buildings.py."""
import math
import numpy as np
from kit import Mesh, rot, norm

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
