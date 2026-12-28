"""Sculpting with distance fields: animals are built from soft shapes that melt together, then get a painted coat."""
import os

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from skimage import measure

CACHE = os.path.join(os.path.expanduser("~"), ".cache", "wineyard")


# ------------------------------------------------------------------ noise
def noise(p, cell, seed=0):
    """Smooth 3D value noise, about -1..1."""
    q = np.asarray(p) / cell
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (i[..., 0] + dx) * 374761393 + (i[..., 1] + dy) * 668265263 + (i[..., 2] + dz) * 2147483647 + seed * 1274126177
                h = (h ^ (h >> 13)) * 1274126177 & 0x7FFFFFFF
                v = ((h ^ (h >> 16)) & 0xFFFF) / 32767.5 - 1
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + v * w
    return out


def fractal(p, cell, seed=0, octaves=3):
    return sum(noise(p, cell / 2 ** o, seed + o) / 2 ** o for o in range(octaves)) / 1.6


class Cells:
    """Nearest random points: locks of wool, feathers, spots."""

    def __init__(self, low, high, cell, seed=0):
        q = np.random.default_rng(seed)
        n = np.ceil((np.asarray(high) - low) / cell).astype(int) + 2
        g = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1).reshape(-1, 3)
        self.points = np.asarray(low) - cell + (g + q.random(g.shape)) * cell
        self.tree = cKDTree(self.points)
        self.cell = cell
        self.value = q.random(len(g))

    def __call__(self, p, k=1):
        d, i = self.tree.query(np.asarray(p).reshape(-1, 3), k=k, workers=-1)
        return d / self.cell, i


# ------------------------------------------------------------------ shapes
class Body:
    """Soft shapes, each owned by a bone."""

    SINGLE = ("head", "jaw", "neck", "chest", "hips", "body", "spine", "pelvis")   # bones without a left and right

    def __init__(self):
        self.shapes = []
        self.tags = []

    def _name(self, bone, s, mirror):
        return bone + ("_l" if s > 0 else "_r") if mirror and not bone.startswith(self.SINGLE) else bone

    def cone(self, bone, a, b, ra, rb, wide=1.0, k=0.02, mirror=False, tag=None):
        """Round cone from a to b. wide stretches it sideways."""
        for s in ((1, -1) if mirror else (1,)):
            m = np.array([1, s, 1])
            name = self._name(bone, s, mirror)
            self.tags.append(tag)
            self.shapes.append((name, "cone", np.asarray(a, float) * m, np.asarray(b, float) * m, ra, rb, wide, k))
        return self

    def ball(self, bone, c, r, tilt=0.0, k=0.02, mirror=False, yaw=0.0, tag=None):
        """Ellipsoid with radii r; tilt lowers the front (degrees), yaw turns it outward."""
        for s in ((1, -1) if mirror else (1,)):
            t, w = np.radians(tilt), np.radians(yaw * s)
            R = np.array([[np.cos(w), -np.sin(w), 0], [np.sin(w), np.cos(w), 0], [0, 0, 1]]) @ np.array([[np.cos(t), 0, np.sin(t)], [0, 1, 0], [-np.sin(t), 0, np.cos(t)]])
            name = self._name(bone, s, mirror)
            self.tags.append(tag)
            self.shapes.append((name, "ball", np.asarray(c, float) * [1, s, 1], R, np.asarray(r, float), None, 1.0, k))
        return self

    def puck(self, bone, c, r, half, edge=.01, tilt=0.0, k=0.01, tag=None, taper=0.0):
        """Rounded disc: r = (length, width), half height. taper narrows the top."""
        t = np.radians(tilt)
        R = np.array([[np.cos(t), 0, np.sin(t)], [0, 1, 0], [-np.sin(t), 0, np.cos(t)]])
        self.tags.append(tag)
        self.shapes.append((bone, "puck", np.asarray(c, float), R, np.array([r[0], r[1], half]), (edge, taper), 1.0, k))
        return self

    def nearest(self, p):
        """Index of the shape that forms the surface at each point."""
        return np.array([self._one(s, p) for s in self.shapes]).argmin(0)

    def owner(self, p):
        """Tag of the shape that forms the surface at each point."""
        return np.array(self.tags, object)[self.nearest(p)]

    @staticmethod
    def _one(s, p):
        if s[1] == "puck":
            q = (p - s[2]) @ s[3]
            (a, b, h), (edge, taper) = s[4], s[5]
            shrink = 1 - taper * np.clip(q[..., 2] / h, -1, 1)
            e = np.hypot(q[..., 0] / a, q[..., 1] / b) / shrink
            r = np.stack([(e - 1) * min(a, b) + edge, np.abs(q[..., 2]) - h + edge], -1)
            return np.linalg.norm(np.maximum(r, 0), axis=-1) + np.minimum(r.max(-1), 0) - edge
        if s[1] == "ball":
            q = (p - s[2]) @ s[3]
            r = s[4]
            k0 = np.linalg.norm(q / r, axis=-1)
            k1 = np.linalg.norm(q / (r * r), axis=-1)
            return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
        _, _, a, b, ra, rb, wide, _ = s
        d = b - a
        q = p - a
        t = np.clip((q @ d) / max(d @ d, 1e-12), 0, 1)
        off = q - t[..., None] * d
        if wide != 1.0:
            off = off * [1, 1 / wide, 1]
        return np.linalg.norm(off, axis=-1) - (ra + (rb - ra) * t)

    def distance(self, p, relief=None):
        """Smooth union of all shapes at points p (n, 3)."""
        out = np.full(len(p), 9.0)
        for s in self.shapes:
            k = s[7]
            if s[1] != "cone":
                c, reach = s[2], s[4].max()
            else:
                c, reach = (s[2] + s[3]) / 2, np.linalg.norm(s[3] - s[2]) / 2 + max(s[4], s[5]) * max(1, s[6])
            near = np.abs(p - c).max(1) < reach + 4 * k + .05
            if not near.any():
                continue
            d = self._one(s, p[near])
            o = out[near]
            h = np.clip(k - np.abs(o - d), 0, None) / k
            out[near] = np.minimum(o, d) - h * h * k * 0.25
        if relief is not None:
            close = np.abs(out) < relief[1] * 2
            out[close] -= relief[0](p[close])
        return out

    def bones_at(self, p, bones, sharp=5.0, soft=0.012):
        """Skin weights from the distance to every bone's own shapes."""
        w = np.zeros((len(p), len(bones)))
        for s in self.shapes:
            d = np.maximum(self._one(s, p), 0)
            i = bones.index(s[0])
            w[:, i] = np.maximum(w[:, i], (soft / (d + soft)) ** sharp)
        return w / w.sum(1, keepdims=True)

    def surface(self, step, low, high, relief=None):
        axes = [np.arange(a, b + step, step) for a, b in zip(low, high)]
        shape = [len(a) for a in axes]
        vol = np.empty(shape, np.float32)
        yz = np.stack(np.meshgrid(axes[1], axes[2], indexing="ij"), -1).reshape(-1, 2)
        for i, x in enumerate(axes[0]):
            vol[i] = self.distance(np.column_stack([np.full(len(yz), x), yz]), relief).reshape(shape[1:])
        v, f, _, _ = measure.marching_cubes(vol, 0, spacing=(step,) * 3)
        return v + np.asarray(low), f[:, ::-1]


# ------------------------------------------------------------------ painting
def rasterize(corner_uv, values, size):
    """Interpolates per corner values over a texture: (size, size, c) and a coverage mask."""
    out = np.zeros((size, size, values.shape[2]), np.float32)
    hit = np.zeros((size, size), bool)
    for t in range(len(corner_uv)):
        p = corner_uv[t] * size
        x0, y0 = np.floor(p.min(0) - 1).astype(int)
        x1, y1 = np.ceil(p.max(0) + 1).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, size), min(y1, size)
        if x0 >= x1 or y0 >= y1:
            continue
        a, b, c = p
        area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(area) < 1e-9:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / area
        w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / area
        w0 = 1 - w1 - w2
        m = (w0 >= -.08) & (w1 >= -.08) & (w2 >= -.08)
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        block = hit[y0:y1, x0:x1]
        m &= inside | ~block
        v = w0[m][:, None] * values[t, 0] + w1[m][:, None] * values[t, 1] + w2[m][:, None] * values[t, 2]
        out[y0:y1, x0:x1][m] = v
        block[m] = True
    return out, hit


def fill(img, hit, rounds=12):
    """Bleeds colours past the edges of the islands."""
    img, hit = img.copy(), hit.copy()
    for _ in range(rounds):
        acc, n = np.zeros_like(img), np.zeros(hit.shape, np.float32)
        for d, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            h = np.roll(hit, d, ax)
            acc += np.roll(img, d, ax) * h[..., None]
            n += h
        new = ~hit & (n > 0)
        img[new] = acc[new] / n[new][:, None]
        hit |= new
    return img


def save(name, img, quality=88):
    folder = os.path.join(CACHE, "painted")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + ".jpg")
    Image.fromarray((np.clip(img[::-1], 0, 1) * 255 + .5).astype(np.uint8)).save(path, quality=quality)
    return path


def normal_map(height, hit, texel, strength=1.0):
    """height in metres per texel, texel = metres per pixel."""
    h = fill(height[..., None], hit, 6)[..., 0]
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * texel) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * texel) * strength
    n = np.dstack([-dx, -dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    n[~hit] = (0, 0, 1)
    return n * .5 + .5
