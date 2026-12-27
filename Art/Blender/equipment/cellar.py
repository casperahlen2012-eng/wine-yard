"""Bottles, crates, boxes and the machines that move grapes and wine through the cellar."""
import math

import numpy as np

from kit import Matrix, Model
from labels import CELLS
from presses import castor, gauge, pi2, tub

# variety: (shape, glass, capsule)
BOTTLES = {
    "Merlot": ("bordeaux", "GlassGreen", "FoilBurgundy"), "PinotNoir": ("burgundy", "GlassAntique", "FoilBlack"),
    "Cabernet": ("bordeaux", "GlassGreen", "FoilGold"), "Syrah": ("burgundy", "GlassAntique", "FoilBurgundy"),
    "Chardonnay": ("burgundy", "GlassGolden", "FoilGold"), "Sauvignon": ("bordeaux", "GlassGolden", "FoilGreen"),
    "Mamie": ("bordeaux", "GlassAntique", "Wax"), "MamieOld": ("bordeaux", "GlassDusty", "Wax"),
}
SHAPES = {  # radius, straight height, then the shoulder up to the neck
    "bordeaux": (0.0375, 0.192, [(0.0368, 0.203), (0.031, 0.217), (0.0195, 0.229), (0.0150, 0.243)]),
    "burgundy": (0.0415, 0.150, [(0.0395, 0.172), (0.0320, 0.198), (0.0215, 0.224), (0.0155, 0.246)]),
}


def bottle(m, variety="Merlot", at=(0, 0, 0), rot=(0, 0, 0), dressed=True, corked=True, segs=18):
    """75 cl bottle that stands on `at`, label towards -Y. dressed adds the label and the capsule."""
    shape, glass, foil = BOTTLES[variety]
    r, h, neck = SHAPES[shape]
    with m.at(at, rot):
        m.lathe([(0, 0.004), (r - 0.006, 0.0), (r, 0.006), (r, h), *neck, (0.0142, 0.285), (0.0163, 0.287), (0.0163, 0.297), (0.0145, 0.300), (0.0, 0.300)], glass, segs, crease=60)
        if dressed:
            m.lathe([(0.0160, 0.241), (0.0153, 0.284), (0.0172, 0.286), (0.0172, 0.299), (0.0150, 0.302), (0, 0.3022)], foil, 14, crease=60)
            top = h - 0.012
            m.wrap(r + 0.0004, top - 0.094, top, 0.0752 / r * 57.3, "Labels", CELLS[variety], 8)
        elif corked:
            m.cyl(0.0095, 0.006, "Cork", (0, 0, 0.299), segs=10, c=0.001)


def bottles():
    for v in BOTTLES:
        m = Model("SM_Bottle_" + v, 40)
        bottle(m, v, segs=24)
        yield m


# ---- crates, boxes and pallets -----------------------------------------------------------
def picking_crate(name, grapes=None):
    """Old wooden picking crate, 60 x 40 cm."""
    m = Model(name, 43)
    for z in (0.055, 0.150, 0.245):
        for s in (-1, 1):
            m.box((0.60, 0.014, 0.082), (0, s * 0.193, z), "Pine", (0, m.rng.uniform(-0.6, 0.6), 0), 0.003, 0.002)
            m.box((0.014, 0.372, 0.082), (s * 0.293, 0, z), "Pine", (m.rng.uniform(-0.6, 0.6), 0, 0), 0.003, 0.002)
            for x in (-0.268, 0.268):
                for q in (-0.018, 0.018):
                    m.rivet((x, s * 0.200, z + q), (0, s, 0), 0.0035, "RustLight")
    for x in (-0.268, 0.268):
        for s in (-1, 1):
            m.box((0.034, 0.034, 0.292), (x, s * 0.169, 0.148), "Pine", c=0.003)
    for i in range(4):
        m.box((0.57, 0.088, 0.012), (0, -0.141 + i * 0.094, 0.012), "Pine", c=0.002)
    m.quad(0.30, 0.1125, (0, -0.2015, 0.150), (90, 0, 0), "Labels", CELLS["Crate"])
    if grapes:
        fill(m, 0.275, 0.175, 0.245, grapes, 520)
    return m


def fill(m, hx, hy, z, grapes, count, r=0.011):
    """Heap of bunches in a box."""
    bumps = [(m.rng.uniform(-hx, hx) * 0.8, m.rng.uniform(-hy, hy) * 0.8, m.rng.uniform(0.02, 0.055)) for _ in range(14)]

    def top(x, y):
        edge = min(1, (hx - abs(x)) / 0.06, (hy - abs(y)) / 0.06)
        return z + edge * (0.018 + max(b[2] * math.exp(-((x - b[0]) ** 2 + (y - b[1]) ** 2) / 0.0045) for b in bumps))
    xs, ys = np.linspace(-hx, hx, 22), np.linspace(-hy, hy, 16)
    p = np.array([[(x, y, top(x, y) - 0.012) for y in ys] for x in xs])
    m.grid(p, np.tile([0, 0, 1.0], (*p.shape[:2], 1)), p[..., :2], grapes)

    def inside(rng):
        x, y = rng.uniform(-hx, hx) * 0.97, rng.uniform(-hy, hy) * 0.97
        return x, y, top(x, y) + rng.uniform(-0.010, 0.006)
    m.grapes(inside, count, grapes, r, leaves=5)


def plastic_crate(name, grapes=None):
    """Modern stacking crate with open sides."""
    m = Model(name, 45)
    c, x, y, h = "PlasticRed", 0.30, 0.20, 0.29
    for s in (-1, 1):
        for z, w in ((0.035, 0.05), (0.145, 0.03), (h - 0.022, 0.044)):
            m.box((2 * x, 0.008, w), (0, s * (y - 0.004), z), c, c=0.002, seg=1)
            m.box((0.008, 2 * y - 0.016, w), (s * (x - 0.004), 0, z), c, c=0.002, seg=1)
        m.box((2 * x + 0.018, 0.018, 0.012), (0, s * y, h - 0.004), c, c=0.003, seg=1)
        m.box((0.018, 2 * y + 0.018, 0.012), (s * x, 0, h - 0.004), c, c=0.003, seg=1)
        for i in range(17):
            m.box((0.007, 0.009, h - 0.03), (-x + 0.02 + i * (2 * x - 0.04) / 16, s * (y - 0.002), h / 2), c, c=0.0015, seg=1)
        for i in range(11):
            if abs(i - 5) > 1:
                m.box((0.009, 0.007, h - 0.03), (s * (x - 0.002), -y + 0.02 + i * (2 * y - 0.04) / 10, h / 2), c, c=0.0015, seg=1)
        m.box((0.012, 0.13, 0.03), (s * (x + 0.001), 0, 0.205), c, c=0.004, seg=1)
    m.box((2 * x - 0.01, 2 * y - 0.01, 0.006), (0, 0, 0.010), c, c=0.002, seg=1)
    if grapes:
        fill(m, x - 0.018, y - 0.018, 0.235, grapes, 520)
    return m


def pallet(m):
    for y in (-0.5, -0.25, 0, 0.25, 0.5):
        m.box((0.80, 0.145 if abs(y) != 0.25 else 0.10, 0.022), (0, y, 0.133), "Pine", c=0.003, bow=0.002)
    for x in (-0.33, 0, 0.33):
        m.box((0.10, 1.2, 0.022), (x, 0, 0.111), "Pine", c=0.003)
        m.box((0.10, 1.2, 0.020), (x, 0, 0.010), "Pine", c=0.003)
        for y in (-0.53, 0, 0.53):
            m.box((0.10, 0.12, 0.080), (x, y, 0.060), "OakWorn", c=0.004)


def carton(m, x, y, z, turn=0):
    """Closed box for six bottles, 26 x 18 x 32 cm, print towards the front."""
    with m.at((x, y, z), (0, 0, turn)):
        for s in (-1, 1):
            m.box((0.258, 0.0885, 0.318), (0, s * 0.0443, 0.159), "Cardboard", c=0.004, seg=1)
        m.box((0.258, 0.050, 0.0012), (0, 0, 0.3182), "Pine", c=0.0003, seg=1)
        for s, r in ((-1, 0), (1, 180)):
            with m.at(rot=(0, 0, r)):
                m.quad(0.22, 0.0825, (0, -0.0892, 0.17), (90, 0, 0), "Labels", CELLS["Carton"])


def wooden_case(name):
    """Open gift case with six bottles lying on straw paper."""
    m = Model(name, 47)
    x, y, h, t = 0.255, 0.17, 0.105, 0.009
    m.box((2 * x, 2 * y, t), (0, 0, t / 2), "Pine", c=0.002)
    for s in (-1, 1):
        m.box((2 * x, t, h), (0, s * (y - t / 2), h / 2), "Pine", c=0.002)
        m.box((t, 2 * y - 2 * t, h), (s * (x - t / 2), 0, h / 2), "Pine", c=0.002)
    m.quad(0.24, 0.09, (0, -y - 0.0006, h / 2), (90, 0, 0), "Labels", CELLS["Crate"])
    names = ("Merlot", "Cabernet", "Mamie", "Merlot", "Cabernet", "Mamie")
    for i, v in enumerate(names):
        with m.at((-0.205 + i * 0.082, 0.150 if i % 2 == 0 else -0.150, 0.052), (90, 0, 0 if i % 2 == 0 else 180)):
            bottle(m, v, rot=(0, 0, 180), segs=14)
    with m.at((0, y + 0.02, h), (68, 0, 0)):
        m.box((2 * x, 2 * y, t), (0, y, 0), "Pine", c=0.002)
    return m


def boxes():
    yield picking_crate("SM_Crate")
    yield picking_crate("SM_Crate_Grapes", "GrapeRed")
    yield picking_crate("SM_Crate_GrapesWhite", "GrapeWhite")
    yield plastic_crate("SM_CrateModern")
    yield plastic_crate("SM_CrateModern_Grapes", "GrapeRed")
    yield plastic_crate("SM_CrateModern_GrapesWhite", "GrapeWhite")
    m = Model("SM_Carton", 48)
    carton(m, 0, 0, 0)
    yield m
    m = Model("SM_Pallet", 49)
    pallet(m)
    yield m
    m = Model("SM_Pallet_Cartons", 50)
    pallet(m)
    for layer in range(4):
        for i in range(3):
            for j in range(6):
                if layer == 3 and (j > 3 or (i, j) == (0, 3)):
                    continue
                carton(m, -0.264 + i * 0.264 + m.rng.uniform(-0.003, 0.003), -0.465 + j * 0.186, 0.145 + layer * 0.321, 0)
    yield m
    yield wooden_case("SM_WineCase")
    # wall rack with bottles for the tasting room and the cellar
    m = Model("SM_BottleRack", 51)
    for x in (-0.78, 0, 0.78):
        for y in (-0.13, 0.13):
            m.box((0.05, 0.045, 1.72), (x, y, 0.86), "OakWorn", c=0.005)
    names = list(BOTTLES)[:7]
    for row in range(7):
        z = 0.20 + row * 0.225
        for y in (-0.13, 0.13):
            m.box((1.60, 0.028, 0.045), (0, y, z), "OakWorn", c=0.004)
        for i in range(14):
            x = -0.70 + i * 0.1077
            if abs(x) < 0.06 or m.rng.random() < 0.14:
                continue
            bottle(m, names[row], (x, 0.165, z + 0.063), (90, 0, 0), segs=12)
    m.box((1.66, 0.36, 0.03), (0, 0, 1.735), "OakWorn", c=0.005)
    yield m


# ---- pumps and hoses ---------------------------------------------------------------------
def old_pump():
    """Cast iron hand pump with a flywheel, bolted to a board."""
    m = Model("SM_Pump_Old", 52)
    p = "PaintGreenOld"
    m.box((0.85, 0.36, 0.05), (0, 0, 0.075), "OakOld", bow=0.003)
    for x in (-0.32, 0.32):
        m.box((0.09, 0.40, 0.05), (x, 0, 0.025), "OakOld")
    m.extrude([(-0.20, 0), (0.20, 0), (0.12, 0.10), (0.09, 0.30), (-0.09, 0.30), (-0.12, 0.10)], 0.16, p, 0.012, (0, 0, 0.10), (90, 0, 0), smooth=60)
    m.lathe([(0, -0.16), (0.085, -0.16, 0.01), (0.10, -0.12, 0.01), (0.10, 0.12, 0.01), (0.085, 0.16, 0.01), (0, 0.16)], p, 32, (0, 0, 0.42), (0, 90, 0))
    for s in (-1, 1):
        m.ring(0.05, 0.115, 0.018, p, (s * 0.165 - 0.009, 0, 0.42), (0, 90, 0), segs=32)
        for i in range(6):
            a = pi2(i, 6)
            m.bolt((s * 0.174, 0.095 * math.cos(a), 0.42 + 0.095 * math.sin(a)), (s, 0, 0), 0.008, "RustHeavy", False)
    m.lathe([(0.07, 0.48), (0.055, 0.56, 0.03), (0.055, 0.66), (0.07, 0.69, 0.02), (0.07, 0.72, 0.01), (0.03, 0.79, 0.03), (0, 0.80)], p, 28)      # air dome
    m.pipe([(-0.17, 0, 0.42), (-0.30, 0, 0.42), (-0.30, 0, 0.30)], 0.032, "BrassOld")
    m.pipe([(0.17, 0, 0.42), (0.30, 0, 0.42), (0.30, 0, 0.56)], 0.032, "BrassOld")
    for x, z in ((-0.30, 0.29), (0.30, 0.55)):
        m.ring(0.028, 0.045, 0.025, "BrassOld", (x, 0, z), segs=24)
    m.wheel(0.27, 0.018, 5, p, (0, -0.20, 0.42), (90, 0, 0), hub=0.04)
    m.cyl(0.016, 0.26, "RustLight", (0, 0.03, 0.42), (90, 0, 0))
    m.cyl(0.010, 0.05, "RustLight", (0.27, -0.21, 0.42), (90, 0, 0), segs=12)
    m.cyl(0.017, 0.11, "OakWorn", (0.27, -0.25, 0.42), (90, 0, 0), segs=16, c=0.006)
    m.quad(0.13, 0.078, (0, -0.0805, 0.24), (90, 0, 0), "Labels", CELLS["Plate"])
    return m


def must_pump():
    """Electric screw pump with a hopper on a small trolley."""
    m = Model("SM_Pump_Modern", 53)
    for y in (-0.20, 0.20):
        m.box((1.50, 0.04, 0.05), (0, y, 0.20), "SteelMatt", c=0.005)
    for x in (-0.70, 0, 0.70):
        m.box((0.05, 0.40, 0.04), (x, 0, 0.20), "SteelMatt", c=0.005)
    for y in (-0.25, 0.25):
        m.cyl(0.11, 0.05, "Rubber", (0.55, y + 0.025, 0.11), (90, 0, 0), 0.015, 28)
        m.cyl(0.06, 0.056, "PlasticGrey", (0.55, y + 0.028, 0.11), (90, 0, 0), 0.004, 20)
        m.box((0.04, 0.04, 0.18), (-0.66, y * 0.8, 0.10), "SteelMatt", c=0.004)
    m.cyl(0.095, 0.30, "PaintBlue", (0.38, 0, 0.42), (0, 90, 0), 0.014, 32)
    for i in range(18):
        a = pi2(i, 18)
        m.box((0.24, 0.005, 0.022), (0.53, 0.098 * math.cos(a), 0.42 + 0.098 * math.sin(a)), "PaintBlue", (math.degrees(a) + 90, 0, 0), 0.001, seg=1)
    m.box((0.12, 0.13, 0.10), (0.52, 0, 0.55), "PlasticBlack", c=0.01)
    m.cyl(0.11, 0.05, "PlasticBlack", (0.66, 0, 0.42), (0, 90, 0), 0.02, 28)
    m.box((0.12, 0.22, 0.24), (0.31, 0, 0.40), "PaintBlue", c=0.02)
    m.cyl(0.062, 0.62, "Steel", (-0.62, 0, 0.42), (0, 90, 0), 0.004, 32)
    # hopper with sloping sides
    b, t = [(-0.10, -0.10), (0.25, -0.10), (0.25, 0.10), (-0.10, 0.10)], [(-0.32, -0.30), (0.36, -0.30), (0.36, 0.30), (-0.32, 0.30)]
    for i in range(4):
        q = [(*b[i], 0.47), (*b[(i + 1) % 4], 0.47), (*t[(i + 1) % 4], 0.80), (*t[i], 0.80)]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0]))
        n = n / np.linalg.norm(n)
        inner = [tuple(np.array(k) - n * 0.004) for k in q]
        uv = [(0, 0), (0.4, 0), (0.5, 0.4), (-0.1, 0.4)]
        m.add(q, [n] * 4, uv, [(0, 1, 2, 3)], "Steel")
        m.add(inner, [-n] * 4, uv, [(3, 2, 1, 0)], "Steel")
        m.beam(q[3], q[2], 0.022, 0.022, "SteelMatt")
    m.box((0.30, 0.16, 0.14), (0.07, 0, 0.42), "Steel", c=0.006)
    m.ring(0.05, 0.085, 0.022, "Steel", (-0.64, 0, 0.42), (0, 90, 0), segs=32)
    m.pipe([(-0.63, 0, 0.42), (-0.80, 0, 0.42), (-0.80, 0, 0.52)], 0.042, "Steel", 0.07)
    m.ring(0.040, 0.062, 0.02, "Steel", (-0.80, 0, 0.51), segs=28)
    m.box((0.14, 0.06, 0.20), (0.62, -0.20, 0.72), "PaintGrey", c=0.008)
    m.box((0.03, 0.03, 0.42), (0.62, -0.18, 0.42), "SteelMatt", c=0.004)
    m.cyl(0.018, 0.018, "LampGreen", (0.59, -0.23, 0.76), (90, 0, 0), segs=14)
    m.cyl(0.024, 0.026, "PlasticRed", (0.65, -0.23, 0.76), (90, 0, 0), 0.006, 16)
    m.pipe([(0.72, -0.20, 0.20), (0.95, -0.20, 0.75), (0.95, 0.20, 0.75), (0.72, 0.20, 0.20)], 0.015, "SteelMatt", 0.08)
    return m


def hose(name, turns, wine=True):
    """Coiled hose on the ground with couplings at both ends."""
    m = Model(name, 54)
    path, r = [], 0.026
    n = turns * 22
    for i in range(n + 1):
        a = 2 * math.pi * i / 22
        ring = 0.40 + 0.05 * math.sin(a * 0.31 + 1) - 0.052 * (i // 22 % 2)
        path.append((ring * math.cos(a), ring * math.sin(a), r + (i / 22) * r * 1.25 + 0.004 * math.sin(a * 2.3)))
    end = np.array(path[-1])
    for i in range(1, 16):
        a = 2 * math.pi * n / 22 + i * 0.12
        k = i / 15
        path.append((end[0] + 0.02 * i * k, end[1] + i * 0.062, r + (end[2] - r) * (1 - k) ** 2))
    m.tube(path, r, "HoseRed" if wine else "PlasticBlack", 10)
    d = np.array(path[-1]) - np.array(path[-2])
    with m.along(path[-1], np.array(path[-1]) + d):
        m.cyl(0.024, 0.07, "Steel", segs=20)
        m.ring(0.02, 0.044, 0.018, "Steel", (0, 0, 0.055), segs=24)
        m.ring(0.0255, 0.031, 0.012, "Galvanised", (0, 0, -0.03), segs=20)
    return m


# ---- crushing, destemming and sorting ----------------------------------------------------
def hopper(m, bottom, top, z0, z1, mat, t=0.018, wood=True):
    """Funnel of four sloping boards. bottom and top are half sizes (x, y)."""
    for s in (-1, 1):
        for axis in (0, 1):
            b, u = bottom, top
            if axis == 0:
                poly3 = [(-b[0], s * b[1], z0), (b[0], s * b[1], z0), (u[0], s * u[1], z1), (-u[0], s * u[1], z1)]
            else:
                poly3 = [(s * b[0], -b[1], z0), (s * b[0], b[1], z0), (s * u[0], u[1], z1), (s * u[0], -u[1], z1)]
            q = np.array(poly3, float)
            x = (q[1] - q[0]) / np.linalg.norm(q[1] - q[0])
            n = np.cross(x, q[3] - q[0])
            n = n / np.linalg.norm(n)
            y = np.cross(n, x)
            local = [(float(np.dot(p - q[0], x)), float(np.dot(p - q[0], y))) for p in q]
            mat4 = Matrix(((x[0], y[0], n[0], q[0][0]), (x[1], y[1], n[1], q[0][1]), (x[2], y[2], n[2], q[0][2]), (0, 0, 0, 1)))
            m.stack.append(m.stack[-1] @ mat4)
            if wood:                                                # three boards above each other
                height = local[2][1]
                for i in range(3):
                    lo, hi = i / 3, (i + 1) / 3
                    left = [local[0][0] + (local[3][0] - local[0][0]) * k for k in (lo, hi)]
                    right = [local[1][0] + (local[2][0] - local[1][0]) * k for k in (lo, hi)]
                    m.extrude([(left[0], lo * height + 0.001), (right[0], lo * height + 0.001), (right[1], hi * height - 0.001), (left[1], hi * height - 0.001)], t, mat, 0.003)
            else:
                m.extrude(local, t, mat, 0.001)
            m.stack.pop()


def old_crusher():
    """Hand-turned grape crusher that stands on a vat or on its own legs."""
    m = Model("SM_Crusher_Old", 55)
    for s in (-1, 1):
        for x in (-0.38, 0.38):
            m.beam((x * 1.12, s * 0.33, 0), (x, s * 0.25, 0.86), 0.06, 0.06, "OakOld", bow=0.003)
        m.box((0.98, 0.06, 0.09), (0, s * 0.25, 0.90), "OakOld", bow=0.003)
        m.box((0.80, 0.04, 0.07), (0, s * 0.295, 0.38), "OakOld", bow=0.003)
    for x in (-0.43, 0.43):
        m.box((0.06, 0.52, 0.08), (x, 0, 0.90), "OakOld")
    hopper(m, (0.24, 0.14), (0.52, 0.38), 0.96, 1.36, "OakOld", 0.02)
    for y in (-0.062, 0.062):                                        # ribbed rollers
        m.cyl(0.052, 0.56, "RustLight", (-0.28, y, 0.92), (0, 90, 0), segs=24)
        for i in range(12):
            a = pi2(i, 12)
            m.box((0.54, 0.008, 0.012), (0, y + 0.055 * math.cos(a), 0.92 + 0.055 * math.sin(a)), "RustLight", (math.degrees(a) + 90, 0, 0), 0.002, seg=1)
        m.cyl(0.013, 0.92, "RustHeavy", (-0.46, y, 0.92), (0, 90, 0), segs=10)
        m.cyl(0.062, 0.022, "RustHeavy", (0.475, y, 0.92), (0, 90, 0), segs=28)
        for i in range(18):
            a = pi2(i, 18)
            m.box((0.022, 0.012, 0.016), (0.486, y + 0.064 * math.cos(a), 0.92 + 0.064 * math.sin(a)), "RustHeavy", (math.degrees(a) + 90, 0, 0), 0.002, seg=1)
    m.wheel(0.26, 0.016, 5, "RustHeavy", (0.55, -0.062, 0.92), (0, 90, 0), hub=0.035)
    m.cyl(0.016, 0.13, "OakWorn", (0.56, -0.062, 1.17), (0, 90, 0), 0.005, 14)
    m.cyl(0.013, 0.12, "RustHeavy", (0.46, -0.062, 0.92), (0, 90, 0), segs=10)
    tub(m, 0.27, 0.34, "OakOld", "RustHeavy", False)
    return m


def destemmer():
    """Stainless destemmer: grapes in at the top, stems out at the end, berries down below."""
    m = Model("SM_Destemmer", 56)
    for x in (-0.80, 0.80):
        for y in (-0.36, 0.36):
            m.box((0.05, 0.05, 0.60), (x, y, 0.44), "SteelMatt", c=0.005)
            castor(m, x, y)
        m.box((0.05, 0.72, 0.05), (x, 0, 0.32), "SteelMatt", c=0.005)
    for y in (-0.36, 0.36):
        m.box((1.60, 0.05, 0.05), (0, y, 0.32), "SteelMatt", c=0.005)
    outline = [(-0.36, 0), (0.36, 0), (0.36, 0.30)] + [(0.36 * math.cos(a), 0.30 + 0.36 * math.sin(a)) for a in [math.radians(k) for k in range(15, 180, 15)]] + [(-0.36, 0.30)]
    m.extrude(outline, 1.72, "Steel", 0.012, (0, 0, 0.74), (90, 0, 90), smooth=30)
    for x in (-0.45, 0.35):
        m.extrude([(p[0] * 1.012, (p[1] - 0.3) * 1.012 + 0.3) for p in outline], 0.035, "SteelMatt", 0.004, (x, 0, 0.74), (90, 0, 90), smooth=30)
    for x in (-0.28, 0.18):                                          # latches and handles
        m.box((0.06, 0.02, 0.09), (x, -0.372, 1.02), "SteelMatt", c=0.004)
        m.pipe([(x + 0.10, -0.355, 0.90), (x + 0.10, -0.40, 0.90), (x + 0.22, -0.40, 0.90), (x + 0.22, -0.355, 0.90)], 0.008, "Steel", 0.025, 8)
    hopper(m, (0.24, 0.20), (0.44, 0.40), 1.36, 1.78, "Steel", 0.005, wood=False)
    with m.at((0, 0, 1.40)):
        fill(m, 0.37, 0.33, 0.24, "GrapeRed", 640, 0.0125)
    # drum opening for the stems
    m.ring(0.20, 0.23, 0.10, "SteelMatt", (0.85, 0, 1.06), (0, 90, 0), segs=40)
    m.lathe([(0, 0.02), (0.20, 0.02)][::-1], "PlasticBlack", 32, (0.85, 0, 1.06), (0, 90, 0))
    m.box((0.40, 0.46, 0.005), (1.08, 0, 0.72), "Steel", (0, 32, 0), 0.001)
    for s in (-1, 1):
        m.box((0.40, 0.005, 0.08), (1.08, s * 0.23, 0.75), "Steel", (0, 32, 0), 0.001)
    # motor, controls and berry outlet
    m.cyl(0.095, 0.26, "PaintBlue", (-1.14, 0, 1.0), (0, 90, 0), 0.014, 30)
    m.box((0.05, 0.40, 0.42), (-0.88, 0, 1.02), "SteelMatt", c=0.01)
    m.box((0.24, 0.10, 0.30), (-0.66, -0.41, 1.02), "PaintGrey", c=0.010)
    for i, c in enumerate(("LampGreen", "PlasticRed", "PlasticBlack")):
        m.cyl(0.018, 0.02, c, (-0.72 + i * 0.06, -0.46, 1.09), (90, 0, 0), 0.004, 16)
    m.quad(0.07, 0.07, (-0.66, -0.4605, 0.97), (90, 0, 0), "Labels", CELLS["Warning"])
    m.box((0.95, 0.46, 0.16), (-0.05, 0, 0.64), "Steel", c=0.02)
    m.pipe([(-0.45, 0, 0.62), (-0.62, 0, 0.50), (-0.95, 0, 0.50)], 0.05, "Steel", 0.1, 20)
    m.ring(0.048, 0.072, 0.022, "Steel", (-0.96, 0, 0.50), (0, 90, 0), segs=28)
    return m


def sorting_table():
    """Vibrating table with a white belt where people pick out bad grapes."""
    m = Model("SM_SortingTable", 57)
    x1, y1, z = 1.45, 0.34, 0.92
    for x in (-1.15, 0, 1.15):
        for y in (-0.30, 0.30):
            m.box((0.05, 0.05, 0.84), (x, y, 0.45), "SteelMatt", c=0.005)
            m.cyl(0.035, 0.03, "PlasticBlack", (x, y, 0), segs=18)
        m.box((0.05, 0.60, 0.04), (x, 0, 0.22), "SteelMatt", c=0.004)
    for s in (-1, 1):
        m.box((2 * x1 + 0.10, 0.012, 0.17), (0, s * (y1 + 0.01), z), "Steel", c=0.003)
        m.box((2 * x1 + 0.10, 0.05, 0.015), (0, s * (y1 + 0.03), z + 0.085), "Steel", c=0.004)
        m.cyl(0.055, 2 * y1, "SteelMatt", (s * x1, y1, z - 0.03), (90, 0, 0), segs=28)
        m.box((2.3, 0.04, 0.04), (0, s * 0.30, 0.22), "SteelMatt", c=0.004)
    loop = [(x1 + 0.057 * math.sin(math.radians(k)), -0.057 * math.cos(math.radians(k))) for k in range(0, 181, 15)]
    loop += [(-x1 - 0.057 * math.sin(math.radians(k)), 0.057 * math.cos(math.radians(k))) for k in range(0, 181, 15)]
    m.extrude(loop, 2 * y1 - 0.02, "PlasticWhite", 0.002, (0, 0, z - 0.03), (90, 0, 0), smooth=30)

    def spread(rng):
        x = rng.uniform(-1, 1)
        return x * 1.35, max(-0.29, min(0.29, rng.gauss(0, 0.13))), z + 0.036 + rng.uniform(0, 0.012)
    m.grapes(spread, 330, "GrapeRed", 0.012, leaves=9)
    m.cyl(0.075, 0.24, "PaintBlue", (x1 - 0.10, 0.62, z - 0.03), (90, 0, 0), 0.012, 28)
    m.box((0.16, 0.08, 0.22), (-0.62, -0.41, 0.72), "PaintGrey", c=0.008)
    m.cyl(0.022, 0.025, "PlasticRed", (-0.62, -0.45, 0.77), (90, 0, 0), 0.006, 16)
    m.cyl(0.014, 0.016, "LampGreen", (-0.62, -0.45, 0.69), (90, 0, 0), segs=14)
    # lamp over the table
    for s in (-1, 1):
        m.pipe([(s * 0.75, 0.36, 0.90), (s * 0.75, 0.36, 1.78), (s * 0.75, 0.0, 1.78)], 0.016, "SteelMatt", 0.08, 10)
    m.box((1.70, 0.14, 0.05), (0, 0, 1.77), "PlasticWhite", c=0.012)
    m.box((1.62, 0.09, 0.006), (0, 0, 1.742), "PlasticWhite", c=0.002)
    return m


def everything():
    yield from bottles()
    yield from boxes()
    yield old_pump()
    yield must_pump()
    yield hose("SM_Hose", 4)
    yield old_crusher()
    yield destemmer()
    yield sorting_table()
