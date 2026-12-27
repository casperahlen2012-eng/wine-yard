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
    "WallHouse": (None, 1, (0.8, 0.68, 0.47), 0.9, 0), "WallRustic": (None, 1, (0.58, 0.46, 0.31), 0.9, 0),
    "Limestone": (None, 1, (0.66, 0.57, 0.42), 0.85, 0), "Stone": (None, 1, (0.48, 0.44, 0.38), 0.8, 0),
    "Plaster": (None, 1, (0.84, 0.72, 0.52), 0.9, 0), "RoofTile": (None, 1, (0.66, 0.19, 0.065), 0.85, 0),
    "Cobble": (None, 1, (0.55, 0.49, 0.38), 0.8, 0), "Slate": (None, 1, (0.17, 0.18, 0.27), 0.6, 0),
    "Wood": (None, 1, (0.4, 0.21, 0.085), 0.7, 0), "WoodDark": (None, 1, (0.17, 0.08, 0.035), 0.65, 0),
    "WoodGrey": (None, 1, (0.36, 0.28, 0.2), 0.9, 0), "Planks": (None, 1, (0.33, 0.19, 0.1), 0.85, 0),
    "Oak": (None, 1, (0.5, 0.26, 0.09), 0.6, 0), "Shutter": (None, 1, (0.075, 0.27, 0.31), 0.6, 0),
    "Paint": (None, 1, (0.80, 0.77, 0.69), 0.5, 0), "Glass": (None, 1, (0.02, 0.03, 0.035), 0.06, 0, "glass"),
    "GlassClear": (None, 1, (0.55, 0.68, 0.66), 0.08, 0, "glass"), "Interior": (None, 1, (0.05, 0.035, 0.02), 0.95, 0),
    "Curtain": (None, 1, (0.62, 0.57, 0.48), 0.95, 0, "still"), "Steel": (None, 1, (0.62, 0.63, 0.64), 0.24, 1),
    "Iron": (None, 1, (0.035, 0.035, 0.038), 0.55, 0.6), "Rust": (None, 1, (0.42, 0.15, 0.05), 0.85, 0),
    "PaintRed": (None, 1, (0.6, 0.055, 0.035), 0.6, 0), "PaintGreen": (None, 1, (0.05, 0.16, 0.05), 0.3, 0),
    "PaintBlue": (None, 1, (0.05, 0.13, 0.27), 0.3, 0), "PaintCream": (None, 1, (0.72, 0.66, 0.50), 0.32, 0), "Rubber": (None, 1, (0.02, 0.02, 0.02), 0.9, 0),
    "Brass": (None, 1, (0.72, 0.48, 0.18), 0.3, 1), "Straw": (None, 1, (0.78, 0.52, 0.13), 0.95, 0),
    "Clay": (None, 1, (0.62, 0.22, 0.09), 0.85, 0), "Bark": (None, 1, (0.24, 0.13, 0.065), 0.95, 0),
    "BarkTree": (None, 1, (0.22, 0.12, 0.06), 0.95, 0), "Cane": (None, 1, (0.36, 0.19, 0.07), 0.8, 0),
    "VineLeaf": (None, 1, (0.16, 0.36, 0.045), 0.6, 0, "leaf"), "TreeLeaf": (None, 1, (0.1, 0.29, 0.045), 0.6, 0, "leaf"),
    "CypressLeaf": (None, 1, (0.035, 0.17, 0.055), 0.7, 0, "still"), "OliveLeaf": (None, 1, (0.25, 0.36, 0.17), 0.6, 0, "still"),
    "BrambleLeaf": (None, 1, (0.09, 0.23, 0.035), 0.6, 0, "leaf"), "GrassBlade": (None, 1, (0.22, 0.42, 0.06), 0.7, 0, "leaf"),
    "GrassGold": (None, 1, (0.62, 0.46, 0.11), 0.8, 0, "still"), "Lavender": (None, 1, (0.20, 0.10, 0.42), 0.8, 0, "still"),
    "Poppy": (None, 1, (0.62, 0.03, 0.015), 0.6, 0, "still"), "FlowerWhite": (None, 1, (0.85, 0.83, 0.74), 0.6, 0, "still"),
    "Geranium": (None, 1, (0.70, 0.04, 0.08), 0.6, 0, "still"), "GrapeRed": (None, 1, (0.045, 0.015, 0.07), 0.38, 0, "grape"),
    "BottleGlass": (None, 1, (0.015, 0.05, 0.018), 0.08, 0, "glass"), "Label": (None, 1, (0.80, 0.74, 0.60), 0.8, 0),
    "Fabric": (None, 1, (0.55, 0.50, 0.42), 0.95, 0), "Denim": (None, 1, (0.055, 0.085, 0.15), 0.95, 0),
    "Skin": (None, 1, (0.50, 0.28, 0.18), 0.55, 0), "Hair": (None, 1, (0.06, 0.035, 0.02), 0.8, 0),
    "Leather": (None, 1, (0.10, 0.05, 0.025), 0.6, 0), "Wool": (None, 1, (0.66, 0.60, 0.49), 1.0, 0),
    "WoolDark": (None, 1, (0.05, 0.04, 0.035), 0.9, 0), "Solar": (None, 1, (0.01, 0.02, 0.06), 0.12, 0.3),
    "Net": (None, 1, (0.75, 0.75, 0.72), 0.9, 0, "still"), "Ground": (None, 1, (0.19, 0.36, 0.05), 0.95, 0), "Water": (None, 1, (0.02, 0.05, 0.05), 0.04, 0, "water"),
    "Lamp": (None, 1, (1.0, 0.78, 0.45), 0.4, 0, "glow"),
    "GrapeBerry": (None, 1, (0.10, 0.02, 0.12), 0.4, 0), "Dandelion": (None, 1, (0.85, 0.55, 0.03), 0.7, 0, "still"),
    # A few lighter and darker pieces make a toy roof or wall lively.
    "RoofTileB": (None, 1, (0.78, 0.27, 0.09), 0.7, 0), "RoofTileC": (None, 1, (0.53, 0.13, 0.05), 0.7, 0), "WallStone": (None, 1, (0.62, 0.50, 0.34), 0.85, 0),
}

for _file in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "looks_*.py"))):
    for _slot, _look in runpy.run_path(_file)["LOOKS"].items():
        if _slot in LOOKS and LOOKS[_slot] != _look:
            raise ValueError(f"{os.path.basename(_file)}: the slot {_slot} already exists")
        LOOKS[_slot] = _look
