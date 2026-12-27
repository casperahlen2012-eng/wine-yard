"""Renders the grape, bottle and planting pictures used in the shop, market and cellar.

Run:  python Art/Blender/ui/render_wine.py            (with `pip install bpy pillow`)
  or  blender -b -P Art/Blender/ui/render_wine.py
Options after `--`: names to render, for example `-- grape_merlot bottle_syrah`.
Needs an HDRI for the reflections: Poly Haven's studio_small_08 (CC0), path in WINE_HDRI.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Euler, Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "Content", "UI", "Pictures")
HDRI = os.environ.get("WINE_HDRI", "/tmp/hdri/studio.hdr")
SIZE = 512

# key: (berry colour, second colour, berry radius, berries, wide), leaf colour, glass, bottle shape, label ink
VARIETIES = {
    "merlot": dict(berry=(0.022, 0.010, 0.055), tint=(0.10, 0.012, 0.05), r=0.105, n=80, wide=0.50, white=False, shape="bordeaux", ink=(110, 24, 38), name="Merlot"),
    "pinotnoir": dict(berry=(0.018, 0.010, 0.045), tint=(0.06, 0.012, 0.06), r=0.092, n=92, wide=0.40, white=False, shape="burgundy", ink=(38, 52, 74), name="Pinot Noir"),
    "cabernet": dict(berry=(0.012, 0.012, 0.050), tint=(0.03, 0.014, 0.07), r=0.088, n=100, wide=0.46, white=False, shape="bordeaux", ink=(30, 44, 34), name="Cabernet Sauvignon"),
    "syrah": dict(berry=(0.025, 0.007, 0.040), tint=(0.12, 0.010, 0.07), r=0.095, n=96, wide=0.38, white=False, shape="burgundy", ink=(120, 58, 20), name="Syrah"),
    "chardonnay": dict(berry=(0.50, 0.52, 0.08), tint=(0.62, 0.42, 0.06), r=0.098, n=84, wide=0.42, white=True, shape="burgundy", ink=(134, 96, 22), name="Chardonnay"),
    "sauvignon": dict(berry=(0.30, 0.46, 0.07), tint=(0.44, 0.52, 0.10), r=0.096, n=84, wide=0.42, white=True, shape="bordeaux", ink=(52, 92, 56), name="Sauvignon Blanc"),
    "mamie": dict(berry=(0.075, 0.010, 0.050), tint=(0.22, 0.020, 0.05), r=0.112, n=66, wide=0.55, white=False, shape="bordeaux", ink=(74, 40, 84), name="Vigne de Mamie"),
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 72
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 10
    s.cycles.transparent_max_bounces = 8
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = SIZE
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = -0.75
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    n = w.node_tree
    bg = n.nodes.get("Background") or n.nodes.new("ShaderNodeBackground")
    if os.path.exists(HDRI):
        env = n.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(HDRI)
        n.links.new(env.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.8
    return s


def camera(target, dist, height=0.0, lens=85):
    cam = bpy.data.cameras.new("c")
    cam.lens = lens
    o = bpy.data.objects.new("c", cam)
    o.location = Vector(target) + Vector((0, -dist, height))
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)
    bpy.context.scene.camera = o


def area(loc, target, size, power, colour=(1, 1, 1)):
    d = bpy.data.lights.new("a", "AREA")
    d.size = size
    d.energy = power
    d.color = colour
    o = bpy.data.objects.new("a", d)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)


def material(name, colour, rough=0.5, **inputs):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    for k, v in inputs.items():
        b.inputs[k.replace("_", " ")].default_value = v
    return m, m.node_tree, b


def mesh_object(name, verts, faces, mat, smooth=True, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    if uvs:
        layer = me.uv_layers.new()
        for loop in me.loops:
            layer.data[loop.index].uv = uvs[loop.vertex_index]
    me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def lathe(name, profile, mat, seg=96, v_range=None):
    verts, faces, uvs = [], [], []
    for i, (r, z) in enumerate(profile):
        for s in range(seg + 1):
            a = 2 * math.pi * s / seg
            verts.append((r * math.sin(a), -r * math.cos(a), z))
            uvs.append((s / seg, i / (len(profile) - 1)))
    w = seg + 1
    for i in range(len(profile) - 1):
        for s in range(seg):
            faces.append((i * w + s, i * w + s + 1, (i + 1) * w + s + 1, (i + 1) * w + s))
    return mesh_object(name, verts, faces, mat, uvs=uvs)


def tube(name, points, radius, mat):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions = "3D"
    c.bevel_depth = radius
    c.bevel_resolution = 4
    s = c.splines.new("NURBS")
    s.points.add(len(points) - 1)
    for p, q in zip(s.points, points):
        p.co = (*q[:3], 1)
        p.radius = q[3] if len(q) > 3 else 1
    s.use_endpoint_u = True
    s.order_u = 3
    o = bpy.data.objects.new(name, c)
    c.materials.append(mat)
    bpy.context.collection.objects.link(o)
    return o


# ------------------------------------------------------------------ vine parts

def leaf_material(young=False):
    m, t, b = material("leaf", (0.07, 0.17, 0.025), 0.42, Transmission_Weight=0.0)
    b.inputs["Subsurface Weight"].default_value = 0.25
    b.inputs["Subsurface Radius"].default_value = (0.05, 0.10, 0.02)
    attr = t.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "vein"
    noise = t.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 7
    ramp = t.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.045, 0.13, 0.016, 1)
    ramp.color_ramp.elements[1].color = (0.15, 0.27, 0.035, 1) if not young else (0.24, 0.36, 0.06, 1)
    mix = t.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[7].default_value = (0.33, 0.42, 0.12, 1)
    t.links.new(noise.outputs["Fac"], ramp.inputs[0])
    t.links.new(ramp.outputs[0], mix.inputs[6])
    t.links.new(attr.outputs["Fac"], mix.inputs[0])
    t.links.new(mix.outputs[2], b.inputs["Base Color"])
    bump = t.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.5
    bump.inputs["Distance"].default_value = 0.02
    fine = t.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 26
    t.links.new(fine.outputs["Fac"], bump.inputs["Height"])
    t.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


LOBES = [0.0, 1.02, -1.02, 2.05, -2.05]


def leaf(size, matrix, mat, seed=0):
    """A five-lobed vine leaf, denser in the middle, with raised pale veins."""
    rnd = random.Random(seed)
    rings, seg = 30, 220
    phase = rnd.random() * 9

    def outline(a):
        r = 0.0
        for k, l in enumerate(LOBES):
            d = math.atan2(math.sin(a - l), math.cos(a - l))
            top = [1.0, 0.90, 0.90, 0.68, 0.68][k]
            r = max(r, top * (0.60 + 0.40 * math.exp(-(d / 0.30) ** 2)) * (1.0 if abs(d) < 0.62 else 0.93))
        stem = math.pi - abs(a)
        r *= 1 - 0.80 * math.exp(-(stem / 0.26) ** 2)
        tooth = abs(((a * 7.2 + phase) % 1.0) - 0.35)
        return r * (1.0 - 0.085 * tooth) + 0.012 * math.sin(a * 23 + phase)

    verts, faces, vein = [(0, 0, 0)], [], [1.0]
    for i in range(1, rings + 1):
        f = i / rings
        for s in range(seg):
            a = 2 * math.pi * s / seg - math.pi
            r = outline(a) * f
            x, y = math.sin(a) * r, math.cos(a) * r
            v = 0.0
            for l in LOBES:
                along = x * math.sin(l) + y * math.cos(l)
                across = abs(x * math.cos(l) - y * math.sin(l))
                if along > 0:
                    v = max(v, 1 - across / (0.022 * (1.25 - along)))
                    side = abs(((along - across * 0.75) * 7.0) % 1.0 - 0.5)
                    if across < 0.30:
                        v = max(v, (1 - side / 0.055) * 0.55)
            v = max(0.0, v)
            z = -0.20 * r * r + 0.045 * math.sin(a * 5 + phase) * f * f + 0.012 * v - 0.03 * math.cos(a * 2)
            verts.append((x, y, z))
            vein.append(v * 0.8)
    for s in range(seg):
        faces.append((0, 1 + s, 1 + (s + 1) % seg))
    for i in range(rings - 1):
        for s in range(seg):
            a, b = 1 + i * seg + s, 1 + i * seg + (s + 1) % seg
            faces.append((a, a + seg, b + seg, b))
    o = mesh_object("leaf", verts, faces, mat)
    at = o.data.attributes.new("vein", "FLOAT", "POINT")
    at.data.foreach_set("value", vein)
    o.matrix_world = matrix @ Matrix.Scale(size, 4)
    return o


def bark_material():
    m, t, b = material("bark", (0.16, 0.085, 0.04), 0.95, Specular_IOR_Level=0.15)
    n = t.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 18
    n.inputs["Detail"].default_value = 8
    r = t.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (0.06, 0.03, 0.015, 1)
    r.color_ramp.elements[1].color = (0.30, 0.17, 0.08, 1)
    t.links.new(n.outputs["Fac"], r.inputs[0])
    t.links.new(r.outputs[0], b.inputs["Base Color"])
    bump = t.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.6
    bump.inputs["Distance"].default_value = 0.02
    t.links.new(n.outputs["Fac"], bump.inputs["Height"])
    t.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def berry_material(v):
    m, t, b = material("berry", v["berry"], 0.30, Specular_IOR_Level=0.5)
    b.inputs["Subsurface Weight"].default_value = 0.65 if v["white"] else 0.18
    b.inputs["Subsurface Radius"].default_value = (0.10, 0.09, 0.03) if v["white"] else (0.05, 0.01, 0.02)
    info = t.nodes.new("ShaderNodeObjectInfo")
    mix = t.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*v["berry"], 1)
    mix.inputs[7].default_value = (*v["tint"], 1)
    t.links.new(info.outputs["Random"], mix.inputs[0])
    # The waxy bloom that makes ripe grapes look dusty.
    noise = t.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 6
    coord = t.nodes.new("ShaderNodeTexCoord")
    t.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    ramp = t.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.40
    ramp.color_ramp.elements[1].position = 0.72
    top = 0.10 if v["white"] else 0.30
    ramp.color_ramp.elements[1].color = (top, top, top, 1)
    t.links.new(noise.outputs["Fac"], ramp.inputs[0])
    dust = t.nodes.new("ShaderNodeMix")
    dust.data_type = "RGBA"
    dust.inputs[7].default_value = (0.70, 0.74, 0.55, 1) if v["white"] else (0.22, 0.25, 0.42, 1)
    t.links.new(ramp.outputs[0], dust.inputs[0])
    t.links.new(mix.outputs[2], dust.inputs[6])
    t.links.new(dust.outputs[2], b.inputs["Base Color"])
    rough = t.nodes.new("ShaderNodeMath")
    rough.operation = "ADD"
    rough.inputs[1].default_value = 0.20
    t.links.new(ramp.outputs[0], rough.inputs[0])
    t.links.new(rough.outputs[0], b.inputs["Roughness"])
    return m


def bunch(v, seed, origin=Vector((0, 0, 0)), scale=1.0):
    """Berries are pushed apart until they touch, inside a cone that hangs down."""
    rnd = random.Random(seed)
    r, n, length = v["r"] * 1.12, int(v["n"] * 1.25), 1.5
    prof = lambda z: v["wide"] * 0.86 * (0.25 + 0.75 * math.sin(math.pi * min(1, (z + 0.12) / 0.62)) ** 0.8) if z < 0.24 else v["wide"] * 0.86 * (1 - ((z - 0.24) / 0.80) ** 1.5 * 0.86)
    pts = []
    for _ in range(n):
        z = rnd.random() ** 1.25
        a = rnd.random() * 2 * math.pi
        q = prof(z) * (0.55 + 0.45 * rnd.random())
        pts.append(Vector((q * math.cos(a), q * math.sin(a), -z * length)))
    rad = [r * rnd.uniform(0.88, 1.08) for _ in range(n)]
    for _ in range(160):
        for i in range(n):
            for j in range(i + 1, n):
                d = pts[i] - pts[j]
                l = d.length or 1e-4
                gap = (rad[i] + rad[j]) * 0.88 - l
                if gap > 0:
                    d *= gap * 0.5 / l
                    pts[i] += d
                    pts[j] -= d
        for p in pts:
            z = min(1.0, max(0.0, -p.z / length))
            q = math.hypot(p.x, p.y)
            lim = prof(z)
            if q > lim:
                p.x *= 1 - 0.35 * (1 - lim / q)
                p.y *= 1 - 0.35 * (1 - lim / q)
            p.z = min(0.02, max(-length, p.z))
    mat = berry_material(v)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=1)
    base = bpy.context.object
    bpy.ops.object.shade_smooth()
    base.data.materials.append(mat)
    stem, _, _ = material("stalk", (0.16, 0.20, 0.05), 0.6)
    for p, q in zip(pts, rad):
        o = bpy.data.objects.new("berry", base.data)
        o.scale = (q * scale, q * scale, q * scale * rnd.uniform(1.0, 1.08))
        o.rotation_euler = (rnd.random() * 6, rnd.random() * 6, rnd.random() * 6)
        o.location = origin + p * scale
        bpy.context.collection.objects.link(o)
        end = Vector((p.x * 0.25, p.y * 0.25, min(0.0, p.z + 0.16)))
        tube("s", [origin + p * scale, origin + (p + end) * 0.5 * scale + Vector((0, 0, 0.03)), origin + end * scale], 0.010 * scale, stem)
    bpy.data.objects.remove(base)
    return stem


def render(name):
    s = bpy.context.scene
    s.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name, flush=True)


def grape(key):
    v = VARIETIES[key]
    reset()
    bunch(v, hash_of(key))
    bark = bark_material()
    tube("cane", [(-0.95, 0.10, 0.34, 1.0), (-0.35, 0.05, 0.40, 1.05), (0.1, 0.02, 0.36, 1.2), (0.55, 0.05, 0.43, 0.95), (0.98, 0.12, 0.40, 0.85)], 0.048, bark)
    green, _, _ = material("stalk2", (0.20, 0.22, 0.06), 0.55)
    tube("stalk", [(0.04, 0.02, 0.36, 1.1), (0.01, 0.0, 0.18, 0.9), (0, 0, -0.10, 0.9)], 0.026, green)
    lm = leaf_material()
    seed = hash_of(key)
    leaf(0.60, Matrix.Translation((0.40, -0.16, 0.32)) @ Euler((1.15, 0.15, 2.35)).to_matrix().to_4x4(), lm, seed)
    leaf(0.50, Matrix.Translation((-0.42, -0.08, 0.34)) @ Euler((1.25, -0.2, -2.30)).to_matrix().to_4x4(), lm, seed + 1)
    leaf(0.40, Matrix.Translation((-0.05, 0.22, 0.38)) @ Euler((1.35, 0.1, 0.35)).to_matrix().to_4x4(), lm, seed + 2)
    camera((0, 0, -0.42), 7.2, 0.7, 100)
    area((-3, -3.5, 3.2), (0, 0, -0.5), 2.2, 330, (1, 0.95, 0.86))
    area((3.2, 1.8, 1.2), (0, 0, -0.5), 1.6, 260, (1, 0.92, 0.80))
    area((2.5, -3, -1.5), (0, 0, -0.6), 3, 60, (0.8, 0.9, 1))
    render("grape_" + key)


def hash_of(text):
    return sum(ord(c) * (i + 3) for i, c in enumerate(text))


# ------------------------------------------------------------------ bottles

def label_image(key, v):
    from PIL import Image, ImageDraw, ImageFont
    w, h = 1400, 1050
    paper = Image.new("RGB", (w, h), (238, 231, 214))
    px = Image.effect_noise((w, h), 14).convert("L")
    paper = Image.blend(paper, Image.merge("RGB", (px, px, px)), 0.06)
    d = ImageDraw.Draw(paper)
    ink = v["ink"]
    title = lambda s: ImageFont.truetype(os.path.join(ROOT, "Art/UI/Fonts/LibreBodoni-Medium.ttf"), s)
    hand = ImageFont.truetype(os.path.join(ROOT, "Art/UI/Fonts/LaBelleAurore.ttf"), 92)
    c = w // 2
    # The label shows on about a third of the bottle, so the drawing stays in the middle.
    d.rectangle((60, 46, w - 60, h - 46), outline=ink, width=7)
    d.rectangle((78, 64, w - 78, h - 64), outline=ink, width=2)
    # The house: a small engraving.
    y = 390
    d.rectangle((c - 170, y - 110, c + 170, y), outline=ink, width=5)
    d.polygon([(c - 190, y - 110), (c - 150, y - 200), (c + 150, y - 200), (c + 190, y - 110)], fill=ink)
    for x in range(-130, 131, 52):
        d.rectangle((c + x - 11, y - 88, c + x + 11, y - 48), fill=ink)
        if x: d.rectangle((c + x - 11, y - 34, c + x + 11, y), fill=ink)
    d.rectangle((c + 88, y - 232, c + 112, y - 190), fill=ink)
    for i in range(7):
        d.line((c - 330 + i * 110, y + 52, c - 200 + i * 66, y + 8), fill=ink, width=3)
    d.line((c - 330, y + 8, c + 330, y + 8), fill=ink, width=4)
    size = 128
    while d.textlength(v["name"], font=title(size)) > 660:
        size -= 4
    d.text((c, 580), v["name"], font=title(size), fill=ink, anchor="mm")
    d.line((c - 60, 680, c + 60, 680), fill=ink, width=4)
    d.text((c, 760), "Domaine de Mamie", font=hand, fill=(40, 36, 34), anchor="mm")
    d.text((c, 890), "MIS EN BOUTEILLE AU DOMAINE", font=title(34), fill=ink, anchor="mm")
    path = os.path.join("/tmp" if os.name != "nt" else os.environ["TEMP"], "label_%s.png" % key)
    paper.save(path)
    return path


SHAPES = {
    # radius, height pairs of the outside of the glass, in units of 10 cm
    "bordeaux": [(0, 0.03), (0.30, 0.02), (0.365, 0.03), (0.38, 0.09), (0.382, 0.2), (0.382, 1.90), (0.372, 2.00), (0.33, 2.09), (0.25, 2.16), (0.185, 2.24), (0.158, 2.34), (0.148, 2.5), (0.142, 2.88)],
    "burgundy": [(0, 0.03), (0.33, 0.02), (0.40, 0.03), (0.415, 0.09), (0.418, 0.2), (0.418, 1.45), (0.410, 1.58), (0.375, 1.76), (0.315, 1.95), (0.245, 2.14), (0.190, 2.31), (0.160, 2.46), (0.145, 2.62), (0.142, 2.88)],
}


def smooth_profile(p, steps=8):
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(0, i - 1)], p[i], p[i + 1], p[min(len(p) - 1, i + 2)]
        for s in range(steps):
            t = s / steps
            q = [0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)]
            # Straight walls must stay straight.
            if abs(b[0] - c[0]) < 1e-4:
                q[0] = b[0]
            out.append((max(0, q[0]), q[1]))
    return out + [p[-1]]


def bottle(key):
    v = VARIETIES[key]
    reset()
    if v["white"]:
        glass, _, _ = material("glass", (0.52, 0.64, 0.24), 0.04, Transmission_Weight=1.0, IOR=1.5)
        wine, _, _ = material("wine", (0.95, 0.80, 0.34), 0.0, Transmission_Weight=1.0, IOR=1.34)
    else:
        glass, _, _ = material("glass", (0.014, 0.035, 0.016), 0.05, Specular_IOR_Level=0.6, Coat_Weight=0.6)
        wine = None
    prof = smooth_profile(SHAPES[v["shape"]])
    lathe("glass", prof, glass)
    if wine:
        lathe("wine", [(max(0, r - 0.022), z + 0.02) for r, z in prof if z < 2.45] + [(0, 2.45)], wine)
    foil, t, b = material("foil", tuple((c / 255) ** 2.2 for c in v["ink"]), 0.34, Metallic=0.75)
    lathe("foil", [(0.153, 2.28 if v["shape"] == "bordeaux" else 2.42), (0.150, 2.60), (0.148, 2.84), (0.168, 2.85), (0.170, 2.98), (0.160, 3.0), (0, 3.005)], foil)
    m, t, b = material("label", (1, 1, 1), 0.72)
    img = t.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(label_image(key, v))
    t.links.new(img.outputs[0], b.inputs["Base Color"])
    r = SHAPES[v["shape"]][5][0] + 0.004
    seg, half, lo, hi = 64, 1.18, 0.34, 1.34
    verts, faces, uvs = [], [], []
    for i, z in enumerate((lo, hi)):
        for s in range(seg + 1):
            a = -half + 2 * half * s / seg
            verts.append((r * math.sin(a), -r * math.cos(a), z))
            uvs.append((s / seg, i))
    for s in range(seg):
        faces.append((s, s + 1, s + seg + 2, s + seg + 1))
    mesh_object("label", verts, faces, m, uvs=uvs)
    # Light behind the glass that the camera itself does not see.
    glow, t, b = material("glow", (0, 0, 0), 1.0)
    b.inputs["Emission Color"].default_value = (1.0, 0.96, 0.86, 1)
    b.inputs["Emission Strength"].default_value = 1.6
    back = mesh_object("back", [(-3, 1.5, -1), (3, 1.5, -1), (3, 1.5, 5), (-3, 1.5, 5)], [(0, 1, 2, 3)], glow)
    back.visible_camera = back.visible_shadow = back.visible_diffuse = False
    camera((0, 0, 1.51), 13.5, 0.9, 146)
    area((-2.6, -2.2, 2.4), (0, 0, 1.5), 1.1, 190, (1, 0.96, 0.9))
    area((2.8, 0.8, 1.8), (0, 0, 1.5), 1.3, 230, (1, 0.93, 0.84))
    area((0.3, -6, 3.4), (0, 0, 1.5), 3, 130)
    render("bottle_" + key)


# ------------------------------------------------------------------ planting material

def cutting():
    """A tied bundle of rooted cuttings."""
    reset()
    rnd = random.Random(4)
    bark, lm = bark_material(), leaf_material(True)
    root, _, _ = material("root", (0.30, 0.19, 0.10), 0.9)
    for i in range(8):
        a = i / 8 * 6.283
        x, y = 0.12 * math.cos(a) * (0.4 + i % 2 * 0.6), 0.12 * math.sin(a) * (0.4 + i % 2 * 0.6)
        lean = Vector((x * 1.9 + rnd.uniform(-0.05, 0.05), y * 1.5, 0))
        top = 1.35 + rnd.uniform(-0.16, 0.22)
        pts = []
        for k in range(9):
            f = k / 8
            pts.append((x + lean.x * f + rnd.uniform(-0.012, 0.012), y + lean.y * f, f * top, 1.25 if k % 2 else 0.95))
        tube("cane", pts, 0.040, bark)
        for _ in range(9):
            q = Vector((x, y, 0.06 * rnd.random()))
            ang = rnd.random() * 6.283
            path = [q]
            for k in range(4):
                q = q + Vector((math.cos(ang) * 0.07 * rnd.random(), math.sin(ang) * 0.07 * rnd.random(), -0.09 - 0.03 * rnd.random()))
                path.append(q)
            tube("root", [(*p, 1 - 0.2 * k) for k, p in enumerate(path)], 0.0075, root)
        if i % 2 == 0:
            tip = Vector(pts[-1][:3])
            leaf(rnd.uniform(0.20, 0.27), Matrix.Translation(tip + Vector((0, -0.02, 0.05))) @ Euler((rnd.uniform(0.7, 1.2), rnd.uniform(-0.4, 0.4), rnd.uniform(-1.6, 1.6))).to_matrix().to_4x4(), lm, i)
    twine, _, _ = material("twine", (0.52, 0.38, 0.20), 0.95)
    for k in range(5):
        tube("twine", [(0.19 * math.cos(j / 24 * 6.4), 0.19 * math.sin(j / 24 * 6.4), 0.46 + k * 0.026 + 0.006 * math.sin(j)) for j in range(25)], 0.012, twine)
    camera((0, 0, 0.60), 8.5, 0.8, 112)
    area((-3, -3.5, 3.2), (0, 0, 0.6), 2.2, 300, (1, 0.95, 0.86))
    area((3.2, 1.8, 1.6), (0, 0, 0.6), 1.6, 220, (1, 0.92, 0.80))
    render("cutting")


def seeds():
    """An open linen sack with grape seeds."""
    reset()
    rnd = random.Random(9)
    m, t, b = material("linen", (0.50, 0.40, 0.26), 0.95)
    b.inputs["Sheen Weight"].default_value = 0.3
    weave = t.nodes.new("ShaderNodeTexWave")
    weave.inputs["Scale"].default_value = 34
    weave.inputs["Distortion"].default_value = 1.5
    weave2 = t.nodes.new("ShaderNodeTexWave")
    weave2.bands_direction = "Z"
    weave2.inputs["Scale"].default_value = 34
    weave2.inputs["Distortion"].default_value = 1.5
    add = t.nodes.new("ShaderNodeMath")
    t.links.new(weave.outputs["Fac"], add.inputs[0])
    t.links.new(weave2.outputs["Fac"], add.inputs[1])
    bump = t.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.012
    t.links.new(add.outputs[0], bump.inputs["Height"])
    t.links.new(bump.outputs[0], b.inputs["Normal"])
    seg, verts, faces = 160, [], []
    prof = [(0.0, 0.0), (0.45, 0.0), (0.60, 0.05), (0.69, 0.20), (0.71, 0.42), (0.66, 0.64), (0.60, 0.80), (0.63, 0.92), (0.72, 0.95), (0.78, 0.88), (0.775, 0.76), (0.73, 0.74)]
    prof = smooth_profile(prof, 7)
    for i, (r, z) in enumerate(prof):
        up = min(1, z / 0.8)
        for s in range(seg):
            a = 2 * math.pi * s / seg
            fold = 0.030 * math.sin(a * 9 + 1.3 * math.sin(a * 2) + z * 2) + 0.016 * math.sin(a * 17 + z * 5)
            q = r * (1 + fold * up * (r > 0.3) + 0.03 * math.sin(a * 2 + 1))
            verts.append((q * math.cos(a), q * math.sin(a), z + 0.018 * math.sin(a * 5) * up))
    for i in range(len(prof) - 1):
        for s in range(seg):
            n = (s + 1) % seg
            faces.append((i * seg + s, i * seg + n, (i + 1) * seg + n, (i + 1) * seg + s))
    mesh_object("sack", verts, faces, m)
    dark, _, _ = material("fill", (0.10, 0.055, 0.03), 0.8)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.6, location=(0, 0, 0.74))
    o = bpy.context.object
    o.scale = (1.0, 1.0, 0.17)
    o.data.materials.append(dark)
    seed_mats = [material("seed%d" % i, c, 0.45)[0] for i, c in enumerate([(0.17, 0.085, 0.040), (0.24, 0.13, 0.06), (0.11, 0.055, 0.03)])]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=1)
    base = bpy.context.object
    for p in base.data.vertices:              # a pip: round at one end, pointed at the other
        p.co.x *= 1 - 0.42 * max(0, p.co.y)
        p.co.z *= 0.62 * (1 - 0.35 * max(0, p.co.y))
        p.co.y *= 1.55 if p.co.y > 0 else 1.0
    bpy.ops.object.shade_smooth()
    shapes = []
    for sm in seed_mats:
        me = base.data.copy()
        me.materials.append(sm)
        shapes.append(me)
    bpy.data.objects.remove(base)

    def put(x, y, z):
        o = bpy.data.objects.new("seed", rnd.choice(shapes))
        k = rnd.uniform(0.030, 0.038)
        o.scale = (k, k, k)
        o.location = (x, y, z)
        o.rotation_euler = (rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), rnd.random() * 6.3)
        bpy.context.collection.objects.link(o)

    for _ in range(1500):
        a, q = rnd.random() * 6.283, 0.60 * math.sqrt(rnd.random())
        put(q * math.cos(a), q * math.sin(a), 0.74 + 0.17 * math.sqrt(max(0, 1 - (q / 0.6) ** 2)) * 0.6 + rnd.uniform(0, 0.035))
    for _ in range(26):
        put(rnd.uniform(-0.85, 0.95), rnd.uniform(-1.05, -0.78), 0.024)
    camera((0, -0.1, 0.42), 7.6, 4.0, 105)
    area((-3, -3.0, 3.6), (0, 0, 0.5), 1.8, 300, (1, 0.95, 0.86))
    area((3.0, 1.8, 2.2), (0, 0, 0.5), 1.6, 190, (1, 0.92, 0.80))
    render("seeds")


def main():
    os.makedirs(OUT, exist_ok=True)
    want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    jobs = {"seeds": seeds, "cutting": cutting}
    for k in VARIETIES:
        jobs["grape_" + k] = lambda k=k: grape(k)
        jobs["bottle_" + k] = lambda k=k: bottle(k)
    for name, job in jobs.items():
        if not want or name in want:
            job()


main()
