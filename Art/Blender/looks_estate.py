"""Extra material slots of the estate buildings and the yard. Same layout as looks.py."""
LOOKS = {
    # Roof tiles in the shades of an old roof. estate_parts.weathered() spreads them over RoofTile.
    "RoofPale": ("Clay", 1.4, (1.0, 0.76, 0.56), 0.88, 0), "RoofRed": ("Clay", 1.4, (0.86, 0.46, 0.31), 0.85, 0),
    "RoofBrown": ("Clay", 1.4, (0.58, 0.40, 0.30), 0.9, 0), "RoofGrey": ("Stone", 0.9, (0.62, 0.55, 0.45), 0.95, 0),
    "RoofMoss": ("Stone", 0.7, (0.36, 0.36, 0.17), 1.0, 0),
    "FacadeCream": ("Stone", 2.6, (1.0, 0.88, 0.66), 0.92, 0), "FacadeRose": ("Stone", 2.6, (1.0, 0.76, 0.56), 0.92, 0),
    "ShutterBlue": (None, 1, (0.17, 0.25, 0.30), 0.6, 0), "ShutterWine": (None, 1, (0.17, 0.028, 0.024), 0.5, 0),
    # The wood photo is warm; this colour takes the orange out, as sun and rain do.
    "WoodSilver": ("Wood", 1.2, (0.44, 0.66, 1.0), 0.9, 0),
    "ZincRoof": (None, 1, (0.33, 0.36, 0.38), 0.45, 0.85), "SteelDull": (None, 1, (0.40, 0.41, 0.42), 0.42, 0.9),
    "IvyDark": (None, 1, (0.028, 0.065, 0.018), 0.45, 0, "still"), "IvyLight": (None, 1, (0.075, 0.135, 0.030), 0.5, 0, "still"),
    "Canvas": (None, 1, (0.80, 0.74, 0.62), 0.95, 0, "still"), "Linen": (None, 1, (0.84, 0.83, 0.80), 0.95, 0, "still"),
    "HiveYellow": (None, 1, (0.62, 0.38, 0.10), 0.6, 0), "HiveBlue": (None, 1, (0.22, 0.34, 0.42), 0.6, 0),
    "HiveWhite": (None, 1, (0.72, 0.68, 0.58), 0.6, 0), "HiveGreen": (None, 1, (0.25, 0.32, 0.18), 0.6, 0),
    "Lead": (None, 1, (0.20, 0.21, 0.23), 0.6, 0.5), "Mortar": ("Stone", 1.2, (0.74, 0.68, 0.58), 0.95, 0),
    "Lettering": (None, 1, (0.085, 0.06, 0.045), 0.7, 0), "Wax": (None, 1, (0.78, 0.68, 0.44), 0.5, 0),
}
