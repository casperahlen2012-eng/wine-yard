"""Every animation of the people, written as functions of time (0..1 through the clip)."""
import numpy as np

from rig import Pose, axis_angle, frame, rx, ry, rz, skeleton, unit

TAU = 2 * np.pi
CLIPS = {}


def clip(name, seconds, loop=True, speed=0.0, tool=None):
    def add(f):
        CLIPS[name] = dict(make=f, seconds=seconds, loop=loop, speed=speed, tool=tool)
        return f
    return add


# ------------------------------------------------------------------ timing
def ease(a):
    a = np.clip(a, 0, 1)
    return a * a * a * (a * (6 * a - 15) + 10)


def keys(t, *points, loop=True):
    """Smooth path through (time, value) points; eases in and out of every key."""
    points = [(k, np.asarray(v, float)) for k, v in points]
    if loop:
        t = t % 1
        points = [(points[-1][0] - 1, points[-1][1])] + points + [(points[0][0] + 1, points[0][1])]
    if t <= points[0][0]:
        return points[0][1]
    for (a, va), (b, vb) in zip(points, points[1:]):
        if t <= b:
            return va + (vb - va) * ease((t - a) / max(b - a, 1e-6))
    return points[-1][1]


def wave(t, cycles=1, phase=0.0):
    return np.sin(TAU * (t * cycles + phase))


def swing_pose(t, soft=1.0, blink=0):
    """Breathing and a slow shift of weight, the base of every standing clip."""
    p = Pose()
    b, w = wave(t, 1) * soft, wave(t, 1, .2) * soft
    p.move = np.array([0.004 * w, 0.012 * w, -0.012 - 0.003 * b])
    p.spine(lean=2 + 1.0 * b, side=-1.0 * w, twist=0, hips=(0, 1.2 * w, 0))
    p.look(down=2 - 0.8 * b, turn=3 * w)
    p.foot("l", x=0.03, y=0.12).foot("r", x=-0.04, y=-0.12)
    p.arm("l", swing=2 + b, bend=16, out=9).arm("r", swing=4 - b, bend=18, out=9)
    return p


# ------------------------------------------------------------------ walking
def gait(t, stride_time, speed, lean=3, hips_yaw=5, bounce=0.016, drop=0.022, wide=0.075, lift=0.045, heel=16, toe_off=52, stance=0.62, forward=0.45):
    """Legs, hips and back of a walk on the spot: the ground slides back at `speed`."""
    p = Pose()
    travel = speed * stride_time * stance
    front, back = travel * forward, -travel * (1 - forward)
    for side, off in (("l", 0.0), ("r", 0.5)):
        f = (t + off) % 1
        s = 1 if side == "l" else -1
        if f < stance:
            x = front + (back - front) * f / stance
            pitch = -heel * (1 - ease(f / .10)) if f < .10 else toe_off * ease((f - .36) / (stance - .36)) * .92 if f > .36 else 0
            up = 0
        else:
            u = (f - stance) / (1 - stance)
            # leaves and lands at ground speed, so the foot never skids
            v = -travel / stance * (1 - stance)
            h00, h10, h01, h11 = 2 * u**3 - 3 * u**2 + 1, u**3 - 2 * u**2 + u, -2 * u**3 + 3 * u**2, u**3 - u**2
            x = h00 * back + h10 * v * .5 + h01 * front + h11 * v * .5
            pitch = keys(u, (0, toe_off * .92), (.15, toe_off), (.62, 2), (.92, -heel), (1, -heel), loop=False)
            up = lift * np.sin(np.pi * u) ** 1.3
        p.foot(side, x=x, y=s * wide, lift=up, pitch=float(pitch), yaw=s * 6)
    c = np.cos(TAU * t)                            # +1 when the left foot lands in front
    p.move = np.array([0.0, 0.016 * np.sin(TAU * (t - .06)), -drop - bounce * np.cos(2 * TAU * (t - .06))])
    p.spine(lean=lean, side=2.0 * np.sin(TAU * (t - .06)), twist=hips_yaw * 1.9 * c, hips=(-hips_yaw * c, 2.6 * np.sin(TAU * (t - .06)), lean * .2))
    p.look(down=4 - lean * .6 + 1.0 * np.cos(2 * TAU * t), turn=-hips_yaw * .9 * c)
    return p, c


def swing_arms(p, c, amount=22, bend=22, out=9, side="lr"):
    if "l" in side:
        p.arm("l", swing=-2 - amount * c, bend=bend * .7 + 12 * max(0, -c), out=out)
    if "r" in side:
        p.arm("r", swing=-2 + amount * c, bend=bend * .7 + 12 * max(0, c), out=out)
    return p


@clip("Walk", 32 / 30, speed=1.3)
def walk(t):
    return swing_arms(*gait(t, 32 / 30, 1.3))


@clip("WalkTired", 40 / 30, speed=0.9)
def walk_tired(t):
    p, c = gait(t, 40 / 30, .9, lean=11, hips_yaw=4, bounce=.012, drop=.045, lift=.028, heel=10, toe_off=40, wide=.09)
    return swing_arms(p, c, 13, 16, 7)


@clip("Run", 20 / 30, speed=3.6)
def run(t):
    p, c = gait(t, 20 / 30, 3.6, lean=13, hips_yaw=7, bounce=-.034, drop=.070, lift=.20, heel=6, toe_off=62, stance=.36, wide=.055, forward=.42)
    for s, k in (("l", -c), ("r", c)):
        p.arm(s, swing=6 + 38 * k, bend=84 + 14 * k, out=12)
        p.grip[s] = .55
    return p


def both_hands(p, pos, turn, half, low=0.0, side_grip=True, elbow=(-.6, .5, -.5)):
    """Hands left and right of something carried; also places the bone it hangs on."""
    p.both = (np.asarray(pos, float), turn)
    for s, k in (("l", 1), ("r", -1)):
        at = p.both[0] + turn @ np.array([0, k * half, low])
        z = turn @ (np.array([.75, 0, .66]) if side_grip else np.array([0, -k, 0]))
        y = turn @ (np.array([.7, 0, -.7]) if side_grip else np.array([1., 0, 0]))
        p.hold(s, at, z, y, (elbow[0], k * elbow[1], elbow[2]), grip=.55 if side_grip else .85)
    return p


@clip("WalkCarry", 34 / 30, speed=1.1, tool="crate")
def walk_carry(t):
    p, c = gait(t, 34 / 30, 1.1, lean=-3, hips_yaw=3, bounce=.012, drop=.034, lift=.035, toe_off=44, wide=.09)
    p.look(down=6)
    bob = p.move[2] + .034
    return both_hands(p, (.36, .4 * p.move[1], .98 + bob * .8), rz(-1.5 * c) @ ry(-3), .245)


@clip("PushWalk", 38 / 30, speed=0.9, tool="wheelbarrow")
def push_walk(t):
    p, c = gait(t, 38 / 30, .9, lean=16, hips_yaw=3, bounce=.010, drop=.050, lift=.032, toe_off=48, wide=.10)
    p.look(down=-6)
    return both_hands(p, (.40, 0, .80 + .006 * np.cos(2 * TAU * t)), np.eye(3), .28, side_grip=False, elbow=(-.8, .35, -.3))


@clip("WalkTool", 32 / 30, speed=1.3, tool="hoe")
def walk_tool(t):
    p, c = gait(t, 32 / 30, 1.3)
    swing_arms(p, c, 22, 22, side="l")
    # the handle rests on the right shoulder, working end behind
    p.hold("r", (.24, -.33, 1.02 + .8 * (p.move[2] + .03)), (.60, .06, -.56), (.45, 0, .5), (-.3, -.6, -.9))
    return p


@clip("SprayWalk", 42 / 30, speed=0.8, tool="sprayer")
def spray_walk(t):
    p, c = gait(t, 42 / 30, .8, lean=5, hips_yaw=3, bounce=.010, drop=.034, lift=.03, toe_off=40, wide=.09)
    s = wave(t, 1)
    p.look(down=6, turn=-20 + 10 * s)
    p.hold("r", (.36, -.24 + .10 * s, 1.02 + .07 * wave(t, 2)), unit([.88, -.25 + .5 * s, .28 + .15 * wave(t, 2)]), (0, 0, -1), (-.4, -.6, -.7))
    p.hold("l", (.16, .27, .92 + .05 * wave(t, 2)), (1, 0, 0), (0, -.3, -1), (-.6, .5, -.2), grip=.8)   # pump lever
    return p


@clip("Scatter", 44 / 30, speed=0.8, tool="seedbag")
def scatter(t):
    p, c = gait(t, 44 / 30, .8, lean=5, hips_yaw=3, bounce=.010, drop=.034, lift=.03, toe_off=40, wide=.09)
    at = keys(t, (0, (.24, .10, .98)), (.18, (.24, .10, .95)), (.52, (.48, -.34, 1.08)), (.66, (.38, -.55, 1.02)), (.84, (.32, -.22, 1.02)))
    p.hold("r", at, unit([.2, .8, .45]), unit([.9, -.35, -.1]), (-.3, -.8, -.5), grip=float(keys(t, (0, .5), (.2, .8), (.42, .75), (.56, .05), (.8, .2))))
    p.hold("l", (.23, .20, .90), (.8, -.5, .3), (.3, .2, -1), (-.4, .7, -.5), grip=.5)
    p.look(down=10, turn=-14 * ease((np.sin(TAU * (t - .3)) + 1) / 2))
    return p


# ------------------------------------------------------------------ standing about
@clip("Idle", 4)
def idle(t):
    return swing_pose(t)


@clip("IdleLook", 7)
def idle_look(t):
    p = swing_pose(t)
    turn = float(keys(t, (0, 0), (.12, 0), (.25, 42), (.42, 38), (.56, -40), (.76, -36), (.92, 0)))
    p.look(down=float(keys(t, (0, 2), (.25, -4), (.45, 6), (.60, -3), (.92, 2))), turn=turn)
    p.spine(lean=1, twist=turn * .28, side=1.2 * wave(t, 1, .2))
    # right hand on the hip
    p.hold("r", (.03, -.215, .985), (.75, .2, .45), (.15, .75, -.65), (-.75, -.9, -.1), grip=.25)
    return p


@clip("Talk", 5)
def talk(t):
    p = swing_pose(t)
    a = keys(t, (0, (.24, -.20, 1.02)), (.16, (.36, -.24, 1.16)), (.27, (.34, -.16, 1.08)), (.38, (.40, -.28, 1.18)), (.55, (.26, -.18, 1.04)), (.75, (.24, -.20, 1.0)))
    b = keys(t, (0, (.22, .18, 1.00)), (.38, (.24, .20, 1.03)), (.60, (.37, .27, 1.16)), (.70, (.35, .20, 1.10)), (.82, (.24, .18, 1.01)))
    p.hold("r", a, unit([.35, .55, .8]), unit([.9, .1, .25]), (-.4, -.6, -.8), grip=.12)
    p.hold("l", b, unit([.35, -.55, .8]), unit([.9, -.1, .25]), (-.4, .6, -.8), grip=.12)
    p.look(down=3 + 4 * wave(t, 3) * float(keys(t, (.1, 0), (.3, 1), (.6, .5), (.9, 0))), turn=6 * wave(t, 1), tilt=4 * wave(t, 2))
    return p


@clip("TasteWine", 7, tool="glass")
def taste_wine(t):
    p = swing_pose(t)
    # swirl, smell, sip, lower
    at = keys(t, (0, (.30, -.13, 1.10)), (.30, (.30, -.13, 1.12)), (.40, (.46, -.06, 1.47)), (.52, (.46, -.06, 1.47)), (.60, (.45, -.04, 1.51)), (.70, (.45, -.04, 1.51)), (.84, (.30, -.13, 1.10)))
    tip = float(keys(t, (0, 0), (.40, 0), (.44, 28), (.52, 28), (.60, 58), (.68, 62), (.80, 0)))
    s = float(keys(t, (0, 0), (.06, 1), (.24, 1), (.32, 0)))
    at = at + s * .018 * np.array([np.cos(TAU * t * 12), np.sin(TAU * t * 12), 0])
    p.hold("r", at, ry(-tip) @ np.array([0.0, 0, 1]), ry(-tip) @ unit([.55, .8, 0]), (-.35, -.75, -.7), grip=.6)
    p.look(down=float(keys(t, (0, 14), (.28, 14), (.42, 10), (.52, 8), (.62, -16), (.70, -18), (.84, 4))))
    return p


@clip("Wave", 2.6, loop=False)
def wave_clip(t):
    p = swing_pose(t)
    u = float(keys(t, (0, 0), (.24, 1), (.76, 1), (1, 0), loop=False))
    k = np.sin(TAU * t * 4.2) * u
    p.arm("r", swing=4 + 20 * u, bend=18, out=9)
    low, high = np.array([.08, -.24, .80]), np.array([.18, -.56 - .09 * k, 1.58])
    mid = np.array([.42, -.38, 1.15]) * np.sin(np.pi * u) * .35
    p.hold("r", low + (high - low) * u + mid, (1 - u) * np.array([.95, .3, 0]) + u * unit([.05, 1, .15 * k]), (1 - u) * np.array([.2, 0, -1]) + u * unit([.05, -.30 * k, 1]), (-.25, -.9, -.5), grip=.12)
    p.look(down=-5 * u, turn=-8 * u)
    return p


@clip("Cheer", 1.6, loop=True)
def cheer(t):
    p = swing_pose(0)
    jump = max(0, np.sin(TAU * t)) ** 1.2 * .13
    dip = max(0, -np.sin(TAU * t)) ** 1.5 * .09
    p.move = np.array([0, 0, jump - dip - .01])
    for s, k in (("l", 1), ("r", -1)):
        p.foot(s, x=0, y=k * .12, lift=jump * .8, pitch=min(48, jump * 420))
        z = 1.62 + .22 * np.sin(TAU * t) + jump
        p.hold(s, (.16, k * (.55 + .04 * np.cos(TAU * t)), z), (.95, -k * .3, 0), (0, k * .12, 1), (-.2, k * .9, -.3), grip=.95)
    p.spine(lean=-5 + dip * 160)
    p.look(down=-14)
    return p


@clip("WipeSweat", 3.4, loop=False)
def wipe(t):
    p = swing_pose(t)
    u = float(keys(t, (0, 0), (.28, 1), (.68, 1), (1, 0), loop=False))
    y = float(keys(t, (.26, -.10), (.60, .10), loop=False))
    low, high = np.array([.08, -.24, .80]), np.array([.47, y, 1.56])
    p.hold("r", low + (high - low) * u + np.array([.20, -.10, 0]) * np.sin(np.pi * u), (1 - u) * np.array([.95, .3, 0]) + u * np.array([-.2, 0, 1.]), (1 - u) * np.array([.2, 0, -1]) + u * np.array([-.1, 1., .1]), (.5, -.9, .1), grip=.35)
    p.spine(lean=2 + 5 * u)
    p.look(down=10 * u, turn=-60 * y * u)
    p.arm("l", swing=0, bend=16, out=10)
    return p


# ------------------------------------------------------------------ work among the vines
def work_stance(t, lean=20, twist=0, drop=.05, front="l", spread=.16, step=.13):
    p = swing_pose(t, .6)
    p.move = p.move + [-.02 - lean * .0016, 0, -drop]
    p.spine(lean=lean, twist=twist, hips=(twist * .25, 0, lean * .35))
    k = 1 if front == "l" else -1
    p.foot("l", x=step * k, y=spread).foot("r", x=-step * k, y=-spread, pitch=0)
    return p


@clip("Prune", 4.6, tool="secateurs")
def prune(t):
    p = work_stance(t, 13, float(keys(t, (0, -8), (.45, 8), (.75, 0))), .03)
    # three cuts at different heights; the left hand holds and throws the cane away
    at = keys(t, (0, (.50, -.14, 1.18)), (.10, (.56, -.08, 1.20)), (.20, (.56, -.08, 1.20)), (.34, (.52, .04, 1.02)), (.46, (.57, .07, 1.01)), (.56, (.57, .07, 1.01)), (.70, (.50, -.20, .92)), (.80, (.56, -.18, .90)), (.90, (.56, -.18, .90)))
    left = keys(t, (0, (.50, .10, 1.26)), (.20, (.55, .06, 1.27)), (.26, (.50, .12, 1.25)), (.36, (.52, .18, 1.12)), (.56, (.56, .19, 1.10)), (.66, (.22, .46, .95)), (.76, (.50, .02, 1.02)), (.90, (.55, -.03, 1.02)))
    snip = max(float(keys(t, *[(c - .05, 0), (c, 1), (c + .04, 0)], loop=False)) for c in (.16, .52, .86))
    p.hold("r", at, unit([.92, .28, .22]), unit([.1, .75, -.6]), (-.3, -.75, -.6), grip=.55 + .4 * snip)
    p.hold("l", left, unit([.2, -.4, .9]), unit([.95, -.2, .1]), (-.3, .75, -.6), grip=float(keys(t, (0, .7), (.24, .7), (.30, .25), (.38, .75), (.60, .75), (.66, .1), (.78, .7))))
    p.look(down=16 + float(keys(t, (0, -6), (.45, 2), (.85, 8))), turn=float(keys(t, (0, -6), (.45, 6), (.60, 16), (.80, -10))))
    return p


def _pick(t, lean, z, drop, crate):
    p = work_stance(t, lean, float(keys(t, (0, -4), (.42, -4), (.58, 24), (.68, 24), (.84, -4))), drop, spread=.19, step=.10)
    h = np.array([0, 0, z])
    right = keys(t, (0, (.52, -.13, .04)), (.12, (.57, -.03, .06)), (.32, (.57, -.03, .06)), (.46, (.46, -.15, .04)), (.80, (.48, -.17, .04))) + h
    left = keys(t, (0, (.53, .10, -.02)), (.12, (.57, .03, -.04)), (.36, (.57, .03, -.05)), (.44, (.45, .10, -.02)), (.60, crate + np.array([0, 0, .10]) - h), (.67, crate - h), (.84, (.50, .12, 0))) + h
    snip = max(float(keys(t, (c - .05, 0), (c, 1), (c + .04, 0), loop=False)) for c in (.20, .31))
    p.hold("r", right, unit([.75, .62, .1]), unit([.3, .3, -.9]), (-.3, -.75, -.6), grip=.55 + .4 * snip)
    p.hold("l", left, unit([.45, -.35, .8]), unit([.75, -.1, -.65]), (-.2, .8, -.5), grip=float(keys(t, (0, .1), (.13, .45), (.62, .45), (.68, .05), (.9, .1))))
    p.look(down=20 + lean * .1, turn=float(keys(t, (0, 0), (.44, 0), (.58, 30), (.68, 30), (.84, 0))))
    return p


@clip("PickGrapes", 3.6, tool="secateurs")
def pick(t):
    return _pick(t, 27, .92, .09, np.array([.26, .47, .56]))


@clip("PickLow", 3.8, tool="secateurs")
def pick_low(t):
    """Squatting on the heels, for the lowest bunches."""
    p = _pick(t, 24, .62, 0, np.array([.22, .50, .34]))
    p.move = p.move + [-.10, 0, -.40]
    p.foot("l", x=.12, y=.17, knee=(1, .45, 0)).foot("r", x=-.10, y=-.15, pitch=38, knee=(1, -.45, 0))
    return p


def long_tool(p, low, up, blade, reach=.45, flip=False, elbow_r=(-.4, -.7, -.5), elbow_l=(-.5, .8, -.3)):
    """Right hand at `low`, left hand further up the handle; `up` points up the handle, `blade` where it faces."""
    up = unit(up)
    p.hold("r", low, up, blade, elbow_r)
    high = np.asarray(low) + up * reach
    p.hold("l", high, -up if flip else up, np.asarray(blade, float) + [0, -.5, 0], elbow_l)
    return p


@clip("Hoe", 1.9, tool="hoe")
def hoe(t):
    a = float(keys(t, (0, 1), (.10, 1), (.34, 0), (.46, 0), (.70, .28), (.90, 1)))       # 1 raised, 0 in the soil
    pull = float(keys(t, (0, 0), (.34, 0), (.66, 1), (.90, 0)))
    p = work_stance(t, 30 - 14 * a + 3 * pull, -6 + 8 * a, .07 - .03 * a, step=.17)
    low = np.array([.52 - .10 * pull, -.10, .80 + .34 * a + .02 * pull])
    slope = 48 - 44 * a - 10 * pull                # handle from upright (90) towards level
    up = np.array([-np.cos(np.radians(slope)), .22, np.sin(np.radians(slope))])
    long_tool(p, low, up, (np.sin(np.radians(slope)) * -1, 0, -np.cos(np.radians(slope))), .42)
    p.look(down=14 - 6 * a)
    return p


@clip("Dig", 2.6, tool="spade")
def dig(t):
    push = float(keys(t, (0, 0), (.18, 1), (.34, 1), (.52, 0)))
    lift = float(keys(t, (.0, 0), (.36, 0), (.58, 1), (.70, 1), (.88, 0)))
    turn = float(keys(t, (0, 0), (.50, 0), (.68, 1), (.76, 1), (.92, 0)))
    p = work_stance(t, 26 + 8 * push - 6 * lift, -6 + 26 * turn, .08 + .03 * push, spread=.17, step=.16)
    low = np.array([.42 + .06 * lift, -.06 + .16 * turn, .60 - .13 * push + .16 * lift])
    up = unit([-.42 - .55 * lift, .16 - .35 * turn, .92 - .35 * lift])
    long_tool(p, low, up, (1, 0, .4), .40, elbow_l=(-.6, .7, .1))
    # the left foot stamps on the blade
    s = float(keys(t, (0, 0), (.10, 1), (.30, 1), (.44, 0)))
    if s > 0:
        p.foot("l", x=.16 + .10 * s, y=.16 - .08 * s, lift=s * (.24 - .13 * push))
    p.look(down=16, turn=18 * turn)
    return p


@clip("Uproot", 3.0, tool="spade")
def uproot(t):
    k = float(keys(t, (0, 0), (.20, .55), (.32, .30), (.50, .75), (.60, .55), (.78, 1), (.90, .1)))
    p = work_stance(t, 42 - 34 * k, 0, .16 - .06 * k, spread=.22, step=.05)
    p.move = p.move + [-.10 * k, 0, 0]
    z = .48 + .22 * k
    up = unit([-.25 * k - .05, 0, 1])
    long_tool(p, (.46 - .12 * k, -.03, z), up, (1, 0, 0), .20, elbow_l=(-.5, .8, -.5))
    p.look(down=14 - 18 * k)
    return p


@clip("Scythe", 2.2, tool="scythe")
def scythe(t):
    s = float(keys(t, (0, 1), (.08, 1), (.48, -1), (.58, -1)))           # +1 right, -1 left
    p = work_stance(t, 20, -34 * s, .07, spread=.21, step=.10)
    p.move = p.move + [0, .03 * -s, 0]
    turn = rz(-42 * s)
    low = turn @ np.array([.42, -.04, 0]) + [.02, -.04, .80 + .05 * abs(s)]
    up = turn @ np.array([-.62, .30, .72])
    long_tool(p, low, up, turn @ np.array([.5, .8, -.1]), .42, elbow_l=(-.3, .9, .1))
    p.look(down=14, turn=16 * s)
    return p


@clip("Plant", 5.0, tool=None)
def plant(t):
    """On one knee: open the soil, set the young vine, press the earth down."""
    p = swing_pose(t, .5)
    dig_ = float(keys(t, (0, 0), (.05, 1), (.34, 1), (.40, 0)))
    press = float(keys(t, (.60, 0), (.66, 1), (.90, 1), (.96, 0)))
    p.move = np.array([-.10, 0, -.475])
    p.spine(lean=36 + 5 * press, hips=(0, 0, 16))
    p.foot("l", x=.24, y=.15, knee=(1, .25, 0))
    a = p.joints[p.i("foot_r")]
    p.feet["r"] = (np.array([-.52, -.13, .115]), ry(82), np.array([.75, -.12, -.9]), -50)
    d = .05 * wave(t, 9) * dig_
    b = .035 * max(0, wave(t, 8)) * press
    reach = keys(t, (0, (.52, 0, .15)), (.34, (.52, 0, .13)), (.44, (.26, -.16, .30)), (.54, (.52, 0, .22)), (.64, (.52, 0, .15)), (.92, (.52, 0, .15)))
    for s, k in (("l", 1), ("r", -1)):
        out = .08 + d * k * .6 + .03 * press
        at = np.array([reach[0] - d, k * out + (reach[1] if s == "r" else 0), (reach[2] if s == "r" else min(reach[2], .20)) + b])
        flat = np.array([.35, -k * .9, .15])
        p.hold(s, at, flat, unit([.75, 0, -.65 + .35 * press]), (-.4, k * .9, .1), grip=float(keys(t, (0, .4), (.38, .3), (.46, .7), (.56, .7), (.62, .15), (.92, .15))))
    p.look(down=16)
    return p


@clip("WaterCan", 4.0, tool="can")
def water(t):
    s = wave(t, 1)
    p = work_stance(t, 13, -8 + 12 * s, .03, step=.12)
    tilt = 34 + 5 * wave(t, 2)
    p.hold("r", (.42, -.17 + .14 * s, .80), ry(tilt) @ np.array([0., 0, 1]), rz(14 * s) @ ry(tilt) @ np.array([1., 0, 0]), (-.5, -.7, -.4))
    p.hold("l", (.26, .02 + .13 * s, .74), unit([.5, -.8, .2]), unit([.6, -.4, -.7]), (-.4, .8, -.5), grip=.4)
    p.look(down=20, turn=10 * s)
    return p


# ------------------------------------------------------------------ winery and yard
@clip("CrankPress", 2.4, tool=None)
def crank(t):
    """Walks a long press bar to and fro: hands at chest height on a bar across."""
    k = float(keys(t, (0, 0), (.50, 1), (.60, 1)))
    p = work_stance(t, 15 + 12 * k, 0, .06 + .03 * k, step=.20)
    p.move = p.move + [-.06 + .16 * k, 0, 0]
    x = .36 + .20 * k
    for s, y in (("l", .20), ("r", -.20)):
        p.hold(s, (x, y, 1.10), (0, -1 if s == "l" else 1, 0), (.9, 0, .4), (-.6, .5 if s == "l" else -.5, -.7), grip=.9)
    p.look(down=4 + 6 * k)
    return p


@clip("BottleTable", 5.0, tool=None)
def bottle(t):
    """Fills, corks and puts away bottles at a table 0.9 m high."""
    p = work_stance(t, 9, float(keys(t, (0, 14), (.30, 0), (.72, -16), (.90, 0))), .01, step=.03, spread=.13)
    left = keys(t, (0, (.36, .36, 1.02)), (.14, (.38, .34, 1.0)), (.30, (.42, .06, 1.0)), (.60, (.42, .05, 1.0)), (.76, (.40, .16, 1.0)), (.92, (.34, .36, 1.06)))
    right = keys(t, (0, (.40, -.18, 1.02)), (.26, (.40, -.06, 1.12)), (.36, (.42, .03, 1.24)), (.44, (.42, .04, 1.17)), (.50, (.42, .04, 1.24)), (.56, (.42, .04, 1.16)), (.64, (.42, .02, 1.04)), (.78, (.42, -.36, 1.02)), (.92, (.38, -.20, 1.02)))
    p.hold("l", left, unit([.1, -.1, 1]), unit([.9, -.4, 0]), (-.4, .8, -.5), grip=float(keys(t, (0, .2), (.12, .65), (.62, .65), (.70, .2))))
    p.hold("r", right, unit([.2, .5, .7]), unit([.8, .5, -.2]), (-.4, -.8, -.4), grip=float(keys(t, (0, .2), (.30, .5), (.58, .5), (.66, .65), (.76, .65), (.84, .15))))
    p.look(down=20, turn=float(keys(t, (0, 20), (.30, 2), (.60, 2), (.78, -22), (.94, 10))))
    return p


def _lift(u):
    """0 = crate on the ground, 1 = crate in the arms."""
    d = 1 - ease(u * 1.08)
    p = swing_pose(0, 0)
    p.move = np.array([-.13 * d, 0, -.012 - .40 * d])
    p.spine(lean=-3 + 34 * d, hips=(0, 0, 20 * d))
    for s, k in (("l", 1), ("r", -1)):
        p.foot(s, x=-.02 + .05 * k, y=k * .16, knee=(1, k * .5 * d + k * .1, 0), pitch=0)
    z = .98 - .72 * (1 - ease(np.clip((u - .28) / .72, 0, 1)))
    x = .36 + .05 * d + .04 * np.sin(np.pi * u)
    p.look(down=10 * d + 6)
    reach = ease(np.clip(u / .28, 0, 1))
    both_hands(p, (x, 0, z), ry(-3), .245 + .07 * (1 - reach))
    return p


@clip("Lift", 1.7, loop=False, tool="crate")
def lift(t):
    return _lift(t)


@clip("PutDown", 1.7, loop=False, tool="crate")
def put_down(t):
    return _lift(1 - t)


def seated(t, height=.46, forward=.42):
    """Hips on a seat; the seat top is `height` above the feet."""
    p = Pose()
    hip = p.joints[p.i("thigh_l")][2]
    p.move = np.array([0, 0, height + .085 - hip])
    p.spine(lean=2 + wave(t, 1), hips=(0, 0, -8))
    for s, k in (("l", 1), ("r", -1)):
        p.foot(s, x=forward, y=k * .13, knee=(.7, k * .12, .8))
    return p


def _drive(t, seat, wheel, radius, tilt, feet):
    """Driver: the seat is `seat` metres above the feet, the wheel centre and feet are relative to it."""
    p = seated(t, height=seat, forward=feet)
    a = 9 * wave(t, 1) + 4 * wave(t, 3)
    centre = np.array([wheel[0], 0, seat + wheel[1]])
    turn = ry(-tilt)                               # out of the flat, facing the driver
    for s, k in (("l", 1), ("r", -1)):
        ang = np.radians(82 * k + a)
        rim = np.array([np.cos(ang), np.sin(ang), 0.0])
        tangent = turn @ np.array([-np.sin(ang), np.cos(ang), 0.0]) * k
        p.hold(s, centre + turn @ (rim * radius), tangent, turn @ np.array([0., 0, -1]) + [.6, 0, 0], (-.3, k * .7, -.8), grip=.85)
    p.move = p.move + [0, 0, .003 * wave(t, 14)]
    p.look(down=6, turn=float(keys(t, (0, 0), (.3, 14), (.45, 12), (.6, -4), (.8, -16), (.95, 0))))
    p.offset = np.array([0, 0, -seat])             # the seat point is the origin
    return p


@clip("Drive", 4.0)
def drive(t):
    """Grandma's tractor: seat 0.63 above the foot plates."""
    return _drive(t, .63, (.38, .27), .17, 60, .62)


@clip("DriveCab", 4.0)
def drive_cab(t):
    """Modern cab: seat 0.40 above the floor, legs further forward."""
    return _drive(t, .40, (.35, .17), .15, 45, .60)


@clip("Sit", 5.0)
def sit(t):
    p = seated(t, forward=.36)
    for s, k in (("l", 1), ("r", -1)):
        p.hold(s, (.33, k * .13, .64), unit([.35, -k * .9, .1]), unit([.9, 0, -.35]), (-.3, k * .8, -.4), grip=.15)
    p.look(down=4 + 2 * wave(t, 1), turn=float(keys(t, (0, 0), (.25, 18), (.45, 16), (.7, -10), (.95, 0))))
    return p


# ------------------------------------------------------------------ baking
def lift_head(D, P):
    """A big head must not sink into the chest or the hands: above 10 degrees it follows only for a quarter."""
    names, _, joints, _ = skeleton()
    neck, head = names.index("neck_01"), names.index("head")
    down = np.degrees(np.arcsin(np.clip(-D[head][2, 0], -1, 1)))
    if down <= 10:
        return
    side = np.cross([0, 0, 1.0], D[head][:, 0])
    back = (down - 10) * .75
    D[neck] = axis_angle(side / np.linalg.norm(side), -back * .5) @ D[neck]
    D[head] = axis_angle(side / np.linalg.norm(side), -back) @ D[head]
    P[head] = P[neck] + D[neck] @ (joints[head] - joints[neck])


def bake(name):
    """Frames of a clip as (turns, positions, carried bone) in the average adult's space."""
    c = CLIPS[name]
    n = max(2, round(c["seconds"] * 30))
    frames = []
    for f in range(n + 1):
        p = c["make"](f / n if not (c["loop"] and f == n) else 0.0)
        D, P = p.solve()
        lift_head(D, P)
        P[1:] += getattr(p, "offset", 0)
        frames.append((D, P, getattr(p, "both", None)))
    return frames
