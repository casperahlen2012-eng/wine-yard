"""Surfaces of the winemaking equipment. See looks.py. T_Eq* comes from equipment/textures.py and labels.py.

With a photo, roughness multiplies its _M map (0.87 leaves it as it is) and metallic only switches the map on.
Tools/Unreal/equipment_setup.py gives EqLabels a material with cut-out edges.
"""

LOOKS = {
    # Wood
    "EqOakOld": ("EqOakOld", 0.6, (1.0, 0.93, 0.84), 1.4, 0), "EqOakWorn": ("EqOakWorn", 0.8, (1.0, 0.95, 0.9), 0.8, 0),
    "EqOakWine": ("EqOakWorn", 0.8, (0.55, 0.26, 0.30), 0.55, 0), "EqOakNew": ("Wood", 1.2, (1.0, 0.88, 0.72), 1.0, 0),
    "EqOakToast": ("Wood", 1.2, (0.22, 0.15, 0.11), 1.3, 0), "EqPine": ("EqPine", 0.6, (1.0, 0.95, 0.82), 0.87, 0),
    # Metal
    "EqRustHeavy": ("EqRustHeavy", 0.7, (0.62, 0.55, 0.52), 1.0, 0.2), "EqRustLight": ("EqRustLight", 0.7, (0.60, 0.56, 0.54), 1.0, 0.5),
    "EqCastIron": ("EqCastIron", 0.8, (1, 1, 1), 1.25, 1), "EqSteel": ("EqSteel", 0.7, (1.0, 1.0, 0.99), 0.62, 1),
    "EqSteelMatt": ("EqSteel", 0.7, (0.88, 0.88, 0.87), 0.95, 1), "EqGalvanised": ("EqGalvanised", 0.6, (2.1, 2.15, 2.2), 1.3, 1),
    "EqBrass": ("EqBrass", 0.4, (0.95, 0.88, 0.75), 1.75, 1), "EqBrassOld": ("EqCopperOld", 0.5, (1.5, 1.25, 0.75), 1.0, 1),
    "EqCopper": ("EqCopperOld", 0.5, (1.6, 1.25, 1.1), 0.77, 1),
    # Paint and plastic
    "EqPaintRedOld": ("EqPaintOld", 0.9, (0.42, 0.075, 0.06), 1.4, 0), "EqPaintGreenOld": ("EqPaintOld", 0.9, (0.10, 0.22, 0.14), 1.4, 0),
    "EqPaintRed": ("EqPaintNew", 0.6, (0.55, 0.045, 0.045), 0.9, 0), "EqPaintBurgundy": ("EqPaintNew", 0.6, (0.30, 0.03, 0.06), 0.9, 0),
    "EqPaintGreen": ("EqPaintNew", 0.6, (0.05, 0.20, 0.11), 0.9, 0), "EqPaintBlue": ("EqPaintNew", 0.6, (0.05, 0.16, 0.42), 0.9, 0),
    "EqPaintGrey": ("EqPaintNew", 0.6, (0.75, 0.77, 0.78), 0.9, 0), "EqPaintDark": ("EqPaintNew", 0.6, (0.07, 0.075, 0.08), 0.9, 0),
    "EqPaintYellow": ("EqPaintNew", 0.6, (1.25, 0.72, 0.03), 0.9, 0), "EqPlasticRed": ("EqPaintNew", 0.6, (0.75, 0.06, 0.05), 1.2, 0),
    "EqPlasticGrey": ("EqPaintNew", 0.6, (0.85, 0.86, 0.86), 1.2, 0), "EqPlasticWhite": ("EqPaintNew", 0.6, (1.9, 1.88, 1.8), 1.2, 0),
    "EqPlasticBlack": ("EqPaintNew", 0.6, (0.05, 0.05, 0.05), 1.2, 0),
    "EqRubber": ("EqRubber", 0.25, (1, 1, 1), 1.2, 0), "EqHoseRed": ("EqRubber", 0.25, (6.0, 0.55, 0.45), 0.75, 0),
    # Other
    "EqConcrete": ("Stone", 1.6, (0.62, 0.65, 0.66), 1.1, 0), "EqCardboard": ("EqCardboard", 0.6, (0.85, 0.85, 0.85), 1.1, 0),
    "EqCork": ("EqCork", 0.12, (0.95, 1.5, 1.2), 1.1, 0), "EqLabels": ("T_EqLabels.png", 1, (1, 1, 1), 0.7, 0, "still"),
    "EqGlassGreen": (None, 1, (0.012, 0.030, 0.010), 0.06, 0), "EqGlassAntique": (None, 1, (0.030, 0.034, 0.010), 0.09, 0),
    "EqGlassGolden": (None, 1, (0.14, 0.115, 0.022), 0.06, 0), "EqGlassDusty": (None, 1, (0.055, 0.053, 0.038), 0.7, 0),
    "EqGlassPale": (None, 1, (0.34, 0.42, 0.40), 0.05, 0), "EqWineRed": (None, 1, (0.060, 0.003, 0.010), 0.08, 0),
    "EqWineWhite": (None, 1, (0.62, 0.44, 0.12), 0.08, 0), "EqMust": (None, 1, (0.085, 0.010, 0.028), 0.30, 0),
    "EqGrapeRed": (None, 1, (0.030, 0.012, 0.034), 0.45, 0), "EqGrapeWhite": (None, 1, (0.36, 0.42, 0.09), 0.38, 0),
    "EqLeaf": (None, 1, (0.075, 0.14, 0.028), 0.6, 0), "EqLeafDry": (None, 1, (0.22, 0.11, 0.04), 0.8, 0),
    "EqMoss": (None, 1, (0.055, 0.075, 0.018), 0.95, 0),
    "EqFoilBlack": (None, 1, (0.025, 0.022, 0.025), 0.38, 0.6), "EqFoilBurgundy": (None, 1, (0.16, 0.012, 0.030), 0.35, 0.6),
    "EqFoilGold": (None, 1, (0.60, 0.42, 0.14), 0.32, 1), "EqFoilGreen": (None, 1, (0.035, 0.10, 0.05), 0.35, 0.6),
    "EqWax": (None, 1, (0.25, 0.012, 0.018), 0.35, 0), "EqScreen": (None, 1, (0.02, 0.10, 0.13), 0.12, 0),
    "EqLampGreen": (None, 1, (0.05, 0.75, 0.15), 0.3, 0), "EqLampAmber": (None, 1, (1.0, 0.42, 0.02), 0.3, 0),
    "EqLampRed": (None, 1, (0.85, 0.03, 0.02), 0.3, 0),
}
