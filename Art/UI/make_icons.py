"""Turns the line icons into white PNG files that the game colours itself.

    npm pack lucide-static   (ISC licence), unpack it, then
    python Art/UI/make_icons.py <package/icons>

Our own icons are the svg files next to this script, in Art/UI/icons.
"""
import os
import re
import sys

import cairosvg

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "Content", "UI", "Icons")
# name in the game: lucide icon
ICONS = {
    "clear": "axe", "plant": "sprout", "water": "droplets", "prune": "scissors", "spray": "spray-can", "harvest": "grape",
    "uproot": "pickaxe", "press": "gauge", "bottle": "bottle-wine", "wine": "wine", "barrel": "barrel", "tractor": "tractor",
    "money": "coins", "crew": "users", "map": "map", "shop": "store", "settings": "settings", "books": "book-open",
    "market": "scale", "sunny": "sun", "cloudy": "cloud", "rain": "cloud-rain", "storm": "cloud-lightning", "frost": "snowflake",
    "heat": "thermometer-sun", "snow": "cloud-snow", "trophy": "trophy", "pause": "pause", "play": "play", "fast": "fast-forward",
    "right": "chevron-right", "left": "chevron-left", "down": "chevron-down", "close": "x", "check": "check", "lock": "lock",
    "mail": "mail", "star": "star", "leaf": "leaf", "hammer": "hammer", "building": "warehouse", "house": "house",
    "calendar": "calendar-days", "save": "save", "folder": "folder-open", "exit": "log-out", "plus": "plus", "minus": "minus",
    "trash": "trash-2", "undo": "undo-2", "arrow": "arrow-right", "info": "info", "warning": "triangle-alert", "bug": "bug",
    "order": "clipboard-list", "land": "land-plot", "clock": "clock", "layers": "layers", "menu": "menu", "up": "trending-up",
    "downtrend": "trending-down", "power": "zap", "person": "user", "hire": "user-plus", "fire": "user-minus", "sound": "volume-2",
    "screen": "monitor", "game": "sliders-horizontal", "hands": "handshake", "target": "crosshair", "auto": "workflow",
    "soil": "mountain", "tank": "cylinder", "quality": "award", "drip": "droplet", "bee": "flower-2", "solar": "solar-panel",
    "loan": "landmark", "basket": "shopping-basket",
}


def convert(path, name):
    svg = open(path, encoding="utf-8").read()
    svg = svg.replace("currentColor", "#ffffff")
    svg = re.sub(r'stroke-width="2"', 'stroke-width="1.75"', svg, count=1)
    cairosvg.svg2png(bytestring=svg.encode(), write_to=os.path.join(OUT, name + ".png"), output_width=96, output_height=96)


os.makedirs(OUT, exist_ok=True)
if len(sys.argv) > 1:
    for name, source in ICONS.items():
        convert(os.path.join(sys.argv[1], source + ".svg"), name)
for f in sorted(os.listdir(os.path.join(HERE, "icons"))):
    if f.endswith(".svg"):
        convert(os.path.join(HERE, "icons", f), f[:-4])
