"""Surfaces of the winemaking equipment. See looks.py.

Plain warm colours without photos, for the cute miniature style. Wood has three shades; the kit gives every board one.
Only the labels are a picture. Tools/Unreal/equipment_setup.py gives EqLabels a material with cut-out edges.
"""


def plain(colour, rough=0.75, metal=0):
    return None, 1, colour, rough, metal


LOOKS = {
    # Wood
    "EqOakOld": plain((0.235, 0.170, 0.115), 0.9), "EqOakOld2": plain((0.285, 0.215, 0.150), 0.9), "EqOakOld3": plain((0.190, 0.135, 0.092), 0.9),
    "EqOakWorn": plain((0.200, 0.085, 0.035)), "EqOakWorn2": plain((0.245, 0.108, 0.046)), "EqOakWorn3": plain((0.165, 0.068, 0.028)),
    "EqOakNew": plain((0.560, 0.270, 0.085)), "EqOakNew2": plain((0.640, 0.330, 0.115)), "EqOakNew3": plain((0.480, 0.220, 0.066)),
    "EqPine": plain((0.660, 0.420, 0.180)), "EqPine2": plain((0.730, 0.490, 0.230)), "EqPine3": plain((0.590, 0.360, 0.145)),
    "EqOakWine": plain((0.150, 0.030, 0.040), 0.6),
    # Metal
    "EqRustHeavy": plain((0.300, 0.095, 0.035), 0.85), "EqRustLight": plain((0.330, 0.170, 0.095), 0.75, 0.2),
    "EqCastIron": plain((0.060, 0.065, 0.075), 0.5, 0.3), "EqSteel": plain((0.560, 0.620, 0.660), 0.30, 0.55),
    "EqSteelMatt": plain((0.400, 0.450, 0.490), 0.45, 0.45), "EqGalvanised": plain((0.200, 0.225, 0.255), 0.5, 0.4),
    "EqBrass": plain((0.850, 0.520, 0.120), 0.3, 0.6), "EqBrassOld": plain((0.420, 0.250, 0.075), 0.5, 0.5), "EqCopper": plain((0.720, 0.260, 0.110), 0.32, 0.6),
    # Paint and plastic
    "EqPaintRedOld": plain((0.380, 0.065, 0.040), 0.8), "EqPaintGreenOld": plain((0.105, 0.200, 0.110), 0.8),
    "EqPaintRed": plain((0.560, 0.045, 0.040), 0.4), "EqPaintBurgundy": plain((0.320, 0.026, 0.055), 0.4), "EqPaintGreen": plain((0.055, 0.215, 0.105), 0.4),
    "EqPaintBlue": plain((0.055, 0.210, 0.430), 0.4), "EqPaintGrey": plain((0.700, 0.660, 0.560), 0.5), "EqPaintDark": plain((0.065, 0.070, 0.085), 0.5),
    "EqPaintYellow": plain((0.850, 0.430, 0.030), 0.45), "EqPlasticRed": plain((0.640, 0.060, 0.040), 0.55), "EqPlasticGrey": plain((0.450, 0.470, 0.480), 0.6),
    "EqPlasticWhite": plain((0.860, 0.820, 0.730), 0.6), "EqPlasticBlack": plain((0.040, 0.042, 0.050), 0.6),
    "EqRubber": plain((0.045, 0.045, 0.055), 0.85), "EqHoseRed": plain((0.430, 0.040, 0.045), 0.6),
    # Other
    "EqConcrete": plain((0.560, 0.520, 0.440), 0.9), "EqCardboard": plain((0.560, 0.350, 0.170), 0.9), "EqCork": plain((0.620, 0.370, 0.180), 0.9),
    "EqLabels": ("T_EqLabels.png", 1, (1, 1, 1), 0.75, 0, "still"),
    "EqGlassGreen": plain((0.020, 0.095, 0.035), 0.12), "EqGlassAntique": plain((0.065, 0.090, 0.018), 0.14), "EqGlassGolden": plain((0.420, 0.340, 0.060), 0.12),
    "EqGlassDusty": plain((0.110, 0.115, 0.080), 0.7), "EqGlassPale": plain((0.480, 0.640, 0.640), 0.1),
    "EqWineRed": plain((0.200, 0.010, 0.035), 0.12), "EqWineWhite": plain((0.780, 0.540, 0.140), 0.12), "EqMust": plain((0.150, 0.016, 0.055), 0.35),
    "EqGrapeRed": plain((0.115, 0.022, 0.130), 0.35), "EqGrapeWhite": plain((0.420, 0.520, 0.090), 0.35),
    "EqLeaf": plain((0.120, 0.300, 0.035)), "EqLeafDry": plain((0.420, 0.170, 0.040), 0.85), "EqMoss": plain((0.140, 0.230, 0.035), 0.95),
    "EqFoilBlack": plain((0.030, 0.028, 0.035), 0.4), "EqFoilBurgundy": plain((0.280, 0.018, 0.045), 0.35), "EqFoilGold": plain((0.800, 0.500, 0.120), 0.3, 0.6),
    "EqFoilGreen": plain((0.040, 0.180, 0.080), 0.35), "EqWax": plain((0.450, 0.025, 0.025), 0.4),
    "EqScreen": plain((0.030, 0.200, 0.250), 0.2), "EqLampGreen": plain((0.060, 0.700, 0.150), 0.3), "EqLampAmber": plain((1.0, 0.420, 0.030), 0.3), "EqLampRed": plain((0.850, 0.040, 0.030), 0.3),
}
