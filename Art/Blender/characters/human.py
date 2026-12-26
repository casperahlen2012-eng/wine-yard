"""Builds the body, clothes, hair and rig weights of one person as numpy meshes.

Space: Blender metres, the person faces +X, +Y is their left, +Z is up, feet at 0.
Everybody is conformed to one rest pose (see Rig), so one set of animations fits all.
"""
import functools
import json
import os

import numpy as np

import sources as src

ORDER = np.array([2, 0, 1])                        # MakeHuman (left, up, front) to (front, left, up)


# ------------------------------------------------------------------ data
@functools.lru_cache(None)
def base():
    _, a = src.pack("base.pack")
    faces = a["faceVerts"].reshape(-1, 4).astype(int)
    fuv = a["faceUVs"].reshape(-1, 4).astype(int)
    return a["positions"].reshape(-1, 3).astype(float), faces, a["uvs"].reshape(-1, 2).astype(float)[fuv]


@functools.lru_cache(None)
def groups():
    with open(os.path.join(src.shapes(), "mesh_metadata", "basemesh_vertex_groups.json")) as f:
        return {k: np.concatenate([np.arange(a, b + 1) for a, b in v]) for k, v in json.load(f).items()}


@functools.lru_cache(None)
def rig_def():
    with open(os.path.join(src.shapes(), "rigs", "standard", "rig.game_engine.json")) as f:
        rig = json.load(f)
    names, todo = ["Root"], ["Root"]
    while todo:
        p = todo.pop(0)
        kids = [k for k in sorted(rig) if rig[k]["parent"] == p]
        names += kids
        todo += kids
    return names, [names.index(rig[n]["parent"]) if rig[n]["parent"] else -1 for n in names], rig


@functools.lru_cache(None)
def base_weights():
    names, _, _ = rig_def()
    with open(os.path.join(src.shapes(), "rigs", "standard", "weights.game_engine.json")) as f:
        table = json.load(f)["weights"]
    w = np.zeros((len(base()[0]), len(names)))
    for n, rows in table.items():
        if rows and n in names:
            r = np.array(rows)
            w[r[:, 0].astype(int), names.index(n)] = r[:, 1]
    # Helper and joint vertices without weights follow the nearest body vertex.
    empty = np.where(w.sum(1) < 1e-4)[0]
    full = np.where(w.sum(1) >= 1e-4)[0]
    pos = base()[0]
    for i in range(0, len(empty), 256):
        e = empty[i:i + 256]
        d = ((pos[e, None] - pos[None, full]) ** 2).sum(2)
        w[e] = w[full[d.argmin(1)]]
    w[:, 0] = 0
    return w / np.maximum(w.sum(1, keepdims=True), 1e-9)


# ------------------------------------------------------------------ shape
def _between(value, low, mid, high):
    """Weights of three named steps around 0.5."""
    if value <= 0.5:
        return {low: 1 - value * 2, mid: value * 2}
    return {mid: 2 - value * 2, high: value * 2 - 1}


def shape(gender=1.0, age=0.5, muscle=0.5, weight=0.5, height=0.5, race=None, detail=None):
    """Vertices of the base mesh for a set of 0..1 sliders (age 0.19 child, 0.5 young adult, 1 old)."""
    v = base()[0].copy()
    race = race or {"caucasian": 1.0}

    def add(name, amount):
        if abs(amount) > 1e-4:
            try:
                i, d = src.target(name)
            except KeyError:
                return
            v[i] += d * amount

    genders = {"male": gender, "female": 1 - gender}
    if age < 0.1875:
        ages = {"baby": 1 - age / 0.1875, "child": age / 0.1875}
    elif age < 0.5:
        ages = {"child": (0.5 - age) / 0.3125, "young": (age - 0.1875) / 0.3125}
    else:
        ages = {"young": 2 - age * 2, "old": age * 2 - 1}
    muscles = _between(muscle, "minmuscle", "averagemuscle", "maxmuscle")
    weights = _between(weight, "minweight", "averageweight", "maxweight")
    for g, gw in genders.items():
        for a, aw in ages.items():
            for r, rw in race.items():
                add(f"macrodetails/{r}-{g}-{a}", gw * aw * rw)
            for m, mw in muscles.items():
                for k, kw in weights.items():
                    f = gw * aw * mw * kw
                    add(f"macrodetails/universal-{g}-{a}-{m}-{k}", f)
                    if height != 0.5:
                        side = "maxheight" if height > 0.5 else "minheight"
                        add(f"macrodetails/height/{g}-{a}-{m}-{k}-{side}", f * abs(height * 2 - 1))
                    add(f"macrodetails/proportions/{g}-{a}-{m}-{k}-idealproportions", f * 0.35)
    for name, amount in (detail or {}).items():
        both = [name.replace("*", "l"), name.replace("*", "r")] if "*" in name else [name]
        for n in both:
            src.target(n)                          # a wrong name must fail, not be skipped
            add(n, amount)
    return v


# ------------------------------------------------------------------ rig
def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def rotation_between(a, b):
    a, b = _unit(a), _unit(b)
    c = float(a @ b)
    x = np.cross(a, b)
    k = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]])
    return np.eye(3) + k + k @ k / max(1 + c, 1e-6)


# Child that shows where a bone points. Bones without one keep their parent's turn.
AIM = {"pelvis": "spine_01", "spine_01": "spine_02", "spine_02": "spine_03", "spine_03": "neck_01", "neck_01": "head"}
for s in "lr":
    AIM.update({f"clavicle_{s}": f"upperarm_{s}", f"upperarm_{s}": f"lowerarm_{s}", f"lowerarm_{s}": f"hand_{s}", f"hand_{s}": f"middle_01_{s}",
                f"thigh_{s}": f"calf_{s}", f"calf_{s}": f"foot_{s}", f"foot_{s}": f"ball_{s}"})
    for f in ("thumb", "index", "middle", "ring", "pinky"):
        AIM[f"{f}_01_{s}"], AIM[f"{f}_02_{s}"] = f"{f}_02_{s}", f"{f}_03_{s}"


def to_blender(v):
    ground = v[groups()["joint-ground"]].mean(0)[1]
    return (v - [0, ground, 0])[..., ORDER] / 10


def joints_of(mh):
    """Joint positions (heads and tails) in Blender space for a shaped base mesh."""
    names, _, rig = rig_def()
    v, g = to_blender(mh), groups()
    head = np.zeros((len(names), 3))
    tail = np.zeros((len(names), 3))
    for i, n in enumerate(names):
        if n == "Root":
            tail[i] = (0.2, 0, 0)
            continue
        head[i] = v[g[rig[n]["head"]["cube_name"]]].mean(0)
        tail[i] = v[g[rig[n]["tail"]["cube_name"]]].mean(0)
    return head, tail


@functools.lru_cache(None)
def reference():
    """Joints whose directions are the shared rest pose: an average adult."""
    return joints_of(shape(gender=0.5, age=0.5, muscle=0.5, weight=0.5))


def conform(mh):
    """Per bone rotation and offset that bring a body into the shared rest pose, plus its new joints."""
    names, parent, _ = rig_def()
    head, tail = joints_of(mh)
    ref, _ = reference()
    ident = {n: i for i, n in enumerate(names)}
    rot = np.zeros((len(names), 3, 3))
    new = np.zeros_like(head)
    new_tail = np.zeros_like(tail)
    for i, n in enumerate(names):
        p = parent[i]
        aim = AIM.get(n)
        if aim:
            rot[i] = rotation_between(head[ident[aim]] - head[i], ref[ident[aim]] - ref[i])
        else:
            rot[i] = np.eye(3) if p < 0 or n.startswith("ball") else rot[p]
        new[i] = head[i] if p < 0 else new[p] + rot[p] @ (head[i] - head[p])
        new_tail[i] = new[i] + rot[i] @ (tail[i] - head[i])
    return head, rot, new, new_tail


def skin(v, w, head, rot, new):
    out = np.zeros_like(v)
    for b in range(w.shape[1]):
        m = w[:, b] > 0
        if m.any():
            out[m] += w[m, b, None] * ((v[m] - head[b]) @ rot[b].T + new[b])
    return out


# ------------------------------------------------------------------ parts
class Part:
    """A piece of mesh with one material. faces: lists of vertex indices, uv: per face corner."""

    def __init__(self, name, v, faces, uv, w, material):
        self.name, self.v, self.faces, self.uv, self.w, self.material = name, np.asarray(v, float), list(faces), list(uv), np.asarray(w, float), material

    def keep(self, mask):
        """Keeps the faces for which mask is true."""
        faces = [f for f, m in zip(self.faces, mask) if m]
        self.uv = [u for u, m in zip(self.uv, mask) if m]
        used = np.unique(np.concatenate([np.asarray(f) for f in faces])) if faces else np.array([], int)
        remap = -np.ones(len(self.v), int)
        remap[used] = np.arange(len(used))
        self.faces = [remap[np.asarray(f)] for f in faces]
        self.v, self.w = self.v[used], self.w[used]
        return self

    def centers(self):
        return np.array([self.v[np.asarray(f)].mean(0) for f in self.faces])


@functools.lru_cache(None)
def proxy_data(file):
    meta, a = src.pack("proxies/" + file + ".pack")
    sizes = a["faceSizes"].astype(int)
    cuts = np.cumsum(sizes)[:-1]
    uvs = a["uvs"].reshape(-1, 2).astype(float)
    return (meta, a["refs"].reshape(-1, 3).astype(int), a["weights"].reshape(-1, 3).astype(float), a["offsets"].reshape(-1, 3).astype(float),
            np.split(a["faceVerts"].astype(int), cuts), [uvs[f] for f in np.split(a["faceUVs"].astype(int), cuts)], a["deleteVerts"].astype(int))


def proxy(file, mh, material, name=None):
    """A garment, hair style or eyes fitted to a shaped body. Returns the part and the body vertices it hides."""
    meta, refs, w, off, faces, uv, hide = proxy_data(file)
    scale = np.array([abs(mh[a, i] - mh[b, i]) / d for i, (a, b, d) in enumerate(meta["scale"])])
    v = (mh[refs] * w[..., None]).sum(1) + off * scale
    bw = (base_weights()[refs] * np.abs(w)[..., None]).sum(1)
    return Part(name or file, to_blender_like(v, mh), faces, uv, bw / bw.sum(1, keepdims=True), material), hide


def to_blender_like(v, mh):
    ground = mh[groups()["joint-ground"]].mean(0)[1]
    return (v - [0, ground, 0])[..., ORDER] / 10


def body(mh, hidden, material="skin"):
    """The visible skin: body faces that are not fully covered by clothes."""
    v, faces, uv = to_blender(mh), base()[1], base()[2]
    is_body = np.zeros(len(v), bool)
    is_body[groups()["body"]] = True
    cover = np.zeros(len(v), bool)
    cover[np.asarray(sorted(hidden), int)] = True
    p = Part("body", v, faces, uv, base_weights(), material)
    return p.keep(is_body[faces].all(1) & ~cover[faces].all(1))


def limit_weights(w, count=4):
    """At most `count` bones per vertex, normalised."""
    drop = np.argsort(-w, axis=1)[:, count:]
    w = w.copy()
    np.put_along_axis(w, drop, 0, axis=1)
    return w / np.maximum(w.sum(1, keepdims=True), 1e-9)
