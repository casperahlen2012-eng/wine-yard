"""Things people wear that the base outfits do not have: hats, scarves, aprons, boots, gloves, beards."""
import numpy as np

import human
from human import Part


def _bone(name):
    return human.rig_def()[0].index(name)


def _rigid(count, bone):
    w = np.zeros((count, len(human.rig_def()[0])))
    w[:, _bone(bone)] = 1
    return w


def _lathe(rings, closed_top=True, scale_u=1.0, scale_v=1.0, seg=40):
    """rings: list of (n, 3) closed loops. Returns verts, faces, uvs."""
    n = len(rings[0])
    v = np.concatenate(rings)
    faces, uv = [], []
    run = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a, axis=1).mean() for a, b in zip(rings, rings[1:])])]) * scale_v
    for i in range(len(rings) - 1):
        for j in range(n):
            k = (j + 1) % n
            faces.append(np.array([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j]))
            uv.append(np.array([[j / n * scale_u, run[i]], [(j + 1) / n * scale_u, run[i]], [(j + 1) / n * scale_u, run[i + 1]], [j / n * scale_u, run[i + 1]]]))
    return v, faces, uv


class Head:
    """Measures of a head in the shared rest pose, hair included."""

    def __init__(self, parts):
        body = next(p for p in parts if p.name == "body")
        eyes = next(p for p in parts if p.name.startswith("eyes"))
        h = body.v[body.w[:, _bone("head")] > 0.5]
        self.eye = float(eyes.v[:, 2].mean())
        self.top = float(h[:, 2].max())
        self.line = self.eye + 0.042               # where a hat rests on the forehead
        ring = h[np.abs(h[:, 2] - self.line) < 0.012]
        self.x = float((ring[:, 0].max() + ring[:, 0].min()) / 2)
        self.rx = float((ring[:, 0].max() - ring[:, 0].min()) / 2)
        self.ry = float((ring[:, 1].max() - ring[:, 1].min()) / 2)
        self.verts = h

    def loop(self, grow, z, n=40, tilt=0.0, dx=0.0, wave=0.0, seed=0, flat=1.0):
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        x, y = np.cos(a) * (self.rx + grow) * flat, np.sin(a) * (self.ry + grow) * flat
        z = np.full(n, z) + x * tilt + wave * (np.sin(a * 2 + seed) + 0.6 * np.sin(a * 3 + seed * 2.3))
        return np.column_stack([x + self.x + dx, y, self.line + z])


def tuck_hair(parts, head, ease=0.006, back=0.0):
    """Presses hair inside a hat: nothing sticks through the crown."""
    for p in parts:
        if not p.material.startswith("hair"):
            continue
        d = p.v - [head.x, 0, 0]
        r = np.sqrt((d[:, 0] / (head.rx + ease)) ** 2 + (d[:, 1] / (head.ry + ease)) ** 2)
        above = p.v[:, 2] > head.line - 0.004
        p.v[:, :2] = np.where((above & (r > 1))[:, None], [head.x, 0] + d[:, :2] / np.maximum(r, 1)[:, None], p.v[:, :2])
        if not p.faces:
            continue
        z = np.array([p.v[np.asarray(f)][:, 2].min() for f in p.faces])
        p.keep(z < head.line + 0.015)
    return parts


def hat(head, material, brim=0.10, crown=0.105, droop=0.012, band=None, pinch=0.0, wave=0.004, seed=1):
    """Straw or felt hat with a brim."""
    g = 0.012
    L = head.loop
    rings = [L(g - 0.004, 0.004), L(g + brim * .5, -droop * .35, wave=wave * .5, seed=seed), L(g + brim, -droop, wave=wave, seed=seed),
             L(g + brim + 0.002, -droop + 0.004, wave=wave, seed=seed), L(g + brim * .5, -droop * .35 + 0.005, wave=wave * .5, seed=seed), L(g + 0.003, 0.006),
             L(g, crown * .5), L(g - 0.006, crown * .82), L(g - 0.016, crown * .96), L(g - 0.035, crown), L(-.04, crown - pinch, flat=.8), L(0, crown - pinch, flat=.01)]
    v, f, uv = _lathe(rings, scale_u=4, scale_v=6)
    out = [Part("hat", v, f, uv, _rigid(len(v), "head"), material)]
    if band:
        v, f, uv = _lathe([L(g + 0.0035, 0.007), L(g + 0.005, 0.010), L(g + 0.004, 0.032), L(g + 0.001, 0.034)], scale_u=4, scale_v=6)
        out.append(Part("band", v, f, uv, _rigid(len(v), "head"), band))
    return out


def _clear_top(rings, head):
    """Stretches a crown upward until the skull fits under it."""
    need = (head.top + 0.014 - head.line) / (rings[-1][:, 2].max() - head.line)
    if need > 1:
        for r in rings:
            r[:, 2] = head.line + (r[:, 2] - head.line) * need


def beret(head, material, lean=1):
    g = 0.010
    L = head.loop
    rings = [L(g - 0.006, 0.000), L(g, 0.002), L(g + 0.001, 0.016), L(g + 0.022, 0.030), L(g + 0.030, 0.043), L(g + 0.018, 0.060), L(-0.012, 0.074), L(-0.045, 0.080), L(0, 0.082, flat=.01)]
    _clear_top(rings, head)
    for i, r in enumerate(rings[3:]):              # the flat pouch slides to one side and to the back
        r[:, 1] += lean * 0.022
        r[:, 0] -= 0.008
        r[:, 2] -= (r[:, 1] * lean) * 0.26
    v, f, uv = _lathe(rings, scale_u=4, scale_v=6)
    c = rings[-1].mean(0)
    a = np.linspace(0, 2 * np.pi, 6, endpoint=False)
    stalk = [np.column_stack([np.cos(a) * r + c[0], np.sin(a) * r + c[1], np.full(6, c[2] + z)]) for r, z in ((.003, -.004), (.0025, .010), (.0005, .012))]
    v2, f2, uv2 = _lathe(stalk)
    return [Part("hat", v, f, uv, _rigid(len(v), "head"), material), Part("stalk", v2, f2, uv2, _rigid(len(v2), "head"), material)]


def cap(head, material, visor=0.06, flat=False):
    """Flat cap (casquette) or a modern cap."""
    g = 0.011
    L = head.loop
    if flat:  # casquette
        rings = [L(g - .005, .002), L(g, .004), L(g + .003, .018), L(g + .016, .034), L(g + .012, .050), L(-.012, .064), L(-.045, .072), L(0, .074, flat=.01)]
        _clear_top(rings, head)
        for r in rings[2:]:                        # pulled forward over the visor
            r[:, 0] += 0.012
            r[:, 2] -= (r[:, 0] - head.x) * 0.16
    else:
        rings = [L(g - .005, .002), L(g, .003), L(g - .001, .04), L(g - .010, .07), L(g - .030, .092), L(-.050, .103), L(0, .106, flat=.01)]
        _clear_top(rings, head)
    v, f, uv = _lathe(rings, scale_u=4, scale_v=6)
    parts = [Part("hat", v, f, uv, _rigid(len(v), "head"), material)]
    a = np.linspace(-1.05, 1.05, 15)
    x, y = np.cos(a), np.sin(a)
    inner = np.column_stack([x * (head.rx + g + .002) + head.x, y * (head.ry + g + .002), np.full(15, head.line + .006)])
    reach = visor * np.sqrt(np.clip(np.cos(a * 1.35), 0, 1))
    outer = inner + np.column_stack([reach, np.zeros(15), -reach * 0.32 - (y ** 2) * 0.010])
    v = np.concatenate([inner, outer, inner - [0, 0, .004], outer - [0, 0, .004]])
    f, uv = [], []
    for j in range(14):
        for q in ([j, j + 15, j + 16, j + 1], [j + 30, j + 31, j + 46, j + 45], [j + 15, j + 45, j + 46, j + 16]):
            f.append(np.array(q))
            uv.append(v[q][:, :2] * 6)
    parts.append(Part("visor", v, f, uv, _rigid(len(v), "head"), material))
    return parts


def _grow(part, mask, offset, name, material, uv_scale=None):
    """A shell over some faces of a part."""
    q = Part(name, part.v.copy(), part.faces, part.uv, part.w.copy(), material).keep(mask)
    n = np.zeros_like(q.v)
    for f in q.faces:
        p = q.v[np.asarray(f)]
        c = np.cross(p[2] - p[0], p[-1] - p[1])
        for i in f:
            n[i] += c
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    q.v = q.v + n * (offset if np.isscalar(offset) else offset(q.v)[:, None])
    if uv_scale:
        q.uv = [np.asarray(u) * uv_scale for u in q.uv]
    return q


def headscarf(parts, head, material):
    """A cotton scarf over the hair, knotted at the neck."""
    for p in parts:                                # only the hair at the temples stays visible
        if p.material.startswith("hair"):
            c = p.centers()
            p.keep((c[:, 2] < head.line - .02) & (c[:, 0] > head.x - .01))
    n = 44
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    front, side, back = np.clip(np.cos(a), 0, 1), np.sin(a) ** 2, np.clip(-np.cos(a), 0, 1)
    edge = 0.018 * front - 0.050 * side - 0.100 * back
    rings = []
    for t in np.linspace(0, 1, 11):
        s = np.sqrt(max(0, 1 - t ** 2.1)) if t < 1 else 0.01
        low = head.line + edge
        z = low + (head.top + 0.020 - low) * t
        bulge = 1 + 0.10 * back * np.sin(np.pi * min(1, t * 1.6))
        r = np.column_stack([np.cos(a) * (head.rx + .015) * s * bulge + head.x - 0.004, np.sin(a) * (head.ry + .014) * s, z])
        if t == 0:
            r[:, 0] += back * 0.030
            r[:, 1] *= 1 - 0.18 * back
        fold = np.sin(a * 11 + 5 * t) * back + 0.6 * np.sin(a * 17 - 7 * t) * side
        r[:, :2] *= (1 + fold * 0.018 * (1 - t))[:, None]
        rings.append(r)
    inner = rings[0].copy()
    inner[:, :2] = [head.x, 0] + (inner[:, :2] - [head.x, 0]) * 0.93
    v, f, uv = _lathe([inner + [0, 0, .004]] + rings, scale_u=4, scale_v=5)
    out = [Part("scarf", v, f, uv, _rigid(len(v), "head"), material)]
    k = rings[0][n // 2] + [-0.006, 0, 0.004]
    for s, l in ((1, .10), (-1, .085), (0, .03)):  # two tails and the knot
        c = [k + [-.004 - .022 * t, s * (.006 + .03 * t), -l * t] for t in np.linspace(0, 1, 5)]
        w = [.010, .016, .020, .018, .003] if s else [.010, .014, .016, .012, .006]
        b = np.linspace(0, 2 * np.pi, 8, endpoint=False)
        v, f, uv = _lathe([np.column_stack([np.cos(b) * (.005 if s else .010) + p[0], np.sin(b) * r + p[1], np.full(8, p[2])]) for p, r in zip(c, w)], scale_v=5)
        out.append(Part("knot", v, f, uv, _rigid(len(v), "head"), material))
    return out


def _cloud(parts):
    return np.concatenate([p.v for p in parts]), np.concatenate([p.w for p in parts])


def _girdle(cloud, z, axis, n, half=0.02, grow=0.0, limit=None):
    """Outline of what lies at height z, seen from an axis point: (n, 3)."""
    v = cloud[np.abs(cloud[:, 2] - z) < half]
    d = v[:, :2] - axis
    if limit:
        d = d[np.hypot(d[:, 0], d[:, 1]) < limit]
    a = np.arctan2(d[:, 1], d[:, 0])
    r = np.hypot(d[:, 0], d[:, 1])
    out = np.zeros(n)
    want = np.linspace(-np.pi, np.pi, n, endpoint=False)
    for i, w in enumerate(want):
        near = np.abs((a - w + np.pi) % (2 * np.pi) - np.pi) < 0.35
        out[i] = r[near].max() if near.any() else 0
    out[out == 0] = np.median(out[out > 0])
    for _ in range(2):
        out = (np.roll(out, 1) + out * 2 + np.roll(out, -1)) / 4
    out += grow
    return np.column_stack([np.cos(want) * out + axis[0], np.sin(want) * out + axis[1], np.full(n, z)])


def _nearest_weights(v, cloud, w, soft=6):
    out = np.zeros((len(v), w.shape[1]))
    for i, p in enumerate(v):
        d = ((cloud - p) ** 2).sum(1)
        k = np.argpartition(d, soft)[:soft]
        f = 1 / (d[k] + 1e-5)
        out[i] = (w[k] * f[:, None]).sum(0) / f.sum()
    return out


def boots(parts, joints, names, material, top=0.36):
    """Rubber boots over the trousers. Shoes must already be part of the outfit; they are replaced in colour."""
    out = []
    n = 20
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    for s in "lr":
        foot, knee = joints[names.index("foot_" + s)], joints[names.index("calf_" + s)]

        def ring(z, r, back):
            c = foot + (knee - foot) * (z - foot[2]) / (knee[2] - foot[2])
            return np.column_stack([np.cos(a) * r * 1.12 + c[0] - back, np.sin(a) * r + c[1], np.full(n, z)])
        steps = [(0.045, .050, .004), (0.085, .052, .006), (0.13, .053, .008), (0.19, .058, .013), (0.26, .066, .017), (top - .012, .070, .016), (top - .010, .073, .016), (top, .073, .016), (top + .001, .067, .016), (top - .03, .064, .016)]
        rings = [ring(*q) for q in steps]
        rings[1][:, 0] += np.clip(np.cos(a), 0, 1) * .010
        rings[2] += np.sin(a * 2)[:, None] * [.002, 0, 0]
        v, f, uv = _lathe(rings, scale_u=2, scale_v=4)
        weights = np.zeros((len(v), len(names)))
        t = np.clip((v[:, 2] - foot[2] + 0.02) / 0.05, 0, 1)
        weights[:, names.index("calf_" + s)] = t
        weights[:, names.index("foot_" + s)] = 1 - t
        out.append(Part("boot_" + s, v, f, uv, weights, material))
        side = 1 if s == "l" else -1
        for p in parts:                            # trouser legs disappear in the boots
            if p.name.startswith("outfit"):
                m = (p.v[:, 2] < top + .07) & (p.v[:, 1] * side > 0)
                c = foot + (knee - foot) * ((p.v[:, 2] - foot[2]) / (knee[2] - foot[2]))[:, None] - [.016, 0, 0]
                d = p.v[:, :2] - c[:, :2]
                r = np.hypot(d[:, 0], d[:, 1])
                most = .056 + np.clip(p.v[:, 2] - top, 0, 1) * .55
                p.v[:, :2] = np.where((m & (r > most))[:, None], c[:, :2] + d * (most / np.maximum(r, 1e-6))[:, None], p.v[:, :2])
    for p in parts:
        if p.name.startswith("outfit") or p.name == "body":
            low = np.array([p.v[np.asarray(f)][:, 2].max() for f in p.faces])
            p.keep((low > top - 0.03) | (low < (0.0 if p.name.startswith("outfit") else 0.03)))
    return out


def _torso(parts, names):
    """Clothes on the trunk and upper legs, without arms and head."""
    cloud, w = _cloud([p for p in parts if p.name.startswith("outfit")])
    own = [names.index(n) for n in ("pelvis", "spine_01", "spine_02", "spine_03", "thigh_l", "thigh_r", "clavicle_l", "clavicle_r")]
    m = w[:, own].sum(1) > 0.55
    return cloud[m], w[m]


def apron(parts, joints, names, material, bib=True, length=0.62):
    """Work apron: a cloth panel in front, tied round the waist."""
    cloud, w = _torso(parts, names)
    waist = joints[names.index("spine_01")][2] + 0.04
    knee = joints[names.index("calf_l")][2]
    low = waist - (waist - knee) * min(1.0, length / 0.55)
    high = joints[names.index("spine_03")][2] + 0.10 if bib else waist + 0.02
    rows, cols = 22, 17
    grid = np.zeros((rows, cols, 3))
    torso = np.abs(cloud[:, 1]) < 0.30
    c = cloud[torso]
    for i, z in enumerate(np.linspace(high, low, rows)):
        wide = 0.115 + 0.07 * np.clip((high - z) / 0.16, 0, 1) if z > waist else 0.185 + 0.02 * (waist - z)
        for j, y in enumerate(np.linspace(-wide, wide, cols)):
            near = (np.abs(c[:, 2] - z) < 0.022) & (np.abs(c[:, 1] - y) < 0.026)
            grid[i, j] = (c[near, 0].max() if near.any() else -9, y, z)
        x = grid[i, :, 0]
        ok = x > -5
        grid[i, :, 0] = np.interp(np.arange(cols), np.where(ok)[0], x[ok]) if ok.any() else grid[i - 1, :, 0]
    for i in range(1, rows):                       # cloth hangs: it never falls back under the belly
        if grid[i, 0, 2] < waist:
            grid[i, :, 0] = np.maximum(grid[i, :, 0], grid[i - 1, :, 0] - 0.004)
    for _ in range(4):
        x = grid[..., 0]
        s = x.copy()
        s[1:-1] = (x[:-2] + x[1:-1] * 2 + x[2:]) / 4
        s[:, 1:-1] = (s[:, :-2] + s[:, 1:-1] * 2 + s[:, 2:]) / 4
        grid[..., 0] = np.maximum(s, x - 0.004)
    grid[..., 0] += 0.012 + 0.004 * np.sin(np.linspace(0, 11, cols))[None] * np.linspace(0, 1, rows)[:, None]
    v = grid.reshape(-1, 3)
    faces, uv = [], []
    for i in range(rows - 1):
        for j in range(cols - 1):
            q = [i * cols + j, (i + 1) * cols + j, (i + 1) * cols + j + 1, i * cols + j + 1]
            faces.append(np.array(q))
            uv.append(v[q][:, [1, 2]] * 4)
    weights = _nearest_weights(v, cloud, w, 24)
    out = [Part("apron", v, faces, uv, weights, material)]
    axis = joints[names.index("spine_01")][:2]
    rings = [_girdle(cloud[torso & (cloud[:, 2] > waist - .1)], waist + d, axis, 32, half=.025, grow=g, limit=.3) for d, g in ((-.016, .006), (-.014, .011), (.014, .011), (.016, .006))]
    v, f, u = _lathe(rings, scale_u=4, scale_v=4)
    belt = Part("belt", v, f, u, _nearest_weights(v, cloud, w, 12), material)
    out.append(belt.keep(belt.centers()[:, 0] < axis[0] + .05))
    if bib:                                        # straps go over the shoulders to the waist at the back
        for s in (1, -1):
            pts = []
            y0 = 0.10 * s
            zs = joints[names.index("neck_01")][2]
            for z in np.linspace(high - .01, zs + .02, 7):
                near = (np.abs(cloud[:, 2] - z) < .025) & (np.abs(cloud[:, 1] - y0) < .03)
                if near.any():
                    pts.append([cloud[near, 0].max() + .010, y0, z])
            near = np.abs(cloud[:, 1] - y0) < .03
            top = cloud[near][cloud[near][:, 2].argmax()]
            shoulder = cloud[near & (np.abs(cloud[:, 2] - top[2]) < .03)]
            pts.append([top[0], y0, top[2] + .012])
            for z in np.linspace(zs + .0, waist, 7):
                near = (np.abs(cloud[:, 2] - z) < .025) & (np.abs(cloud[:, 1] - y0) < .03)
                if near.any():
                    pts.append([cloud[near, 0].min() - .008, y0, z])
            pts = [p for i, p in enumerate(pts) if i == 0 or np.linalg.norm(np.subtract(p, pts[i - 1])) > .012]
            pts = np.array(pts)
            v = np.concatenate([pts - [0, .014, 0], pts + [0, .014, 0]])
            n = len(pts)
            f = [np.array([i, i + 1, n + i + 1, n + i]) for i in range(n - 1)]
            u = [v[q][:, [1, 2]] * 4 for q in f]
            out.append(Part("strap", v, f, u, _nearest_weights(v, cloud, w, 10), material))
    return out


def neckerchief(parts, joints, names, material):
    clothes = [p for p in parts if p.name.startswith("outfit") or p.name == "body"]
    cloud, w = _cloud(clothes)
    neck = joints[names.index("neck_01")]
    n = 28
    a = np.linspace(-np.pi, np.pi, n, endpoint=False)
    keep = np.hypot(cloud[:, 0] - neck[0], cloud[:, 1]) < 0.105
    z0 = neck[2] + 0.034
    rings = []
    for d, g in ((-.022, .010), (-.012, .022), (.004, .020), (.018, .008), (.012, .003)):
        r = _girdle(cloud[keep], z0 + d, neck[:2] + [0.012, 0], n, half=.02, grow=g, limit=.10)
        front = np.clip(np.cos(a), 0, 1) ** 2
        r[:, 2] -= front * 0.030
        r[:, 0] += front * 0.006
        r[:, 2] += 0.0025 * np.sin(a * 9 + d * 200)
        rings.append(r)
    v, f, uv = _lathe(rings, scale_u=3, scale_v=6)
    out = [Part("neckerchief", v, f, uv, _nearest_weights(v, cloud, w, 10), material)]
    k = rings[1][n // 2] + [.010, 0, -.004]
    b = np.linspace(0, 2 * np.pi, 8, endpoint=False)
    for s, l in ((1, .085), (-1, .07), (0, .02)):
        c = [k + [.004 + .006 * np.sin(t * 2), s * (.004 + .026 * t), -l * t] for t in np.linspace(0, 1, 5)]
        wd = [.008, .014, .018, .016, .003] if s else [.008, .012, .013, .010, .005]
        v, f, uv = _lathe([np.column_stack([np.cos(b) * (.004 if s else .009) + p[0], np.sin(b) * r + p[1], np.full(8, p[2])]) for p, r in zip(c, wd)], scale_v=5)
        out.append(Part("knot", v, f, uv, _rigid(len(v), "spine_03"), material))
    return out


def gloves(parts, names, material):
    body = next(p for p in parts if p.name == "body")
    hands = [i for i, n in enumerate(names) if n.startswith(("hand", "thumb", "index", "middle", "ring", "pinky"))]
    on = body.w[:, hands].sum(1) > 0.62
    mask = np.array([on[np.asarray(f)].all() for f in body.faces])
    g = _grow(body, mask, 0.0022, "gloves", material, 14)
    body.keep(~mask)
    return [g]


def beard(parts, head, material, kind="moustache", seed=3, count=None):
    """Short tapered strands that grow out of the face."""
    body = next(p for p in parts if p.name == "body")
    q = np.random.default_rng(seed)
    centers = body.centers()
    normals, area = [], []
    for f in body.faces:
        p = body.v[np.asarray(f)]
        n = np.cross(p[2] - p[0], p[-1] - p[1])
        l = np.linalg.norm(n)
        normals.append(n / max(l, 1e-12))
        area.append(l)
    normals, area = np.array(normals), np.array(area)
    mouth = head.mouth
    d = centers - mouth
    up = (d[:, 2] > 0.006) & (d[:, 2] < 0.019) & (np.abs(d[:, 1]) < 0.030) & (d[:, 0] > -0.02)
    jaw = (d[:, 2] < 0.012 - 0.0 * d[:, 1]) & (d[:, 2] > -0.055) & (d[:, 0] > -0.075) & (normals[:, 2] < 0.5)
    lips = (np.abs(d[:, 2]) < 0.0085) & (np.abs(d[:, 1]) < 0.026) & (d[:, 0] > -0.02)
    side = (d[:, 2] >= 0.012) & (d[:, 2] < 0.045) & (d[:, 0] < -0.045) & (d[:, 0] > -0.072) & (np.abs(d[:, 1]) > 0.045)
    face = body.w[:, _bone("head")] > 0.5
    onhead = np.array([face[np.asarray(f)].all() for f in body.faces])
    mask = onhead & (up if kind == "moustache" else (up | jaw | side) & ~lips)
    idx = np.where(mask)[0]
    count = count or (420 if kind == "moustache" else 1500)
    pick = q.choice(idx, count, p=area[idx] / area[idx].sum())
    v, faces, uv = [], [], []
    for i in pick:
        p = body.v[np.asarray(body.faces[i])]
        r = q.dirichlet(np.ones(len(p)))
        root = (p * r[:, None]).sum(0)
        n = normals[i]
        rel = root - mouth
        if kind == "moustache" or up[i]:
            grow = np.array([0.35, np.sign(rel[1] + 1e-6) * (0.55 + 14 * abs(rel[1])), -0.75])
            length = 0.013 + 0.010 * q.random() + 0.12 * abs(rel[1])
        else:
            grow = np.array([0.30, 0.15 * np.sign(rel[1]), -1.0])
            length = 0.012 + 0.012 * q.random() + 0.10 * max(0, -rel[2])
        grow = grow - n * min(0, grow @ n) + n * 0.45
        grow = grow / np.linalg.norm(grow)
        across = np.cross(grow, n)
        across /= max(np.linalg.norm(across), 1e-9)
        w = 0.0011 + 0.0007 * q.random()
        mid = root + (grow * 0.55 + n * 0.12) * length
        tip = root + (grow + np.array([0, 0, -0.35])) * length * 0.95
        s = len(v)
        v += [root - across * w, root + across * w, mid - across * w * 1.1 + n * .0006, mid + across * w * 1.1 + n * .0006, tip]
        u = q.random()
        faces += [np.array([s, s + 1, s + 3, s + 2]), np.array([s + 2, s + 3, s + 4])]
        uv += [np.array([[u, 0], [u + .03, 0], [u + .03, .5], [u, .5]]), np.array([[u, .5], [u + .03, .5], [u + .015, 1]])]
    return [Part("beard", np.array(v), faces, uv, _rigid(len(v), "head"), material)]


def glasses(head, material):
    out = []
    a = np.linspace(0, 2 * np.pi, 18, endpoint=False)
    front = head.front
    for s in (1, -1):
        c = np.array([front + .014, s * head.eye_y, head.eye - .003])
        ring = np.column_stack([np.zeros(18) - np.abs(np.cos(a)) * .004, np.cos(a) * .023, np.sin(a) * .017]) + c
        out.append((ring, True))
        out.append((np.array([[front + .010, s * (head.eye_y + .022), head.eye], [front - .01, s * (head.ry + .004), head.eye + .002], [front - .095, s * (head.ry + .004), head.eye + .002]]), False))
    out.append((np.array([[front + .013, -(head.eye_y - .023), head.eye], [front + .017, 0, head.eye + .003], [front + .013, head.eye_y - .023, head.eye]]), False))
    v, faces, uv = [], [], []
    for pts, closed in out:
        n = len(pts)
        base = len(v)
        for i, p in enumerate(pts):
            t = pts[(i + 1) % n] - pts[i - 1] if closed else pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
            t = t / np.linalg.norm(t)
            x = np.cross(t, [0.3, 0.1, 1.0] if abs(t[2]) < .9 else [1, 0, 0])
            x /= np.linalg.norm(x)
            y = np.cross(t, x)
            v += [p + (x * cx + y * cy) * .0011 for cx, cy in ((1, 0), (0, 1), (-1, 0), (0, -1))]
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            for k in range(4):
                m = (k + 1) % 4
                faces.append(np.array([base + i * 4 + k, base + i * 4 + m, base + j * 4 + m, base + j * 4 + k]))
                uv.append(np.zeros((4, 2)))
    return [Part("glasses", np.array(v), faces, uv, _rigid(len(v), "head"), material)]
