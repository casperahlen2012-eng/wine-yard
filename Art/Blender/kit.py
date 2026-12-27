"""Small modelling kit on top of Blender (bpy).

Models are written in the game's own space: metres, X forward, Y right, Z up.
Mesh.build() mirrors Y for Blender, and the glTF import in Unreal mirrors it back.
UVs are in metres, so a material only has to know how large its photo is.
"""
import math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "..", "Models")
TEXTURES = os.path.join(HERE, "..", "Textures")

def rot(ax=0, ay=0, az=0):
    """Rotation matrix from degrees, applied X, then Y, then Z."""
    a, b, c = map(math.radians, (ax, ay, az))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X

def norm(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)

def face_normals(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a)
    if F.shape[1] == 4:
        n = n + np.cross(c - a, V[F[:, 3]] - a)
    return norm(n)

def box_uv(V, F, offset=(0, 0)):
    n = np.abs(face_normals(V, F))
    P = V[F]
    axis = np.argmax(n, axis=1)[:, None]
    u = np.where(axis == 0, P[..., 1], P[..., 0])
    v = np.where(axis == 2, P[..., 1], P[..., 2])
    return np.stack([u + offset[0], v + offset[1]], -1)

class Mesh:
    def __init__(self, name):
        self.name, self.parts, self.mats = name, [], []

    def add(self, V, F, mat, uv=None, smooth=False):
        V, F = np.asarray(V, float).reshape(-1, 3), np.asarray(F, int)
        if len(F) == 0:
            return self
        if uv is None:
            uv = box_uv(V, F)
        if mat not in self.mats:
            self.mats.append(mat)
        self.parts.append((V, F, np.asarray(uv, float).reshape(F.shape[0], F.shape[1], 2), self.mats.index(mat), smooth))
        return self

    def merge(self, other, at=(0, 0, 0), R=None, scale=1.0):
        R = np.eye(3) if R is None else R
        for V, F, uv, m, s in other.parts:
            self.add((V * scale) @ R.T + np.asarray(at, float), F, other.mats[m], uv, s)
        return self

    def scatter(self, V, F, uv, mat, pos, R, scale=None, smooth=False):
        """Many copies of one small shape: pos (n,3), R (n,3,3), scale (n,) or (n,3)."""
        pos, R = np.asarray(pos, float), np.asarray(R, float)
        n, k = len(pos), len(V)
        S = np.asarray(1.0 if scale is None else scale, float)
        S = np.full((n, 1), float(S)) if S.ndim == 0 else S.reshape(n, -1)
        W = np.einsum("nij,nkj->nki", R, V[None] * S[:, None, :]) + pos[:, None]
        FF = (F[None] + (np.arange(n) * k)[:, None, None]).reshape(-1, F.shape[1])
        UV = np.broadcast_to(uv[None], (n,) + uv.shape).reshape(-1, F.shape[1], 2)
        return self.add(W.reshape(-1, 3), FF, mat, UV, smooth)

    # ---- solid shapes
    def box(self, c, size, mat, R=None, bevel=0.0, grain=False, seed=None):
        """Box around c. With a bevel the edges catch light. grain runs the photo along the longest side."""
        h = np.asarray(size, float) / 2
        b = min(bevel, 0.45 * 2 * h.min())
        V, F = [], []
        if b <= 0:
            for s in np.ndindex(2, 2, 2):
                V.append([(2 * s[i] - 1) * h[i] for i in range(3)])
            F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
            T = []
        else:
            idx = {}
            for s in np.ndindex(2, 2, 2):
                sg = [2 * q - 1 for q in s]
                for ax in range(3):
                    p = [sg[i] * (h[i] if i == ax else h[i] - b) for i in range(3)]
                    idx[s, ax] = len(V)
                    V.append(p)
            for ax in range(3):
                o1, o2 = [i for i in range(3) if i != ax]
                for q in (0, 1):
                    ring = []
                    for a1, a2 in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        s = [0, 0, 0]; s[ax] = q; s[o1] = a1; s[o2] = a2
                        ring.append(idx[tuple(s), ax])
                    F.append(ring)
                for a1, a2 in np.ndindex(2, 2):
                    s0 = [0, 0, 0]; s0[o1] = a1; s0[o2] = a2
                    s1 = list(s0); s1[ax] = 1
                    F.append([idx[tuple(s0), o1], idx[tuple(s1), o1], idx[tuple(s1), o2], idx[tuple(s0), o2]])
            T = [[idx[s, 0], idx[s, 1], idx[s, 2]] for s in np.ndindex(2, 2, 2)]
        V = np.array(V)
        mirrored = R is not None and np.linalg.det(R) < 0      # wall frames are left-handed
        F = self._outward(V, np.array(F), mirrored)
        rng = np.random.default_rng(seed if seed is not None else abs(hash(tuple(np.round(c, 3)))) % 2**32)
        off = rng.random(2) * 5 if grain else (0, 0)
        def uv(FF):
            if not grain:
                W = (V if R is None else V @ np.asarray(R).T) + np.asarray(c, float)
                return box_uv(W, FF)
            order = np.argsort(-h)                 # long side goes along V
            L = V[:, order]
            P = L[FF]; nn = np.abs(face_normals(L, FF)); a = np.argmax(nn, 1)[:, None]
            u = np.where(a == 1, P[..., 2], P[..., 1])
            v = np.where(a == 0, P[..., 2], P[..., 0])
            return np.stack([u + off[0], v + off[1]], -1)
        W = (V if R is None else V @ np.asarray(R).T) + np.asarray(c, float)
        self.add(W, F, mat, uv(F))
        if len(T):
            T = self._outward(V, np.array(T), mirrored)
            self.add(W, T, mat, uv(T))
        return self

    @staticmethod
    def _outward(V, F, mirrored=False):
        n = face_normals(V, F)
        flip = (np.einsum("ij,ij->i", n, V[F].mean(1)) < 0) != mirrored
        F = F.copy()
        F[flip] = F[flip][:, ::-1]
        return F

    def beam(self, a, b, w, d, mat, bevel=0.006, grain=True):
        a, b = np.asarray(a, float), np.asarray(b, float)
        z = norm(b - a)
        x = norm(np.cross([0, 0, 1], z)) if abs(z[2]) < 0.98 else np.array([1.0, 0, 0])
        y = np.cross(z, x)
        return self.box((a + b) / 2, (w, d, np.linalg.norm(b - a)), mat, np.stack([x, y, z], 1), bevel, grain)

    def tube(self, path, radii, mat, seg=8, caps=True, tile=None):
        P = np.asarray(path, float)
        r = np.broadcast_to(np.asarray(radii, float), (len(P),))
        t = norm(np.gradient(P, axis=0))
        up = np.array([0, 0, 1.0]) if abs(t[0][2]) < 0.9 else np.array([1.0, 0, 0])
        V, x = [], norm(np.cross(up, t[0]))
        for i in range(len(P)):
            x = norm(x - t[i] * np.dot(x, t[i]))
            y = np.cross(t[i], x)
            a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
            V.append(P[i] + r[i] * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y))
        V = np.concatenate(V)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        F, UV = [], []
        girth = tile or max(2 * np.pi * r.max(), 0.05)
        for i in range(len(P) - 1):
            for j in range(seg):
                k = (j + 1) % seg
                F.append([i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j])
                u0, u1 = j / seg * girth, (j + 1) / seg * girth
                UV.append([[u0, L[i]], [u1, L[i]], [u1, L[i + 1]], [u0, L[i + 1]]])
        self.add(V, F, mat, UV, True)
        if caps:
            for i, rev in ((0, True), (len(P) - 1, False)):
                ring = V[i * seg:(i + 1) * seg]
                self.disc(ring, mat, rev)
        return self

    def disc(self, ring, mat, rev=False):
        ring = np.asarray(ring)
        V = np.concatenate([ring, ring.mean(0)[None]])
        n = len(ring)
        F = np.array([[i, (i + 1) % n, n] for i in range(n)])
        return self.add(V, F[:, ::-1] if rev else F, mat)

    def cyl(self, a, b, r0, r1, mat, seg=16, caps=True):
        return self.tube([a, b], [r0, r1], mat, seg, caps)

    def lathe(self, profile, mat, seg=24, at=(0, 0, 0), R=None, smooth=True):
        """Turn (radius, height) points around Z. Go up along the outside."""
        pr = np.asarray(profile, float)
        a = np.linspace(0, 2 * np.pi, seg + 1)
        V = np.stack([np.outer(pr[:, 0], np.cos(a)), np.outer(pr[:, 0], np.sin(a)), np.repeat(pr[:, 1:2], seg + 1, 1)], -1)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))])
        F, UV = [], []
        w, g = seg + 1, 2 * np.pi * pr[:, 0].max()
        for i in range(len(pr) - 1):
            for j in range(seg):
                F.append([i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j])
                UV.append([[j / seg * g, L[i]], [(j + 1) / seg * g, L[i]], [(j + 1) / seg * g, L[i + 1]], [j / seg * g, L[i + 1]]])
        V = V.reshape(-1, 3)
        V = (V if R is None else V @ np.asarray(R).T) + np.asarray(at, float)
        return self.add(V, F, mat, UV, smooth)

    def ball(self, c, r, mat, seg=12, rings=8, R=None):
        t = np.linspace(-np.pi / 2, np.pi / 2, rings + 1)
        r = np.broadcast_to(np.asarray(r, float), (3,))
        sub = Mesh("t").lathe(np.stack([np.cos(t), np.sin(t)], 1), mat, seg)
        V, F, uv, _, _ = sub.parts[0]
        V = V * r
        return self.add((V if R is None else V @ np.asarray(R).T) + np.asarray(c, float), F, mat, uv * r.mean(), True)

    # ---- into Blender
    def triangles(self):
        return sum(len(F) * (F.shape[1] - 2) for _, F, *_ in self.parts)

    def build(self, bare=False):
        """bare gives materials that are only a name, for the game."""
        import bpy
        for o in [o for o in bpy.data.objects if o.name in ("Cube", "Light", "Camera")]:
            bpy.data.objects.remove(o)
        V = np.concatenate([p[0] for p in self.parts]) * [1, -1, 1]
        loops, starts, uvs, mats, smooth, off, at = [], [], [], [], [], 0, 0
        for P, F, uv, m, s in self.parts:
            k = F.shape[1]
            loops.append((F[:, ::-1] + off).ravel()); uvs.append(uv[:, ::-1].reshape(-1, 2))
            starts.append(np.arange(len(F)) * k + at)
            mats.append(np.full(len(F), m)); smooth.append(np.full(len(F), s))
            off += len(P); at += F.size
        me = bpy.data.meshes.new(self.name)
        loops, starts = np.concatenate(loops), np.concatenate(starts)
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel().astype(np.float32))
        me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops.astype(np.int32))
        me.polygons.add(len(starts)); me.polygons.foreach_set("loop_start", starts.astype(np.int32))
        for m in self.mats:
            me.materials.append(name_only(m) if bare else material(m))
        me.polygons.foreach_set("material_index", np.concatenate(mats).astype(np.int32))
        me.polygons.foreach_set("use_smooth", np.concatenate(smooth).astype(bool))
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.concatenate(uvs).ravel().astype(np.float32))
        me.update(calc_edges=True); me.validate()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def export(self, area=""):
        """Write Art/Models/<area>/<name>.glb."""
        import bpy
        folder = os.path.join(MODELS, area)
        os.makedirs(folder, exist_ok=True)
        for o in list(bpy.data.objects):
            o.select_set(False)
        ob = self.build(bare=True)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(folder, self.name + ".glb"), export_format="GLB", use_selection=True,
                                  export_materials="EXPORT", export_image_format="NONE", export_yup=True, export_animations=False)
        bpy.data.objects.remove(ob)
        print(f"{self.name}: {self.triangles()} triangles", flush=True)

from looks import LOOKS

def name_only(name):
    """A material without photos: the glb then carries the slot name and nothing else."""
    import bpy
    m = bpy.data.materials.get(name)
    if m and not m.get("bare"):
        m.name = name + "_preview"
        m = None
    if not m:
        if name not in LOOKS:
            raise KeyError(f"slot {name} is not in looks.py or a looks_<area>.py")
        m = bpy.data.materials.new(name)
        m["bare"] = True
    return m

def material(name):
    """Preview material for renders in Blender. The game gets its own in Tools/import_assets.py."""
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    photo, size, colour, rough, metal = LOOKS[name][:5]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if photo:
        uv = nt.nodes.new("ShaderNodeUVMap"); sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"
        sc.inputs["Scale"].default_value = 1 / size
        tx = nt.nodes.new("ShaderNodeTexImage")
        path = os.path.join(TEXTURES, photo if "." in photo else f"T_{photo}_D.jpg")
        tx.image = bpy.data.images.load(path, check_existing=True)
        mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1
        mul.inputs[7].default_value = (*colour, 1)
        nt.links.new(uv.outputs[0], sc.inputs[0]); nt.links.new(sc.outputs[0], tx.inputs[0])
        nt.links.new(tx.outputs[0], mul.inputs[6]); nt.links.new(mul.outputs[2], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*colour, 1)
    return m

def render(objs, path, target=(0, 0, 1), distance=6, yaw=35, pitch=30, size=(1100, 750), samples=24, sun=4.0):
    """Quick look, for the maker only. yaw 0 looks along +X, as in the game."""
    import bpy
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.9, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    s = bpy.data.lights.new("sun", "SUN"); s.energy = sun; s.angle = 0.02; s.color = (1, 0.9, 0.75)
    so = bpy.data.objects.new("sun", s); so.rotation_euler = (math.radians(48), 0, math.radians(-35 - 90)); sc.collection.objects.link(so)
    cam = bpy.data.cameras.new("c"); cam.lens = 45; cam.clip_end = 20000
    co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
    y, p = math.radians(yaw), math.radians(pitch)
    d = np.array([math.cos(y) * math.cos(p), math.sin(y) * math.cos(p), -math.sin(p)])
    eye = (np.asarray(target, float) - d * distance) * [1, -1, 1]
    from mathutils import Vector
    co.location = eye; co.rotation_euler = Vector(d * [1, -1, 1]).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
