"""The machines of the tractor barn: grandma's old Daubrac as a wreck and repaired, a modern vineyard tractor,
a self-driving one with a face, and the grape harvester. Front toward +X, origin at the centre of the footprint."""
import math

import numpy as np

from geo import TAU, V, Model, catmull, rrect


def wheels(m, rear, front, colours, tyre="ToyTyre", skip=()):
    """rear and front are (x, y, radius, width). The front ones steer."""
    rim, hub = colours
    for s, n in ((-1, "L"), (1, "R")):
        x, y, r, w = rear
        with m.part("WheelR" + n, (x, s * y, r), motion="spin", axis="y", note=r):
            m.wheel(r, w, (x, s * y, r), rim, hub, s, 11, tyre)
        x, y, r, w = front
        with m.part("Knuckle" + n, (x, s * (y - w * 0.6), r), motion="steer", axis="z", limits=(-40, 40)):
            m.cyl("ToyDark", 0.05, 0.16, (x, s * (y - w * 0.62), r), "z", 12, 0.01)
        if "F" + n not in skip:
            with m.part("WheelF" + n, (x, s * y, r), "Knuckle" + n, "spin", "y", note=r):
                m.wheel(r, w, (x, s * y, r), rim, hub, s, 0 if r < 0.4 else 9, tyre)
    m.rod("ToyDark", (rear[0], -rear[1], rear[2]), (rear[0], rear[1], rear[2]), 0.075, 14)
    m.rod("ToyDark", (front[0], -front[1] + front[3] * 0.5, front[2]), (front[0], front[1] - front[3] * 0.5, front[2]), 0.05, 12)
    m.socket("RearAxle", (rear[0], 0, 0))
    m.socket("FrontAxle", (front[0], 0, 0))


def hitch(m, x, z=0.42):
    with m.part("Lift", (x + 0.42, 0, z), motion="hinge", axis="y", limits=(-4, 42)):
        for s in m.sides():
            m.pipe("ToyDark", [(x + 0.42, 0.16, z), (x + 0.15, 0.18, z), (x, 0.24, z)], 0.030, 8, bend=0.08)
            m.ball("ToySteel", 0.050, (x, 0.25, z), 10)
        m.socket("Hitch", (x, 0, z), "Lift")


def steering(m, a, b, r=0.17, tilt=-55, mat="ToyDark"):
    a, b = V(a), V(b)
    m.rod("ToyDark", a, b, 0.022, 10)
    with m.at(tuple(b), (0, tilt, 0)):
        with m.part("SteeringWheel", (0, 0, 0), motion="steer", axis=tuple((b - a) / np.linalg.norm(b - a))):
            m.pipe(mat, [(r * math.cos(t), r * math.sin(t), 0) for t in np.linspace(0, TAU, 20, endpoint=False)], 0.022, 7, closed=True)
            for i in range(3):
                t = TAU * i / 3 + math.pi
                m.rod(mat, (0, 0, -0.02), (r * math.cos(t), r * math.sin(t), 0), 0.012, 6)
            m.cyl(mat, 0.04, 0.03, (0, 0, -0.01), "z", 12, 0.006)
    m.socket("SteeringWheelCentre", tuple(b))


def old(name, wreck):
    paint, cream = ("ToyTealFaded", "ToyCreamFaded") if wreck else ("ToyTeal", "ToyCream")
    metal = "ToyRust" if wreck else "ToyGrey"
    m = Model(name, 3)
    REAR, FRONT, RR = -0.56, 0.86, 0.62
    # gearbox, engine, bonnet with a rounded nose
    m.blob(metal, [(-0.92, 0.28, 0.40, 0.74), (-0.86, 0.38, 0.36, 0.82), (-0.20, 0.38, 0.38, 0.84), (0.0, 0.34, 0.40, 0.82)], 0.08)
    m.blob(metal, [(-0.02, 0.36, 0.38, 0.86), (0.90, 0.34, 0.40, 0.86)], 0.05)
    for s in m.sides():
        for i in range(4):
            m.cyl("ToyDark" if not wreck else "ToyRustLight", 0.045, 0.06, (0.16 + i * 0.17, 0.18, 0.68), "y", 12, 0.01)
    m.blob(paint, [(-0.02, 0.50, 0.82, 1.27), (0.02, 0.54, 0.80, 1.30), (0.55, 0.53, 0.80, 1.30), (0.92, 0.52, 0.62, 1.28), (1.06, 0.48, 0.58, 1.22), (1.12, 0.40, 0.62, 1.14)], 0.17, 5)
    m.pipe(cream, [(0.0, 0, 1.302), (0.55, 0, 1.302), (0.92, 0, 1.283), (1.06, 0, 1.223)], 0.022, 8)
    for s in m.sides():
        m.box(cream, (0.86, 0.02, 0.035), (0.46, 0.268, 1.10), bevel=0.008)
        for i in range(4):
            m.box("ToyDark", (0.030, 0.012, 0.13), (0.50 + i * 0.075, 0.262, 0.965), (0, 0, 0), bevel=0.004)
    # grille: a broad cream mouth
    m.pipe(cream, [(1.125, a, b) for a, b in rrect(0.32, 0.40, 0.12, 5, 0, 0.86)], 0.022, 8, closed=True)
    m.extrude("ToyDark", rrect(0.31, 0.39, 0.12, 5, 0, 0.86), 0.02, (1.118, 0, 0), plane="yz", bevel=0)
    for i in range(-2, 3):
        m.rod(cream, (1.135, i * 0.056, 0.69 + abs(i) * 0.015), (1.135, i * 0.056, 1.03 - abs(i) * 0.015), 0.013, 6)
    # eyes
    for s in (1, -1):
        hurt = wreck and s < 0
        m.rod("ToyDark", (0.90, s * 0.24, 1.06), (0.92, s * 0.34, 1.10), 0.022, 8)
        with m.at((0.95, s * 0.37, 1.14), (0, 32, -18) if hurt else (0, 0, 0)):
            m.eye((0, 0, 0), 0.105, paint)
    m.socket("HeadlampR", (1.0, 0.37, 1.14))
    m.socket("HeadlampL", (1.0, -0.37, 1.14))
    # exhaust
    p = "ToyRust" if wreck else "ToyDark"
    m.rod(p, (0.52, 0.16, 1.26), (0.52, 0.16, 1.50), 0.030, 10)
    m.lathe(p, [(0.03, 0), (0.06, 0.03), (0.06, 0.24), (0.03, 0.27)], (0.52, 0.16, 1.46), "z", 14)
    m.pipe(p, [(0.52, 0.16, 1.70), (0.52, 0.16, 1.86), (0.44, 0.16, 1.93)], 0.030, 10, bend=0.07)
    m.socket("Exhaust", (0.42, 0.16, 1.94))
    if not wreck:
        m.lathe("ToyWhite", [(0, 0), (0.035, 0), (0.06, 0.03), (0.06, 0.10), (0, 0.11)], (0.24, -0.13, 1.38), "z", 14)
        m.rod(p, (0.24, -0.13, 1.28), (0.24, -0.13, 1.40), 0.026, 8)
    # mudguards, seat, steering
    for s in (1, -1):
        m.mudguard(paint, RR + 0.06, 5, 150, s * 0.32, s * 0.72, (REAR, 0, RR), 0.05, 11)
        m.box("ToyDark", (0.42, 0.20, 0.03), (0.10, s * 0.27, 0.44), bevel=0.008)
        m.ball("ToyRust" if wreck else "ToyRed", 0.035, (REAR - 0.60, s * 0.52, RR + 0.40), 10)
    m.pipe("ToyDark", [(-0.30, 0, 0.82), (-0.55, 0, 0.90), (-0.66, 0, 1.02)], 1, bend=0.12, section=rrect(0.09, 0.03, 0.008, 1), up=(0, 0, 1))
    m.pillow("ToyRust" if wreck else "ToyLeather", [(1.00, 0.24, 0.32, -0.64), (1.02, 0.34, 0.42, -0.64), (1.06, 0.36, 0.45, -0.64), (1.085, 0.31, 0.40, -0.64)], 0.12, 5)
    m.blob("ToyRust" if wreck else "ToyLeather", [(-0.86, 0.32, 1.10, 1.27), (-0.84, 0.40, 1.04, 1.32), (-0.80, 0.40, 1.04, 1.32), (-0.78, 0.34, 1.08, 1.28)], 0.08, 4)
    m.socket("Driver", (-0.62, 0, 1.09))
    steering(m, (0.02, 0, 1.10), (-0.24, 0, 1.36))
    m.box(cream, (0.02, 0.30, 0.10), (-0.03, 0, 1.17), bevel=0.02)
    hitch(m, -1.24)
    wheels(m, (REAR, 0.52, RR, 0.34), (FRONT, 0.46, 0.35, 0.20), (cream, paint if not wreck else "ToyRust"), "ToyTyreOld" if wreck else "ToyTyre", ("FR",) if wreck else ())
    if wreck:
        for i, a in enumerate((4, 88)):
            m.box("ToyWoodOld", (0.36, 0.16, 0.13), (FRONT, 0.32, 0.065 + i * 0.13), (0, 0, a), bevel=0.012)
        with m.at((0.35, 0.86, 0.10), (90, 0, 0)):
            m.wheel(0.35, 0.20, (0, 0, 0), cream, "ToyRust", 1, 0, "ToyTyreOld")
        # rust patches, a bird's nest on the seat, a daisy through the footplate
        for x, y, z, l, h in ((0.30, 0.272, 0.90, 0.20, 0.10), (0.72, 0.268, 1.20, 0.16, 0.07), (0.20, -0.272, 1.19, 0.22, 0.08), (0.80, -0.264, 0.90, 0.18, 0.16)):
            m.extrude("ToyRustLight", rrect(l, h, 0.045, 3, x, z), 0.012, (0, y, 0), bevel=0.003)
        for x, y, l, w in ((0.28, 0.10, 0.22, 0.13), (0.72, -0.08, 0.18, 0.15)):
            m.extrude("ToyRustLight", rrect(l, w, 0.05, 3, x, y), 0.02, (0, 0, 1.296), plane="xy", bevel=0.004)
        for k in range(3):
            r = 0.10 + k * 0.018
            m.pipe("ToySack", [(-0.62 + r * math.cos(t) * (1 + 0.05 * math.sin(5 * t + k)), r * math.sin(t), 1.10 + k * 0.025) for t in np.linspace(0, TAU, 14, endpoint=False)], 0.022, 6, closed=True)
        for i in range(3):
            m.ball("ToyWater", 0.030, (-0.62 + 0.035 * math.cos(i * 2.1), 0.035 * math.sin(i * 2.1), 1.12), 8, 1.2)
        for at, f in (((0.12, -0.36, 0.0), True), ((-0.05, 0.42, 0), False), ((1.25, 0.05, 0), True), ((-0.95, -0.80, 0), False), ((0.62, 0.62, 0), True)):
            m.tuft(at, 6, 0.26, f)
    else:
        m.lathe("ToyAmber", [(0.045, 0), (0.05, 0.07), (0.035, 0.10), (0, 0.105)], (REAR, 0.52, RR + 0.12 + 0.03), "z", 14)
        m.socket("Beacon", (REAR, 0.52, 1.42))
    return m


def cab(m, x0, x1, w, z0, z1, paint):
    """Round-cornered cab with big windows."""
    cx, L = (x0 + x1) / 2, x1 - x0
    m.pillow("ToyDark", [(z0 - 0.02, L, w, cx), (z0 + 0.05, L, w, cx)], 0.10)
    for s in m.sides():
        for x, d in ((x0 + 0.04, 0.02), (x1 - 0.04, -0.05)):
            m.beam(paint, (x, w / 2 - 0.04, z0), (x + d, w / 2 - 0.06, z1), 0.06, 0.06, 0.015)
    with m.part("Glass"):
        m.pillow("ToyGlass", [(z0 + 0.04, L - 0.06, w - 0.05, cx), (z1, L - 0.12, w - 0.10, cx - 0.015)], 0.10)
    m.pillow(paint, [(z1 - 0.02, L + 0.04, w + 0.02, cx), (z1, L + 0.12, w + 0.10, cx), (z1 + 0.07, L + 0.12, w + 0.10, cx), (z1 + 0.13, L - 0.02, w - 0.05, cx), (z1 + 0.145, L - 0.30, w - 0.30, cx)], 0.15, 5)


def modern():
    m = Model("TractorModern", 5)
    REAR, FRONT, RR, RF = -0.66, 0.88, 0.62, 0.45
    m.blob("ToyGrey", [(-0.98, 0.34, 0.40, 0.90), (-0.92, 0.42, 0.36, 0.94), (0.98, 0.38, 0.40, 0.84), (1.10, 0.32, 0.44, 0.78)], 0.08)
    m.blob("ToyRed", [(0.06, 0.62, 0.82, 1.38), (0.12, 0.66, 0.80, 1.40), (0.60, 0.64, 0.78, 1.33), (0.98, 0.60, 0.74, 1.20), (1.16, 0.54, 0.72, 1.06), (1.22, 0.44, 0.74, 0.96)], 0.16, 5)
    for s in m.sides():
        m.extrude("ToyDark", [(0.22, 0.90), (0.86, 0.87), (0.94, 0.96), (0.84, 1.08), (0.22, 1.16)], 0.02, (0, 0.325, 0), bevel=0.006)
        for i in range(5):
            m.box("ToyGrey", (0.035, 0.02, 0.17), (0.30 + i * 0.115, 0.334, 1.0), (0, 16, 0), bevel=0.005)
        m.box("ToyWhite", (0.60, 0.014, 0.035), (0.42, 0.330, 1.225), (0, 7, 0), bevel=0.006)
        with m.at((1.195, 0.165, 1.005), (0, -14, 10)):
            m.eye((0, 0, 0), 0.085, "ToyDark")
    m.extrude("ToyDark", rrect(0.34, 0.11, 0.05, 4, 0, 0.82), 0.03, (1.215, 0, 0), plane="yz", bevel=0.006)
    m.blob("ToyDark", [(1.16, 0.34, 0.44, 0.66), (1.34, 0.34, 0.44, 0.66)], 0.05)
    m.socket("HeadlampR", (1.22, 0.17, 1.02))
    m.socket("HeadlampL", (1.22, -0.17, 1.02))
    m.pillow("ToyLeather", [(1.02, 0.34, 0.38, -0.52), (1.16, 0.36, 0.40, -0.52)], 0.09)
    m.socket("Driver", (-0.52, 0, 1.17))
    steering(m, (0.0, 0, 1.10), (-0.17, 0, 1.34), 0.15)
    cab(m, -0.92, 0.10, 0.90, 0.92, 1.84, "ToyRed")
    m.lathe("ToyAmber", [(0.05, 0), (0.055, 0.07), (0.04, 0.10), (0, 0.105)], (-0.76, 0.26, 1.96), "z", 14)
    m.socket("Beacon", (-0.76, 0.26, 2.04))
    for s in (1, -1):
        m.mudguard("ToyRed", RR + 0.06, 8, 150, s * 0.42, s * 0.76, (REAR, 0, RR), 0.055, 11)
        m.ball("ToyLamp", 0.045, (0.16, s * 0.30, 1.90), 10)
        m.box("ToyDark", (0.22, 0.18, 0.04), (0.10, s * 0.50, 0.50), bevel=0.01)
        m.pipe("ToyDark", [(0.06, s * 0.46, 1.78), (0.16, s * 0.60, 1.78)], 0.016, 7)
        m.box("ToyDark", (0.05, 0.13, 0.20), (0.17, s * 0.63, 1.68), bevel=0.02, seg=2)
        m.box("ToyRed", (0.03, 0.10, 0.05), (REAR - 0.62, s * 0.58, RR + 0.42), bevel=0.012)
    m.rod("ToySteel", (0.24, 0.36, 1.10), (0.20, 0.42, 2.06), 0.038, 12)
    m.socket("Exhaust", (0.20, 0.42, 2.10))
    hitch(m, -1.32)
    wheels(m, (REAR, 0.57, RR, 0.38), (FRONT, 0.52, RF, 0.28), ("ToyWhite", "ToyRed"))
    return m


def robot():
    """Self-driving, electric, and it looks where it is going."""
    m = Model("TractorRobot", 21)
    AX, R = 0.68, 0.42
    m.blob("ToyDark", [(-0.94, 0.52, 0.36, 0.66), (-0.88, 0.62, 0.32, 0.70), (0.88, 0.62, 0.32, 0.70), (0.94, 0.52, 0.36, 0.66)], 0.08)
    m.blob("ToyWhite", [(-1.10, 0.66, 0.74, 1.06), (-1.04, 0.80, 0.66, 1.16), (-0.90, 0.88, 0.62, 1.22), (0.20, 0.88, 0.62, 1.24), (0.72, 0.88, 0.62, 1.42), (1.00, 0.86, 0.62, 1.42), (1.12, 0.78, 0.66, 1.34), (1.17, 0.64, 0.74, 1.24)], 0.20, 6)
    # face
    m.blob("ToyScreen", [(1.10, 0.62, 0.86, 1.28), (1.175, 0.60, 0.87, 1.27), (1.19, 0.54, 0.90, 1.24)], 0.13, 5)
    for s in (1, -1):
        m.extrude("ToyEyes", rrect(0.085, 0.15, 0.042, 5, s * 0.13, 1.09), 0.02, (1.19, 0, 0), plane="yz", bevel=0.004)
    m.pipe("ToyEyes", [(1.196, 0.055 * math.cos(t), 0.985 + 0.028 * math.sin(t)) for t in np.linspace(math.pi, TAU, 7)], 0.009, 6)
    for s in m.sides():
        m.box("ToyWine", (1.50, 0.02, 0.09), (-0.15, 0.438, 0.86), bevel=0.008)
        m.box("ToyEyes", (1.50, 0.02, 0.022), (-0.15, 0.438, 0.785), bevel=0.004)
        m.ball("ToyLamp", 0.05, (1.10, 0.30, 0.76), 10)
    m.box("ToyDark", (0.98, 0.70, 0.04), (-0.38, 0, 1.235), bevel=0.012)
    for i in range(4):
        for j in range(3):
            m.box("ToyBlue", (0.215, 0.205, 0.02), (-0.73 + i * 0.235, -0.225 + j * 0.225, 1.258), bevel=0.004)
    m.rod("ToyDark", (0.78, 0, 1.40), (0.78, 0, 1.58), 0.028, 10)
    with m.part("Lidar", (0.78, 0, 1.62), motion="spin", axis="z"):
        m.lathe("ToyWine", [(0, 0), (0.08, 0), (0.095, 0.02), (0.095, 0.06), (0.07, 0.10), (0, 0.105)], (0.78, 0, 1.57), "z", 18)
        m.box("ToyEyes", (0.02, 0.06, 0.03), (0.872, 0, 1.61), bevel=0.004)
    m.lathe("ToyAmber", [(0.045, 0), (0.05, 0.06), (0.035, 0.09), (0, 0.095)], (-0.96, 0, 1.19), "z", 14)
    m.socket("Beacon", (-0.96, 0, 1.27))
    m.socket("HeadlampR", (1.17, 0.30, 0.76))
    m.socket("HeadlampL", (1.17, -0.30, 0.76))
    for s in (1, -1):
        for x in (AX, -AX):
            m.mudguard("ToyWhite", R + 0.05, 25, 155, s * 0.42, s * 0.72, (x, 0, R), 0.045, 8)
    hitch(m, -1.38)
    wheels(m, (-AX, 0.56, R, 0.28), (AX, 0.56, R, 0.28), ("ToyWine", "ToyWhite"))
    return m


def harvester():
    """Drives over a row of vines, 0.9 m wide and 1.75 m high inside."""
    m = Model("Harvester", 22)
    AX, R, WI, ZI = 0.98, 0.50, 0.45, 1.75
    for s in m.sides():
        with m.at((0, WI + 0.21, 0)):
            m.blob("ToyWine", [(-1.44, 0.30, 0.92, 1.96), (-1.36, 0.42, 0.82, 2.02), (1.36, 0.42, 0.82, 2.02), (1.44, 0.30, 0.92, 1.96)], 0.10)
            m.box("ToyCream", (2.3, 0.02, 0.07), (0, 0.212, 1.42), bevel=0.008)
            for i in range(5):
                m.box("ToyDark", (0.05, 0.02, 0.24), (-0.30 + i * 0.12, 0.212, 1.72), (0, 14, 0), bevel=0.006)
        m.eye((1.47, WI + 0.21, 1.66), 0.12, "ToyCream")
        m.mudguard("ToyCream", R + 0.06, 20, 160, WI + 0.20, WI + 0.60, (AX, 0, R), 0.05, 9)
        m.mudguard("ToyCream", R + 0.06, 20, 160, WI + 0.20, WI + 0.60, (-AX, 0, R), 0.05, 9)
    m.blob("ToyWine", [(-1.43, 1.56, ZI + 0.02, 2.12), (-1.34, 1.70, ZI, 2.18), (1.34, 1.70, ZI, 2.18), (1.43, 1.56, ZI + 0.02, 2.12)], 0.10)
    for s, n in ((-1, "L"), (1, "R")):
        with m.part("Shaker" + n, (0.60, s * 0.40, 1.2), motion="shake", axis="z", limits=(-8, 8)):
            m.rod("ToyDark", (0.60, s * 0.41, 0.80), (0.60, s * 0.41, 1.70), 0.035, 10)
            for i in range(5):
                z = 0.86 + i * 0.18
                m.pipe("ToyYellow", catmull([(0.60, s * 0.41, z), (0.20, s * 0.20, z), (-0.35, s * 0.18, z), (-0.75, s * 0.38, z)], 3), 0.026, 7)
        for x, f in ((AX, "F"), (-AX, "R")):
            y = WI + 0.40
            m.cyl("ToyDark", 0.10, 0.34, (x, s * (WI + 0.21), 0.72), "z", 16, 0.02)
            with m.part("Knuckle" + f + n, (x, s * (WI + 0.21), 0.55), motion="steer" if f == "F" else None, axis="z", limits=(-35, 35)):
                m.cyl("ToyDark", 0.085, 0.20, (x, s * (WI + 0.20), 0.55), "z", 14, 0.02)
            with m.part("Wheel" + f + n, (x, s * y, R), "Knuckle" + f + n, "spin", "y", note=R):
                m.wheel(R, 0.32, (x, s * y, R), "ToyCream", "ToyWine", s, 10)
    # hopper full of grapes behind the cab
    k = lambda z, L, W: [(-0.72 + a, b, z) for a, b in rrect(L, W, 0.14, 4)]
    with m.part("Bin", (-1.30, 0, 2.20), motion="hinge", axis="y", limits=(-55, 0)):
        m.loft("ToyCream", [k(2.12, 0.92, 0.90), k(2.18, 1.0, 1.0), k(2.66, 1.24, 1.36), k(2.70, 1.24, 1.36), k(2.70, 1.14, 1.26), k(2.30, 0.92, 0.92)])
        with m.part("Load", (-0.72, 0, 2.62), "Bin", "slide", "z", (-0.38, 0)):
            m.grapes(-1.23, -0.21, 1.14, 2.60, 0.18, 0.075, 0.125)
    with m.at((0.78, 0, 2.12)):
        m.pillow("ToyLeather", [(0.12, 0.34, 0.38, -0.10), (0.28, 0.36, 0.40, -0.10)], 0.09)
        m.socket("Driver", (-0.10, 0, 0.29))
        steering(m, (0.32, 0, 0.18), (0.18, 0, 0.46), 0.15)
        cab(m, -0.42, 0.52, 0.98, 0.04, 0.96, "ToyWine")
        m.lathe("ToyAmber", [(0.05, 0), (0.055, 0.07), (0.04, 0.10), (0, 0.105)], (-0.28, 0.28, 1.08), "z", 14)
        m.socket("Beacon", (-0.28, 0.28, 1.16))
    m.rod("ToySteel", (-0.02, -0.50, 2.10), (-0.02, -0.50, 2.86), 0.045, 12)
    m.socket("Exhaust", (-0.02, -0.50, 2.90))
    m.socket("HeadlampR", (1.52, 0.66, 1.66))
    m.socket("HeadlampL", (1.52, -0.66, 1.66))
    for i in range(5):
        m.box("ToySteel", (0.30, 0.05, 0.035), (0.60, -WI - 0.47, 0.95 + i * 0.24), bevel=0.008)
    m.socket("RearAxle", (-AX, 0, 0))
    m.socket("FrontAxle", (AX, 0, 0))
    return m


MODELS = {"TractorOldWreck": lambda: old("TractorOldWreck", True), "TractorOld": lambda: old("TractorOld", False), "TractorModern": modern,
          "TractorRobot": robot, "Harvester": harvester}
