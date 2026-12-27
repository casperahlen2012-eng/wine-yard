"""Renders the winery as the game fills it, in a plain stand-in for the room. Not used by the game.

Usage: equipment_test | python3 preview_room.py out.png level4 [--size 1400x800] [--samples 16] [--pitch 38]
"""
import argparse
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

from kit import LOOKS, MODELS
from preview import sky, surface

ROOM = {"RoomFloor": (0.50, 0.36, 0.25), "RoomWall": (0.86, 0.76, 0.60)}


def box(name, look, lo, hi):
    mesh = bpy.data.meshes.new(name)
    v = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    mesh.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    mesh.materials.append(surface(look))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, mesh))


def load(name, cache):
    """Meshes of one model with their place in the model, in Blender axes."""
    if name not in cache:
        bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, name + ".glb"))
        bpy.context.view_layer.update()
        obs = [o for o in bpy.context.selected_objects if o.type == "MESH"]
        cache[name] = [(o.data, o.matrix_world.copy()) for o in obs]
        for o in list(bpy.context.selected_objects):
            bpy.data.objects.remove(o)
    return cache[name]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("state")
    p.add_argument("--size", default="1400x800")
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--pitch", type=float, default=38)
    a = p.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    for name, colour in ROOM.items():
        LOOKS[name] = (None, 1, colour, 0.85, 0)
    # Game y runs the other way in Blender, because Unreal is left-handed.
    box("floor", "RoomFloor", (-5, -8, -0.2), (5, 8, 0))
    box("back", "RoomWall", (5, -8.2, -0.2), (5.2, 8.2, 4))
    box("left", "RoomWall", (-5, 8, -0.2), (5, 8.2, 4))
    box("right", "RoomWall", (-5, -8.2, -0.2), (5, -8, 4))
    cache, on = {}, False
    for line in sys.stdin:
        word = line.split()
        if word[0] == "state":
            on = word[1] == a.state
        elif on:
            x, y, z, yaw = map(float, word[1:5])
            place = Matrix.Translation((x, -y, z)) @ Matrix.Rotation(-math.radians(yaw), 4, "Z")
            for mesh, inside in load(word[0], cache):
                o = bpy.data.objects.new(word[0], mesh)
                o.matrix_world = place @ inside
                sc.collection.objects.link(o)
    for m in list(bpy.data.materials):
        base = m.name.split(".")[0]
        if base in LOOKS:
            m.user_remap(bpy.data.materials.get("P_" + base) or surface(base))
    sc.world = sky()
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.angle, sun.color = 3.2, 0.03, (1, 0.90, 0.75)
    light = bpy.data.objects.new("sun", sun)
    light.rotation_euler = Vector((0.55, -0.40, -0.85)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(light)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 60
    pitch = math.radians(a.pitch)
    d = Vector((-math.cos(pitch), 0, math.sin(pitch)))
    cam.location, cam.rotation_euler = Vector((0, 0, 1.2)) + d * 31, (-d).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    w, h = map(int, a.size.split("x"))
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = a.samples, True, 5
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    sc.render.filepath = os.path.abspath(a.out)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
