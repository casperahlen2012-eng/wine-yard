"""Exports the animals: python3 build_animals.py [Sheep ...]   ->  Art/Models/Characters/SK_<Animal>.glb with their clips inside."""
import os
import sys

import numpy as np

import animal_clips
import animals
import build_people
import mesh
import scene


def frames(a):
    """Rest frame of each bone: Y along it, X to the animal's left."""
    names = list(a.bones)
    out, lengths = [], []
    for n in names:
        _, h, t = a.bones[n]
        y = (t - h) / np.linalg.norm(t - h)
        x = np.array([0, 1.0, 0]) if abs(y[1]) < .8 else np.array([1.0, 0, 0])
        x = x - y * (x @ y)
        x /= np.linalg.norm(x)
        m = np.eye(4)
        m[:3, :3] = np.eye(3) if n == "root" else np.column_stack([x, y, np.cross(x, y)])
        m[:3, 3] = h
        out.append(m)
        lengths.append(np.linalg.norm(t - h))
    return names, [names.index(a.bones[n][0]) if a.bones[n][0] else -1 for n in names], out, lengths


def build(name):
    a = animals.HERD[name]()
    names, parents, rest, lengths = frames(a)
    v, tri, nor, uv = mesh.coat_mesh(a.body, a.step, a.low, a.high, None, a.triangles)
    picture, _, rough = mesh.paint(name, a.coat, v, tri, nor, uv, a.texture)
    w = mesh.limit_weights(a.body.bones_at(v, names, sharp=4, soft=np.linalg.norm(a.high - a.low) * (.008 if animal_clips.is_bird(a) else .022)))
    parts = [mesh.Part("coat", v, tri, uv, w, "coat")]
    head = np.zeros(len(names))
    head[names.index("head")] = 1
    for c, r in a.eyes:
        for mat, at, size, seg in (("eye", c, r, 12), ("glint", c + r * [.75, .30 + .3 * np.sign(c[1]), .45], r * .30, 8)):
            bv, bf = mesh.ball(at, size, seg, seg * 2 // 3)
            parts.append(mesh.Part(mat, bv, bf, mesh.plain_uv(bf), np.tile(head, (len(bv), 1)), mat))
    mats = {"coat": scene.material(f"{name}_coat", picture, rough=rough), "eye": scene.material(f"{name}_eye", tint=(.022, .015, .013), rough=.15),
            "glint": scene.material(f"{name}_glint", tint=(.95, .95, .92), rough=.3)}
    arm = scene.armature("Armature", names, parents, rest, lengths)
    ob = scene.mesh_object("SK_" + name, parts, mats, names)
    scene.bind(ob, arm)
    return a, ob, arm


if __name__ == "__main__":
    for n in sys.argv[1:] or animals.HERD:
        scene.clear()
        a, ob, arm = build(n)
        for c in a.clips:
            animal_clips.action(a, arm, c, *frames(a)[:3])
        arm.animation_data.action = None
        path = os.path.join(build_people.OUT, f"SK_{n}.glb")
        build_people.export(path, animations=True)
        print("BUILT", n, sum(len(p.vertices) - 2 for p in ob.data.polygons), "%.2f MB" % (os.path.getsize(path) / 1e6), flush=True)
