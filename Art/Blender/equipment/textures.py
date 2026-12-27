"""Fetches the CC0 surfaces of the winemaking equipment and packs them for Unreal.

Usage: python3 textures.py
Writes Art/Textures/T_Eq<Surface>_{D,N,M}.jpg; labels.py draws the labels.
N is DirectX style. M = occlusion, roughness, metallic. Wood grain always runs along V.
"""
import concurrent.futures, io, os, subprocess, sys, zipfile
from PIL import Image

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../Textures"))

# surface: (source, asset, pixels, turn the grain a quarter?)
SURFACES = {
    "OakOld": ("ph", "rough_wood", 2048, False),
    "OakWorn": ("ph", "wood_table_worn", 1024, True),
    "Pine": ("ph", "plywood", 1024, True),
    "RustHeavy": ("acg", "Metal055C", 1024, False),
    "RustLight": ("acg", "Metal053C", 1024, False),
    "CastIron": ("acg", "Metal046B", 1024, False),
    "Steel": ("acg", "Metal009", 1024, False),
    "Galvanised": ("acg", "Metal038", 1024, False),
    "PaintOld": ("acg", "PaintedMetal010", 1024, False),
    "PaintNew": ("acg", "Plastic010", 1024, False),
    "Brass": ("acg", "Metal048B", 1024, False),
    "CopperOld": ("acg", "Metal047B", 1024, False),
    "Rubber": ("acg", "Rubber004", 1024, False),
    "Cardboard": ("acg", "Cardboard004", 1024, False),
    "Cork": ("acg", "Cork001", 1024, False),
}


def fetch(url):
    r = subprocess.run(["curl", "-fsSL", "--retry", "3", "-m", "180", url], capture_output=True)
    if r.returncode:
        raise RuntimeError(url + " " + r.stderr.decode()[-200:])
    return r.stdout


def picture(data, mode, px):
    return Image.open(io.BytesIO(data)).convert(mode).resize((px, px), Image.LANCZOS)


def turned_normal(n):
    """Quarter turn of a normal map: the picture turns, and so do its vectors."""
    r, g, b = n.transpose(Image.ROTATE_90).split()
    # turning 90 degrees counterclockwise maps (x, y) to (-y, x); green points down in DirectX
    return Image.merge("RGB", (g, r.point(lambda v: 255 - v), b))


def make(item):
    name, (source, asset, px, turn) = item
    size = "2k" if px > 1024 else "1k"
    if source == "ph":
        base = f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/{size}/{asset}/{asset}"
        colour = picture(fetch(f"{base}_diff_{size}.jpg"), "RGB", px)
        normal = picture(fetch(f"{base}_nor_dx_{size}.jpg"), "RGB", px)
        orm = picture(fetch(f"{base}_arm_{size}.jpg"), "RGB", px)
    else:
        z = zipfile.ZipFile(io.BytesIO(fetch(f"https://ambientcg.com/get?file={asset}_{size.upper()}-JPG.zip")))
        files = {n.rsplit("_", 1)[-1].split(".")[0]: n for n in z.namelist() if n.endswith(".jpg")}
        colour = picture(z.read(files["Color"]), "RGB", px)
        normal = picture(z.read(files["NormalDX"]), "RGB", px)
        rough = picture(z.read(files["Roughness"]), "L", px)
        metal = picture(z.read(files["Metalness"]), "L", px) if "Metalness" in files else Image.new("L", (px, px), 0)
        occlusion = picture(z.read(files["AmbientOcclusion"]), "L", px) if "AmbientOcclusion" in files else Image.new("L", (px, px), 255)
        orm = Image.merge("RGB", (occlusion, rough, metal))
    if turn:
        colour, orm, normal = colour.transpose(Image.ROTATE_90), orm.transpose(Image.ROTATE_90), turned_normal(normal)
    for suffix, image, quality in (("D", colour, 88), ("N", normal, 90), ("M", orm, 86)):
        image.save(f"{OUT}/T_Eq{name}_{suffix}.jpg", quality=quality, subsampling=0 if suffix != "D" else 2)
    return name


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    wanted = {k: v for k, v in SURFACES.items() if len(sys.argv) < 2 or k in sys.argv[1:]}
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for name in pool.map(make, wanted.items()):
            print("ok", name)
