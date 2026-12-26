"""Renders strips of animations from the exported files:
python3 preview.py out.jpg Walk,Hoe Lucie,Jean [frames]   (needs build_people.py first)"""
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

import build_people as bp
import clips
import human
import rig
import scene


def stick(points, radius, mat, name="tool"):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.bevel_depth = "3D", radius
    s = c.splines.new("POLY")
    s.points.add(len(points) - 1)
    for p, q in zip(s.points, points):
        p.co = (*q, 1)
    c.materials.append(mat)
    o = bpy.data.objects.new(name, c)
    bpy.context.scene.collection.objects.link(o)
    return o


def box(size, at, mat):
    x, y, z = np.array(size) / 2
    v = [(sx * x + at[0], sy * y + at[1], sz * z + at[2]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    me = bpy.data.meshes.new("box")
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(mat)
    o = bpy.data.objects.new("box", me)
    bpy.context.scene.collection.objects.link(o)
    return o


def stand_in(kind, wood, iron):
    """Rough tools in the agreed convention: grip at the origin, handle along Z, front +Y."""
    if kind == "hoe":
        return [stick([(0, 0, .75), (0, 0, -.72)], .014, wood), box((.15, .15, .01), (0, .07, -.72), iron)]
    if kind == "spade":
        return [stick([(0, 0, .48), (0, 0, -.35)], .015, wood), box((.18, .012, .28), (0, 0, -.49), iron)]
    if kind == "scythe":
        return [stick([(0, 0, .75), (0, 0, -.75)], .014, wood), stick([(0, 0, -.75), (-.3, .15, -.77), (-.65, .15, -.78)], .012, iron)]
    if kind == "secateurs":
        return [stick([(0, 0, -.07), (0, 0, .11)], .009, iron)]
    if kind == "can":
        return [box((.16, .24, .26), (0, .02, -.22), iron), stick([(0, .14, -.30), (0, .42, -.06)], .013, iron)]
    if kind == "crate":
        return [box((.40, .30, .22), (0, 0, -.02), wood)]
    if kind == "wheelbarrow":
        return [stick([(.28, -.1, 0), (.22, .9, -.35)], .016, wood), stick([(-.28, -.1, 0), (-.22, .9, -.35)], .016, wood), box((.55, .6, .25), (0, .75, -.15), iron)]
    if kind == "glass":
        return [stick([(0, 0, -.05), (0, 0, .04)], .004, iron), stick([(0, 0, .05), (0, 0, .11)], .03, iron)]
    if kind == "sprayer":
        return [stick([(0, 0, -.1), (0, 0, .8)], .008, iron)]
    return []


def strip(names, who, frames=6, pace=1.35, row=2.3):
    wood, iron = scene.material("wood", tint=(.42, .27, .13)), scene.material("iron", tint=(.2, .2, .22), rough=.4)
    bpy.ops.import_scene.gltf(filepath=f"{bp.OUT}/A_Human.glb")
    actions = {a.name.split("_Armature")[0]: a for a in bpy.data.actions}
    for o in list(bpy.context.selected_objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for r, clip in enumerate(names):
        person = who[r % len(who)]
        bpy.ops.import_scene.gltf(filepath=f"{bp.OUT}/SK_{person}.glb")
        new = list(bpy.context.selected_objects)
        arm = next(o for o in new if o.type == "ARMATURE")
        mesh = next(o for o in new if o.type == "MESH" and o.name.startswith("SK_"))
        arm.animation_data_create()
        act = actions["A_" + clip]
        arm.animation_data.action = act
        if hasattr(act, "slots") and act.slots:
            arm.animation_data.action_slot = act.slots[0]
        baked = clips.bake(clip)
        n = len(baked) - 1
        for k in range(frames):
            f = int(k * n / (frames if clips.CLIPS[clip]["loop"] else frames - 1))
            bpy.context.scene.frame_set(f)
            at = Vector(((k - frames / 2 + .5) * pace, r * row, 0))
            me = bpy.data.meshes.new_from_object(mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            o = bpy.data.objects.new(f"{clip}{k}", me)
            o.matrix_world = Matrix.Translation(at) @ mesh.matrix_world
            bpy.context.scene.collection.objects.link(o)
            kind = clips.CLIPS[clip]["tool"]
            D, P, both = baked[f]
            if both and kind in ("crate", "wheelbarrow"):
                R, p = both[1] @ np.column_stack([[0, -1, 0], [1, 0, 0], [0, 0, 1]]), both[0]
            else:
                rest, F, _ = rig.hand_frame(rig.skeleton()[2], "r")
                h = human.rig_def()[0].index("hand_r")
                R, p = D[h] @ F, P[h] + D[h] @ (rest - rig.skeleton()[2][h])
            m = np.eye(4)
            m[:3, :3], m[:3, 3] = R, p
            for t in stand_in(kind, wood, iron):
                t.matrix_world = Matrix.Translation(at) @ Matrix(m.tolist())
        for o in new:
            bpy.data.objects.remove(o, do_unlink=True)


if __name__ == "__main__":
    out, names, who = sys.argv[1], sys.argv[2].split(","), sys.argv[3].split(",")
    frames = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    scene.clear()
    scene.studio(sun=(.5, -.6, .9))
    strip(names, who, frames)
    R = len(names)
    scene.shot(out, (0, -12, 2.2 + 1.6 * R), (0, (R - 1) * 1.15, .75), (1800, 330 + 190 * R), 36 * 12 / (frames * 1.42), 8)
