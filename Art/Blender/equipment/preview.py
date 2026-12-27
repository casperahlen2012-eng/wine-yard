"""Renders models with their real surfaces, to look at them. Not used by the game.

Usage: python3 preview.py out.png SM_Name [SM_Name ...] [--yaw 30] [--pitch 22] [--zoom 1.2] [--samples 20] [--size 1200x780]
"""
import argparse
import math
import os
import subprocess
import tempfile

import bpy
from mathutils import Vector

from kit import LOOKS, MODELS

TEXTURES = os.path.normpath(os.path.join(MODELS, "../../Textures"))


def surface(name):
    photo, size, colour, rough, metal = LOOKS[name][:5]
    m = bpy.data.materials.new("P_" + name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    if not photo:
        b.inputs["Base Color"].default_value = (*colour, 1)
        return m
    uv = t.nodes.new("ShaderNodeUVMap")
    scale = t.nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs["Scale"].default_value = 1 / size
    t.links.new(uv.outputs[0], scale.inputs[0])

    def picture(file, data):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(TEXTURES, file), check_existing=True)
        n.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
        t.links.new(scale.outputs[0], n.inputs[0])
        return n
    single = "." in photo
    d = picture(photo if single else f"T_{photo}_D.jpg", False)
    mul = t.nodes.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = colour
    t.links.new(d.outputs[0], mul.inputs[0])
    t.links.new(mul.outputs[0], b.inputs["Base Color"])
    if single:
        t.links.new(d.outputs[1], b.inputs["Alpha"])
        return m
    split = t.nodes.new("ShaderNodeSeparateColor")
    t.links.new(picture(f"T_{photo}_M.jpg", True).outputs[0], split.inputs[0])
    level = t.nodes.new("ShaderNodeMath")                         # the same sums as M_Photo in import_assets.py
    level.operation, level.use_clamp, level.inputs[1].default_value = "MULTIPLY", True, rough * 1.15
    t.links.new(split.outputs[1], level.inputs[0])
    t.links.new(level.outputs[0], b.inputs["Roughness"])
    if metal:
        t.links.new(split.outputs[2], b.inputs["Metallic"])
    parts, join = t.nodes.new("ShaderNodeSeparateColor"), t.nodes.new("ShaderNodeCombineColor")
    flip, normal = t.nodes.new("ShaderNodeMath"), t.nodes.new("ShaderNodeNormalMap")
    flip.operation, flip.inputs[0].default_value = "SUBTRACT", 1
    t.links.new(picture(f"T_{photo}_N.jpg", True).outputs[0], parts.inputs[0])
    t.links.new(parts.outputs[1], flip.inputs[1])
    for i, s in ((0, parts.outputs[0]), (1, flip.outputs[0]), (2, parts.outputs[2])):
        t.links.new(s, join.inputs[i])
    t.links.new(join.outputs[0], normal.inputs["Color"])
    t.links.new(normal.outputs[0], b.inputs["Normal"])
    return m


def sky():
    path = os.path.join(tempfile.gettempdir(), "wineyard_sky.hdr")
    if not os.path.exists(path):
        subprocess.run(["curl", "-fsSL", "-o", path, "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/kloofendal_48d_partly_cloudy_puresky_1k.hdr"], check=True)
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    n = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
    n.image = bpy.data.images.load(path)
    w.node_tree.links.new(n.outputs[0], w.node_tree.nodes["Background"].inputs[0])
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    return w


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("names", nargs="+")
    p.add_argument("--yaw", type=float, default=30)
    p.add_argument("--pitch", type=float, default=22)
    p.add_argument("--zoom", type=float, default=1.2)
    p.add_argument("--samples", type=int, default=20)
    p.add_argument("--size", default="1200x780")
    p.add_argument("--gap", type=float, default=0.35)
    p.add_argument("--row", type=float, default=99)
    a = p.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    lo, hi, at, back = Vector((9e9,) * 3), Vector((-9e9,) * 3), 0.0, 0.0
    for name in a.names:
        files = [name] + [f[:-4] for f in sorted(os.listdir(MODELS)) if f.startswith(name + "_") and f[:-4].rsplit("_", 1)[1] in ("Head", "Drum", "Carousel", "Turntable")]
        obs = []
        for f in files:
            bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, f + ".glb"))
            obs += [o for o in bpy.context.selected_objects if o.type == "MESH"]
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
        y0, y1 = min(q.y for q in pts), max(q.y for q in pts)
        if at + y1 - y0 > a.row:
            at, back = 0.0, back - a.row * 0.28
        for o in obs:
            o.matrix_world.translation += Vector((back, at - y0, 0))
        for q in pts:
            q += Vector((back, at - y0, 0))
            lo, hi = Vector(map(min, lo, q)), Vector(map(max, hi, q))
        at += y1 - y0 + a.gap
    for m in list(bpy.data.materials):
        base = m.name.split(".")[0]
        if base in LOOKS:
            m.user_remap(bpy.data.materials.get("P_" + base) or surface(base))
    floor = bpy.data.meshes.new("floor")
    floor.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    uv = floor.uv_layers.new(name="UVMap")
    for i, c in enumerate(((0, 0), (120, 0), (120, 120), (0, 120))):
        uv.data[i].uv = c
    LOOKS["EqFloor"] = ("Cobble", 2.5, (0.75, 0.72, 0.66), 0.9, 0)
    floor.materials.append(surface("EqFloor"))
    sc.collection.objects.link(bpy.data.objects.new("floor", floor))
    sc.world = sky()
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.angle, sun.color = 3.0, 0.02, (1, 0.93, 0.82)
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = Vector((-0.55, 0.45, -0.8)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(so)
    cam = bpy.data.cameras.new("cam")
    cam.lens = 60
    co = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    yaw, pitch = math.radians(a.yaw), math.radians(a.pitch)
    d = Vector((math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch)))
    centre = (lo + hi) / 2
    w, h = map(int, a.size.split("x"))
    rot = (-d).to_track_quat("-Z", "Y")
    rx, ry = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0))
    corners = [Vector((x, y, z)) - centre for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    tan = 18 / 60
    dist = max(max(abs(c.dot(rx)) / tan, abs(c.dot(ry)) / (tan * h / w)) + c.dot(d) for c in corners) * 1.05 / a.zoom
    co.location, co.rotation_euler = centre + d * dist, rot.to_euler()
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = a.samples, True, 5
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.filepath = os.path.abspath(a.out)
    bpy.ops.render.render(write_still=True)
