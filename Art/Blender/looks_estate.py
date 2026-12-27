"""Material slots of the estate buildings: flat, warm colours. Same layout as looks.py."""
def _c(r, g, b, rough=0.85, metal=0, *kind):
    """Colour as you would pick it on the screen (0-255), stored linear."""
    f = lambda v: round((v / 255 / 12.92) if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4, 4)
    return (None, 1, (f(r), f(g), f(b)), rough, metal, *kind)

LOOKS = {
    # Roofs: three shades each, mixed tile by tile
    "RoofHoneyA": _c(232, 158, 62), "RoofHoneyB": _c(218, 140, 50), "RoofHoneyC": _c(242, 176, 84),
    "RoofClayA": _c(212, 102, 62), "RoofClayB": _c(194, 86, 52), "RoofClayC": _c(226, 122, 78),
    "RoofPlumA": _c(122, 98, 138), "RoofPlumB": _c(106, 84, 122), "RoofPlumC": _c(140, 116, 154),
    "RoofRoseA": _c(204, 92, 92), "RoofRoseB": _c(186, 78, 82), "RoofRoseC": _c(220, 114, 108),
    "RoofMossA": _c(112, 132, 86), "RoofMossB": _c(96, 116, 74), "RoofMossC": _c(130, 148, 100),
    "RoofSlateA": _c(98, 126, 142), "RoofSlateB": _c(84, 110, 128), "RoofSlateC": _c(116, 144, 158),
    # Walls and trim
    "WallCream": _c(250, 234, 202), "WallPeach": _c(246, 208, 172), "WallWhite": _c(248, 244, 232), "WallBarn": _c(188, 66, 54), "WallBarnDark": _c(166, 54, 46),
    "StoneA": _c(206, 196, 178), "StoneB": _c(186, 174, 156), "StoneC": _c(222, 212, 192), "StoneDark": _c(142, 134, 126),
    "TimberA": _c(150, 98, 62), "TimberB": _c(132, 84, 52), "TimberLight": _c(206, 156, 102), "TimberPale": _c(226, 190, 140), "TimberDark": _c(96, 62, 44),
    "TrimWhite": _c(255, 250, 238, 0.7), "DoorTeal": _c(74, 146, 144, 0.65), "DoorWine": _c(150, 44, 70, 0.65), "DoorBlue": _c(88, 136, 182, 0.65), "DoorGreen": _c(98, 148, 86, 0.65),
    "WindowWarm": _c(255, 206, 120, 0.3, 0, "glow"), "WindowDay": _c(116, 168, 190, 0.12), "Dark": _c(58, 44, 42, 0.95),
    # Things
    "MetalLight": _c(204, 212, 218, 0.28, 0.6), "MetalDark": _c(78, 80, 90, 0.5, 0.3), "Copper": _c(214, 132, 84, 0.3, 0.7), "Gold": _c(240, 190, 80, 0.35, 0.5),
    "ClothCream": _c(250, 240, 218, 0.95), "ClothRed": _c(214, 80, 76, 0.95), "ClothBlue": _c(126, 170, 204, 0.95), "Rope": _c(212, 180, 128, 0.95),
    "Pot": _c(214, 120, 80), "Earth": _c(116, 78, 56, 0.95), "HayA": _c(240, 202, 104, 0.95), "HayB": _c(226, 184, 86, 0.95),
    "HiveYellow": _c(246, 200, 92), "HiveBlue": _c(140, 186, 206), "HiveWhite": _c(250, 244, 226), "HiveGreen": _c(156, 190, 136), "HivePink": _c(238, 168, 160),
    "GrassCute": _c(142, 190, 92, 0.95), "BushA": _c(104, 158, 74, 0.8, 0, "still"), "BushB": _c(86, 138, 64, 0.8, 0, "still"), "BushC": _c(128, 178, 86, 0.8, 0, "still"), "VineA": _c(122, 172, 72, 0.75, 0, "leaf"), "VineB": _c(98, 148, 62, 0.75, 0, "leaf"),
    "PetalPink": _c(246, 150, 176, 0.7, 0, "still"), "PetalRed": _c(230, 82, 78, 0.7, 0, "still"), "PetalWhite": _c(255, 250, 240, 0.7, 0, "still"), "PetalPurple": _c(168, 132, 212, 0.7, 0, "still"), "PetalYellow": _c(252, 212, 92, 0.7, 0, "still"),
    "GrapeCute": _c(124, 62, 130, 0.35), "WineCute": _c(136, 26, 62, 0.15), "SolarCute": _c(52, 84, 146, 0.15), "WaterCute": _c(92, 178, 204, 0.08),
    "PaneCute": _c(190, 226, 226, 0.08, 0, "glass"), "PaperCute": _c(250, 238, 206, 0.95), "CatOrange": _c(236, 158, 82, 0.95), "Rubber2": _c(60, 58, 66, 0.9),
    "RoomBackdrop": _c(74, 104, 112, 0.95),
    # Preview only: the ground belongs to the landscape
    "PreviewGrass": _c(132, 184, 84, 0.95), "PreviewSide": _c(150, 112, 80, 0.95),
}
