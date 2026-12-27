"""Builds the machines and hand tools.

    python3 build.py                     everything to Art/Models/Machines, plus the rig table for Unreal
    python3 build.py Tractor             only the machines with this in their name
    python3 build.py Tractor --look DIR  pictures for the maker, nothing is exported
"""
import importlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]

import bpy
import numpy as np
from mathutils import Vector

from geo import V, unit
from looks import LOOKS

ART = os.path.join(HERE, "..", "..")
MODELS = os.path.join(ART, "Models", "Machines")
FAMILIES = ["tools", "tractors", "implements", "water"]


def material(name):
    """Preview of a slot. All machine slots are plain colours."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    _, _, colour, rough, metal = LOOKS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    b.inputs["Base Color"].default_value = (*colour, 1)
    return m


def objects(M):
    """One Blender object per part, with its origin at the joint."""
    P = np.concatenate(M.V)
    part = np.array(M.P)
    out = {}
    for k, (name, info) in enumerate(M.parts.items()):
        ids = np.nonzero(part == k)[0]
        if not len(ids):
            continue
        used = np.unique(np.concatenate([M.F[i] for i in ids]))
        remap = {o: n for n, o in enumerate(used.tolist())}
        v = (P[used] - info["pivot"]) * [1, -1, 1]
        faces = [[remap[q] for q in reversed(M.F[i])] for i in ids]
        me = bpy.data.meshes.new(f"SM_{M.name}" + ("" if name == "body" else f"_{name}"))
        me.from_pydata(v.tolist(), [], faces)
        slots = sorted({M.M[i] for i in ids})
        for s in slots:
            me.materials.append(material(M.order[s]))
        me.polygons.foreach_set("material_index", [slots.index(M.M[i]) for i in ids])
        uv = me.uv_layers.new(name="UVMap")
        uv.data.foreach_set("uv", np.array([c for i in ids for c in reversed(M.UV[i])], np.float32).ravel())
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(50))
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.modifiers.new("tri", "TRIANGULATE").keep_custom_normals = True
        wn = ob.modifiers.new("wn", "WEIGHTED_NORMAL")
        wn.keep_sharp, wn.weight = True, 80
        ob.location = Vector((info["pivot"] * [1, -1, 1]).tolist())
        out[name] = ob
    return out


def triangles(M):
    return sum(len(f) - 2 for f in M.F)


def export(M):
    os.makedirs(MODELS, exist_ok=True)
    obs = objects(M)
    for o in obs.values():
        for q in bpy.data.objects:
            q.select_set(q == o)
        o.location = (0, 0, 0)
        bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, o.name + ".glb"), export_format="GLB", use_selection=True,
                                  export_materials="EXPORT", export_image_format="NONE", export_yup=True, export_animations=False, export_apply=True)
        bpy.data.objects.remove(o)


def rig(M):
    P = np.concatenate(M.V)
    r = lambda a: [round(float(x), 4) + 0.0 for x in a]
    keys = list(M.parts)
    filled = {keys[i] for i in set(M.P)}
    parts = []
    for n, i in M.parts.items():
        up = M.parts[i["parent"]]["pivot"] if i["parent"] else V(0, 0, 0)
        d = dict(name=n, mesh=None if n not in filled else f"SM_{M.name}" + ("" if n == "body" else f"_{n}"), parent=i["parent"], at=r(i["pivot"] - up))
        if i["motion"]:
            d.update(motion=i["motion"], axis=r(i["axis"]))
            if i["limits"]:
                d["limits"] = list(i["limits"])
            if i["motion"] == "aim":
                d["target"] = i["note"]
            elif i["note"]:
                d["radius"] = i["note"]
        parts.append(d)
    socks = {n: dict(part=s["part"], at=r(s["pos"] - M.parts[s["part"]]["pivot"])) for n, s in M.sockets.items()}
    return dict(name=M.name, triangles=triangles(M), min=r(P.min(0)), max=r(P.max(0)), parts=parts, sockets=socks)


def stage(size=(1200, 760), samples=28):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = samples, True, 5
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform, sc.view_settings.look = "Standard", "None"
    w = sc.world or bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.58, 0.70, 0.92, 1), 0.75
    s = bpy.data.lights.new("sun", "SUN")
    s.energy, s.angle, s.color = 3.2, 0.03, (1, 0.90, 0.76)
    so = bpy.data.objects.new("sun", s)
    so.rotation_euler = (math.radians(46), 0, math.radians(35))
    sc.collection.objects.link(so)
    me = bpy.data.meshes.new("ground")
    me.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", np.array([(-40, -40), (40, -40), (40, 40), (-40, 40)], np.float32).ravel())
    g = bpy.data.materials.new("g")
    g.use_nodes = True
    nt = g.node_tree
    nt.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.17, 0.30, 0.06, 1)
    nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
    me.materials.append(g)
    sc.collection.objects.link(bpy.data.objects.new("ground", me))
    cam = bpy.data.cameras.new("c")
    co = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(co)
    sc.camera = co


def shoot(path, target, distance, yaw=-140, pitch=28, lens=55):
    """yaw 0 looks along +X; -140 shows nose and left flank from the front."""
    sc = bpy.context.scene
    y, p = math.radians(yaw), math.radians(pitch)
    d = V(math.cos(y) * math.cos(p), math.sin(y) * math.cos(p), -math.sin(p))
    sc.camera.data.lens = lens
    sc.camera.location = Vector(((V(target) - d * distance) * [1, -1, 1]).tolist())
    sc.camera.rotation_euler = Vector((d * [1, -1, 1]).tolist()).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def models(want):
    for f in FAMILIES:
        if os.path.exists(os.path.join(HERE, f + ".py")):
            for name, make in importlib.import_module(f).MODELS.items():
                if not want or any(w.lower() in name.lower() for w in want):
                    M = make()
                    assert M.name == name, (M.name, name)
                    yield M


def look(want, folder):
    os.makedirs(folder, exist_ok=True)
    views = [tuple(map(float, a[7:].split(","))) for a in sys.argv if a.startswith("--view=")] or [(-140, 28)]
    zoom = next((float(a[7:]) for a in sys.argv if a.startswith("--zoom=")), 1.0)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage()
    for M in models(want):
        obs = objects(M)
        P = np.concatenate(M.V)
        lo, hi = P.min(0), P.max(0)
        if lo[2] < -0.05:
            for o in obs.values():
                o.location.z -= lo[2]
            hi[2] -= lo[2]
            lo[2] = 0
        for i, (yaw, pitch) in enumerate(views):
            shoot(os.path.join(folder, f"{M.name}_{i}.png"), (lo + hi) / 2, np.linalg.norm(hi - lo) * 1.35 / zoom, yaw, pitch)
        print(M.name, triangles(M), "triangles", len(M.parts), "parts", np.round(hi - lo, 2), flush=True)
        for o in obs.values():
            bpy.data.objects.remove(o)


def everything(want):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path = os.path.join(HERE, "rigs.json")
    table = json.load(open(path)) if os.path.exists(path) and want else {}
    for M in models(want):
        export(M)
        table[M.name] = rig(M)
        print(M.name, triangles(M), "triangles", len(M.parts), "parts", flush=True)
    with open(path, "w") as f:
        json.dump(table, f, indent=1)
    importlib.import_module("rig_table").write(table)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--look" in sys.argv:
        look(args[:-1], args[-1])
    else:
        everything(args)
