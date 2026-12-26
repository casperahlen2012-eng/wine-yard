"""Recolours the base outfits: the same jacket becomes work blue, the striped shirt becomes a checked one."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import human
import sources as src

OUT = os.path.join(src.CACHE, "painted")


def _load(name, size, mode="RGB"):
    return np.asarray(Image.open(src.texture(name)).convert(mode).resize((size, size), Image.LANCZOS)).astype(np.float32) / 255


def _save(name, rgb):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + (".png" if rgb.shape[2] == 4 else ".jpg"))
    Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, **({} if rgb.shape[2] == 4 else {"quality": 88}))
    return path


def _noise(size, cell, seed):
    q = np.random.default_rng(seed)
    n = max(2, size // cell)
    return np.asarray(Image.fromarray(q.random((n, n)).astype(np.float32)).resize((size, size), Image.BICUBIC))


def _pieces(part):
    """Connected pieces of a garment, biggest height first: list of face index arrays."""
    root = np.arange(len(part.v))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i
    for f in part.faces:
        a = find(f[0])
        for k in f[1:]:
            root[find(k)] = a
    key = np.array([find(f[0]) for f in part.faces])
    return [np.where(key == k)[0] for k in np.unique(key)]


def _mask(part, faces, size):
    im = Image.new("L", (size, size))
    d = ImageDraw.Draw(im)
    for i in faces:
        d.polygon([(u * size, (1 - v) * size) for u, v in part.uv[i]], fill=255)
    return np.asarray(im.filter(ImageFilter.MaxFilter(9))) > 0


def _rects(rects, size):
    m = np.zeros((size, size), bool)
    for x0, y0, x1, y1 in rects:
        m[int(y0 * size):int(y1 * size), int(x0 * size):int(x1 * size)] = True
    return m


# Where the shirt sits on outfits that mix several fabrics in one piece (image coordinates).
JACKET_SHIRT = [(0, .1, .17, .24), (.53, 0, .72, .31), (.83, .24, 1, .57), (.6, .55, .82, .64)]
SUIT_SHIRT = [(.32, .1, .362, .38), (.35, 0, .5, .2), (.362, .31, .405, .4), (.88, .38, .94, .47)]


def _regions(outfit, size):
    part, _ = human.proxy(outfit, human.base()[0], "x")
    top, bottom = np.zeros((size, size), bool), np.zeros((size, size), bool)
    if outfit == "outfit_male_casualsuit01":
        shoes = _rects([(0, 0, .33, .3), (.7, 0, 1, .2)], size)
        bottom = _rects([(.33, 0, .71, 1)], size)
        return {"top": ~shoes & ~bottom, "bottom": bottom, "shoes": shoes}
    if outfit.startswith("outfit_toigo"):
        return {"top": np.ones((size, size), bool)}
    waist = 1.05 if "_male" in outfit else 0.97
    for faces in _pieces(part):
        z = np.concatenate([part.v[part.faces[i]][:, 2] for i in faces])
        if outfit == "outfit_male_worksuit01":
            target = top if len(faces) == 1048 else bottom
        elif outfit == "outfit_female_elegantsuit01":
            target = bottom if len(faces) == 364 else top
        else:
            target = bottom if z.max() < waist else top
        target |= _mask(part, faces, size)
    r = {"top": top & ~bottom, "bottom": bottom}
    if outfit == "outfit_male_casualsuit05":
        s = _rects(JACKET_SHIRT, size) & top
        r = {"jacket": top & ~s & ~bottom, "top": s & ~bottom, "bottom": bottom}
    if outfit == "outfit_male_elegantsuit01":
        lum = Image.fromarray((_load(outfit + ".jpg", size).mean(2) > 0.3).astype(np.uint8) * 255)
        s = _rects(SUIT_SHIRT, size) & (np.asarray(lum.filter(ImageFilter.MaxFilter(size // 64 * 2 + 1))) > 0)
        r = {"jacket": top & ~s & ~_rects([(.72, .46, 1, .76)], size), "bottom": bottom}
    if outfit == "outfit_male_worksuit01":
        r["bottom"] &= ~_rects([(0, 0, .26, .2), (.165, .79, .215, .86), (.41, .83, .53, .96)], size)
    return r


def paint(name, outfit, size=1024, **style):
    """style: region name -> dict(color, stripe, check, breton, keep). Colours are sRGB 0..1."""
    source = outfit.replace("casualsuit01", "sportsuit01") if "_female_casualsuit01" in outfit else outfit
    rgb = _load(outfit + ".jpg", size)
    try:
        nrm = _load(outfit + "_normal.jpg", size)
    except FileNotFoundError:
        nrm = np.dstack([np.full((size, size), v, np.float32) for v in (.5, .5, 1)])
    y, x = np.mgrid[0:size, 0:size] / size
    # Folds: light from the top of the garment piece, read from the normal map
    fold = 1 + (nrm[..., 1] - 0.5) * 0.35 + (nrm[..., 2] - 1) * 0.5
    worn = 0.93 + 0.10 * _noise(size, 90, 1) + 0.05 * _noise(size, 22, 2)
    weave = 1 + 0.035 * (np.random.default_rng(3).random((size, size)) - 0.5) * 2
    for region, mask in _regions(outfit, size).items():
        s = style.get(region)
        if not s:
            continue
        color = np.array(s["color"], np.float32)
        lum = rgb.mean(2)
        if s.get("keep"):                          # keep seams and wear of the photographed cloth
            base = lum / max(1e-3, float(np.median(lum[mask])))
            blank = (np.ptp(rgb, axis=2) < 0.05) & (lum > 0.7)
            base = np.where(blank, 1, np.clip(1 + (base - 1) * s["keep"], 0.35, 1.45))
            cloth = color * base[..., None]
        else:
            cloth = np.broadcast_to(color, rgb.shape).copy()
            if "stripe" in s:                      # the printed stripes become another colour
                t = np.clip((lum - 0.12) / 0.3, 0, 1)[..., None]
                cloth = cloth * (1 - t) + np.array(s["stripe"], np.float32) * t
            if "check" in s:                       # woven checks, half tone where one band crosses
                n = s.get("count", 46)
                a = (np.sin(x * n * 2 * np.pi) > 0).astype(np.float32)
                b = (np.sin(y * n * 2 * np.pi) > 0).astype(np.float32)
                t = ((a + b) / 2)[..., None]
                cloth = cloth * (1 - t) + np.array(s["check"], np.float32) * t
            if "breton" in s:
                axis = x if s.get("along") == "x" else y
                t = (np.sin(axis * s.get("count", 34) * 2 * np.pi) > 0.45).astype(np.float32)[..., None]
                cloth = cloth * (1 - t) + np.array(s["breton"], np.float32) * t
            cloth = cloth * (fold * weave)[..., None]
        rgb[mask] = (cloth * worn[..., None])[mask]
    return _save(name, rgb)


def normal(outfit, size=1024):
    path = os.path.join(OUT, outfit + "_n.jpg")
    if not os.path.exists(path):
        try:
            _save(outfit + "_n", _load(outfit + "_normal.jpg", size))
        except FileNotFoundError:
            return None
    return path


def shoes(name, base, color, size=512):
    rgb = _load("outfit_" + base + ".jpg", size)
    lum = rgb.mean(2, keepdims=True)
    return _save(name, np.array(color, np.float32) * (0.35 + 1.5 * lum))


def skin(name, base, tone=(1, 1, 1), size=2048, weathered=0.0):
    rgb = _load(base + ".jpg", size)
    rgb = rgb * np.array(tone, np.float32)
    if weathered:                                  # sun on nose and cheeks, uneven tan
        n = _noise(size, 60, 5)[..., None]
        rgb = rgb * (1 - weathered * 0.25 * n * np.array([0.3, 0.8, 1.0], np.float32))
    return _save(name, rgb)


def hair(name, base, color, size=1024):
    rgba = _load(base + ".png", size, "RGBA")
    lum = rgba[..., :3].mean(2, keepdims=True)
    solid = rgba[..., 3] > 0.5
    lum = lum / max(1e-3, float(lum[solid].mean()))
    rgba[..., :3] = np.array(color, np.float32) * np.clip(0.45 + 0.55 * lum, 0, 1.7)
    return _save(name, rgba)


# ------------------------------------------------------------------ made up fabrics
def _to_normal(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack([-dx, dy, np.ones_like(height)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def _soften(a, passes):
    for _ in range(passes):                        # wraps round, so the result stays tileable
        a = (np.roll(a, 1, 0) + 2 * a + np.roll(a, -1, 0)) / 4
        a = (np.roll(a, 1, 1) + 2 * a + np.roll(a, -1, 1)) / 4
    return a


def fabric(kind, size=512):
    """Tileable neutral fabric (colour near white, tinted per item) and its normal map."""
    c, n = os.path.join(OUT, f"fabric_{kind}.jpg"), os.path.join(OUT, f"fabric_{kind}_n.jpg")
    if os.path.exists(c) and os.path.exists(n):
        return c, n
    y, x = np.mgrid[0:size, 0:size] / size
    tau = 2 * np.pi
    q = np.random.default_rng(7)
    grain = q.random((size, size)).astype(np.float32)
    if kind == "straw":                            # flat braids sewn row after row, each braid woven slantwise
        rows = 16
        v = (y * rows) % 1
        slant = np.sin((x * 48 + np.abs(v - 0.5) * 3) * tau)
        height = np.sqrt(np.clip(1 - (v * 2 - 1) ** 2, 0, 1)) * 0.7 + slant * 0.3
        color = 0.62 + 0.38 * np.clip(height, 0, 1) - 0.12 * grain
        strength = 3.0
    elif kind == "canvas":
        height = np.sin(x * 128 * tau) * np.sin(y * 128 * tau)
        color = 0.93 + 0.05 * height - 0.08 * grain
        strength = 0.8
    elif kind == "wool":
        height = _soften(grain, 2)
        height = (height - height.mean()) / height.std() * 0.3
        color = 0.86 + 0.13 * height
        strength = 1.6
    elif kind == "strands":                        # fine hairs along v, for moustaches, beards and manes
        line = q.random(size).astype(np.float32)
        height = np.broadcast_to(line[None], (size, size)) * (0.8 + 0.2 * grain)
        color = 0.55 + 0.6 * height
        strength = 1.5
    else:                                          # rubber and leather
        height = _soften(grain, 9)
        height = (height - height.mean()) / height.std() * 0.2
        color = 0.93 + 0.06 * height
        strength = 0.8
    _save(f"fabric_{kind}", np.dstack([color] * 3))
    _save(f"fabric_{kind}_n", _to_normal(height.astype(np.float32), strength))
    return c, n


def tinted(name, kind, color, size=512):
    """A fabric multiplied with a colour, as its own picture."""
    c, n = fabric(kind)
    rgb = np.asarray(Image.open(c).convert("RGB").resize((size, size))).astype(np.float32) / 255
    return _save(name, rgb * np.array(color, np.float32)), n
