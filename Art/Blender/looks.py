"""Surface of every material slot: (photo, metres per photo, colour, roughness, metallic[, kind]).

The colour is linear, 0..1. kind is "solid" when left out, or one of
  "leaf"  thin, lets light through, moves in the wind and turns colour in autumn
  "still" like leaf, without the autumn colour (evergreen, flowers, cloth)
  "grape" ripens with the first custom number of each instance
  "glass" smooth and dark, "water" with small waves, "glow" gives light

Read by the Blender kit for previews and by Tools/import_assets.py inside Unreal.
Every part of the game adds its own slots in Art/Blender/looks_<area>.py, a file with one dict
called LOOKS, so nobody has to edit this one. Two files may not use the same slot name.
"""
import glob, os, runpy

LOOKS = {
    "WallHouse": ("WallHouse", 2.6, (1.0, 0.95, 0.84), 0.9, 0), "WallRustic": ("WallRustic", 2.4, (1.0, 0.95, 0.86), 0.9, 0),
    "Limestone": ("Limestone", 3.0, (1.0, 0.94, 0.82), 0.85, 0), "Stone": ("Stone", 1.6, (0.92, 0.84, 0.70), 0.8, 0),
    "Plaster": ("Stone", 2.0, (1.0, 0.90, 0.72), 0.9, 0), "RoofTile": ("Clay", 1.4, (1.0, 0.62, 0.42), 0.85, 0),
    "Cobble": ("Cobble", 2.5, (1.0, 0.95, 0.85), 0.8, 0), "Slate": ("Stone", 1.0, (0.12, 0.13, 0.16), 0.5, 0),
    "Wood": ("Wood", 1.2, (0.75, 0.62, 0.48), 0.7, 0), "WoodDark": ("Wood", 1.2, (0.24, 0.16, 0.11), 0.65, 0),
    "WoodGrey": ("Wood", 1.2, (0.50, 0.47, 0.43), 0.9, 0), "Planks": ("WoodOld", 2.0, (1.0, 0.92, 0.82), 0.85, 0),
    "Oak": ("Wood", 1.0, (0.72, 0.46, 0.26), 0.55, 0), "Shutter": ("Wood", 1.2, (0.24, 0.37, 0.42), 0.6, 0),
    "Paint": (None, 1, (0.80, 0.77, 0.69), 0.5, 0), "Glass": (None, 1, (0.02, 0.03, 0.035), 0.06, 0, "glass"),
    "GlassClear": (None, 1, (0.55, 0.68, 0.66), 0.08, 0, "glass"), "Interior": (None, 1, (0.05, 0.035, 0.02), 0.95, 0),
    "Curtain": (None, 1, (0.62, 0.57, 0.48), 0.95, 0, "still"), "Steel": (None, 1, (0.62, 0.63, 0.64), 0.24, 1),
    "Iron": (None, 1, (0.035, 0.035, 0.038), 0.55, 0.6), "Rust": ("Rust", 1.0, (0.62, 0.36, 0.22), 0.85, 0.15),
    "PaintRed": ("Rust", 1.4, (0.55, 0.06, 0.04), 0.6, 0), "PaintGreen": (None, 1, (0.05, 0.16, 0.05), 0.3, 0),
    "PaintBlue": (None, 1, (0.05, 0.13, 0.27), 0.3, 0), "PaintCream": (None, 1, (0.72, 0.66, 0.50), 0.32, 0), "Rubber": (None, 1, (0.02, 0.02, 0.02), 0.9, 0),
    "Brass": (None, 1, (0.72, 0.48, 0.18), 0.3, 1), "Straw": ("Wood", 0.3, (1.0, 0.82, 0.48), 0.95, 0),
    "Clay": ("Clay", 0.8, (0.95, 0.52, 0.34), 0.85, 0), "Bark": ("Bark", 0.5, (0.72, 0.62, 0.52), 0.95, 0),
    "BarkTree": ("BarkTree", 1.2, (0.85, 0.8, 0.72), 0.95, 0), "Cane": ("Wood", 0.4, (0.42, 0.25, 0.13), 0.8, 0),
    "VineLeaf": ("T_VineLeaf.png", 1, (1, 1, 1), 0.55, 0, "leaf"), "TreeLeaf": (None, 1, (0.075, 0.14, 0.03), 0.6, 0, "leaf"),
    "CypressLeaf": (None, 1, (0.022, 0.055, 0.018), 0.7, 0, "still"), "OliveLeaf": (None, 1, (0.17, 0.21, 0.12), 0.55, 0, "still"),
    "BrambleLeaf": (None, 1, (0.06, 0.12, 0.028), 0.6, 0, "leaf"), "GrassBlade": (None, 1, (0.12, 0.20, 0.04), 0.7, 0, "leaf"),
    "GrassGold": (None, 1, (0.38, 0.30, 0.12), 0.8, 0, "still"), "Lavender": (None, 1, (0.20, 0.10, 0.42), 0.8, 0, "still"),
    "Poppy": (None, 1, (0.62, 0.03, 0.015), 0.6, 0, "still"), "FlowerWhite": (None, 1, (0.85, 0.83, 0.74), 0.6, 0, "still"),
    "Geranium": (None, 1, (0.70, 0.04, 0.08), 0.6, 0, "still"), "GrapeRed": (None, 1, (0.045, 0.015, 0.07), 0.38, 0, "grape"),
    "BottleGlass": (None, 1, (0.015, 0.05, 0.018), 0.08, 0, "glass"), "Label": (None, 1, (0.80, 0.74, 0.60), 0.8, 0),
    "Fabric": (None, 1, (0.55, 0.50, 0.42), 0.95, 0), "Denim": (None, 1, (0.055, 0.085, 0.15), 0.95, 0),
    "Skin": (None, 1, (0.50, 0.28, 0.18), 0.55, 0), "Hair": (None, 1, (0.06, 0.035, 0.02), 0.8, 0),
    "Leather": (None, 1, (0.10, 0.05, 0.025), 0.6, 0), "Wool": (None, 1, (0.66, 0.60, 0.49), 1.0, 0),
    "WoolDark": (None, 1, (0.05, 0.04, 0.035), 0.9, 0), "Solar": (None, 1, (0.01, 0.02, 0.06), 0.12, 0.3),
    "Net": (None, 1, (0.75, 0.75, 0.72), 0.9, 0, "still"), "Ground": ("Grass", 4, (1, 1, 1), 0.95, 0), "Water": (None, 1, (0.02, 0.05, 0.05), 0.04, 0, "water"),
    "Lamp": (None, 1, (1.0, 0.78, 0.45), 0.4, 0, "glow"),
}

for _file in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "looks_*.py"))):
    for _slot, _look in runpy.run_path(_file)["LOOKS"].items():
        if _slot in LOOKS and LOOKS[_slot] != _look:
            raise ValueError(f"{os.path.basename(_file)}: the slot {_slot} already exists")
        LOOKS[_slot] = _look
