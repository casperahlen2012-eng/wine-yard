"""The four presses: Upgrade::Press level 0 to 3."""
import math

from kit import Model
from labels import CELLS


def pi2(i, n):
    return i * 2 * math.pi / n


def leaf_litter(m, rng, count, spread, z=0.004, mat="LeafDry"):
    for _ in range(count):
        a, r = rng.uniform(0, 6.28), rng.uniform(*spread)
        m.leaf((r * math.cos(a), r * math.sin(a), z), rng.uniform(0.04, 0.08), mat)


def tub(m, r, h, wood, iron, wine=True, segs=40):
    """Half barrel that catches the juice."""
    wall = lambda z: r * (0.88 + 0.12 * z / h)
    m.staves(wall, 0, h, 18, wood, wood, thick=0.02, steps=3)
    m.disc_boards(r * 0.86, 5, 0.018, wood, (0, 0, 0.04))
    for z in (0.18, 0.78):
        m.hoop(wall, h * z, 0.028, iron, segs=segs)
    if wine:
        m.lathe([(r * 0.93, h * 0.55), (0, h * 0.55)], "WineRed", 24)


def basket_press(name, old):
    """Vineyard basket press with a ratchet head, about 1920."""
    m = Model(name, 11 if old else 12)
    wood, iron, steel = ("OakOld", "RustHeavy", "RustLight") if old else ("OakNew", "PaintGreen", "SteelMatt")
    brass = "BrassOld" if old else "Brass"
    # three cast legs under a pan with a pouring lip
    for i in range(3):
        a = 90 + i * 120
        with m.at(rot=(0, 0, a)):
            leg = [(0.30, 0.36), (0.30, 0.28), (0.44, 0.19), (0.52, 0.03), (0.52, 0), (0.66, 0), (0.66, 0.03), (0.60, 0.08), (0.55, 0.26), (0.56, 0.36)]
            m.extrude(leg, 0.045, iron, 0.006, rot=(90, 0, 0), smooth=50)
            m.box((0.14, 0.13, 0.022), (0.59, 0, 0.011), iron)
            m.bolt((0.62, 0.04, 0.022), r=0.010, mat=steel)
            m.bolt((0.62, -0.04, 0.022), r=0.010, mat=steel)
    m.lathe([(0, 0.33), (0.50, 0.33, 0.02), (0.575, 0.36, 0.02), (0.585, 0.455, 0.008), (0.56, 0.455, 0.008), (0.545, 0.39, 0.03), (0.10, 0.372), (0, 0.372)], iron, 56)
    if not old:
        m.lathe([(0.545, 0.396), (0.09, 0.396)], "WineRed", 40)
    lip = [(-0.055, 0.075), (-0.055, 0), (0.055, 0), (0.055, 0.075), (0.043, 0.075), (0.043, 0.012), (-0.043, 0.012), (-0.043, 0.075)]
    m.extrude(lip, 0.22, iron, 0.002, (0, -0.65, 0.372), (96, 0, 0), smooth=5)
    # basket of slats, in two halves that open on hinge pins
    count, gone, broken = 34, (6, 21) if old else (), 27 if old else -1
    for i in range(count):
        if i in gone:
            continue
        a = pi2(i + 0.5, count)
        with m.at((0.435 * math.cos(a), 0.435 * math.sin(a), 0), (0, 0, math.degrees(a))):
            h = 0.33 if i == broken else 0.76
            tilt = m.rng.uniform(-1.6, 1.6) if old else 0
            m.box((0.022, 0.058, h), (0, 0, 0.40 + h / 2 + (m.rng.uniform(-0.012, 0.012) if old else 0)), wood, (tilt, 0, 0), 0.004, 0.003 if old else 0, seg=4)
    for z in (0.47, 0.78, 1.09):
        m.ring(0.447, 0.455, 0.045, iron, (0, 0, z - 0.022), segs=68)
        for i in range(0, count, 1 if not old else 2):
            a = pi2(i + 0.5, count)
            m.rivet((0.455 * math.cos(a), 0.455 * math.sin(a), z), (math.cos(a), math.sin(a), 0), 0.007, steel)
        for s in (-1, 1):
            m.box((0.05, 0.05, 0.05), (s * 0.475, 0, z), iron, c=0.008)
    for s in (-1, 1):
        m.cyl(0.010, 0.80, steel, (s * 0.482, 0, 0.42), segs=10)
        m.ball(0.017, (s * 0.482, 0, 1.225), steel, 10, 6)
    m.cyl(0.075, 0.05, iron, (0, 0, 0.36), segs=20, c=0.01)
    m.screw(0.033, 1.72, 0.030, steel, (0, 0, 0.38), segs=12)
    # pomace: pressed skins inside
    top = 0.62 if old else 0.80
    m.lathe([(0.42, 0.40), (0.42, top), (0.04, top + 0.02)], "Must", 32)
    if old:
        leaf_litter(m, m.rng, 16, (0.10, 0.38), top + 0.03)
        leaf_litter(m, m.rng, 22, (0.45, 1.0))
        for _ in range(26):
            a, z = m.rng.uniform(0, 6.28), m.rng.choice((0.0, 0.458))
            r = m.rng.uniform(0.50, 0.60) if z else m.rng.uniform(0.5, 0.68)
            m.ball(m.rng.uniform(0.012, 0.035), (r * math.cos(a), r * math.sin(a), z), "Moss", 7, 5, 0.35)
    with m.at((0, -0.96, 0), (0, 0, 15)):
        tub(m, 0.24, 0.27, wood, "RustHeavy" if old else "Galvanised", not old)
    # head: travels down the spindle
    h = m.part("Head", "slide_z")
    z = top + 0.04
    h.disc_boards(0.405, 6, 0.045, wood, (0, 0, z + 0.022))
    for s in (-1, 1):
        h.box((0.09, 0.70, 0.075), (s * 0.17, 0, z + 0.083), wood, bow=0.004 if old else 0)
        h.box((0.62, 0.10, 0.085), (0, s * 0.12, z + 0.164), wood, bow=0.004 if old else 0)
    z += 0.207
    h.lathe([(0.04, z), (0.165, z, 0.01), (0.165, z + 0.035, 0.015), (0.10, z + 0.06, 0.03), (0.085, z + 0.15, 0.01), (0.04, z + 0.15)], iron, 32)
    for i in range(24):                                             # ratchet teeth
        a = pi2(i, 24)
        h.box((0.03, 0.018, 0.032), (0.125 * math.cos(a), 0.125 * math.sin(a), z + 0.085), iron, (0, 0, math.degrees(a)), 0.003)
    h.lathe([(0.04, z + 0.105), (0.15, z + 0.105, 0.006), (0.15, z + 0.125, 0.006), (0.08, z + 0.135, 0.02), (0.07, z + 0.20, 0.01), (0.036, z + 0.20)], iron, 32)
    for s in (-1, 1):
        h.box((0.035, 0.035, 0.09), (s * 0.135, 0, z + 0.14), steel, (0, s * 20, 0))
    with h.at((0, 0, z + 0.165), (0, 0, 28)):
        h.box((0.24, 0.075, 0.05), (0.14, 0, 0), iron, c=0.01)
        h.tube([(0.12, 0, 0), (0.55, 0, 0.008), (0.95, 0, 0.0), (1.15, 0, 0.0)], [0.021, 0.021, 0.019, 0.018], "OakWorn" if not old else "RustHeavy", 12)
        h.ring(0.02, 0.028, 0.05, steel, (0.24, 0, 0), (0, 90, 0), segs=16)
    h.quad(0.13, 0.078, (0, -0.176, z - 0.044), (90, 0, 0), "Labels", CELLS["Plate"])
    if not old:
        h.lathe([(0.036, z + 0.20), (0.062, z + 0.20), (0.062, z + 0.232, 0.01), (0.036, z + 0.24)], brass, 24)
    return m


def hydraulic_press():
    m = Model("SM_Press_Hydraulic", 13)
    paint, steel = "PaintBurgundy", "Steel"
    # base frame on wheels
    for s in (-1, 1):
        m.box((0.09, 1.25, 0.13), (s * 0.62, 0, 0.215), paint, c=0.012)
    for y in (-0.5, 0, 0.5):
        m.box((1.16, 0.08, 0.10), (0, y, 0.21), paint, c=0.008)
    for x in (-0.62, 0.62):
        for y in (-0.5, 0.5):
            m.extrude([(-0.05, 0.02), (0.05, 0.02), (0.018, -0.08), (-0.018, -0.08)], 0.07, "Galvanised", 0.003, (x, y, 0.14), (90, 0, 90))
            m.cyl(0.075, 0.045, "Rubber", (x - 0.0225, y, 0.075), (0, 90, 0), 0.012, 28)
            m.cyl(0.045, 0.052, "PlasticGrey", (x - 0.026, y, 0.075), (0, 90, 0), 0.004, 20)
    # two columns and a crosshead
    for s in (-1, 1):
        m.box((0.10, 0.16, 1.95), (s * 0.60, 0, 1.24), paint, c=0.014)
        m.extrude([(0, 0), (0.24, 0), (0, 0.26)], 0.018, paint, 0.003, (s * 0.60, 0.08, 0.28), (90, 0, 90))
        m.extrude([(0, 0), (0.24, 0), (0, 0.26)], 0.018, paint, 0.003, (s * 0.60, -0.08, 0.28), (90, 0, -90))
        for z in (2.07, 2.17):
            for y in (-0.05, 0.05):
                m.bolt((s * 0.652, y, z), (s, 0, 0), 0.014)
    m.box((1.32, 0.20, 0.24), (0, 0, 2.20), paint, c=0.018)
    m.box((1.0, 0.012, 0.13), (0, -0.118, 2.20), "SteelMatt", c=0.003)
    m.quad(0.32, 0.12, (0.0, -0.1255, 2.20), (90, 0, 0), "Labels", CELLS["Carton"])
    # cylinder through the crosshead
    m.cyl(0.115, 0.62, paint, (0, 0, 2.10), c=0.012, segs=36)
    m.cyl(0.135, 0.045, "SteelMatt", (0, 0, 2.03), c=0.006, segs=36)
    m.cyl(0.13, 0.04, "SteelMatt", (0, 0, 2.70), c=0.006, segs=36)
    for i in range(8):
        a = pi2(i + 0.5, 8)
        m.bolt((0.105 * math.cos(a), 0.105 * math.sin(a), 2.74), r=0.010)
    # pan, juice and basket of stainless steel
    m.lathe([(0, 0.27), (0.50, 0.27, 0.02), (0.545, 0.30, 0.02), (0.55, 0.42, 0.004), (0.535, 0.42, 0.004), (0.52, 0.315, 0.02), (0, 0.30)], steel, 64)
    m.lathe([(0.52, 0.335), (0, 0.335)], "WineRed", 48)
    m.pipe([(0, -0.50, 0.31), (0, -0.66, 0.31), (0, -0.70, 0.24)], 0.030, steel, 0.05, 20)
    m.ring(0.029, 0.044, 0.02, steel, (0, -0.56, 0.31), (90, 0, 0), segs=24)
    count = 48
    for i in range(count):
        a = pi2(i + 0.5, count)
        with m.at((0.43 * math.cos(a), 0.43 * math.sin(a), 0.72), (0, 0, math.degrees(a))):
            m.box((0.010, 0.046, 0.78), (0, 0, 0), steel, c=0.003, seg=1)
    for z in (0.36, 0.72, 1.07):
        m.ring(0.435, 0.447, 0.06, "SteelMatt", (0, 0, z - 0.03), segs=64)
        for s in (-1, 1):
            m.box((0.05, 0.06, 0.055), (s * 0.465, 0, z), "SteelMatt", c=0.006)
    for s in (-1, 1):
        m.cyl(0.010, 0.86, steel, (s * 0.475, 0, 0.32), segs=10)
        m.pipe([(s * 0.44, -0.2, 0.62), (s * 0.52, -0.23, 0.62), (s * 0.52, -0.23, 0.86), (s * 0.44, -0.2, 0.86)], 0.009, steel, 0.03, 8)
    m.lathe([(0.42, 0.34), (0.42, 0.94), (0, 0.96)], "Must", 40)
    # pump unit with motor, tank, gauge and hoses
    with m.at((0.88, 0.12, 0)):
        m.box((0.34, 0.42, 0.30), (0, 0, 0.33), paint, c=0.02)
        m.box((0.40, 0.48, 0.03), (0, 0, 0.17), "PaintDark", c=0.004)
        m.box((0.30, 0.06, 0.05), (-0.08, 0, 0.15), "PaintDark")
        m.cyl(0.085, 0.24, "PaintGrey", (0, 0.03, 0.48), segs=28, c=0.012)
        for i in range(14):
            a = pi2(i, 14)
            m.box((0.018, 0.005, 0.18), (0.09 * math.cos(a), 0.03 + 0.09 * math.sin(a), 0.61), "PaintGrey", (0, 0, math.degrees(a)), 0.001, seg=1)
        m.lathe([(0.088, 0.72), (0.09, 0.79, 0.02), (0, 0.80)], "PlasticBlack", 28, (0, 0.03, 0))
        m.box((0.06, 0.10, 0.08), (0.10, 0.03, 0.62), "PlasticBlack", c=0.006)
        m.cyl(0.020, 0.05, "PlasticBlack", (0.08, -0.13, 0.48), segs=16)
        gauge(m, (-0.04, -0.23, 0.60), 0.05)
        m.pipe([(-0.04, -0.20, 0.48), (-0.04, -0.20, 0.60)], 0.010, "Brass")
        m.box((0.10, 0.08, 0.06), (-0.04, -0.15, 0.50), "SteelMatt", c=0.006)
        m.tube([(-0.10, -0.12, 0.46), (-0.10, -0.12, 0.60)], 0.009, steel)
        m.ball(0.022, (-0.10, -0.12, 0.62), "PlasticBlack", 12, 8)
    m.pipe([(0.84, 0.05, 0.52), (0.86, 0.10, 1.2), (0.76, 0.12, 2.0), (0.50, 0.13, 2.62), (0.11, 0.0, 2.62)], 0.012, "Rubber", 0.25, 10)
    m.pipe([(0.88, 0.0, 0.52), (0.92, 0.05, 1.1), (0.80, 0.06, 1.8), (0.40, 0.16, 2.42), (0.10, 0.06, 2.38)], 0.012, "Rubber", 0.25, 10)
    # control box
    with m.at((-0.70, -0.12, 1.32)):
        m.box((0.14, 0.22, 0.32), (0, 0, 0), "PaintGrey", c=0.010)
        with m.at((0, -0.112, 0)):
            for i, c in enumerate(("LampGreen", "LampRed")):
                m.cyl(0.018, 0.018, c, (-0.03 + i * 0.06, 0, 0.06), (90, 0, 0), 0.004, 16)
            m.cyl(0.028, 0.03, "PlasticRed", (0, 0, -0.05), (90, 0, 0), 0.008, 20)
            m.quad(0.05, 0.05, (0, -0.001, 0.12), (90, 0, 0), "Labels", CELLS["Warning"])
    ram = m.part("Head", "slide_z")
    ram.cyl(0.055, 0.92, "Steel", (0, 0, 1.13), segs=28)
    ram.cyl(0.10, 0.05, "SteelMatt", (0, 0, 1.10), c=0.008, segs=28)
    ram.cyl(0.405, 0.045, "SteelMatt", (0, 0, 0.99), c=0.008, segs=48)
    for i in range(4):
        with ram.at((0, 0, 1.035), (0, 0, 45 + 90 * i)):
            ram.extrude([(0.09, 0), (0.36, 0), (0.09, 0.075)], 0.014, "SteelMatt", 0.002, rot=(90, 0, 0))
    return m


def gauge(m, loc, r):
    with m.at(loc, (90, 0, 0)):
        m.lathe([(0, -0.012), (r, -0.012, 0.004), (r, 0.018, 0.004), (r * 0.9, 0.022), (r * 0.88, 0.014), (0, 0.014)], "SteelMatt", 28)
        m.cyl(r * 0.87, 0.002, "PlasticWhite", (0, 0, 0.0135), segs=24)
        m.box((r * 0.05, r * 0.75, 0.002), (r * 0.2, r * 0.2, 0.0175), "PlasticRed", (0, 0, -40), 0.0005, seg=1)
        for i in range(9):
            a = math.radians(-40 + i * 32.5)
            m.box((r * 0.16, r * 0.04, 0.0015), (r * 0.72 * math.cos(a), r * 0.72 * math.sin(a), 0.0163), "PlasticBlack", (0, 0, math.degrees(a)), 0.0003, seg=1)


def castor(m, x, y, r=0.06):
    m.cyl(r, 0.04, "Rubber", (x - 0.02, y, r), (0, 90, 0), 0.01, 24)
    m.cyl(r * 0.55, 0.046, "PlasticGrey", (x - 0.023, y, r), (0, 90, 0), 0.003, 16)
    for s in (-1, 1):
        m.box((0.006, 0.05, r * 1.5), (x + s * 0.031, y, r * 1.55), "Galvanised", c=0.002)
    m.box((0.085, 0.08, 0.010), (x, y, r * 2.3), "Galvanised", c=0.002)


def light_tower(m, loc):
    with m.at(loc):
        m.cyl(0.012, 0.12, "SteelMatt", segs=12)
        for i, c in enumerate(("LampGreen", "LampAmber", "LampRed")):
            m.cyl(0.028, 0.05, c, (0, 0, 0.12 + i * 0.054), c=0.004, segs=20)
        m.cyl(0.029, 0.015, "PlasticBlack", (0, 0, 0.282), c=0.004, segs=20)


def pneumatic_press():
    """Closed membrane press: the drum turns around its long axis (X)."""
    m = Model("SM_Press_Pneumatic", 14)
    steel, zc, r, half = "Steel", 1.42, 0.68, 1.15
    # frame of square tube
    for s in (-1, 1):
        for y in (-0.62, 0.62):
            m.box((0.08, 0.08, 1.02), (s * 1.42, y, 0.67), "SteelMatt", c=0.008)
            castor(m, s * 1.42, y)
        m.box((0.08, 1.32, 0.08), (s * 1.42, 0, 1.22), "SteelMatt", c=0.008)
        m.box((0.08, 1.18, 0.08), (s * 1.42, 0, 0.32), "SteelMatt", c=0.008)
        m.extrude([(-0.40, 0), (0.40, 0), (0.18, 0.34), (-0.18, 0.34)], 0.05, "SteelMatt", 0.005, (s * 1.42, 0, 1.24), (90, 0, 90))
        m.lathe([(0, -0.07), (0.15, -0.07, 0.01), (0.15, 0.07, 0.01), (0, 0.07)], "PaintDark", 32, (s * 1.42, 0, zc), (0, 90, 0))
        for i in range(6):
            a = pi2(i, 6)
            m.bolt((s * 1.49, 0.12 * math.cos(a), zc + 0.12 * math.sin(a)), (s, 0, 0), 0.010)
    for y in (-0.62, 0.62):
        m.box((2.76, 0.07, 0.07), (0, y, 0.34), "SteelMatt", c=0.008)
    # juice tray, sloping to the middle
    for s in (-1, 1):
        m.box((2.56, 0.60, 0.006), (0, s * 0.285, 0.545), steel, (s * 9, 0, 0), 0.002)
        m.box((2.56, 0.008, 0.16), (0, s * 0.585, 0.655), steel, c=0.003)
        m.box((0.008, 1.18, 0.22), (s * 1.28, 0, 0.62), steel, c=0.003)
    m.box((2.5, 0.16, 0.003), (0, 0, 0.517), "WineRed", c=0.001)
    m.pipe([(0, 0, 0.50), (0, 0, 0.28), (0, -0.74, 0.24)], 0.038, steel, 0.09, 20)
    m.ring(0.036, 0.056, 0.022, steel, (0, -0.70, 0.243), (87, 0, 0), segs=28)
    m.tube([(0, -0.60, 0.29), (0.13, -0.60, 0.31)], 0.008, "PlasticRed", 10)
    # drive cabinet with the screen
    with m.at((1.72, 0, 0)):
        m.box((0.46, 0.92, 1.36), (0.03, 0, 0.98), "PaintGrey", c=0.018)
        m.box((0.44, 0.86, 0.10), (0.03, 0, 0.25), "PaintDark", c=0.008)
        m.box((0.40, 0.012, 1.20), (0.03, -0.463, 0.98), "SteelMatt", c=0.004)
        m.quad(0.27, 0.20, (0.03, -0.4725, 1.34), (90, 0, 0), "Labels", CELLS["Panel"])
        m.box((0.31, 0.010, 0.24), (0.03, -0.466, 1.34), "PlasticBlack", c=0.004)
        m.cyl(0.028, 0.03, "PlasticRed", (0.12, -0.468, 1.12), (90, 0, 0), 0.008, 20)
        m.cyl(0.016, 0.018, "LampGreen", (0.02, -0.468, 1.12), (90, 0, 0), 0.004, 16)
        m.cyl(0.016, 0.018, "LampAmber", (-0.05, -0.468, 1.12), (90, 0, 0), 0.004, 16)
        m.quad(0.09, 0.09, (0.03, -0.4705, 0.92), (90, 0, 0), "Labels", CELLS["Warning"])
        for i in range(9):
            m.box((0.004, 0.50, 0.018), (0.262, 0, 0.62 + i * 0.035), "PaintDark", (0, 20, 0), 0.001, seg=1)
        light_tower(m, (0.12, 0.30, 1.66))
    # inlet pipe on the other side
    m.pipe([(-1.44, 0, zc), (-1.72, 0, zc), (-1.72, 0, 0.55), (-1.72, -0.40, 0.55)], 0.050, steel, 0.14, 22)
    for p, q in (((-1.56, 0, zc), (0, 90, 0)), ((-1.72, -0.36, 0.55), (90, 0, 0)), ((-1.72, 0, 0.95), (0, 0, 0))):
        m.ring(0.048, 0.072, 0.026, steel, p, q, segs=28)
    m.tube([(-1.72, 0, 0.965), (-1.72, -0.17, 0.975)], 0.009, "PlasticRed", 10)
    m.beam((-1.50, 0, 0.32), (-1.72, 0, 0.52), 0.05, 0.03, "SteelMatt")
    # safety bars around the drum
    for y in (-0.80, 0.80):
        m.pipe([(-1.42, y * 0.79, 0.90), (-1.42, y, 0.90), (-1.42, y, 1.08), (1.42, y, 1.08), (1.42, y, 0.90), (1.42, y * 0.79, 0.90)], 0.015, "PaintYellow", 0.06, 10)
    d = m.part("Drum", "turn_x", (0, 0, zc))
    with d.at((0, 0, zc), (0, 90, 0)):
        d.lathe([(0, -half - 0.20), (0.12, -half - 0.20, 0.01), (0.16, -half - 0.16, 0.05), (0.52, -half - 0.10, 0.12), (r, -half + 0.08, 0.16), (r, 0), (r, half - 0.08, 0.16),
                 (0.52, half + 0.10, 0.12), (0.16, half + 0.16, 0.05), (0.12, half + 0.20, 0.01), (0, half + 0.20)], steel, 72)
        for z in (-0.95, -0.38, 0.38, 0.95):
            d.ring(r - 0.004, r + 0.022, 0.05, "SteelMatt", (0, 0, z - 0.025), segs=72)
        for i in range(7):                                          # juice channels on the lower half
            a = math.radians(115 + i * 21.6)
            for z0, z1 in ((-0.91, -0.42), (-0.34, 0.34), (0.42, 0.91)):
                d.box((0.030, 0.075, z1 - z0), ((r + 0.004) * math.cos(a), (r + 0.004) * math.sin(a), (z0 + z1) / 2), "SteelMatt", (0, 0, math.degrees(a)), 0.012)
    # sliding hatch on top with rails
    for s in (-1, 1):
        d.box((1.80, 0.03, 0.045), (0, s * 0.27, zc + r - 0.035), "SteelMatt", c=0.006)
    arc = [(math.sin(a) * (r + 0.022), math.cos(a) * (r + 0.022) - r) for a in [math.radians(k) for k in range(-21, 22, 6)]]
    lid = arc + [(x * 0.975, y - 0.016) for x, y in reversed(arc)]
    d.extrude(lid, 0.66, "SteelMatt", 0.003, (-0.36, 0, zc + r), (90, 0, 90))
    for x in (-0.56, -0.16):
        d.pipe([(x, -0.10, zc + r + 0.01), (x, -0.10, zc + r + 0.075), (x, 0.10, zc + r + 0.075), (x, 0.10, zc + r + 0.01)], 0.010, steel, 0.03, 10)
    return m


def everything():
    yield basket_press("SM_Press_Old", True)
    yield basket_press("SM_Press_Restored", False)
    yield hydraulic_press()
    yield pneumatic_press()
