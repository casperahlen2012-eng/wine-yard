"""Exports the people: python3 build_people.py [name ...] [--clips]

Writes Art/Models/Characters/SK_<Name>.glb per person and A_Human.glb with all animations.
"""
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import clips
import human
import people
import rig
import scene

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Models", "Characters"))
TRIANGLES = 20000


def export(path, animations=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", export_yup=True, export_apply=False, export_skins=True, export_all_influences=False,
        export_def_bones=False, export_rest_position_armature=True, export_image_format="AUTO", export_jpeg_quality=85, export_tangents=False,
        export_animations=animations, export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=True,
        export_optimize_animation_keep_anim_armature=False, export_morph=False)


def reduce(ob, limit):
    """Fewer triangles, applied before the armature."""
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if tris > limit:
        m = ob.modifiers.new("Less", "DECIMATE")
        m.ratio = limit / tris
        m.use_collapse_triangulate = True
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def skeleton_object(name="Armature"):
    names, parents, frames, lengths = rig.bone_table()
    return scene.armature(name, names, parents, frames, lengths)


def build(name, limit=TRIANGLES):
    parts, mats, scale = people.assemble(name)
    arm = skeleton_object()
    ob = scene.mesh_object("SK_" + name, parts, {k: f() for k, f in mats.items()}, human.rig_def()[0])
    for m in ob.data.materials:
        m.name = f"{name}_{m.name}"
    scene.bind(ob, arm)
    return ob, arm, scale, reduce(ob, limit)


def action(arm, name):
    """Turns a baked clip into a Blender action on the shared skeleton."""
    names, parents, frames, _ = rig.bone_table()
    rest = np.array(frames)
    local = np.array([np.linalg.inv(rest[p]) @ rest[i] if p >= 0 else rest[i] for i, p in enumerate(parents)])
    act = bpy.data.actions.new("A_" + name)
    arm.animation_data_create()
    arm.animation_data.action = act
    baked = clips.bake(name)
    n_body = len(human.rig_def()[0])
    last = {}
    for f, (D, P, both) in enumerate(baked):
        world = rest.copy()
        for i in range(n_body):
            world[i, :3, :3] = D[i] @ rest[i, :3, :3]
            world[i, :3, 3] = P[i]
        for i in range(n_body, len(names)):
            world[i] = world[parents[i]] @ local[i]
        if both:
            i = names.index("tool_both")
            turn = rest[i, :3, :3]
            world[i, :3, :3] = both[1] @ turn
            world[i, :3, 3] = both[0]
        for i, bone in enumerate(names):
            if bone in ("Root", "tool_r", "tool_l", "tool_back") or (bone == "tool_both" and not both):
                continue
            basis = np.linalg.inv(local[i]) @ np.linalg.inv(world[parents[i]]) @ world[i]
            b = arm.pose.bones[bone]
            q = Matrix(basis[:3, :3].tolist()).to_quaternion()
            if bone in last and last[bone].dot(q) < 0:
                q.negate()
            last[bone] = q
            b.rotation_quaternion = q
            b.keyframe_insert("rotation_quaternion", frame=f, group=bone)
            if bone in ("pelvis", "tool_both"):
                b.location = Vector(basis[:3, 3])
                b.keyframe_insert("location", frame=f, group=bone)
    act.use_fake_user = True
    for b in arm.pose.bones:
        b.rotation_quaternion, b.location = Quaternion(), Vector()
    return act


def carrier(arm):
    """A few tiny triangles that touch every bone: importers need a skinned mesh to see the skeleton."""
    names = [b.name for b in arm.data.bones]
    v, f = [], []
    for i, b in enumerate(arm.data.bones):
        h = np.array(b.head_local)
        v += [h, h + [.001, 0, 0], h + [0, .001, 0]]
        f.append((i * 3, i * 3 + 1, i * 3 + 2))
    me = bpy.data.meshes.new("SK_Human")
    me.from_pydata([tuple(p) for p in v], [], f)
    me.uv_layers.new(name="UVMap")
    ob = bpy.data.objects.new("SK_Human", me)
    bpy.context.scene.collection.objects.link(ob)
    for i, n in enumerate(names):
        ob.vertex_groups.new(name=n).add([i * 3, i * 3 + 1, i * 3 + 2], 1.0, "REPLACE")
    scene.bind(ob, arm)
    return ob


def build_clips(which=None):
    scene.clear()
    arm = skeleton_object()
    carrier(arm)
    for n in which or clips.CLIPS:
        action(arm, n)
    arm.animation_data.action = None
    export(os.path.join(OUT, "A_Human.glb"), animations=True)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    if "--clips" in sys.argv:
        build_clips()
    for n in args or ([] if "--clips" in sys.argv else people.CAST):
        scene.clear()
        _, _, scale, tris = build(n)
        export(os.path.join(OUT, f"SK_{n}.glb"))
        print("BUILT", n, tris, "scale %.3f" % scale, "%.1f MB" % (os.path.getsize(os.path.join(OUT, f"SK_{n}.glb")) / 1e6), flush=True)
