"""Animations of the animals, written as poses: body offset and turns, plus feet that are placed on the ground."""
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

FPS = 30
TAU = 2 * np.pi
V = np.array


def turn(axis, deg):
    a, x = np.radians(deg), np.asarray(axis, float)
    K = V([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def euler(down=0, left=0, roll=0):
    """down lowers the nose, left turns to the animal's left, roll leans right."""
    return turn((0, 0, 1), left) @ turn((0, 1, 0), down) @ turn((1, 0, 0), roll)


def between(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    x, c = np.cross(a, b), a @ b
    K = V([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]])
    return np.eye(3) + K + K @ K / max(1 + c, 1e-6)


class Pose:
    def __init__(self, a):
        self.a, self.turns, self.move, self.feet, self.knee_up = a, {}, V([0, 0, 0.]), {}, 0.0

    def set(self, bone, **k):
        self.turns[bone] = euler(**k)

    def foot(self, leg, side, x=0.0, y=0.0, z=0.0):
        self.feet[leg, side] = V([x, y, z])

    def solve(self):
        """World turn and position of each bone."""
        a, D, P = self.a, {}, {}
        for n, (parent, h, _) in a.bones.items():
            if parent is None:
                D[n], P[n] = np.eye(3), h.copy()
                continue
            P[n] = P[parent] + D[parent] @ (h - a.bones[parent][1]) + (self.move if n == "body" else 0)
            leg, side = n[:-3], n[-1]
            if leg in a.legs and n[-3] == "0":
                J = a.legs[leg] * V([1, 1 if side == "l" else -1, 1])
                goal = J[2] + self.feet.get((leg, side), 0)
                l0, l1 = np.linalg.norm(J[1] - J[0]), np.linalg.norm(J[2] - J[1])
                d = goal - P[n]
                r = np.clip(np.linalg.norm(d), abs(l0 - l1) + 1e-4, (l0 + l1) * .9995)
                d = d / np.linalg.norm(d)
                pole = V([1.0 if leg == "front" else -1.0, 0, self.knee_up])
                pole = pole - d * (pole @ d)
                pole /= np.linalg.norm(pole)
                c = (l0 * l0 + r * r - l1 * l1) / (2 * l0 * r)
                knee = P[n] + d * l0 * c + pole * l0 * np.sqrt(max(0, 1 - c * c))
                D[n] = between(J[1] - J[0], knee - P[n])
                self._shin = between(J[2] - J[1], P[n] + d * r - knee)
            elif leg in a.legs and n[-3] == "1":
                D[n] = self._shin
            else:
                D[n] = D[parent] @ self.turns.get(n, np.eye(3))
        return D, P


def wave(t, cycles=1, phase=0.0):
    return np.sin(TAU * (t * cycles + phase))


def pulse(t, at, width):
    d = abs((t - at + .5) % 1 - .5) / width
    return .5 + .5 * np.cos(np.pi * d) if d < 1 else 0.0


def leg_length(a):
    J = next(iter(a.legs.values()))
    return J[0][2]


def is_bird(a):
    return "wing_l" in a.bones


def ears(p, t, down=0.0):
    if "ear_l" in p.a.bones:
        p.set("ear_l", roll=-down - 22 * pulse(t, .32, .05) - 18 * pulse(t, .42, .05))
        p.set("ear_r", roll=down + 24 * pulse(t, .74, .05))


def tail(p, t, amount=12, cycles=2):
    p.set("tail0", left=amount * wave(t, cycles))
    if "tail1" in p.a.bones:
        p.set("tail1", left=amount * 1.2 * wave(t, cycles, -.14))


def stride(p, t, speed, seconds, stance, lift, phases):
    """Feet travel back at walking speed while they carry, so they do not slide."""
    reach = speed * seconds * stance
    for (leg, side), ph in phases.items():
        u = (t + ph) % 1
        if u < stance:
            p.foot(leg, side, reach * (.5 - u / stance))
        else:
            w = (u - stance) / (1 - stance)
            e = w * w * (3 - 2 * w)
            p.foot(leg, side, reach * (e - .5), z=lift * np.sin(np.pi * w))


WALK = {("hind", "l"): 0, ("front", "l"): .75, ("hind", "r"): .5, ("front", "r"): .25}
TROT = {("hind", "l"): 0, ("front", "r"): .0, ("hind", "r"): .5, ("front", "l"): .5}
BOUND = {("hind", "l"): 0, ("hind", "r"): .08, ("front", "l"): .45, ("front", "r"): .53}
TWO = {("hind", "l"): 0, ("hind", "r"): .5}


def cadence(a, speed, reach, stance):
    """Seconds per step cycle, so that the feet stay within reach of the legs."""
    return round(np.clip(leg_length(a) * reach / speed / stance, .27, 1.3) * FPS) / FPS


def walk(a, plough=False):
    speed, stance = a.speeds["Plough" if plough else "Walk"], .62
    T = cadence(a, speed, .85, stance)
    L = leg_length(a)

    def f(t):
        p = Pose(a)
        stride(p, t, speed, T, stance, L * .22, TWO if is_bird(a) else WALK)
        p.move = V([0, L * .03 * wave(t), -L * .045 + L * .025 * wave(t, 2)])
        if is_bird(a):
            p.set("body", down=2 * wave(t, 2), roll=5 * wave(t), left=4 * wave(t))
            k = 10 * wave(t, 2, .1)                # the head stays behind, then shoots forward
            p.set("neck", down=k + 4)
            p.set("head", down=-k - 4)
            tail(p, t, 7, 1)
        else:
            low = 24 if plough else 0
            p.set("body", down=(3 if plough else 0) + 1.6 * wave(t, 2), roll=2.4 * wave(t), left=2 * wave(t, 1, .2))
            p.set("hips", left=-4 * wave(t, 1, .2))
            p.set("neck", down=low + 5 * wave(t, 2, .15))
            p.set("head", down=-low * .4 - 3 * wave(t, 2, .05), left=-2 * wave(t, 1, .2))
            tail(p, t, 14, 1)
            ears(p, .1, 6 * wave(t, 2))
        return p
    return T, f


def run(a):
    speed, stance = a.speeds["Run"], .42
    T = cadence(a, speed, 1.15, stance)
    L = leg_length(a)
    big = a.name.startswith(("Cow", "Calf", "Horse", "Donkey"))

    def f(t):
        p = Pose(a)
        if is_bird(a):
            stride(p, t, speed, T, stance, L * .45, TWO)
            p.move = V([0, 0, -L * .05 + L * .10 * abs(wave(t))])
            p.set("body", down=9, roll=7 * wave(t))
            p.set("neck", down=14 + 5 * wave(t, 2))
            p.set("head", down=-20)
            f_ = 34 + 16 * wave(t, 2)
            p.set("wing_l", roll=-f_, left=-14)
            p.set("wing_r", roll=f_, left=14)
            tail(p, t, 10, 1)
            return p
        stride(p, t, speed, T, stance, L * .38, TROT if big else BOUND)
        rock = 0 if big else 7 * wave(t, 1, .12)
        p.move = V([0, 0, -L * .06 + (L * .07 * wave(t, 2, .1) if big else L * .13 * wave(t, 1, .30))])
        p.set("body", down=rock)
        p.set("hips", down=-rock * .5)
        p.set("neck", down=8 - rock * .8 + 5 * wave(t, 2, .2))
        p.set("head", down=-8 - rock * .2)
        p.set("tail0", down=-28 if not a.name.startswith("Cat") else 30, left=12 * wave(t))
        ears(p, .1, -14 + 14 * wave(t, 2 if big else 1))
        return p
    return T, f


def idle(a):
    def f(t):
        p = Pose(a)
        breath = wave(t, 2)
        L = leg_length(a)
        p.move = V([0, L * .012 * wave(t), -L * .035 + L * .010 * breath])
        look = 20 * (pulse(t, .30, .20) - .9 * pulse(t, .72, .20))
        if is_bird(a):
            jerk = np.round(look / 9) * 11
            p.set("neck", left=jerk * .5, down=2 * breath)
            p.set("head", left=jerk, roll=8 * pulse(t, .5, .06))
            p.set("tail0", down=-8 * pulse(t, .55, .05) - 8 * pulse(t, .62, .05))
            return p
        p.set("body", down=.8 * breath)
        p.set("neck", down=2.5 * breath, left=look * .45)
        p.set("head", down=-1.5 * breath, left=look * .7, roll=-7 * pulse(t, .30, .15))
        dog = a.name.startswith("Dog")
        tail(p, t, 26 if dog else 10, 9 if dog else 3)
        ears(p, t)
        return p
    return 4.0, f


def lower_head(a, u, chew=0.0, left=0.0):
    """Brings the mouth to the ground: neck first, then the front of the body."""
    p = Pose(a)
    bird_ = is_bird(a)
    L = leg_length(a)
    p.move = V([0, 0, -L * (.10 if bird_ else .16) * u])
    p.set("body", down=(34 if bird_ else 13) * u)
    p.set("neck", down=(75 if bird_ else 78) * u + chew, left=left)
    p.set("head", down=(8 if bird_ else -34) * u - chew * .5)
    return p


def reach_ground(a):
    """How far lower_head has to go: found by trying, because every animal is built differently."""
    tip = a.bones["head"][2]
    best = 1.0
    for u in np.linspace(.2, 1.35, 60):
        D, P = lower_head(a, u).solve()
        if (P["head"] + D["head"] @ (tip - a.bones["head"][1]))[2] < leg_length(a) * .13:
            best = u
            break
    else:
        best = 1.35
    return best


def graze(a):
    full = reach_ground(a)
    if is_bird(a):
        def f(t):                                  # quick pecks, then a look around
            k = max(pulse(t, at, .055) for at in (.12, .24, .36, .62, .74))
            up = pulse(t, .92, .12)
            p = lower_head(a, full * (.55 * (1 - up) + .45 * k))
            p.set("tail0", down=-10 * k)
            return p
        return 3.0, f

    def f(t):
        p = lower_head(a, full * (.97 + .02 * wave(t, 6)), 2.5 * wave(t, 6), 13 * wave(t))
        tail(p, t, 14, 3)
        ears(p, t)
        return p
    return 4.0, f


def rest(a):
    L = leg_length(a)
    low = min(s[2][2] - (s[4][2] if s[1] == "ball" else max(s[4], s[5] or 0)) for s in a.body.shapes if s[0] in ("body", "hips"))

    def f(t):
        p = Pose(a)
        breath = wave(t, 2)
        p.move = V([0, 0, -low + L * .02 + L * .010 * breath])
        p.knee_up = 1.6
        for s, k in (("l", 1), ("r", -1)):
            if "front" in a.legs:
                p.foot("front", s, L * .42, k * L * .10, L * .05)
            p.foot("hind", s, L * (.34 if "front" in a.legs else .10), k * L * .22, L * .05 if "front" in a.legs else 0)
        if is_bird(a):
            p.set("neck", down=-16 + 2 * breath)
            p.set("head", down=20 + 6 * pulse(t, .5, .2), left=14 * wave(t))
            return p
        p.set("neck", down=9 + 2 * breath, left=8 * wave(t))
        p.set("head", down=5 + 7 * pulse(t, .6, .2), left=5 * wave(t))
        tail(p, t, 10, 1)
        ears(p, t, 6)
        return p
    return 5.0, f


def sit(a):
    L = leg_length(a)

    def f(t):
        p = Pose(a)
        breath = wave(t, 2)
        p.move = V([-L * .22, 0, -L * .30 + L * .008 * breath])
        p.set("body", down=-27)
        for s, k in (("l", 1), ("r", -1)):
            p.foot("hind", s, L * .22, k * L * .12)
            p.foot("front", s, -L * .22)
        p.set("neck", down=14 + 2 * breath, left=9 * wave(t))
        p.set("head", down=13, left=8 * wave(t), roll=11 * pulse(t, .4, .15))
        dog = a.name.startswith("Dog")
        p.set("tail0", down=16 if dog else 34, left=(24 if dog else 9) * wave(t, 8 if dog else 2))
        ears(p, t)
        return p
    return 4.0, f


def flap(a):
    def f(t):
        p = Pose(a)
        k = np.sin(np.pi * np.clip(t / .85, 0, 1)) ** .6
        L = leg_length(a)
        p.move = V([0, 0, L * .02 * k])
        p.set("body", down=-22 * k)
        p.set("neck", down=8 * k)
        p.set("head", down=8 * k)
        w = k * (62 + 40 * wave(t, 6))
        p.set("wing_l", roll=-w, left=-10 * k)
        p.set("wing_r", roll=w, left=10 * k)
        p.set("tail0", left=12 * k * wave(t, 6))
        return p
    return 1.5, f


MAKERS = dict(Idle=idle, Walk=walk, Run=run, Graze=graze, Rest=rest, Sit=sit, Flap=flap, Plough=lambda a: walk(a, True))


def bake(a, name):
    """All frames as (turns, positions); the last one equals the first."""
    T, f = MAKERS[name](a)
    n = max(2, round(T * FPS))
    return [f(i / n % 1).solve() for i in range(n + 1)]


def action(a, arm, clip, names, parents, rest_frames):
    rest_ = np.array(rest_frames)
    local = [np.linalg.inv(rest_[p]) @ rest_[i] if p >= 0 else rest_[i] for i, p in enumerate(parents)]
    act = bpy.data.actions.new(f"A_{a.name}_{clip}")
    arm.animation_data_create()
    arm.animation_data.action = act
    last = {}
    for f, (D, P) in enumerate(bake(a, clip)):
        world = rest_.copy()
        for i, n in enumerate(names):
            world[i, :3, :3], world[i, :3, 3] = D[n] @ rest_[i, :3, :3], P[n]
        for i, n in enumerate(names):
            if parents[i] < 0:
                continue
            m = np.linalg.inv(local[i]) @ np.linalg.inv(world[parents[i]]) @ world[i]
            q = Matrix(m[:3, :3].tolist()).to_quaternion()
            if n in last and last[n].dot(q) < 0:
                q.negate()
            last[n] = q
            b = arm.pose.bones[n]
            b.rotation_quaternion = q
            b.keyframe_insert("rotation_quaternion", frame=f, group=n)
            if n == "body":
                b.location = Vector(m[:3, 3])
                b.keyframe_insert("location", frame=f, group=n)
    act.use_fake_user = True
    for b in arm.pose.bones:
        b.rotation_quaternion, b.location = Quaternion(), Vector()
    return act
