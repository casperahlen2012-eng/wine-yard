"""Clouds and everything that falls out of them, in the round style of the miniature world.

Run: python3 Art/Blender/sky.py [preview.png]
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import Mesh, rot, render

def cloud(name, puffs, voxel):
    """Balls melted together, with a flat belly. puffs: (x, y, z, radius)."""
    import bpy
    blob = Mesh("blob")
    for x, y, z, r in puffs:
        blob.ball((x, y, z), r, "SkyCloud", 20, 14)
    ob = blob.build()
    for v in ob.data.vertices:                       # flatten below the belly line
        if v.co.z < 0:
            v.co.z *= 0.22
    remesh = ob.modifiers.new("r", "REMESH"); remesh.mode = "VOXEL"; remesh.voxel_size = voxel
    smooth = ob.modifiers.new("s", "SMOOTH"); smooth.factor = 0.5; smooth.iterations = 5
    less = ob.modifiers.new("d", "DECIMATE"); less.ratio = 0.35
    done = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    done.calc_loop_triangles()
    V = np.array([v.co for v in done.vertices]) * [1, -1, 1]
    F = np.array([t.vertices for t in done.loop_triangles])[:, ::-1]
    bpy.data.objects.remove(ob)
    return Mesh(name).add(V, F, "SkyCloud", smooth=True)

def clouds():
    yield cloud("SM_SkyCloud1", [(0, 0, 0.6, 2.6), (0.4, 2.9, 0.2, 2.0), (-0.3, -2.8, 0.1, 1.9), (0.6, 5.0, -0.1, 1.2), (0.2, -4.7, -0.1, 1.1), (1.3, 1.2, 0.3, 1.8), (-1.4, -1.0, 0.0, 1.6)], 0.24)
    yield cloud("SM_SkyCloud2", [(0, 1.0, 0.5, 2.1), (0.2, -1.4, 0.2, 1.7), (0.3, 3.2, 0.0, 1.4), (-0.8, 0.0, 0.0, 1.3)], 0.2)
    yield cloud("SM_SkyCloud3", [(0, -1.5, 0.7, 2.7), (0.6, 1.9, 0.9, 2.9), (-0.5, 4.9, 0.2, 2.0), (0.2, -4.8, 0.1, 2.0), (0.5, 7.0, -0.1, 1.3), (1.8, 0.3, 0.2, 2.0), (-1.7, 1.4, 0.1, 1.9), (0.1, -6.9, -0.1, 1.1)], 0.27)

def drop():
    """A streak of one by one metre in the YZ plane, pointed at both ends. The material gives it its real size."""
    z = [-0.5, -0.3, 0.05, 0.5]; w = [0.0, 0.5, 0.34, 0.0]
    V = [p for a, b in zip(z, w) for p in ((0, -b, a), (0, b, a))]
    F = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(3)]
    uv = [[(V[k][1] + 0.5, V[k][2] + 0.5) for k in f] for f in F]
    return Mesh("SM_SkyDrop").add(V, F, "SkyWater", uv)

def flake():
    return Mesh("SM_SkyFlake").ball((0, 0, 0), 0.5, "SkySnow", 8, 5)

def hailstone():
    m = Mesh("SM_SkyHail").ball((0, 0, 0), 0.5, "SkyIce", 9, 6)
    V, F, uv, i, s = m.parts[0]
    lump = 1 + 0.12 * np.sin(V[:, 0] * 9 + 1) * np.sin(V[:, 1] * 8) * np.cos(V[:, 2] * 7)
    m.parts[0] = (V * lump[:, None], F, uv, i, s)
    return m

def leaf():
    """A vine leaf with five soft lobes, one metre wide and slightly curled."""
    n = 30
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = 0.42 + 0.07 * np.cos(5 * a) + 0.04 * np.cos(a) - 0.2 * np.exp(-((a - np.pi) / 0.22) ** 2)
    rim = np.stack([r * np.cos(a), r * np.sin(a)], 1)
    P = np.concatenate([[[0, 0]], rim * 0.5, rim])
    V = np.column_stack([P, 0.35 * P[:, 1] ** 2 - 0.25 * P[:, 0] ** 2])
    F3 = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)]
    F4 = [[1 + i, 1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n] for i in range(n)]
    m = Mesh("SM_SkyLeaf")
    m.add(V, F3, "SkyLeaf", smooth=True)
    return m.add(V, F4, "SkyLeaf", smooth=True)

def petal():
    P = [(-0.5, 0), (-0.2, 0.26), (-0.2, -0.26), (0.2, 0.36), (0.2, -0.36), (0.47, 0.2), (0.47, -0.2), (0.38, 0), (0, 0)]
    V = [(x, y, 0.9 * y * y + 0.35 * x * x) for x, y in P]
    F = [[0, 2, 8], [0, 8, 1], [1, 8, 3], [2, 4, 8], [8, 4, 7], [8, 7, 3], [7, 4, 6], [7, 5, 3]]
    return Mesh("SM_SkyPetal").add(V, F, "SkyPetal", smooth=True)

def splash():
    """A little crown of water, one metre across."""
    n, V, F = 14, [], []
    for i in range(n):
        a = 2 * np.pi * i / n
        V += [(0.32 * math.cos(a), 0.32 * math.sin(a), 0.0), (0.5 * math.cos(a), 0.5 * math.sin(a), 0.34 if i % 2 else 0.12)]
    for i in range(n):
        j = (i + 1) % n
        F.append([2 * i, 2 * j, 2 * j + 1, 2 * i + 1])
    return Mesh("SM_SkySplash").add(V, F, "SkyWater", smooth=True)

def bolt():
    """A chunky zigzag of 26 m: two slanted slabs. It stands on its point."""
    m = Mesh("SM_SkyBolt")
    for outline in ([(0.8, 26), (5.2, 26), (2.4, 11.5), (-2.4, 11.5)], [(-0.4, 14), (4.8, 14), (0.25, 0), (-0.25, 0)]):
        deep = 0.5 if outline[0][1] == 26 else 0.38
        V = np.array([(x, y, z) for x in (-deep, deep) for y, z in outline])
        F = np.array([[0, 1, 2, 3], [4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)])
        middle = V.mean(0)
        m.add(V, Mesh._outward(V - middle, F), "SkyBolt")
    return m

def shadow_map(path, size=1024):
    """Soft blobs that repeat without a seam, for the shadows of clouds. Every grey value covers an equal area, so
    cutting at 1 - cover gives exactly that much cloud."""
    from PIL import Image
    rng = np.random.default_rng(7)
    f = np.fft.fftfreq(size) * size
    d = np.hypot(f[:, None], f[None])
    spectrum = np.where(d > 0, np.exp(-(d / 9.0) ** 2) + 0.05 * np.exp(-(d / 26.0) ** 2), 0)
    field = np.fft.ifft2(np.fft.fft2(rng.standard_normal((size, size))) * spectrum).real
    rank = np.empty(size * size); rank[np.argsort(field, axis=None)] = np.linspace(0, 255, size * size)
    Image.fromarray(rank.reshape(size, size).round().astype(np.uint8)).save(path)

if __name__ == "__main__":
    from kit import TEXTURES
    shadow_map(os.path.join(TEXTURES, "T_SkyClouds_M.png"))
    made = [*clouds(), drop(), flake(), hailstone(), leaf(), petal(), splash(), bolt()]
    for m in made:
        m.export("Sky")
    if len(sys.argv) > 1:
        at = [(6, -9, 9), (0, 4, 9), (4, 14, 9)] + [(-9, -7.5 + 2 * i, 2) for i in range(6)] + [(6, 24, 0)]
        for m, p in zip(made, at):
            ob = m.build(); ob.location = (p[0], -p[1], p[2])
            if p[0] == -9: ob.scale = (1.5,) * 3; ob.rotation_euler = (0, -0.7 if "Leaf" in m.name or "Petal" in m.name else 0, 0)
        render([], sys.argv[1], target=(0, 5, 6), distance=52, yaw=0, pitch=22, size=(1100, 600), samples=16)
