"""Download the CC0 surface photos from polyhaven.com into Art/Textures (2K, DirectX normals)."""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

SETS = {
    "WallHouse": "plaster_stone_wall_02", "WallRustic": "rustic_stone_wall_02", "Limestone": "large_sandstone_blocks_01",
    "Stone": "beige_wall_001", "Clay": "clay_floor_001", "Grass": "leafy_grass", "GrassWild": "sparse_grass",
    "GrassDry": "withered_grass", "Soil": "farm_soil", "Gravel": "stone_wall_03", "Wood": "oak_veneer_01",
    "WoodOld": "weathered_plank_siding", "Bark": "bark_willow_02", "BarkTree": "jolcham_oak_bark_01", "Rust": "rusty_metal_02",
    "Cobble": "cobblestone_floor_04",
}
MAPS = {"Diffuse": "D", "nor_dx": "N", "arm": "M"}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Art", "Textures")
AGENT = {"User-Agent": "wine-yard-asset-fetch/1.0"}

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60).read()

def one(item):
    name, asset = item
    files = json.loads(get("https://api.polyhaven.com/files/" + asset))
    for kind, suffix in MAPS.items():
        path = os.path.join(OUT, f"T_{name}_{suffix}.jpg")
        if not os.path.exists(path):
            data = get(files[kind]["2k"]["jpg"]["url"])
            with open(path, "wb") as f:
                f.write(data)
    return name

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        for n in pool.map(one, SETS.items()):
            print("ok", n, flush=True)
