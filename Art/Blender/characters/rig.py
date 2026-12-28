"""The shared human skeleton and a small pose solver.

A pose is written in the person's own space (front +X, left +Y, up +Z) for an average adult.
Every bone turn is a rotation about those axes, relative to its parent, starting from the rest pose.
Hands and feet can also be placed directly; elbows and knees are then solved.
"""
import functools
import json
import os

import numpy as np

TOOLS = ["tool_r", "tool_l", "tool_both", "tool_back"]


# Child that shows where a bone points.
AIM = {"pelvis": "spine_01", "spine_01": "spine_02", "spine_02": "spine_03", "spine_03": "neck_01", "neck_01": "head"}
for _s in "lr":
    AIM.update({f"clavicle_{_s}": f"upperarm_{_s}", f"upperarm_{_s}": f"lowerarm_{_s}", f"lowerarm_{_s}": f"hand_{_s}", f"hand_{_s}": f"middle_01_{_s}",
                f"thigh_{_s}": f"calf_{_s}", f"calf_{_s}": f"foot_{_s}", f"foot_{_s}": f"ball_{_s}"})
    for _f in ("thumb", "index", "middle", "ring", "pinky"):
        AIM[f"{_f}_01_{_s}"], AIM[f"{_f}_02_{_s}"] = f"{_f}_02_{_s}", f"{_f}_03_{_s}"


def rotation_between(a, b):
    a, b = unit(a), unit(b)
    x = np.cross(a, b)
    k = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]])
    return np.eye(3) + k + k @ k / max(1 + float(a @ b), 1e-6)


def rx(a):
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


def frame(z, y):
    """Rotation whose Z axis is z and whose Y axis lies as close to y as possible."""
    z = unit(z)
    y = np.asarray(y, float)
    y = y - z * (y @ z)
    y = unit(y)
    return np.column_stack([np.cross(y, z), y, z])


def axis_angle(axis, a):
    axis = unit(axis)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    a = np.radians(a)
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k


def twist_angle(r, axis):
    """Part of rotation r (degrees) that spins about an axis."""
    axis = unit(axis)
    s = 0.5 * np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]]) @ axis
    side = np.cross(axis, [1, 0, 0] if abs(axis[0]) < .9 else [0, 1, 0])
    side = unit(side)
    p = r @ side
    p = p - axis * (p @ axis)
    if np.linalg.norm(p) < 1e-6:
        return 0.0
    return float(np.degrees(np.arctan2(np.cross(side, p) @ axis, side @ p)) if abs(s) >= 0 else 0)


@functools.lru_cache(None)
def skeleton():
    """Names, parents, rest joints and bone ends of the shared skeleton."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "skeleton.json")) as f:
        rows = json.load(f)["bones"]
    names = [r[0] for r in rows]
    return names, [names.index(r[1]) if r[1] else -1 for r in rows], np.array([r[2] for r in rows]), np.array([r[3] for r in rows])


def rest_frames(joints, tails):
    """Bone axes: Y along the bone, X as close as possible to the person's left (like Blender's own bones)."""
    names, parents, ref, ref_tails = skeleton()
    out = np.zeros((len(names), 3, 3))
    for i, n in enumerate(names):
        aim = AIM.get(n)
        y = ref[names.index(aim)] - ref[i] if aim else ref_tails[i] - ref[i]
        y = unit(y)
        x = np.array([0, 1.0, 0]) if abs(y[1]) < .8 else np.array([1.0, 0, 0])
        x = unit(x - y * (x @ y))
        out[i] = np.column_stack([x, y, np.cross(x, y)])
    out[0] = np.eye(3)
    return out


def hand_frame(joints, side):
    """Palm frame at rest: origin in the fist, Y to the fingers, Z to the thumb side (up the handle)."""
    names = skeleton()[0]
    j = lambda n: joints[names.index(f"{n}_{side}")]
    y = unit(j("middle_01") - j("hand"))
    z = j("index_01") - j("pinky_01")
    f = frame(z - y * (z @ y), y)
    palm = f[:, 0] * (-1 if side == "r" else 1)     # out of the palm
    origin = j("hand") + (j("middle_01") - j("hand")) * 0.90 + palm * 0.030
    return origin, f, palm


class Pose:
    def __init__(self):
        self.names, self.parents, self.joints, _ = skeleton()
        self.turn = {}                             # bone -> 3x3 relative to its parent
        self.move = np.zeros(3)                    # hips
        self.hands = {}                            # side -> (fist position, frame, elbow direction)
        self.feet = {}                             # side -> (ankle position, foot turn, knee direction)
        self.grip = {"r": 0.15, "l": 0.15}
        self.thumb = {"r": 0.2, "l": 0.2}

    def i(self, n):
        return self.names.index(n)

    def set(self, bone, *r):
        m = np.eye(3)
        for k in r:
            m = m @ k
        self.turn[bone] = m
        return self

    def spine(self, lean=0, side=0, twist=0, hips=(0, 0, 0)):
        """lean forward, bend to the left, turn to the left; spread over the back. hips: turn, tilt, pitch."""
        self.set("pelvis", rz(hips[0]), rx(-hips[1]), ry(hips[2]))
        for b, k in (("spine_01", .3), ("spine_02", .35), ("spine_03", .35)):
            self.set(b, rz(twist * k), ry(lean * k), rx(-side * k))
        return self

    def look(self, down=0, turn=0, tilt=0):
        self.set("neck_01", rz(turn * .4), ry(down * .4), rx(-tilt * .4))
        self.set("head", rz(turn * .6), ry(down * .6), rx(-tilt * .6))
        return self

    def arm(self, side, swing=0, out=None, bend=15, turn=0):
        """Forward kinematics: arm hangs down, swings forward, elbow bends."""
        s = 1 if side == "l" else -1
        a, b, c = self.i("upperarm_" + side), self.i("lowerarm_" + side), self.i("hand_" + side)
        out = 9 if out is None else out
        want = rz(-s * turn) @ ry(-swing) @ np.array([0, s * np.sin(np.radians(out)), -np.cos(np.radians(out))])
        fore = axis_angle(rz(-s * turn) @ np.array([0, 1, 0]), -bend) @ want
        self.hands[side] = ("fk", want, fore)
        return self

    def solve(self):
        """World turn (relative to rest) and position of every bone."""
        n = len(self.names)
        D, P = np.zeros((n, 3, 3)), np.zeros((n, 3))
        for i, name in enumerate(self.names):
            p = self.parents[i]
            if p < 0:
                D[i], P[i] = self.turn.get(name, np.eye(3)), self.joints[i]
                continue
            P[i] = P[p] + D[p] @ (self.joints[i] - self.joints[p])
            if name == "pelvis":
                P[i] = P[i] + self.move
            D[i] = D[p] @ self.turn.get(name, np.eye(3))
        for side in "lr":
            if side in self.hands:
                self._arm(D, P, side)
            if side in self.feet:
                self._leg(D, P, side)
            self._fingers(D, P, side)
        return D, P

    def _chain(self, D, P, top):
        """Recomputes everything below a bone."""
        inside = {top}
        for i in range(len(self.names)):
            p = self.parents[i]
            if p in inside and i != top:
                inside.add(i)
                P[i] = P[p] + D[p] @ (self.joints[i] - self.joints[p])
                D[i] = D[p] @ self.turn.get(self.names[i], np.eye(3))

    @staticmethod
    def _swing(a, b):
        return rotation_between(np.asarray(a, float), np.asarray(b, float))

    def _limb(self, D, P, a, b, c, target, pole, hinge):
        """Two bones a-b-c so that c reaches the target. hinge: rest axis the middle joint bends about."""
        A, B, C = self.joints[a], self.joints[b], self.joints[c]
        l1, l2 = np.linalg.norm(B - A), np.linalg.norm(C - B)
        d = target - P[a]
        dist = np.clip(np.linalg.norm(d), abs(l1 - l2) + .02, (l1 + l2) * .9985)
        d = unit(d)
        pole = np.asarray(pole, float)
        pole = unit(pole - d * (pole @ d))
        cos = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
        up = d * cos + pole * np.sqrt(max(0, 1 - cos * cos))
        low = unit(d * dist - up * l1)
        axis = unit(np.cross(d, pole))
        for bone, rest, now in ((a, B - A, up), (b, C - B, low)):
            r = unit(rest)
            h = unit(hinge - r * (hinge @ r))
            n = unit(axis - now * (axis @ now))
            D[bone] = np.column_stack([now, n, np.cross(now, n)]) @ np.column_stack([r, h, np.cross(r, h)]).T
        P[b] = P[a] + D[a] @ (B - A)
        P[c] = P[b] + D[b] @ (C - B)

    def _arm(self, D, P, side):
        s = 1 if side == "l" else -1
        clav, a, b, c = (self.i(f"{n}_{side}") for n in ("clavicle", "upperarm", "lowerarm", "hand"))
        goal = self.hands[side]
        o, F, palm = hand_frame(self.joints, side)
        hinge = np.cross(self.joints[c] - self.joints[b], self.joints[b] - self.joints[a])
        if isinstance(goal[0], str):
            want, fore = D[clav] @ goal[1], D[clav] @ goal[2]
            l1, l2 = np.linalg.norm(self.joints[b] - self.joints[a]), np.linalg.norm(self.joints[c] - self.joints[b])
            target = P[a] + want * l1 + fore * l2
            back = want * l1 - (target - P[a]) * ((want * l1) @ (target - P[a])) / max(1e-6, (target - P[a]) @ (target - P[a]))
            if np.linalg.norm(back) < 1e-3:
                back = D[clav] @ np.array([-1.0, 0, 0])
            self._limb(D, P, a, b, c, target, back, hinge)
            # a relaxed hand: palm to the thigh, thumb forward
            f = unit(fore)
            thumb = D[clav] @ np.array([0.95, -s * 0.30, 0.1])
            H = frame(thumb - f * (thumb @ f), f)
            world = H @ F.T
        else:
            pos, H, pole = goal
            world = H @ F.T
            wrist = pos - world @ (o - self.joints[c])
            reach = np.linalg.norm(wrist - P[a])
            # the shoulder follows a far or high reach
            full = np.linalg.norm(self.joints[b] - self.joints[a]) + np.linalg.norm(self.joints[c] - self.joints[b])
            d = unit(wrist - P[a])
            lift = np.clip((reach / full - .75) * 1.2, 0, .35) + np.clip(d[2], 0, 1) * .3
            swing = self._swing(D[clav] @ (self.joints[a] - self.joints[clav]), D[clav] @ (self.joints[a] - self.joints[clav]) + d * lift * .15)
            D[clav] = swing @ D[clav]
            P[a] = P[clav] + D[clav] @ (self.joints[a] - self.joints[clav])
            self._limb(D, P, a, b, c, wrist, pole, hinge)
        # The forearm takes most of the twist, so the wrist skin does not collapse.
        along = unit(P[c] - P[b])
        t = twist_angle(world @ D[b].T, along)
        D[b] = axis_angle(along, t * 0.55) @ D[b]
        D[a] = axis_angle(unit(P[b] - P[a]), t * 0.12) @ D[a]
        D[c] = world
        for i, name in enumerate(self.names):
            if self.parents[i] >= 0 and name.endswith("_" + side) and self.parents[i] in (c,):
                P[i] = P[c] + D[c] @ (self.joints[i] - self.joints[c])
                D[i] = D[c]

    def _fingers(self, D, P, side):
        s = 1 if side == "l" else -1
        _, F, palm = hand_frame(self.joints, side)
        c = self.i("hand_" + side)
        g, th = self.grip[side], self.thumb[side]
        for f in ("index", "middle", "ring", "pinky"):
            prev = c
            for k, full in ((1, 72), (2, 82), (3, 55)):
                i = self.i(f"{f}_0{k}_{side}")
                P[i] = P[prev] + D[prev] @ (self.joints[i] - self.joints[prev])
                rest = 6 if k == 1 else 10
                bend = np.cross(F[:, 1], palm)     # curl toward the palm
                D[i] = D[prev] @ axis_angle(bend, rest + (full - rest) * g)
                prev = i
        prev = c
        for k, full in ((1, 26), (2, 30), (3, 45)):
            i = self.i(f"thumb_0{k}_{side}")
            P[i] = P[prev] + D[prev] @ (self.joints[i] - self.joints[prev])
            across = unit(palm - F[:, 2] * 0.8)
            d = unit(self.joints[self.i(f"thumb_02_{side}")] - self.joints[self.i(f"thumb_01_{side}")])
            D[i] = D[prev] @ axis_angle(np.cross(d, across), full * th)
            prev = i

    def _leg(self, D, P, side):
        a, b, c, t = (self.i(f"{n}_{side}") for n in ("thigh", "calf", "foot", "ball"))
        pos, turn, pole, toe = self.feet[side]
        self._limb(D, P, a, b, c, np.asarray(pos, float), pole, np.array([0, -1.0, 0]))
        D[c] = turn
        P[t] = P[c] + D[c] @ (self.joints[t] - self.joints[c])
        D[t] = D[c] @ ry(toe)

    # ---- helpers for writing clips
    def foot(self, side, x=0.0, y=None, lift=0.0, pitch=0.0, toe=0.0, yaw=None, knee=None):
        """Foot on the ground: x is the ball of the foot relative to rest, pitch > 0 lifts the heel."""
        s = 1 if side == "l" else -1
        yaw = s * 7 if yaw is None else yaw
        y = s * 0.095 if y is None else y
        ankle, ball = self.joints[self.i("foot_" + side)], self.joints[self.i("ball_" + side)]
        R = rz(yaw) @ ry(pitch)
        flat = rz(yaw)
        sole = np.array([ball[0], 0, 0.0]) - [ankle[0], 0, 0]
        root = np.array([x + ankle[0], y, ankle[2] + lift])
        if pitch > 0:                              # roll over the ball
            pivot = root + flat @ (ball - ankle)
            pos = pivot - R @ (ball - ankle)
            toe = toe - pitch if toe == 0 else toe
        else:                                      # roll over the heel
            heel = np.array([-0.045, 0, -ankle[2]])
            pos = root + flat @ heel - R @ heel
        k = np.array([1.0, s * 0.10, 0.0]) if knee is None else np.asarray(knee, float)
        self.feet[side] = (pos, R, rz(yaw) @ k, toe)
        return self

    def hold(self, side, pos, z, y, elbow=None, grip=0.85):
        """Fist at pos with the handle along z (thumb side) and the fingers' side along y."""
        s = 1 if side == "l" else -1
        elbow = np.array([-0.5, s * 0.55, -0.8]) if elbow is None else np.asarray(elbow, float)
        self.hands[side] = (np.asarray(pos, float), frame(z, y), elbow)
        self.grip[side], self.thumb[side] = grip, min(1, grip + .1)
        return self


def bone_table():
    """Names, parents, 4x4 rest frames and lengths, tool bones included."""
    names, parents, joints, tails = skeleton()
    R = rest_frames(joints, tails)
    frames, lengths = [], []
    for i, n in enumerate(names):
        m = np.eye(4)
        m[:3, :3], m[:3, 3] = R[i], joints[i]
        frames.append(m)
        aim = AIM.get(n)
        lengths.append(float(np.linalg.norm((joints[names.index(aim)] if aim else tails[i]) - joints[i])))
    names, parents = names + TOOLS, parents + [names.index("hand_r"), names.index("hand_l"), 0, names.index("spine_03")]
    # glTF stores a model with Y up, bones keep their own axes; this makes an attached model line up.
    to_gltf = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    for t in TOOLS:
        m = np.eye(4)
        if t in ("tool_r", "tool_l"):
            o, F, _ = hand_frame(joints, t[-1])
        else:                                      # Y is the front
            F = np.column_stack([[0, -1, 0], [1, 0, 0], [0, 0, 1]]).astype(float)
            chest = joints[names.index("spine_03")]
            o = np.array([0.42, 0, 0.95]) if t == "tool_both" else chest + [-0.17, 0, 0.0]
        m[:3, :3], m[:3, 3] = F @ to_gltf.T, o
        frames.append(m)
        lengths.append(0.08)
    return names, parents, frames, lengths
