"""Shared mesh building: sculpted body to painted, unwrapped, skinned parts."""
import bpy
import numpy as np

import sculpt


class Part:
    """A piece of mesh with one material. uv: per face corner. w: one column per bone."""

    def __init__(self, name, v, faces, uv, w, material):
        self.name, self.v, self.faces, self.uv, self.w, self.material = name, np.asarray(v, float), list(faces), list(uv), np.asarray(w, float), material


def limit_weights(w, count=4):
    drop = np.argsort(-w, axis=1)[:, count:]
    w = w.copy()
    np.put_along_axis(w, drop, 0, axis=1)
    return w / np.maximum(w.sum(1, keepdims=True), 1e-9)


def coat_mesh(body, step, low, high, relief, triangles):
    """The sculpted body with fewer triangles and an unwrap: positions, triangles, normals, corner uvs."""
    v, f = body.surface(step, low, high, relief)
    me = bpy.data.meshes.new("raw")
    me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new("raw", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    m = ob.modifiers.new("Less", "DECIMATE")
    m.ratio = min(1, triangles / len(f))
    bpy.ops.object.modifier_apply(modifier="Less")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.uv.smart_project(angle_limit=np.radians(72), island_margin=.006)
    bpy.ops.object.mode_set(mode="OBJECT")
    me = ob.data
    n = len(me.polygons)
    tri, pos, nor, uv = np.empty(n * 3, int), np.empty(len(me.vertices) * 3), np.empty(len(me.vertices) * 3), np.empty(n * 6)
    me.polygons.foreach_get("vertices", tri)
    me.vertices.foreach_get("co", pos)
    me.vertices.foreach_get("normal", nor)
    me.uv_layers[0].data.foreach_get("uv", uv)
    bpy.data.objects.remove(ob, do_unlink=True)
    return pos.reshape(-1, 3), tri.reshape(-1, 3), nor.reshape(-1, 3), uv.reshape(-1, 3, 2)


def paint(name, coat, v, tri, nor, uv, size, bumpy=False):
    """Evaluates coat(points, normals) for every texel. Returns picture paths and roughness."""
    data, hit = sculpt.rasterize(uv, np.concatenate([v[tri], nor[tri]], 2), size)
    p, n = data[hit][:, :3].astype(float), data[hit][:, 3:].astype(float)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    c, h, rough = coat(p, n)
    c = np.clip(c, 0, 1)
    color = np.zeros((size, size, 3), np.float32)
    color[hit] = np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-6), 1 / 2.4) - .055)      # pictures are sRGB
    picture = sculpt.save(f"{name}_coat", sculpt.fill(color, hit))
    if not bumpy:
        return picture, None, rough
    height = np.zeros((size, size), np.float32)
    height[hit] = h
    area = np.linalg.norm(np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]]), axis=1).sum()
    e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    texel = np.sqrt(area / np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum()) / size
    return picture, sculpt.save(f"{name}_coat_n", sculpt.normal_map(height, hit, texel)), rough


def ball(c, r, seg=12, rows=8):
    v = [(0, 0, 1)]
    for i in range(1, rows):
        t = np.pi * i / rows
        v += [(np.sin(t) * np.cos(q), np.sin(t) * np.sin(q), np.cos(t)) for q in np.linspace(0, 2 * np.pi, seg, endpoint=False)]
    v.append((0, 0, -1))
    f = [(0, 1 + j, 1 + (j + 1) % seg) for j in range(seg)]
    for i in range(rows - 2):
        f += [(1 + i * seg + j, 1 + (i + 1) * seg + j, 1 + (i + 1) * seg + (j + 1) % seg, 1 + i * seg + (j + 1) % seg) for j in range(seg)]
    last = len(v) - 1
    f += [(last, last - 1 - j, last - 1 - (j + 1) % seg) for j in range(seg)]
    return np.array(v) * r + c, f


def tube(path, radius, seg=9, ridges=False, closed=False):
    path = np.asarray(path, float)
    v, f, side, n = [], [], None, len(path)
    for i, p in enumerate(path):
        t = path[(i + 1) % n] - path[i - 1] if closed else path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        t = t / np.linalg.norm(t)
        side = np.cross(t, [0.1, .99, 0.1]) if side is None else side - t * (side @ t)
        side /= np.linalg.norm(side)
        up = np.cross(t, side)
        r = (radius[i] if np.ndim(radius) else radius) * (1 + (.09 if i % 2 else -.03) * ridges)
        v += [p + (side * np.cos(q) + up * np.sin(q)) * r for q in np.linspace(0, 2 * np.pi, seg, endpoint=False)]
    for i in range(n if closed else n - 1):
        k = (i + 1) % n
        f += [(i * seg + j, i * seg + (j + 1) % seg, k * seg + (j + 1) % seg, k * seg + j) for j in range(seg)]
    return np.array(v), f


def plain_uv(faces):
    return [np.zeros((len(q), 2)) for q in faces]
