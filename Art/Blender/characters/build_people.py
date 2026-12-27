"""Exports the people: python3 build_people.py [Worker_0 ...] [--clips]

Writes Art/Models/Characters/SK_Worker_<look>.glb, SK_Visitor_<n>.glb and A_Human.glb with all animations.
"""
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import clips
import crew
import mesh
import rig
import scene

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Models", "Characters"))
TRIANGLES = 5400


def export(path, animations=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", export_yup=True, export_apply=False, export_skins=True, export_all_influences=False,
        export_def_bones=False, export_rest_position_armature=True, export_image_format="AUTO", export_jpeg_quality=85, export_tangents=False,
        export_animations=animations, export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=True,
        export_optimize_animation_keep_anim_armature=False, export_morph=False)


def skeleton_object(name="Armature"):
    names, parents, frames, lengths = rig.bone_table()
    return scene.armature(name, names, parents, frames, lengths)


def build(name, c):
    """One figure: skinned mesh on the shared skeleton, and its scale in the game."""
    f = crew.build(c)
    names, parents, frames, lengths = rig.bone_table()
    low, high = np.array([-.70, -.66, -.02]), np.array([.66, .66, 2.36])
    v, tri, nor, uv = mesh.coat_mesh(f["body"], .0125, low, high, f["relief"], TRIANGLES)
    picture, _, rough = mesh.paint(name, f["paint"], v, tri, nor, uv, 1024)
    parts = [mesh.Part("figure", v, tri, uv, mesh.limit_weights(crew.weights(f["body"], v, names)), "coat")]
    mats = {"coat": scene.material(f"{name}_coat", picture, rough=rough)}

    def on_head(n):
        w = np.zeros((n, len(names)))
        w[:, names.index("head")] = 1
        return w
    for at, r in f["eyes"]:
        ev, ef = mesh.ball(at, r, 10, 7)
        parts.append(mesh.Part("eye", ev, ef, mesh.plain_uv(ef), on_head(len(ev)), "eye"))
        gv, gf = mesh.ball(at + r * [.80, .30, .40], r * [.35, .26, .24], 6, 4)
        parts.append(mesh.Part("glint", gv, gf, mesh.plain_uv(gf), on_head(len(gv)), "glint"))
    mats["eye"] = scene.material(f"{name}_eye", tint=(.022, .015, .013), rough=.15)
    mats["glint"] = scene.material(f"{name}_glint", tint=(.95, .95, .92), rough=.3)
    if f["glasses"]:
        a = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        for c0 in f["glasses"]:
            side = np.sign(c0[1])
            ring = c0 + crew.BIG * np.column_stack([-.05 * np.abs(np.cos(a)) * (np.cos(a) * side > 0), np.cos(a) * .062, np.sin(a) * .056])
            gv, gf = mesh.tube(ring, .0075 * crew.BIG, 7, closed=True)
            parts.append(mesh.Part("glasses", gv, gf, mesh.plain_uv(gf), on_head(len(gv)), "glasses"))
        l, r = f["glasses"]
        gv, gf = mesh.tube(np.array([l + crew.BIG * np.array([.004, -.060, .01]), (l + r) / 2 + crew.BIG * np.array([.022, 0, .016]), r + crew.BIG * np.array([.004, .060, .01])]), .0075 * crew.BIG, 7)
        parts.append(mesh.Part("glasses", gv, gf, mesh.plain_uv(gf), on_head(len(gv)), "glasses"))
        mats["glasses"] = scene.material(f"{name}_glasses", tint=(.05, .035, .03), rough=.3)
    arm = skeleton_object()
    ob = scene.mesh_object("SK_" + name, parts, mats, names)
    scene.bind(ob, arm)
    return ob, arm, f["scale"], sum(len(p.vertices) - 2 for p in ob.data.polygons)


def action(arm, name):
    """Turns a baked clip into a Blender action on the shared skeleton."""
    names, parents, frames, _ = rig.bone_table()
    rest = np.array(frames)
    local = np.array([np.linalg.inv(rest[p]) @ rest[i] if p >= 0 else rest[i] for i, p in enumerate(parents)])
    act = bpy.data.actions.new("A_" + name)
    arm.animation_data_create()
    arm.animation_data.action = act
    baked = clips.bake(name)
    n_body = len(rig.skeleton()[0])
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


def cast():
    out = {f"Worker_{i}": c for i, c in enumerate(crew.WORKERS)}
    out.update({f"Visitor_{i}": c for i, c in enumerate(crew.VISITORS)})
    return out


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    if "--clips" in sys.argv:
        build_clips()
    everyone = cast()
    for n in args or ([] if "--clips" in sys.argv else everyone):
        scene.clear()
        _, _, scale, tris = build(n, everyone[n])
        path = os.path.join(OUT, f"SK_{n}.glb")
        export(path)
        print("BUILT", n, tris, "scale %.3f" % scale, "%.2f MB" % (os.path.getsize(path) / 1e6), flush=True)
