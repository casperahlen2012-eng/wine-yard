"""Geometry toolkit for the toy-like field equipment. Game space: metres, X forward, Y right, Z up.

A Model collects primitives into parts. A part is one rigid piece that can move by itself
in the game (a wheel, a steering knuckle, a lift arm) and has its pivot at the real joint.
"""
import math
import random
from contextlib import contextmanager

import bpy
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

TAU = math.tau


def V(*a):
    return np.array(a[0] if len(a) == 1 else a, float)


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else V(0, 0, 1)


def frame(d, up=None):
    """Two directions square to d; the second one points as much upward as possible."""
    d = unit(d)
    up = V(0, 0, 1) if up is None else unit(up)
    if abs(d @ up) > 0.98:
        up = V(1, 0, 0) if abs(d[0]) < 0.9 else V(0, 1, 0)
    a = unit(np.cross(up, d))
    return a, np.cross(d, a)


AXES = {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1), "-x": V(-1, 0, 0), "-y": V(0, -1, 0), "-z": V(0, 0, -1)}


def direction(a):
    return AXES[a] if isinstance(a, str) else unit(a)


def rrect(w, h, r, n=4, cx=0.0, cy=0.0):
    """Rounded rectangle loop, counter-clockwise."""
    r = min(r, w / 2 - 1e-5, h / 2 - 1e-5)
    out = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(n + 1):
            a = (k + i / n) * math.pi / 2
            out.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (h / 2 - r) + r * math.sin(a)))
    return out


def circle(r, n=12):
    return [(r * math.cos(TAU * i / n), r * math.sin(TAU * i / n)) for i in range(n)]


def smooth_path(pts, r, n=5):
    """Round the inner corners of a polyline with quadratic curves."""
    pts = [V(p) for p in pts]
    if r <= 0 or len(pts) < 3:
        return pts
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b)
        k = min(r, la * 0.48, lc * 0.48)
        p, q = b + (a - b) / la * k, b + (c - b) / lc * k
        for i in range(n + 1):
            t = i / n
            out.append((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q)
    return out + [pts[-1]]


def catmull(pts, n=6):
    pts = [V(p) for p in pts]
    e = [2 * pts[0] - pts[1]] + pts + [2 * pts[-1] - pts[-2]]
    out = []
    for i in range(1, len(e) - 2):
        a, b, c, d = e[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [pts[-1]]


def sag(a, b, drop, n=10):
    """A hose hanging between two points."""
    a, b = V(a), V(b)
    return [a + (b - a) * t - V(0, 0, drop * 4 * t * (1 - t)) for t in np.linspace(0, 1, n)]


class Model:
    def __init__(self, name, seed=1, skin=None, edges=None):
        """skin renames slots, so one shape can be worn or restored. edges gives bevels of a slot another slot:
        paint always wears through on the corners first."""
        self.name = name
        self.skin, self.edges = skin or {}, edges or {}
        self.rng = random.Random(seed)
        self.parts = {"body": dict(pivot=V(0, 0, 0), parent=None, motion=None)}
        self.cur = "body"
        self.order = []
        self.stack = [Matrix.Identity(4)]
        self.V, self.F, self.UV, self.M, self.P = [], [], [], [], []
        self.nv = 0
        self.sockets = {}

    # ---- structure -------------------------------------------------------
    def slot(self, mat):
        mat = self.skin.get(mat, mat)
        if mat not in self.order:
            self.order.append(mat)
        return self.order.index(mat)

    @contextmanager
    def part(self, name, pivot=(0, 0, 0), parent="body", motion=None, axis=None, limits=None, note=None):
        """motion: spin, steer, hinge or slide, around/along axis; limits in degrees or metres."""
        if name not in self.parts:
            p = np.array(self.stack[-1] @ Vector(pivot))
            self.parts[name] = dict(pivot=p, parent=parent, motion=motion, axis=None if axis is None else direction(axis),
                                    limits=limits, note=note)
        old, self.cur = self.cur, name
        yield
        self.cur = old

    def socket(self, name, pos, part="body"):
        self.sockets[name] = dict(pos=np.array(self.stack[-1] @ Vector(pos)), part=part)

    @contextmanager
    def at(self, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        m = Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))
        self.stack.append(self.stack[-1] @ m)
        yield
        self.stack.pop()

    def sides(self):
        for s in (1, -1):
            with self.at(scale=(1, s, 1)):
                yield s

    # ---- raw input -------------------------------------------------------
    def add(self, mat, verts, faces, uvs=None, worn=()):
        """verts Nx3, faces index lists, uvs per face corner (metres) or None for box projection."""
        v = np.asarray(verts, float)
        if uvs is None:
            uvs = self._boxuv(v, faces)
        ou, ov = self.rng.random() * 7, self.rng.random() * 7
        m = np.array(self.stack[-1])
        v = v @ m[:3, :3].T + m[:3, 3]
        flip = np.linalg.det(m[:3, :3]) < 0
        mi, pi = self.slot(mat), list(self.parts).index(self.cur)
        edge = self.edges.get(self.skin.get(mat, mat)) if len(worn) else None
        ei = self.slot(edge) if edge else mi
        for k, (f, uv) in enumerate(zip(faces, uvs)):
            f = [i + self.nv for i in f]
            uv = [(a + ou, b + ov) for a, b in uv]
            if flip:
                f, uv = f[::-1], uv[::-1]
            self.F.append(f)
            self.UV.append(uv)
            self.M.append(ei if k in worn else mi)
            self.P.append(pi)
        self.V.append(v)
        self.nv += len(v)

    @staticmethod
    def _boxuv(v, faces):
        ext = v.max(0) - v.min(0)
        g = int(np.argmax(ext))
        others = [i for i in range(3) if i != g]
        out = []
        for f in faces:
            p = v[list(f)]
            n = np.zeros(3)
            for i in range(len(p)):
                n += np.cross(p[i], p[(i + 1) % len(p)])
            k = int(np.argmax(np.abs(n)))
            if k == g:
                u, w = others
            else:
                w = g
                u = [i for i in others if i != k][0]
            out.append([(q[u] + q[k] * 0.3, q[w]) for q in p])
        return out

    def _place(self, v, loc, rot):
        m = np.array(Euler([math.radians(a) for a in rot]).to_matrix())
        return np.asarray(v, float) @ m.T + V(loc)

    # ---- solids ----------------------------------------------------------
    def box(self, mat, size, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.004, seg=1, taper=(1, 1), jitter=0.0):
        """taper scales the top face in x and y."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for q in bm.verts:
            t = taper if q.co.z > 0 else (1, 1)
            q.co = Vector((q.co.x * size[0] * t[0], q.co.y * size[1] * t[1], q.co.z * size[2]))
            if jitter:
                q.co += Vector([self.rng.uniform(-jitter, jitter) for _ in range(3)])
        self._bm(mat, bm, bevel, seg, loc, rot)

    def _bm(self, mat, bm, bevel, seg, loc, rot):
        worn = set()
        if bevel > 0:
            es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.45]
            new = bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True)["faces"]
            bm.faces.index_update()
            worn = {g.index for g in new}
        bm.verts.index_update()
        v = [tuple(q.co) for q in bm.verts]
        f = [[q.index for q in g.verts] for g in bm.faces]
        bm.free()
        self.add(mat, self._place(v, loc, rot), f, self._boxuv(np.array(v), f), worn)

    def extrude(self, mat, poly, thick, loc=(0, 0, 0), rot=(0, 0, 0), plane="xz", bevel=0.003, seg=1):
        """Flat outline with thickness, centred on its plane."""
        ax = {"xz": lambda a, b, c: (a, c, b), "xy": lambda a, b, c: (a, b, c), "yz": lambda a, b, c: (c, a, b)}[plane]
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
        if (area < 0) != (plane == "xz"):
            poly = poly[::-1]
        bm = bmesh.new()
        lo = [bm.verts.new(ax(a, b, -thick / 2)) for a, b in poly]
        hi = [bm.verts.new(ax(a, b, thick / 2)) for a, b in poly]
        n = len(poly)
        bm.faces.new(lo[::-1])
        bm.faces.new(hi)
        for i in range(n):
            bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self._bm(mat, bm, min(bevel, thick * 0.45), seg, loc, rot)

    def loft(self, mat, loops, caps=True, closed=True):
        """Skin over equal-length 3D loops. Winding is fixed automatically."""
        loops = [np.asarray(l, float) for l in loops]
        k, n = len(loops), len(loops[0])
        v = np.concatenate(loops)
        faces, uvs = [], []
        along = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a, axis=1).mean() for a, b in zip(loops, loops[1:])])])
        round_ = [np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(l, -1, 0) - l, axis=1))]) for l in loops]
        for i in range(k - 1):
            for j in range(n if closed else n - 1):
                q = (j + 1) % n
                faces.append([i * n + j, i * n + q, (i + 1) * n + q, (i + 1) * n + j])
                uvs.append([(round_[i][j], along[i]), (round_[i][j + 1], along[i]),
                            (round_[i][j + 1], along[i + 1]), (round_[i][j], along[i + 1])])
        if caps and closed:
            for idx, l in ((0, loops[0]), (k - 1, loops[-1])):
                f = [idx * n + j for j in range(n)]
                if idx == 0:
                    f = f[::-1]
                a, b = frame(l.mean(0) - loops[1 if idx == 0 else -2].mean(0))
                faces.append(f)
                uvs.append([(v[i] @ a, v[i] @ b) for i in f])
            vol = sum(np.dot(v[f[0]], np.cross(v[f[i]], v[f[i + 1]])) for f in faces for i in range(1, len(f) - 1))
            if vol < 0:
                faces = [f[::-1] for f in faces]
                uvs = [u[::-1] for u in uvs]
        self.add(mat, v, faces, uvs)

    def lathe(self, mat, prof, loc=(0, 0, 0), axis="z", seg=28, close=False):
        """prof is (radius, height) from bottom to top along the axis, solid on the inside."""
        d = direction(axis)
        a, b = frame(d)
        loc = V(loc)
        if close:
            prof = list(prof) + [prof[0]]
        v, faces, uvs, rows = [], [], [], []
        s = 0.0
        for i, (r, h) in enumerate(prof):
            if i:
                s += math.hypot(r - prof[i - 1][0], h - prof[i - 1][1])
            if close and i == len(prof) - 1:
                rows.append((rows[0][0], r, s))
                continue
            row = []
            if r < 1e-6:
                row = [len(v)] * seg
                v.append(loc + d * h)
            else:
                for j in range(seg):
                    t = TAU * j / seg
                    row.append(len(v))
                    v.append(loc + d * h + (a * math.cos(t) + b * math.sin(t)) * r)
            rows.append((row, r, s))
        for (r0, a0, s0), (r1, a1, s1) in zip(rows, rows[1:]):
            m = max(a0, a1)
            for j in range(seg):
                q = (j + 1) % seg
                u0, u1 = TAU * m * j / seg, TAU * m * (j + 1) / seg
                f = [r0[j], r0[q], r1[q], r1[j]]
                u = [(u0, s0), (u1, s0), (u1, s1), (u0, s1)]
                if r0[j] == r0[q]:
                    f, u = [f[0], f[2], f[3]], [u[0], u[2], u[3]]
                elif r1[j] == r1[q]:
                    f, u = f[:3], u[:3]
                if a0 < 1e-6 and a1 < 1e-6:
                    continue
                faces.append(f)
                uvs.append(u)
        self.add(mat, v, faces, uvs)

    def cyl(self, mat, r, h, loc=(0, 0, 0), axis="z", seg=24, bevel=0.003, r2=None):
        """Cylinder or cone centred on loc."""
        r2 = r if r2 is None else r2
        b = min(bevel, h * 0.4, r * 0.5, max(r2, 1e-4) * 0.5)
        p = [(0, -h / 2), (r - b, -h / 2), (r, -h / 2 + b), (r2, h / 2 - b), (max(r2 - b, 0), h / 2), (0, h / 2)]
        if b <= 0:
            p = [(0, -h / 2), (r, -h / 2), (r2, h / 2), (0, h / 2)]
        self.lathe(mat, p, loc, axis, seg)

    def ring(self, mat, r_out, r_in, h, loc=(0, 0, 0), axis="z", seg=28, bevel=0.002):
        b = min(bevel, h * 0.4, (r_out - r_in) * 0.4)
        self.lathe(mat, [(r_in, -h / 2), (r_out - b, -h / 2), (r_out, -h / 2 + b), (r_out, h / 2 - b), (r_out - b, h / 2), (r_in, h / 2)],
                   loc, axis, seg, close=True)

    def ball(self, mat, r, loc, seg=16, squash=1.0, axis="z"):
        n = seg // 2
        self.lathe(mat, [(r * math.sin(math.pi * i / n) if 0 < i < n else 0, -r * squash * math.cos(math.pi * i / n)) for i in range(n + 1)], loc, axis, seg)

    def rod(self, mat, a, b, r, seg=12, r2=None, bevel=0.001):
        a, b = V(a), V(b)
        self.cyl(mat, r, np.linalg.norm(b - a), (a + b) / 2, b - a, seg, bevel, r2)

    def beam(self, mat, a, b, w, h, bevel=0.003, up=None, r=None):
        """Box section between two points, h measured upward."""
        a, b = V(a), V(b)
        d = unit(b - a)
        s, t = frame(d, up)
        e = min(bevel, w * 0.4, h * 0.4)
        L = np.linalg.norm(b - a)
        def loop(x, k):
            return [a + d * x + s * p + t * q for p, q in rrect(w - 2 * k, h - 2 * k, max(e - k, 1e-4) if r is None else r, 2 if r is None else 4)]
        self.loft(mat, [loop(0, e), loop(e, 0), loop(L - e, 0), loop(L, e)])

    def pipe(self, mat, pts, r, seg=10, bend=0.0, n=5, section=None, closed=False, taper=None, up=None):
        """Sweep a round tube, or a (x, y) section, along a path without twisting."""
        p = [V(q) for q in pts]
        if bend:
            p = smooth_path(p, bend, n)
        p = [q for i, q in enumerate(p) if i == 0 or np.linalg.norm(q - p[i - 1]) > 1e-5]
        sec = section or circle(1.0, seg)
        k = len(p)
        tan = []
        for i in range(k):
            if closed:
                tan.append(unit(p[(i + 1) % k] - p[i - 1]))
            else:
                tan.append(unit(p[min(i + 1, k - 1)] - p[max(i - 1, 0)]))
        a, b = frame(tan[0], up)
        loops = []
        for i in range(k):
            if up is not None:
                a, b = frame(tan[i], up)
            elif i:
                a = unit(a - tan[i] * (a @ tan[i]))
                b = np.cross(tan[i], a)
            s = (taper(i / max(k - 1, 1)) if taper else 1.0) * (1.0 if section else r)
            loops.append(np.array([p[i] + (a * x + b * y) * s for x, y in sec]))
        if closed:
            loops.append(loops[0].copy())
        self.loft(mat, loops, caps=not closed)

    def sheet(self, mat, grid, thick, skip=None, wrap=False):
        """Metal sheet from a grid of points, thickened along its normals. skip(i, j) cuts a cell out."""
        g = np.asarray(grid, float)
        ni, nj = g.shape[:2]
        idx = lambda i, j: i * nj + (j % nj)
        cells = [(i, j) for i in range(ni - 1) for j in range(nj if wrap else nj - 1) if not (skip and skip(i, j))]
        faces = [[idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)] for i, j in cells]
        self.shell(mat, g.reshape(-1, 3), faces, thick)

    def shell(self, mat, v, faces, thick):
        v = np.asarray(v, float)
        nrm = np.zeros_like(v)
        for f in faces:
            p = v[f]
            n = np.cross(p[2] - p[0], p[-1] - p[1]) if len(f) == 4 else np.cross(p[1] - p[0], p[2] - p[0])
            nrm[f] += n
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
        n = len(v)
        allv = np.concatenate([v + nrm * thick / 2, v - nrm * thick / 2])
        out = [list(f) for f in faces] + [[i + n for i in f[::-1]] for f in faces]
        edges = {(a, b) for f in faces for a, b in zip(f, f[1:] + f[:1])}
        for a, b in edges:
            if (b, a) not in edges:
                out.append([b, a, a + n, b + n])
        used = sorted({i for f in out for i in f})
        remap = {o: k for k, o in enumerate(used)}
        self.add(mat, allv[used], [[remap[i] for i in f] for f in out])

    def bolt(self, loc, axis="z", s=0.012, mat="ToyDark", washer=True):
        d = direction(axis)
        loc = V(loc)
        if washer:
            self.cyl(mat, s * 0.95, s * 0.2, loc + d * s * 0.1, d, 12, 0)
        self.cyl(mat, s * 0.7, s * 0.6, loc + d * s * 0.45, d, 6, s * 0.08)

    def bolts(self, loc, axis, radius, n, s=0.012, mat="ToyDark", phase=0.0):
        a, b = frame(direction(axis))
        for i in range(n):
            t = TAU * i / n + phase
            self.bolt(V(loc) + (a * math.cos(t) + b * math.sin(t)) * radius, axis, s, mat)

    def spring(self, mat, a, b, r, wire, turns, seg=6):
        a, b = V(a), V(b)
        s, t = frame(b - a)
        n = int(turns * 12)
        self.pipe(mat, [a + (b - a) * i / n + (s * math.cos(TAU * i / 12) + t * math.sin(TAU * i / 12)) * r for i in range(n + 1)], wire, seg)

    def text(self, mat, s, size, loc, face="right", depth=0.002, bold=0.0, tilt=0.0):
        """Raised lettering that reads correctly from outside. face: left, right, front, back or up."""
        c = bpy.data.curves.new("t", "FONT")
        c.body, c.size, c.extrude, c.align_x, c.align_y, c.offset = s, size, depth, "CENTER", "CENTER", bold
        c.resolution_u = 2
        o = bpy.data.objects.new("t", c)
        me = o.to_mesh()
        v = np.array([tuple(q.co) for q in me.vertices])
        f = [list(p.vertices) for p in me.polygons]
        o.to_mesh_clear()
        bpy.data.objects.remove(o)
        bpy.data.curves.remove(c)
        # Y points right in game space, which mirrors everything, so the winding turns around here
        u, w, n = {"right": ((1, 0, 0), (0, 0, 1), (0, 1, 0)), "left": ((-1, 0, 0), (0, 0, 1), (0, -1, 0)),
                   "front": ((0, -1, 0), (0, 0, 1), (1, 0, 0)), "back": ((0, 1, 0), (0, 0, 1), (-1, 0, 0)),
                   "up": ((0, 1, 0), (1, 0, 0), (0, 0, 1))}[face]
        u, w, n = V(u), V(w), V(n)
        t = math.radians(tilt)
        u, w = u * math.cos(t) + w * math.sin(t), w * math.cos(t) - u * math.sin(t)
        self.add(mat, V(loc) + v[:, :1] * u + v[:, 1:2] * w + v[:, 2:3] * n, [q[::-1] for q in f])

    # ---- toy pieces ------------------------------------------------------
    def wheel(self, R, W, loc, rim="ToyCream", hub="ToyRed", side=1, lugs=12, tyre="ToyTyre", inner=0.56, flat=0.0):
        """Fat tyre with chunky blocks and a dished rim. side is the outward direction along y."""
        x, y, z = loc
        d, b = (0, side, 0), W * 0.24
        body = R * (0.93 if lugs else 1.0)
        self.lathe(tyre, [(R * inner, -W * 0.42), (body * 0.86, -W / 2), (body - b * 0.35, -W / 2 + b * 0.35), (body, -W / 2 + b * 1.2),
                          (body, W / 2 - b * 1.2), (body - b * 0.35, W / 2 - b * 0.35), (body * 0.86, W / 2), (R * inner, W * 0.42)], loc, d, 28)
        for i in range(lugs):
            for s in (1, -1):
                a = TAU * (i + (0.5 if s < 0 else 0)) / lugs
                self.box(tyre, (R * 0.16, W * 0.50, R * 0.13), (x + math.cos(a) * R * 0.94, y + s * W * 0.25, z + math.sin(a) * R * 0.94),
                         (0, 90 - math.degrees(a), 0), bevel=R * 0.03, taper=(0.8, 0.9))
        r = R * inner
        self.lathe(rim, [(0, -W * 0.30), (r, -W * 0.40), (r * 1.06, -W * 0.40), (r * 1.06, W * 0.46), (r * 0.90, W * 0.46), (r * 0.82, W * 0.24), (r * 0.36, W * 0.20), (0, W * 0.20)], loc, d, 28)
        self.lathe(hub, [(0, W * 0.18), (r * 0.36, W * 0.18), (r * 0.34, W * 0.36), (r * 0.22, W * 0.44), (0, W * 0.45)], loc, d, 14)
        for i in range(5):
            a = TAU * i / 5
            self.cyl("ToyDark", r * 0.075, W * 0.08, (x + math.cos(a) * r * 0.58, y + side * W * 0.25, z + math.sin(a) * r * 0.58), "y", 8, 0.002)

    def blob(self, mat, rows, r, n=4):
        """Soft closed body from (x, width, z0, z1) rows along x."""
        self.loft(mat, [[(x, a, b) for a, b in rrect(w, z1 - z0, r, n, 0, (z0 + z1) / 2)] for x, w, z0, z1 in rows])

    def pillow(self, mat, rows, r, n=4):
        """The same, stacked upward from (z, length, width, x) rows."""
        self.loft(mat, [[(x + a, b, z) for a, b in rrect(l, w, r, n)] for z, l, w, x in rows])

    def mudguard(self, mat, R, a0, a1, y0, y1, centre, thick=0.045, n=9):
        """Thick curved mudguard around the y axis; 0 degrees is forward, 90 is up."""
        x, _, z = centre
        lo, hi = min(y0, y1), max(y0, y1)
        loops = []
        for a in np.radians(np.linspace(a0, a1, n)):
            loops.append([(x + (R + d) * math.cos(a), y, z + (R + d) * math.sin(a)) for y, d in rrect(hi - lo, thick, thick * 0.45, 2, (lo + hi) / 2, thick / 2)])
        self.loft(mat, loops)

    def eye(self, loc, r=0.10, shell="ToyCream", axis="x"):
        """Round headlamp that reads as an eye."""
        self.lathe(shell, [(0, -r * 0.9), (r * 0.6, -r * 0.75), (r * 0.98, -r * 0.2), (r * 1.08, 0), (r * 1.08, r * 0.22), (r * 0.86, r * 0.22), (r * 0.84, r * 0.05), (0, r * 0.05)], loc, axis, 20)
        self.lathe("ToyLamp", [(r * 0.86, r * 0.06), (r * 0.6, r * 0.22), (0, r * 0.30)], loc, axis, 20)

    def grapes(self, x0, x1, w, z, h, r=0.055, step=0.095, base=True, round_=2.5):
        """A heap of big round grapes."""
        cx, L = (x0 + x1) / 2, x1 - x0
        f = lambda x, y: z + h * max(0, 1 - abs(2 * (x - cx) / L) ** round_) * max(0, 1 - abs(2 * y / w) ** round_)
        if base:
            g = [[(x, y, f(x, y) - r * 0.7) for y in np.linspace(-w / 2, w / 2, 7)] for x in np.linspace(x0, x1, 9)]
            self.sheet("ToyGrape", g, 0.01)
        nx, ny = max(1, round((L - 2 * r) / step)), max(1, round((w - 2 * r) / step))
        for i in range(nx + 1):
            for j in range(ny + 1):
                x = x0 + r + (L - 2 * r) * min(1, max(0, (i + (j % 2) * 0.5 - 0.25 + self.rng.uniform(-0.15, 0.15)) / nx))
                y = -w / 2 + r + (w - 2 * r) * min(1, max(0, (j + self.rng.uniform(-0.2, 0.2)) / ny))
                self.ball(self.rng.choice(("ToyGrape", "ToyGrape", "ToyGrapeLight")), r * self.rng.uniform(0.9, 1.12), (x, y, f(x, y) + self.rng.uniform(-0.2, 0.2) * r), 8)

    def tuft(self, loc, n=6, h=0.22, flower=False):
        x, y, z = loc
        for i in range(n):
            a = TAU * i / n + self.rng.random()
            k = h * self.rng.uniform(0.7, 1.2)
            self.pipe("ToyLeaf", [(x, y, z), (x + 0.25 * k * math.cos(a), y + 0.25 * k * math.sin(a), z + k * 0.7), (x + 0.6 * k * math.cos(a), y + 0.6 * k * math.sin(a), z + k)], 0.022, 4, taper=lambda t: 1.05 - t)
        if flower:
            self.rod("ToyLeaf", (x, y, z), (x + 0.02, y, z + h * 1.2), 0.008, 5)
            c = V(x + 0.02, y, z + h * 1.22)
            self.ball("ToyYellow", 0.022, c, 8)
            for i in range(6):
                a = TAU * i / 6
                self.ball("ToyFlower", 0.022, c + V(0.036 * math.cos(a), 0.036 * math.sin(a), 0), 6, 0.6)
