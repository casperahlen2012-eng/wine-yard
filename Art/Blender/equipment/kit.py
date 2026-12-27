"""Modelling kit for the winemaking equipment.

The style is a cute miniature: few and thick parts, big round edges, plain warm colours. The
kit takes care of most of that: SOFT and the numbers next to it make every part chunkier than
the size that a model asks for. Every piece is written as plain vertices with exact normals, so
edges are round without any modifiers. Units are metres and Z is up. Models are drawn as you
see them from the front: X to the right, front towards -Y. export() turns the front to the
game's +X. UVs are in metres and slots come from looks_equipment.py, as Docs/CONVENTIONS.md asks.
"""
import math
import os
import random
import sys
from contextlib import contextmanager

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from looks import LOOKS  # noqa: E402

MODELS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../Models/Equipment"))

# Pictures that are drawn sharp and one to one; their UVs stay as given.
ATLAS = {"EqLabels"}
SOFT = 3.0          # how much rounder edges are than asked
FAT = 1.4           # how much thicker thin bars, pipes and hoops are
FEWER = 0.55        # share of the staves and boards that is left, each one wider
# Wood comes in three shades, so that boards next to each other differ.
SHADES = {"OakOld", "OakWorn", "OakNew", "Pine"}


def unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n < 1e-12, 1, n)


class Model:
    """Collects pieces. `with m.at(loc, rot, scale):` moves everything made inside it."""

    def __init__(self, name, seed=1, **info):
        self.name, self.info = name, info
        self.rng = random.Random(seed)
        self.np = np.random.default_rng(seed)
        self.V, self.N, self.UV, self.F, self.M = [], [], [], [], []
        self.count = 0
        self.slots = []
        self.stack = [Matrix()]
        self.parts = []          # moving parts: Models that share this origin

    def part(self, suffix, motion, pivot=(0, 0, 0)):
        p = Model(f"{self.name}_{suffix}", self.rng.randrange(1 << 30), motion=motion, pivot=pivot)
        p.stack = [self.stack[-1].copy()]
        self.parts.append(p)
        return p

    @contextmanager
    def at(self, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
        m = Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot], "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((scale, scale, scale, 1))
        self.stack.append(self.stack[-1] @ m)
        try:
            yield self
        finally:
            self.stack.pop()

    @contextmanager
    def along(self, a, b):
        """Local Z runs from point a towards point b."""
        a, b = Vector(a), Vector(b)
        q = (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
        self.stack.append(self.stack[-1] @ Matrix.Translation(a) @ q)
        try:
            yield (b - a).length
        finally:
            self.stack.pop()

    def shade(self, mat):
        """Picks the shade of one board. Calls it makes in turn get the shade itself and keep it."""
        return mat + self.rng.choice(("", "2", "3")) if mat in SHADES else mat

    # ---- raw input -------------------------------------------------------
    def add(self, v, n, uv, faces, mat):
        """uv is in metres. Every piece starts at a random spot of the photo, so no two boards look alike."""
        mat = "Eq" + mat
        v, n, uv = np.asarray(v, float), np.asarray(n, float), np.array(uv, float)
        if mat not in LOOKS:
            raise KeyError(mat)
        if mat not in self.slots:
            self.slots.append(mat)
        if mat not in ATLAS:
            uv = uv + self.np.random(2) * LOOKS[mat][1]
        t = np.array(self.stack[-1])
        self.V.append(v @ t[:3, :3].T + t[:3, 3])
        self.N.append(unit(n @ np.linalg.inv(t[:3, :3])))
        self.UV.append(uv)
        self.F.append((np.asarray(faces, int) + self.count) if not isinstance(faces, list) else [tuple(i + self.count for i in f) for f in faces])
        self.M.append((self.slots.index(mat), len(faces)))
        self.count += len(v)

    def grid(self, p, n, uv, mat, flip=False):
        """Surface from arrays of nu x nv points."""
        p, n, uv = np.asarray(p, float), np.asarray(n, float), np.asarray(uv, float)
        a, b = p.shape[:2]
        i = np.arange(a * b).reshape(a, b)
        f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
        if flip:
            f = f[:, ::-1]
        self.add(p.reshape(-1, 3), n.reshape(-1, 3), uv.reshape(-1, 2), f, mat)

    # ---- pieces ----------------------------------------------------------
    def board(self, length, w, t, mat, c=0.004, bow=0.0, seg=None):
        """Bevelled bar centred on the origin, along local Z. bow bends it a little."""
        c = min(max(c * SOFT, 0.010), w * 0.32, t * 0.36, length * 0.3)
        mat = self.shade(mat)
        w2, t2 = w / 2, t / 2
        ring = [((w2, -t2 + c), (1, 0)), ((w2, t2 - c), (1, 0)), ((w2 - c, t2), (0, 1)), ((-w2 + c, t2), (0, 1)),
                ((-w2, t2 - c), (-1, 0)), ((-w2, -t2 + c), (-1, 0)), ((-w2 + c, -t2), (0, -1)), ((w2 - c, -t2), (0, -1)), ((w2, -t2 + c), (1, 0))]
        q = np.array([r[0] for r in ring])
        nn = np.array([r[1] for r in ring])
        per = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        seg = seg or max(1, min(12, round(length / 0.4)))
        z = np.linspace(-length / 2 + c, length / 2 - c, seg + 1)
        ph = self.np.random(4) * 6.28
        bx = bow * (np.sin(z / length * 3.1 + ph[0]) - np.sin(ph[0])) if bow else z * 0
        by = bow * (np.sin(z / length * 2.7 + ph[1]) - np.sin(ph[1])) if bow else z * 0
        tw = bow / max(w, 0.05) * 0.6 * np.sin(z / length * 2 + ph[2]) if bow else z * 0
        co, si = np.cos(tw)[None], np.sin(tw)[None]
        x = q[:, 0:1] * co - q[:, 1:2] * si + bx
        y = q[:, 0:1] * si + q[:, 1:2] * co + by
        p = np.stack([x, y, np.broadcast_to(z, x.shape)], -1)
        n = np.stack([nn[:, 0:1] * co - nn[:, 1:2] * si, nn[:, 0:1] * si + nn[:, 1:2] * co, x * 0], -1)
        uv = np.stack([np.broadcast_to(per[:, None], x.shape), np.broadcast_to(z, x.shape)], -1)
        self.grid(p, n, uv, mat)
        for end, s in ((0, -1), (seg, 1)):
            cap = p[:8, end].copy()
            centre = cap.mean(0)
            side = cap.copy()
            shrink = np.array([(w2 - c) / w2, (t2 - c) / t2])
            local = cap - centre
            cap[:, 0] = centre[0] + local[:, 0] * shrink[0]
            cap[:, 1] = centre[1] + local[:, 1] * shrink[1]
            cap[:, 2] += s * c
            v = np.concatenate([side, cap])
            nr = np.concatenate([n[:8, end], np.tile([0, 0, s], (8, 1))])
            u = np.stack([v[:, 0], v[:, 1]], -1)
            f = [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [tuple(range(8, 16))]
            if s < 0:
                f = [tuple(reversed(k)) for k in f]
            self.add(v, nr, u, f, mat)

    def box(self, size, loc, mat, rot=(0, 0, 0), c=0.004, bow=0.0, seg=None):
        """Bevelled box. The wood grain follows the longest side."""
        x, y, z = size
        with self.at(loc, rot):
            if z >= x and z >= y:
                self.board(z, x, y, mat, c, bow, seg)
            elif x >= y:
                with self.at(rot=(0, 90, 0)):
                    self.board(x, z, y, mat, c, bow, seg)
            else:
                with self.at(rot=(-90, 0, 0)):
                    self.board(y, x, z, mat, c, bow, seg)

    def beam(self, a, b, w, t, mat, c=0.003, roll=0, bow=0.0):
        """Bar from point a to point b."""
        with self.along(a, b) as length:
            with self.at((0, 0, length / 2), (0, 0, roll)):
                self.board(length, w, t, mat, c, bow)

    def lathe(self, profile, mat, segs=40, loc=(0, 0, 0), rot=(0, 0, 0), crease=32, arc=360.0, start=0.0, wobble=None):
        """Turns points (radius, height[, fillet]) around Z. Going up gives an outward surface."""
        pts = rounded(profile)
        pts = [p for i, p in enumerate(pts) if i == 0 or np.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > 1e-6]
        q = np.array(pts, float)
        d = unit(np.diff(q, axis=0))
        sn = np.stack([d[:, 1], -d[:, 0]], -1)
        rows, norm, runs = [], [], [[]]
        for i in range(len(q)):
            if i == 0 or i == len(q) - 1:
                rows.append(q[i]); norm.append(sn[0 if i == 0 else -1]); runs[-1].append(len(rows) - 1)
            elif np.dot(sn[i - 1], sn[i]) < math.cos(math.radians(crease)):
                rows.append(q[i]); norm.append(sn[i - 1]); runs[-1].append(len(rows) - 1)
                rows.append(q[i]); norm.append(sn[i]); runs.append([len(rows) - 1])
            else:
                rows.append(q[i]); norm.append(unit(sn[i - 1] + sn[i])); runs[-1].append(len(rows) - 1)
        rows, norm = np.array(rows), np.array(norm)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rows, axis=0), axis=1))])
        a = np.radians(start + np.linspace(0, arc, segs + 1))
        ref = max(rows[:, 0].max(), 1e-4)
        with self.at(loc, rot):
            for run in runs:
                r, z, nr, nz = rows[run, 0], rows[run, 1], norm[run, 0], norm[run, 1]
                rr = r[None] * np.ones((segs + 1, 1))
                zz = np.broadcast_to(z, rr.shape).copy()
                if wobble:
                    rr = rr * wobble(a)[:, None]
                p = np.stack([rr * np.cos(a)[:, None], rr * np.sin(a)[:, None], zz], -1)
                n = np.stack([nr * np.cos(a)[:, None], nr * np.sin(a)[:, None], np.broadcast_to(nz, rr.shape)], -1)
                flat = abs(nz).mean() > 0.95
                uv = p[..., :2] if flat else np.stack([np.broadcast_to((a * ref)[:, None], rr.shape), np.broadcast_to(s[run], rr.shape)], -1)
                self.grid(p, n, uv, mat)

    def cyl(self, r, h, mat, loc=(0, 0, 0), rot=(0, 0, 0), c=0.003, segs=32):
        """Closed cylinder that stands on loc."""
        c = min(max(c * SOFT, 0.006), r * 0.4, h * 0.4)
        self.lathe([(0, 0), (r - c, 0), (r - c * 0.3, c * 0.3), (r, c), (r, h - c), (r - c * 0.3, h - c * 0.3), (r - c, h), (0, h)], self.shade(mat), min(segs, 28), loc, rot, crease=60)

    def ring(self, r0, r1, h, mat, loc=(0, 0, 0), rot=(0, 0, 0), c=0.002, segs=40):
        """Hollow cylinder that stands on loc."""
        r1 = r0 + max((r1 - r0) * FAT, 0.012)
        c = min(c * SOFT, (r1 - r0) * 0.4, h * 0.4)
        self.lathe([(r0 + c, 0), (r1 - c, 0), (r1, c), (r1, h - c), (r1 - c, h), (r0 + c, h), (r0, h - c), (r0, c), (r0 + c, 0)], mat, segs, loc, rot, crease=50)

    def tube(self, path, r, mat, segs=12, caps=True):
        """Round bar or hose along a path. r may be one radius or one for every point."""
        p = np.array(path, float)
        r = np.where(np.asarray(r, float) < 0.035, np.maximum(np.asarray(r, float) * FAT, 0.008), r)
        t = np.empty_like(p)
        t[1:-1] = unit(unit(p[2:] - p[1:-1]) + unit(p[1:-1] - p[:-2]))
        t[0], t[-1] = unit(p[1] - p[0]), unit(p[-1] - p[-2])
        x = np.cross(t[0], (0, 0, 1) if abs(t[0][2]) < 0.9 else (1, 0, 0))
        frames = []
        for k in t:
            x = unit(x - k * np.dot(x, k))
            frames.append((x, np.cross(k, x)))
        a = np.linspace(0, 2 * math.pi, segs + 1)
        rad = np.broadcast_to(np.asarray(r, float), (len(p),))
        fx, fy = np.array([f[0] for f in frames]), np.array([f[1] for f in frames])
        n = np.cos(a)[:, None, None] * fx + np.sin(a)[:, None, None] * fy
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        uv = np.stack([np.broadcast_to((a * rad.max())[:, None], n.shape[:2]), np.broadcast_to(s, n.shape[:2])], -1)
        self.grid(p + n * rad[None, :, None], n, uv, mat)
        if caps:
            for e, sgn in ((0, -1), (-1, 1)):
                v = p[e] + n[:-1, e] * rad[e]
                f = [tuple(range(segs))]
                self.add(v, np.tile(t[e] * sgn, (segs, 1)), n[:-1, e, :2] * rad[e], f if sgn > 0 else [f[0][::-1]], mat)

    def pipe(self, pts, r, mat, bend=None, segs=14):
        """Tube through corner points with rounded bends."""
        self.tube(rounded3(pts, bend or r * 2.5), r, mat, segs)

    def extrude(self, poly, h, mat, c=0.003, loc=(0, 0, 0), rot=(0, 0, 0), smooth=35):
        """Plate from a counterclockwise outline in XY, thickness h centred on Z."""
        q = np.array(poly, float)
        area = 0.5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
        if area < 0:
            q = q[::-1]
        k = len(q)
        c = min(c * SOFT, h * 0.36, np.linalg.norm(np.roll(q, -1, 0) - q, axis=1).min() * 0.35)
        mat = self.shade(mat)
        e = unit(np.roll(q, -1, 0) - q)
        en = np.stack([e[:, 1], -e[:, 0]], -1)
        pn = np.roll(en, 1, 0)
        mitre = unit(pn + en)
        inner = q - mitre * (c / np.clip(np.sum(mitre * en, 1), 0.4, 1))[:, None]
        soft = np.sum(pn * en, 1) > math.cos(math.radians(smooth))
        v, n, uv, f = [], [], [], []
        run = 0
        for i in range(k):
            j = (i + 1) % k
            na, nb = (mitre[i] if soft[i] else en[i]), (mitre[j] if soft[j] else en[i])
            length = np.linalg.norm(q[j] - q[i])
            b = len(v)
            for pt, no, u in ((q[i], na, run), (q[j], nb, run + length)):
                for z in (-h / 2 + c, h / 2 - c):
                    v.append((*pt, z)); n.append((*no, 0)); uv.append((u, z))
            f.append((b, b + 2, b + 3, b + 1))
            for s, order in ((1, (1, 3)), (-1, (0, 2))):
                d = len(v)
                v += [(*inner[i], s * h / 2), (*inner[j], s * h / 2)]
                n += [(0, 0, s)] * 2
                uv += [(run, s * h / 2), (run + length, s * h / 2)]
                quad = (b + order[0], b + order[1], d + 1, d)
                f.append(quad if s > 0 else quad[::-1])
            run += length
        with self.at(loc, rot):
            self.add(v, n, uv, f, mat)
            for s in (1, -1):
                cap = [(*p, s * h / 2) for p in inner]
                self.add(cap, [(0, 0, s)] * k, inner[:, ::1], [tuple(range(k)) if s > 0 else tuple(reversed(range(k)))], mat)

    def ball(self, r, loc, mat, segs=14, rings=9, squash=1.0, rot=(0, 0, 0)):
        t = np.linspace(-math.pi / 2, math.pi / 2, rings)
        self.lathe([(max(r * math.cos(a), 0), r * squash * math.sin(a)) for a in t], mat, segs, loc, rot, crease=80)

    def bolt(self, loc, axis=(0, 0, 1), r=0.009, mat="Galvanised"):
        r *= 1.6
        with self.along(loc, Vector(loc) + Vector(axis)):
            hexagon = [(r * math.cos(a * math.pi / 3), r * math.sin(a * math.pi / 3)) for a in range(6)]
            self.extrude(hexagon, r * 1.1, mat, r * 0.15, (0, 0, r * 0.8))

    def rivet(self, *_, **__):
        """Too small for this style."""

    def wheel(self, r, rim, spokes, mat, loc=(0, 0, 0), rot=(0, 0, 0), hub=None, spoke=None, width=None):
        """Handwheel or flywheel in the XY plane."""
        rim, spokes = rim * FAT, min(spokes, 4)
        hub, spoke = hub or r * 0.18, spoke or rim * 0.6
        with self.at(loc, rot):
            a = np.linspace(0, 2 * math.pi, 10, endpoint=False)
            w = (width or rim * 2) / 2
            self.lathe([(r + rim * math.cos(k), w * math.sin(k)) for k in np.append(a, 2 * math.pi)], mat, 48, crease=80)
            self.cyl(hub, w * 2.6, mat, (0, 0, -w * 1.3), segs=24)
            for i in range(spokes):
                k = i * 2 * math.pi / spokes
                d = np.array([math.cos(k), math.sin(k), 0])
                mid = d * (r + hub) / 2 + np.array([-d[1], d[0], 0]) * r * 0.05
                path = [d * hub * 0.7, d * (hub + (r - hub) * 0.25), mid, d * (hub + (r - hub) * 0.8), d * r]
                self.tube(path, [spoke * 1.35, spoke, spoke * 0.9, spoke, spoke * 1.35], mat, 8, caps=False)

    def screw(self, r, length, pitch, mat, loc=(0, 0, 0), segs=20):
        """Threaded spindle that stands on loc, with a square thread."""
        depth = pitch * 0.32
        with self.at(loc):
            self.cyl(r - depth, length, mat, segs=segs)
            turns = (length - pitch * 2) / pitch
            a = np.linspace(0, turns * 2 * math.pi, int(turns * segs) + 1)
            prof = [(r - depth, -0.30), (r - depth * 0.1, -0.22), (r, -0.18), (r, 0.18), (r - depth * 0.1, 0.22), (r - depth, 0.30)]
            nr = np.array([(0.2, -1), (0.6, -0.8), (1, -0.1), (1, 0.1), (0.6, 0.8), (0.2, 1)])
            z = a / (2 * math.pi) * pitch + pitch
            p = np.array([[(q * math.cos(k), q * math.sin(k), h + o * pitch) for q, o in prof] for k, h in zip(a, z)])
            n = np.array([[(m[0] * math.cos(k), m[0] * math.sin(k), m[1]) for m in nr] for k in a])
            uv = np.array([[(k * r, j * 0.01) for j in range(6)] for k in a])
            self.grid(p, unit(n), uv, mat)

    def staves(self, radius, z0, z1, count, mat, inner=None, thick=0.028, gap=0.0012, steps=12, jitter=0.0, missing=(), drop=None):
        """Coopered wall. radius(z) gives the outside. inner names the material of the inside."""
        first, count = count, max(9, round(count * FEWER))
        drop = {int(k * count / first): v for k, v in drop.items()} if drop else {}
        gap, thick, steps = max(gap, 0.0025), thick * 1.25, min(steps, 6)
        zs = np.linspace(z0, z1, steps + 1)
        widths = np.array([1 + self.rng.uniform(-0.22, 0.22) for _ in range(count)])
        edge = np.concatenate([[0], np.cumsum(widths / widths.sum())]) * 2 * math.pi
        for i in range(count):
            if i in missing:
                continue
            a0, a1 = edge[i], edge[i + 1]
            top, tone = zs.copy(), self.shade(mat)
            if jitter:
                top[-1] += self.rng.uniform(-jitter, jitter) * 2
            shift = self.rng.uniform(-jitter, jitter) * 0.5 if jitter else 0
            lean = self.rng.uniform(-1, 1) * jitter
            if drop and i in drop:
                top = z0 + (top - z0) * drop[i]
            rr = np.array([radius(z) for z in top]) + shift + lean * np.linspace(0, 1, steps + 1) * 0.5
            slope = np.gradient(rr, top)
            m = rr.max()
            e0, e1, bev = gap / m, 0.013 / m, 0.011
            cols = [(a0 + e0, thick * 0.55, -0.9), (a0 + e0, bev, -0.75), (a0 + e1, 0, -0.18), (a0 + (a1 - a0) / 3, 0, 0), (a0 + (a1 - a0) * 2 / 3, 0, 0),
                    (a1 - e1, 0, 0.18), (a1 - e0, bev, 0.75), (a1 - e0, thick * 0.55, 0.9)]

            def surface(sign):
                p, n, uv = [], [], []
                for a, d, tilt in cols:
                    off = rr - d if sign > 0 else rr - thick + d
                    rad, tan = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
                    p.append(np.stack([off * rad[0], off * rad[1], top], -1))
                    nn = sign * (rad - np.array([0, 0, 1]) * slope[:, None]) + tan * tilt * 1.2
                    n.append(nn)
                    uv.append(np.stack([np.full(steps + 1, a * m), top], -1))
                return np.array(p), unit(np.array(n)), np.array(uv)
            p, n, uv = surface(1)
            self.grid(p, n, uv, tone)
            q, k, uv2 = surface(-1)
            if inner:
                self.grid(q, k, uv2, inner, flip=True)
            for e, s in ((0, -1), (steps, 1)):
                strip = np.stack([p[1:7, e], q[1:7, e]], 1)
                self.grid(strip, np.broadcast_to([0, 0, s], strip.shape), np.stack([uv[1:7, e], uv[1:7, e] + [0, thick]], 1), tone, flip=s < 0)

    def hoop(self, radius, z, width, mat, thick=0.009, tilt=0.0, segs=40, at=0.0, **_):
        """Thick round band that follows the wall radius(z)."""
        width *= FAT
        zs = [z + width * k for k in (-0.5, -0.36, 0.36, 0.5)]
        r = [radius(k) for k in zs]
        prof = [(r[0] - 0.003, zs[0]), (r[0] + thick * 0.65, zs[0] + 0.002), (r[1] + thick, zs[1]), (r[2] + thick, zs[2]), (r[3] + thick * 0.65, zs[3] - 0.002), (r[3] - 0.003, zs[3])]
        with self.at((0, 0, 0), (tilt, tilt * 0.7, at)):
            self.lathe(prof, mat, segs, crease=70)

    def disc_boards(self, r, count, t, mat, loc=(0, 0, 0), rot=(0, 0, 0), gap=0.0015, bow=0.0, missing=()):
        """Round lid or bottom made of parallel boards, with the grain along local Y."""
        count = max(3, round(count * 0.7))
        cuts = np.linspace(-r, r, count + 1)
        with self.at(loc, rot):
            for i in range(count):
                if i in missing:
                    continue
                x0, x1 = cuts[i] + gap, cuts[i + 1] - gap
                xs = np.linspace(max(x0, -r * 0.985), min(x1, r * 0.985), 6)
                up = [(x, math.sqrt(max(r * r - x * x, 0))) for x in xs]
                poly = [(x, -y) for x, y in up] + list(reversed(up))
                self.extrude(poly, t, mat, min(0.003, t * 0.3), (0, 0, self.rng.uniform(-bow, bow)))

    def quad(self, w, h, loc, rot, mat, uv=(0, 0, 1, 1)):
        """Flat picture facing local +Z. uv = left, bottom, right, top in the atlas."""
        with self.at(loc, rot):
            self.add([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(0, 0, 1)] * 4,
                     [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])], [(0, 1, 2, 3)], mat)

    def wrap(self, r, z0, z1, arc, mat, uv, segs=14, facing=-90.0):
        """Label around a cylinder of radius r, arc degrees wide, centred on the direction `facing`."""
        a = np.radians(np.linspace(facing - arc / 2, facing + arc / 2, segs + 1))
        n = np.stack([np.cos(a), np.sin(a), a * 0], -1)
        p = np.stack([np.stack([n[:, 0] * r, n[:, 1] * r, np.full(segs + 1, z)], -1) for z in (z0, z1)], 1)
        u = np.linspace(uv[0], uv[2], segs + 1)
        t = np.stack([np.stack([u, np.full(segs + 1, v)], -1) for v in (uv[1], uv[3])], 1)
        self.grid(p, np.stack([n, n], 1), t, mat)

    def grapes(self, inside, count, mat, r=0.0085, leaves=0):
        """Top layer of big round berries. inside(rng) returns a point on the heap."""
        r, count = r * 2.1, count // 4
        for _ in range(count):
            x, y, z = inside(self.rng)
            q = r * self.rng.uniform(0.82, 1.12)
            self.ball(q, (x, y, z), mat, 9, 6, self.rng.uniform(0.95, 1.08), rot=(self.rng.uniform(0, 90), 0, self.rng.uniform(0, 360)))
        for _ in range(leaves):
            x, y, z = inside(self.rng)
            self.leaf((x, y, z + r * 1.4), self.rng.uniform(0.09, 0.13), "Leaf")

    def leaf(self, loc, size, mat):
        pts = [(0, -0.5), (0.22, -0.62), (0.55, -0.42), (0.42, -0.15), (0.62, 0.12), (0.34, 0.2), (0.2, 0.36), (0, 0.66)]
        poly = pts + [(-x, y) for x, y in reversed(pts[1:-1])]
        rot = (self.rng.uniform(-25, 25), self.rng.uniform(-25, 25), self.rng.uniform(0, 360))
        self.extrude([(x * size, y * size) for x, y in poly], 0.006, mat, 0.001, loc, rot)

    # ---- result ----------------------------------------------------------
    def arrays(self):
        return np.concatenate(self.V), np.concatenate(self.N), np.concatenate(self.UV)

    def bounds(self):
        v = self.arrays()[0]
        return v.min(0), v.max(0)

    def triangles(self):
        return sum(sum(len(f) - 2 for f in block) for block in self.F)

    def build(self):
        """Makes the Blender object, with the front turned to +X."""
        v, n, uv = self.arrays()
        v, n = (np.stack([-a[:, 1], a[:, 0], a[:, 2]], -1) for a in (v, n))
        faces = [tuple(int(i) for i in f) for block in self.F for f in block]
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(v.tolist(), [], faces)
        for s in self.slots:
            me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        me.polygons.foreach_set("material_index", np.concatenate([np.full(c, i, np.int32) for i, c in self.M]))
        me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
        loops = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", loops)
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", uv[loops].astype(np.float32).ravel())
        me.normals_split_custom_set_from_vertices(n.tolist())
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def export(self):
        os.makedirs(MODELS, exist_ok=True)
        for m in (self, *self.parts):
            ob = m.build()
            bpy.ops.object.select_all(action="DESELECT")
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
            bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, m.name + ".glb"), export_format="GLB", use_selection=True,
                                      export_materials="EXPORT", export_yup=True, export_animations=False)
            bpy.data.objects.remove(ob)


def rounded(profile, steps=5):
    """Replaces points (x, y, radius) by an arc."""
    out = []
    for i, p in enumerate(profile):
        if len(p) < 3 or not p[2] or i in (0, len(profile) - 1):
            out.append((p[0], p[1]))
            continue
        a, b, c = (np.array(profile[j][:2], float) for j in (i - 1, i, i + 1))
        u, w = unit(a - b), unit(c - b)
        r = min(p[2], np.linalg.norm(a - b) * 0.49, np.linalg.norm(c - b) * 0.49)
        for t in np.linspace(0, 1, steps + 1):
            out.append(tuple((1 - t) ** 2 * (b + u * r) + 2 * t * (1 - t) * b + t * t * (b + w * r)))
    return out


def rounded3(pts, r, steps=6):
    pts = [np.array(p, float) for p in pts]
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u, w = unit(a - b), unit(c - b)
        q = min(r, np.linalg.norm(a - b) * 0.49, np.linalg.norm(c - b) * 0.49)
        for t in np.linspace(0, 1, steps + 1):
            out.append((1 - t) ** 2 * (b + u * q) + 2 * t * (1 - t) * b + t * t * (b + w * q))
    out.append(pts[-1])
    return out
