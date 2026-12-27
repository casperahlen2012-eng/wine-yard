"""Draws T_EqLabels.png: wine labels for every grape, and the stamps on crates, boxes and machines.

Usage: python3 labels.py   (needs Pillow; fetches the open source fonts from Google Fonts)
The see-through parts are cut out. CELLS says where every picture is, as left, bottom, right, top from 0 to 1.
"""
import math
import os
import random
import subprocess
import tempfile

SIZE = 2048
W, H = 512, 640
NAMES = ["Merlot", "PinotNoir", "Cabernet", "Syrah", "Chardonnay", "Sauvignon", "Mamie", "MamieOld"]


def cell(x, y, w, h):
    return (x / SIZE, 1 - (y + h) / SIZE, (x + w) / SIZE, 1 - y / SIZE)


CELLS = {n: cell(i % 4 * W + 4, i // 4 * H + 4, W - 8, H - 8) for i, n in enumerate(NAMES)}
CELLS |= {"Crate": cell(0, 1280, 1024, 384), "Carton": cell(1024, 1280, 1024, 384), "Barrel": cell(0, 1664, 512, 384),
          "Panel": cell(512, 1664, 512, 384), "Warning": cell(1024, 1664, 384, 384), "Plate": cell(1408, 1664, 640, 384)}

if __name__ == "__main__":
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

    FONTS = {"title": ("ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf", 700), "script": ("ofl/greatvibes/GreatVibes-Regular.ttf", None),
             "caps": ("ofl/cormorantsc/CormorantSC-SemiBold.ttf", None), "hand": ("ofl/caveat/Caveat%5Bwght%5D.ttf", 700)}
    cache = os.path.join(tempfile.gettempdir(), "wineyard_fonts")
    os.makedirs(cache, exist_ok=True)

    def font(kind, size):
        path, weight = FONTS[kind]
        local = os.path.join(cache, kind + ".ttf")
        if not os.path.exists(local):
            subprocess.run(["curl", "-fsSL", "-o", local, "https://raw.githubusercontent.com/google/fonts/main/" + path], check=True)
        f = ImageFont.truetype(local, size)
        if weight:
            f.set_variation_by_axes([weight])
        return f

    def centred(d, y, text, f, fill, width=W, spacing=0):
        total = sum(d.textlength(c, f) for c in text) + spacing * (len(text) - 1) if spacing else d.textlength(text, f)
        x = (width - total) / 2
        if spacing:
            for c in text:
                d.text((x, y), c, font=f, fill=fill)
                x += d.textlength(c, f) + spacing
        else:
            d.text((x, y), text, font=f, fill=fill)

    def paper(w, h, colour, rng, age=0.0):
        noise = Image.effect_noise((w, h), 14).filter(ImageFilter.GaussianBlur(0.8))
        im = ImageChops.multiply(Image.new("RGB", (w, h), colour), Image.merge("RGB", [noise.point(lambda v: min(255, 243 + (v - 128) // 3))] * 3))
        if age:
            spots = Image.new("L", (w, h), 255)
            d = ImageDraw.Draw(spots)
            for _ in range(60):
                x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(4, 60)
                d.ellipse((x - r, y - r, x + r, y + r), fill=int(rng.uniform(190, 245)))
            d.rectangle((0, 0, w - 1, h - 1), outline=150, width=16)
            spots = spots.filter(ImageFilter.GaussianBlur(14))
            im = ImageChops.multiply(im, Image.merge("RGB", (spots.point(lambda v: 200 + v * 55 // 255), spots.point(lambda v: 150 + v * 105 // 255), spots.point(lambda v: 90 + v * 165 // 255))))
        return im

    def engraving(w, h, ink, rng, kind):
        """The house on its hill with rows of vines, drawn with fine lines like an old engraving."""
        s = 3
        im = Image.new("L", (w * s, h * s), 0)
        d = ImageDraw.Draw(im)
        W2, H2 = w * s, h * s
        def line(p, q, k=2):
            d.line((*p, *q), fill=255, width=k)
        base = H2 * 0.62
        if kind == 0:                                               # the house
            x0, x1, top = W2 * 0.27, W2 * 0.73, H2 * 0.34
            d.rectangle((x0, top, x1, base), outline=255, width=4)
            d.polygon([(x0 - 14, top), (x0 + 50, H2 * 0.16), (x1 - 50, H2 * 0.16), (x1 + 14, top)], outline=255, width=4)
            for i in range(14):
                y = H2 * 0.16 + (top - H2 * 0.16) * i / 14
                k = 64 * i / 14
                line((x0 + 50 - k, y), (x1 - 50 + k, y), 2)
            for c in (0.36, 0.62):
                d.rectangle((W2 * c, H2 * 0.08, W2 * c + 26, H2 * 0.18), fill=0, outline=255, width=4)
            for r in range(2):
                for c in range(7):
                    cx = x0 + (x1 - x0) * (c + 0.5) / 7
                    cy = top + (base - top) * (0.28 + 0.46 * r)
                    if r == 1 and c == 3:
                        d.rectangle((cx - 15, cy - 14, cx + 15, base), fill=255)
                        continue
                    d.rectangle((cx - 9, cy - 20, cx + 9, cy + 18), fill=255)
                    d.rectangle((cx - 19, cy - 20, cx - 12, cy + 18), outline=255, width=2)
                    d.rectangle((cx + 12, cy - 20, cx + 19, cy + 18), outline=255, width=2)
            for side in (0.12, 0.17, 0.83, 0.89):                   # cypresses
                x, t = W2 * side, H2 * rng.uniform(0.18, 0.3)
                for i in range(26):
                    y = t + (base - t) * i / 26
                    k = 24 * math.sin(math.pi * min(i / 26 * 0.9 + 0.08, 1)) * rng.uniform(0.8, 1.1)
                    line((x - k, y + 8), (x + k, y), 3)
        elif kind == 1:                                             # a bunch of grapes
            cx, cy, r = W2 / 2, H2 * 0.36, W2 * 0.034
            for row, n in enumerate((5, 6, 5, 4, 3, 2, 1)):
                for i in range(n):
                    x, y = cx + (i - (n - 1) / 2) * r * 1.85 + rng.uniform(-3, 3), cy + row * r * 1.55
                    d.ellipse((x - r, y - r, x + r, y + r), fill=0, outline=255, width=4)
                    for k in range(5):
                        d.arc((x - r + k * 7, y - r + k * 7, x + r - k * 2, y + r - k * 2), 10, 110 - k * 8, fill=255, width=2)
            line((cx, cy - r), (cx + 14, H2 * 0.10), 8)
            for side in (-1, 1):
                pts = [(0, 0), (0.5, -0.5), (0.8, -0.35), (1.15, -0.55), (1.2, -0.1), (1.6, 0.05), (1.2, 0.3), (1.2, 0.62), (0.75, 0.45), (0.4, 0.6), (0, 0)]
                k = W2 * 0.17
                poly = [(cx + side * (10 + x * k), H2 * 0.24 + y * k) for x, y in pts]
                d.polygon(poly, fill=0, outline=255, width=4)
                for p in poly[1:-1]:
                    line(poly[0], ((p[0] + poly[0][0] * 0.15) / 1.15, (p[1] + poly[0][1] * 0.15) / 1.15), 2)
        else:                                                       # hills and an old press
            for j in range(9):
                pts = [(x, H2 * (0.50 - 0.05 * j / 3) + math.sin(x / W2 * 5 + j * 0.5) * H2 * 0.06 + j * 9) for x in range(0, W2, 12)]
                d.line(pts, fill=255, width=2)
            cx = W2 / 2
            d.rectangle((cx - 95, H2 * 0.30, cx + 95, base), fill=0)
            for i in range(11):
                x = cx - 90 + i * 18
                d.rectangle((x - 6, H2 * 0.32, x + 6, base - 10), outline=255, width=3)
            for y in (0.36, 0.47, 0.56):
                d.rectangle((cx - 98, H2 * y, cx + 98, H2 * y + 9), fill=255)
            d.rectangle((cx - 8, H2 * 0.08, cx + 8, H2 * 0.32), fill=255)
            line((cx - 150, H2 * 0.13), (cx + 150, H2 * 0.13), 10)
            d.rectangle((cx - 115, base - 10, cx + 115, base + 8), fill=255)
        for i in range(19):                                         # vine rows running to the front
            x = (i - 9) / 9
            line((W2 * (0.5 + x * 0.32), base + 14), (W2 * (0.5 + x * 1.1), H2), 3)
        for j in range(16):
            y = base + 14 + (H2 - base) * (j / 16) ** 1.6
            for i in range(60):
                x = rng.uniform(0, W2)
                line((x, y), (x + rng.uniform(6, 20), y - rng.uniform(2, 10)), 2)
        fade = Image.new("L", (W2, H2), 0)
        ImageDraw.Draw(fade).ellipse((-W2 * 0.02, -H2 * 0.25, W2 * 1.02, H2 * 1.0), fill=255)
        mask = ImageChops.multiply(im, fade.filter(ImageFilter.GaussianBlur(30))).resize((w, h), Image.LANCZOS)
        return Image.new("RGB", (w, h), ink), mask

    def label(name, title, sub, back, ink, accent, kind, year, old=False):
        rng = random.Random(name)
        im = paper(W, H, back, rng, 1.0 if old else 0.0)
        d = ImageDraw.Draw(im)
        d.rectangle((18, 18, W - 19, H - 19), outline=accent, width=4)
        d.rectangle((27, 27, W - 28, H - 28), outline=accent, width=1)
        pic, mask = engraving(440, 250, ink, rng, kind)
        im.paste(pic, (36, 44), mask)
        centred(d, 292, "Clos de Mamie", font("script", 78), accent)
        d.line((120, 392, W - 120, 392), fill=accent, width=2)
        d.regular_polygon((W // 2, 392, 8), 4, fill=accent)
        size = 58
        while font("title", size).getlength(title) > W - 90:
            size -= 2
        centred(d, 402, title, font("title", size), ink)
        centred(d, 482, sub, font("caps", 29), ink, spacing=1)
        centred(d, 522, str(year) if old else "75 cl  ·  13 % vol", font("title", 38 if old else 27), accent, spacing=8 if old else 1)
        centred(d, 578, "MIS EN BOUTEILLE AU DOMAINE", font("caps", 20), ink, spacing=2)
        if old:                                                     # torn corner and damp edge
            hole = Image.new("L", (W, H), 255)
            q = ImageDraw.Draw(hole)
            q.polygon([(W, H), (W, H - 150), (W - 40, H - 120), (W - 55, H - 70), (W - 110, H - 45), (W - 130, H)], fill=0)
            q.polygon([(0, 0), (75, 0), (50, 22), (30, 30), (18, 62), (0, 80)], fill=0)
            im.putalpha(hole)
        return im.convert("RGBA")

    cream, white, night = (246, 239, 220), (250, 248, 242), (34, 28, 34)
    designs = [
        ("Merlot", "Merlot", "Rouge de France", cream, (52, 28, 30), (122, 24, 40), 0, 2024, False),
        ("PinotNoir", "Pinot Noir", "Cuvée des Collines", white, (30, 30, 34), (150, 116, 52), 1, 2024, False),
        ("Cabernet", "Cabernet Sauvignon", "Élevé en fût de chêne", night, (232, 220, 190), (196, 156, 80), 0, 2024, False),
        ("Syrah", "Syrah", "Vieilles pierres", (232, 216, 196), (60, 22, 40), (104, 30, 72), 2, 2024, False),
        ("Chardonnay", "Chardonnay", "Blanc de terroir", white, (50, 62, 44), (166, 130, 48), 1, 2024, False),
        ("Sauvignon", "Sauvignon Blanc", "Blanc sec", (236, 243, 232), (30, 66, 52), (60, 118, 84), 0, 2024, False),
        ("Mamie", "Vigne de Mamie", "Le cépage oublié", (240, 226, 208), (72, 34, 30), (158, 40, 48), 2, 2024, False),
        ("MamieOld", "Vigne de Mamie", "Réserve de famille", (232, 214, 172), (74, 52, 36), (120, 52, 40), 0, 1987, True),
    ]
    sheet = Image.new("RGBA", (SIZE, SIZE), (128, 110, 90, 0))
    for i, design in enumerate(designs):
        sheet.paste(label(*design), (i % 4 * W, i // 4 * H))

    def stamp(w, h, ink, draw, wear=0.0):
        """Ink that is burnt or printed on a surface: only the ink stays."""
        mask = Image.new("L", (w, h), 0)
        draw(ImageDraw.Draw(mask))
        if wear:
            rough = Image.effect_noise((w, h), 90).filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: 255 if v > 128 - 60 * (1 - wear) + 12 else 0)
            mask = ImageChops.multiply(mask, rough)
        im = Image.new("RGBA", (w, h), (*ink, 0))
        im.putalpha(mask)
        return im

    def crate(d):
        d.rectangle((14, 14, 1009, 369), outline=255, width=9)
        centred(d, 24, "CLOS DE MAMIE", font("title", 104), 255, 1024, 6)
        centred(d, 176, "Grand Vin de France", font("script", 92), 255, 1024)
        centred(d, 294, "12 BOUTEILLES  ·  PRODUIT DE FRANCE", font("caps", 44), 255, 1024, 3)

    def barrel(d):
        d.ellipse((66, 6, 446, 378), outline=255, width=9)
        d.ellipse((86, 26, 426, 358), outline=255, width=4)
        centred(d, 74, "Clos de", font("script", 66), 255, 512)
        centred(d, 138, "MAMIE", font("title", 74), 255, 512, 6)
        d.line((140, 246, 372, 246), fill=255, width=4)
        centred(d, 254, "CHÊNE · 225 L", font("caps", 38), 255, 512, 2)

    sheet.paste(stamp(1024, 384, (38, 22, 14), crate, 0.35), (0, 1280))
    sheet.paste(stamp(1024, 384, (84, 18, 30), crate, 0.05), (1024, 1280))
    sheet.paste(stamp(512, 384, (30, 17, 11), barrel, 0.3), (0, 1664))

    panel = Image.new("RGBA", (512, 384), (30, 34, 38, 255))        # touch screen with the state of the machine
    d = ImageDraw.Draw(panel)
    d.rectangle((8, 8, 503, 375), fill=(10, 34, 48))
    d.rectangle((8, 8, 503, 62), fill=(24, 92, 120))
    d.text((24, 12), "PRESSURAGE", font=font("title", 36), fill=(235, 245, 250))
    d.line([(24 + i * 6, 220 - 90 * abs(math.sin(i / 8)) * (0.5 + i / 90)) for i in range(48)], fill=(110, 230, 150), width=5)
    for i, (t, c) in enumerate((("1.4 bar", (250, 190, 60)), ("16 °C", (120, 210, 250)), ("82 %", (120, 235, 150)))):
        d.rounded_rectangle((334, 80 + i * 66, 490, 138 + i * 66), 8, outline=c, width=3)
        d.text((350, 86 + i * 66), t, font=font("title", 34), fill=c)
    for i, c in enumerate(((60, 190, 90), (220, 170, 40), (200, 50, 45))):
        d.rounded_rectangle((24 + i * 156, 300, 164 + i * 156, 360), 10, fill=c)
    sheet.paste(panel, (512, 1664))

    warn = Image.new("RGBA", (384, 384), (0, 0, 0, 0))
    d = ImageDraw.Draw(warn)
    d.polygon([(192, 18), (372, 350), (12, 350)], fill=(20, 20, 20, 255))
    d.polygon([(192, 52), (344, 334), (40, 334)], fill=(245, 190, 20, 255))
    d.polygon([(200, 120), (150, 230), (190, 230), (172, 316), (238, 200), (198, 200), (226, 120)], fill=(20, 20, 20, 255))
    sheet.paste(warn, (1024, 1664))

    plate = Image.new("RGBA", (640, 384), (150, 118, 62, 255))      # cast maker's plate on the old machines
    d = ImageDraw.Draw(plate)
    d.rectangle((14, 14, 625, 369), outline=(66, 44, 22), width=8)
    centred(d, 36, "MORINEAU & FILS", font("title", 56), (56, 36, 18), 640, 2)
    centred(d, 142, "Constructeurs", font("script", 78), (56, 36, 18), 640)
    centred(d, 258, "ANGERS · 1926 · N° 418", font("caps", 48), (56, 36, 18), 640, 2)
    sheet.paste(plate, (1408, 1664))

    out = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../Textures/T_EqLabels.png"))
    sheet.save(out, optimize=True)
    print("ok", out)
