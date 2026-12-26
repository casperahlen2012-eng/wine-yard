"""Downloads the public domain (CC0) human base data and decodes it.

The body shape, morph targets, skins, hair and base outfits come from the MakeHuman
project, released under CC0. They are published in two packages:
  ara3d-data (npm)  meshes, outfits, hair and textures in a small binary format
  anny (PyPI)       MPFB2 rig, skin weights and body shape targets
Nothing is stored in the repository; the cache lives outside of it.
"""
import gzip
import io
import json
import os
import struct
import tarfile
import urllib.request
import zipfile

import numpy as np

CACHE = os.environ.get("WINEYARD_CACHE", os.path.join(os.path.expanduser("~"), ".cache", "wineyard"))
NPM = "https://registry.npmjs.org/ara3d-data/-/ara3d-data-1.4.0.tgz"
PYPI = "https://pypi.org/pypi/anny/0.6.2/json"

_TYPES = {"Uint32Array": "u4", "Float32Array": "f4", "Uint8Array": "u1", "Uint16Array": "u2", "Int16Array": "i2", "Int32Array": "i4"}


def _get(url):
    with urllib.request.urlopen(url) as r:
        return r.read()


def _inside(root, name):
    path = os.path.realpath(os.path.join(root, name))
    if not path.startswith(os.path.realpath(root) + os.sep):
        raise ValueError("unsafe path in archive: " + name)
    return path


def meshes():
    """Folder with packs and textures."""
    root = os.path.join(CACHE, "ara3d-data-1.4.0")
    if not os.path.isdir(root):
        with tarfile.open(fileobj=io.BytesIO(_get(NPM))) as t:
            for m in t.getmembers():
                if m.isfile():
                    path = _inside(root + ".part", m.name)
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    with open(path, "wb") as f:
                        f.write(t.extractfile(m).read())
        os.rename(root + ".part", root)
    return os.path.join(root, "package", "assets")


def shapes():
    """Folder with rig, weights and body shape targets."""
    root = os.path.join(CACHE, "anny-0.6.2")
    if not os.path.isdir(root):
        urls = json.loads(_get(PYPI))["urls"]
        url = next(u["url"] for u in urls if u["filename"].endswith(".whl"))
        with zipfile.ZipFile(io.BytesIO(_get(url))) as z:
            for name in z.namelist():
                if name.startswith("anny/data/mpfb2/") and not name.endswith("/"):
                    path = _inside(root + ".part", name)
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    with open(path, "wb") as f:
                        f.write(z.read(name))
        os.rename(root + ".part", root)
    return os.path.join(root, "anny", "data", "mpfb2")


def pack(name):
    """Decodes a mesh pack: (meta, {array name: numpy array})."""
    with gzip.open(os.path.join(meshes(), name)) as f:
        data = f.read()
    size = struct.unpack("<I", data[4:8])[0]
    head = json.loads(data[8:8 + size])
    base = 8 + size
    return head["meta"], {a["name"]: np.frombuffer(data, "<" + _TYPES[a["type"]], a["length"], base + a["offset"]) for a in head["arrays"]}


def texture(name):
    return os.path.join(meshes(), "textures", name)


def target(name):
    """A body shape target as (vertex indices, offsets)."""
    path = os.path.join(shapes(), "targets", name + ".target.gz")
    if not os.path.exists(path):
        raise KeyError(name)
    with gzip.open(path, "rt") as f:
        rows = [l.split() for l in f if l.strip() and not l.startswith("#")]
    a = np.array(rows, dtype=np.float64).reshape(-1, 4)
    return a[:, 0].astype(int), a[:, 1:4]
