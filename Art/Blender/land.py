"""What marks the edge of the estate: a low dry-stone wall in 4 m stretches, its corner pillar, and the sign on land for sale."""
import math, os, sys
import numpy as np
from kit import Mesh, rot, render

LENGTH = 4.0

def stone(M, c, size, rng, mat, turn=6.0):
    """A field stone: a block whose corners are pushed about, with worn edges."""
    h = np.asarray(size) / 2
    B = Mesh("s").box((0, 0, 0), size, mat, None, min(size) * 0.2)
    V = B.parts[0][0]
    # Skew the whole block, so that the bevels stay closed.
    k = rng.uniform(-0.16, 0.16, 6)
    s = V / h
    W = np.stack([V[:, 0] * (1 + k[0] * s[:, 2] + k[1] * s[:, 1]), V[:, 1] * (1 + k[2] * s[:, 0] + k[3] * s[:, 2]), V[:, 2] * (1 + k[4] * s[:, 0] + k[5] * s[:, 1])], 1)
    R = rot(*rng.uniform(-turn, turn, 3)); shift = rng.uniform(0, 5, 2)
    for _, F, uv, m, _ in B.parts:
        M.add(W @ R.T + np.asarray(c, float), F, mat, uv + shift)

def course(M, x0, x1, z, height, depth, rng, mats):
    """One layer of stones on both faces of the wall."""
    for side in (-1, 1):
        x = x0
        while x < x1 - 0.05:
            w = min(rng.uniform(0.16, 0.46), x1 - x)
            if x1 - x - w < 0.12: w = x1 - x
            d = depth * rng.uniform(0.50, 0.62)
            stone(M, (x + w / 2, side * (depth / 2 - d / 2) + rng.uniform(-.015, .015), z + height / 2), (w * 1.03, d, height * rng.uniform(1.0, 1.14)), rng, mats[int(rng.integers(len(mats)))])
            x += w

MATS = ["Limestone", "Limestone", "WallStoneWarm", "WallStoneGrey"]

def wall(name, seed, slump=0.0):
    """slump is how far the middle has fallen in; the ends stay level so that the stretches join."""
    rng, M = np.random.default_rng(seed), Mesh(name)
    a, z = LENGTH / 2, -0.35                       # it starts below the ground, for slopes
    layers = []
    while z < 0.72:
        h = rng.uniform(0.13, 0.19); layers.append((z, h)); z += h
    top = z
    for z, h in layers:
        level = (z + h) / top
        gap = 0 if not slump or level < 1 - slump else 1.25 * slump * (level - (1 - slump)) / slump + 0.25
        depth = 0.62 - 0.16 * max(z, 0) / top
        for x0, x1 in ([(-a, a)] if not gap else [(-a, -gap + rng.uniform(-.1, .1)), (gap + rng.uniform(-.1, .1), a)]):
            course(M, x0, x1, z, h, depth, rng, MATS)
    # Flat stones standing on edge along the top, as in the old walls.
    x = -a
    while x < a - 0.03:
        w = min(rng.uniform(0.09, 0.17), a - x)
        if not slump or abs(x) > 1.25 * slump + 0.3:
            stone(M, (x + w / 2, 0, top + 0.10), (w * 1.02, 0.44, rng.uniform(0.20, 0.27)), rng, MATS[int(rng.integers(4))], 9)
        x += w
    if slump:                                      # what fell down lies in the grass
        for _ in range(26):
            s = rng.uniform(0.10, 0.26); side = rng.choice([-1, 1])
            stone(M, (rng.normal(0, 0.55), side * (0.35 + abs(rng.normal(0, 0.28))), s * 0.28), (s * 1.5, s * 1.1, s * 0.8), rng, MATS[int(rng.integers(4))], 40)
    return M

def pillar():
    rng, M = np.random.default_rng(5), Mesh("SM_FieldWallEnd")
    z = -0.4
    while z < 1.12:
        h = rng.uniform(0.2, 0.28); cut = rng.uniform(-0.09, 0.09); flip = int(rng.integers(2))
        for s in (-1, 1):                          # two blocks a layer, turned a quarter every time
            w = 0.36 + s * cut; mid = s * (0.36 - w / 2)
            stone(M, (mid, 0, z + h / 2) if flip else (0, mid, z + h / 2), ((w, 0.72, h * 1.02) if flip else (0.72, w, h * 1.02)), rng, "Limestone", 1.0)
        z += h
    M.box((0, 0, z + 0.05), (0.88, 0.88, 0.11), "Limestone", None, 0.03)
    M.box((0, 0, z + 0.14), (0.60, 0.60, 0.09), "Limestone", None, 0.035)
    M.ball((0, 0, z + 0.36), 0.19, "Limestone", 20, 14)
    return M

def letters(text, height):
    """Flat raised letters, centred, in the plane u (right) and v (up)."""
    import bpy
    cu = bpy.data.curves.new("t", "FONT"); cu.body = text; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.size = height; cu.extrude = 0.004; cu.resolution_u = 4
    ob = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update()
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles()
    V = np.array([v.co for v in me.vertices]); F = np.array([t.vertices for t in me.loop_triangles])
    ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear(); bpy.data.objects.remove(ob)
    return V, F

def sign():
    """An estate agent's board of painted planks on two grey posts, a little crooked. The front is on +X."""
    rng, M = np.random.default_rng(3), Mesh("SM_SaleSign")
    for y in (-0.78, 0.78):
        M.beam((0, y, -0.5), (0.02, y * 1.01, 1.95 + 0.05 * (y > 0)), 0.09, 0.09, "WoodGrey", 0.012)
        M.beam((-0.62, y, -0.2), (-0.03, y, 1.05), 0.06, 0.06, "WoodGrey", 0.008)
    for i in range(5):                             # planks
        M.box((0.065 + rng.uniform(-.004, .004), rng.uniform(-.02, .02), 0.92 + i * 0.205), (0.026, 2.02 + rng.uniform(-.05, .05), 0.196), "SignPaint", rot(rng.uniform(-.7, .7), 0, 0), 0.006, True)
    for y in (-0.78, 0.78):
        for i in range(5):
            for dz in (-0.05, 0.05): M.lathe([(0, 0.005), (0.009, 0.004), (0.011, 0)][::-1], "Rust", 8, (0.079, y, 0.92 + i * 0.205 + dz), rot(0, 90, 0))
    # Seen from the front (+X looking back), right is -Y.
    for text, size, z, mat in (("À VENDRE", 0.40, 1.50, "SignRed"), ("terrain 100 × 100 m", 0.165, 1.16, "Iron"), ("Maître Dubois, notaire", 0.125, 0.955, "Iron")):
        V, F = letters(text, size)
        M.add(np.stack([V[:, 2] + 0.084, -V[:, 0], V[:, 1] + z], 1), F, mat)
    M.box((0.05, 0, 1.92), (0.16, 2.16, 0.03), "WoodGrey", rot(0, 12, 0), 0.006, True)
    return M

def build():
    return [wall("SM_FieldWall_A", 11), wall("SM_FieldWall_B", 23), wall("SM_FieldWall_C", 37, 0.62), pillar(), sign()]

if __name__ == "__main__":
    models = build()
    for m in models: m.export("Land")
    if "preview" in sys.argv:
        scene = []
        for i, m in enumerate(models[:3]):
            o = m.build(); o.location = (0, -(i - 1) * LENGTH, 0); o.rotation_euler = (0, 0, math.radians(90)); scene.append(o)
        o = models[3].build(); o.location = (0.0, -1.5 * LENGTH - 0.4, 0)
        o = models[4].build(); o.location = (1.6, -2.2, 0); o.rotation_euler = (0, 0, math.radians(180))
        g = Mesh("ground"); g.add([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [[0, 1, 2, 3]], "Ground"); g.build()
        render(None, "/tmp/land.png", (0.3, 3.0, 0.7), 9, 20, 24, (1300, 760), 20)
