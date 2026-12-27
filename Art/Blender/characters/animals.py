"""The animals of the estate as cute miniature figures: round bodies, short legs, big heads, dot eyes.

Blender space: nose +X, left +Y, up +Z, metres. Two builds share all code: four legs, and birds.
"""
import numpy as np

import sculpt
from crew import hexes
from sculpt import Body

V = np.array


class Animal:
    def __init__(self, name, step, triangles, texture=512):
        self.name, self.step, self.triangles, self.texture = name, step, triangles, texture
        self.body, self.bones, self.legs, self.eyes = Body(), {}, {}, []
        self.grown = None
        self.colors, self.pattern, self.speeds, self.clips = {}, None, {}, []
        self.low, self.high = V([0, 0, 0.]), V([0, 0, 0.])

    def bone(self, name, parent, head, tail):
        self.bones[name] = (parent, V(head, float), V(tail, float))

    def pair(self, name, parent, head, tail):
        for s, k in (("_l", 1), ("_r", -1)):
            self.bone(name + s, parent, V(head, float) * [1, k, 1], V(tail, float) * [1, k, 1])

    def leg(self, name, parent, x, y, top, knee, r):
        """Two bones and a foot on the ground. name is 'front' or 'hind'."""
        bend = .02 if name == "front" else -.02
        J = [V([x, y, top]), V([x + bend * top / .4, y, knee]), V([x, y, 0.])]
        self.pair(name + "0", parent, J[0], J[1])
        for s, k in (("_l", 1), ("_r", -1)):
            self.bone(name + "1" + s, name + "0" + s, J[1] * [1, k, 1], J[2] * [1, k, 1])
        self.legs[name] = J
        self.body.cone(name + "0", J[0], J[1], r[0], r[1], 1, r[1] * .5, True, tag="leg")
        return J

    def eye(self, c, r, size, side=.62, up=.18, front=1.0):
        d = V([front, side, up])
        p = c + d / np.linalg.norm(d / r)
        self.eyes = [(p * [1, k, 1], V([size * .85, size * .85, size * 1.12])) for k in (1, -1)]
        self.cheek = c + V([front, side * .98, up - .62]) / np.linalg.norm(V([front, side * .98, up - .62]) / r)
        self.cheek_r = size * 1.5

    def grow_head(self, c, k):
        """Bigger head around its centre c. Patterns keep seeing the size it was drawn in."""
        self.grown = (c, k)
        for i, q in enumerate(self.body.shapes):
            if not q[0].startswith(("head", "ear")):
                continue
            q = list(q)
            q[2] = c + (q[2] - c) * k
            if q[1] == "cone":
                q[3], q[4], q[5] = c + (q[3] - c) * k, q[4] * k, q[5] * k
            else:
                q[4] = q[4] * k
            self.body.shapes[i] = tuple(q)
        for n in ("ear_l", "ear_r", "head"):
            parent, h, t = self.bones[n]
            self.bones[n] = (parent, h if n == "head" else c + (h - c) * k, c + (t - c) * k)
        self.eyes = [(c + (p - c) * k, r * k) for p, r in self.eyes]

    def fit(self, pad=.05):
        """Bounding box around all shapes."""
        lo, hi = [], []
        for s in self.body.shapes:
            if s[1] == "cone":
                r = max(s[4], s[5]) * max(1, s[6])
                lo.append(np.minimum(s[2], s[3]) - r)
                hi.append(np.maximum(s[2], s[3]) + r)
            else:
                lo.append(s[2] - max(s[4]))
                hi.append(s[2] + max(s[4]))
        self.low, self.high = np.min(lo, 0) - pad, np.max(hi, 0) + pad
        self.low[2] = max(self.low[2], -pad)
        return self

    def coat(self, p, n):
        i = self.body.nearest(p)
        tag = np.array(self.body.tags, object)[i]
        if self.grown:
            c, k = self.grown
            on = np.array([q[0].startswith(("head", "ear")) for q in self.body.shapes])[i]
            p = np.where(on[:, None], c + (p - c) / k, p)
        out = np.zeros(p.shape)
        for t in set(tag):
            out[tag == t] = self.colors[t]
        if self.pattern:
            self.pattern(p, n, tag, out)
        d = np.linalg.norm((p * [1, 0, 1] + [0, 1, 0] * np.abs(p)) - self.cheek, axis=1)
        k = (np.clip(1.25 - d / self.cheek_r, 0, 1) * .6)[:, None] * np.isin(tag, ("head", "face"))[:, None]
        out = out * (1 - k) + hexes("#f08a80") * k
        shade = 1 - .16 * np.clip(-n[:, 2], 0, 1) + .05 * np.clip(n[:, 2], 0, 1)
        return np.clip(out * shade[:, None], 0, 1), np.zeros(len(p)), .7


def trunk(a, back, front, neck, head, nose, tail):
    """Bones shared by everything on four legs."""
    mid = (V(back, float) + front) / 2
    a.bone("root", None, (0, 0, 0), (.1, 0, 0))
    a.bone("body", "root", mid, front)
    a.bone("hips", "body", mid, back)
    a.bone("neck", "body", neck, head)
    a.bone("head", "neck", head, nose)
    a.bone("tail0", "hips", tail[0], tail[1])
    a.bone("tail1", "tail0", tail[1], tail[2])


def cloud(c, r, count, size, seed=1, keep=None):
    """Evenly spread points on an ellipsoid, for bumps of wool."""
    i = np.arange(count) + .5
    z = 1 - 2 * i / count
    a = i * np.pi * (3 - 5 ** .5)
    p = np.column_stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z])
    q = np.random.default_rng(seed)
    s = size * (.88 + .24 * q.random(count))
    p = c + p * r
    ok = np.ones(count, bool) if keep is None else keep(p)
    return p[ok], s[ok]


FOUR = ["Idle", "Walk", "Run", "Graze", "Rest"]


def sheep(name="Sheep", wool="#fbf4e4", face="#4a3f3c", s=1.0, horns=False, lamb=False):
    a = Animal(name, .0125 * s, 5000)
    b = a.body
    W = lambda *p: V(p, float) * s
    leg = 1.18 if lamb else 1.0
    lift = .40 * (leg - 1)
    c, r = W(-.03, 0, .57 + lift), W(.40, .265, .245) * (.84 if lamb else 1)
    hs = 1.22 if lamb else 1.0
    hc, hr = W(.545, 0, .80 + lift), W(.150, .130, .145) * hs
    trunk(a, W(-.34, 0, .58 + lift), W(.26, 0, .60 + lift), W(.30, 0, .68 + lift), W(.44, 0, .78 + lift), W(.70, 0, .74 + lift), [W(-.42, 0, .64 + lift), W(-.49, 0, .58 + lift), W(-.53, 0, .50 + lift)])
    b.ball("body", c + [.10 * s, 0, 0], r * [.72, 1, 1], k=.06 * s, tag="wool")
    b.ball("hips", c - [.10 * s, 0, 0], r * [.72, 1, 1], k=.06 * s, tag="wool")
    P, R = cloud(c, r, 62, .098 * s)
    for p, q in zip(P, R):
        b.ball("body" if p[0] > c[0] else "hips", p, (q, q, q), k=.012 * s, tag="wool")
    b.cone("neck", W(.24, 0, .66 + lift), W(.46, 0, .77 + lift), .150 * s, .105 * s, 1, .03 * s, tag="wool")
    b.ball("head", hc, hr, k=.02 * s, tag="face")
    b.ball("head", hc + W(.095, 0, -.045) * hs, W(.095, .088, .080) * hs, k=.04 * s, tag="face")
    P, R = cloud(hc + W(-.045, 0, .055) * hs, hr * [.80, .86, .80], 26, .056 * s * hs, 3, lambda p: p[:, 2] > hc[2] + (.03 + .30 * np.maximum(p[:, 0] - hc[0], 0)) * s)
    for p, q in zip(P, R):
        b.ball("head", p, (q, q, q), k=.010 * s, tag="wool")
    a.pair("ear", "head", hc + W(-.03, .115, .03) * hs, hc + W(-.05, .235, -.005) * hs)
    b.ball("ear", hc + W(-.04, .185, .008) * hs, W(.036, .080, .024) * hs, k=.012 * s, mirror=True, tag="face")
    b.ball("tail0", W(-.455, 0, .60 + lift), W(.065, .06, .07), k=.012 * s, tag="wool")
    b.ball("tail1", W(-.51, 0, .53 + lift), W(.05, .048, .062), k=.012 * s, tag="wool")
    for n, x in (("front", .20), ("hind", -.27)):
        J = a.leg(n, "body" if n == "front" else "hips", x * s, .135 * s, .46 * s + lift * s, .22 * s, (.066 * s, .050 * s))
        b.cone(n + "1", J[1], J[2] + W(0, 0, .055), .050 * s, .052 * s, 1, .02 * s, True, tag="leg")
        b.cone(n + "1", J[2] + W(.004, 0, .050), J[2] + W(.012, 0, .030), .056 * s, .058 * s, 1, .005 * s, True, tag="hoof")
    if horns:
        for i in range(12):
            t = i / 11 * 4.9
            q = .098 * (1 - i * .028)
            p = W(-.045 - q * np.sin(t) * 1.0, .125 + .011 * i, .045 + q * np.cos(t) - .03)
            g = (.047 - .0026 * i) * s
            b.ball("head", hc + p, (g, g, g), k=.012 * s, mirror=True, tag="horn")
    a.eye(hc, hr, .026 * s * hs, .72, .16)
    a.colors = dict(wool=hexes(wool), face=hexes(face), leg=hexes(face), hoof=hexes("#2c2626"), horn=hexes("#d8bd8a"))
    nose = hc + W(.19, 0, -.025) * hs

    def pattern(p, n, tag, out):
        out[(tag == "face") & (np.linalg.norm((p - nose) / (W(.03, .032, .020) * hs), axis=1) < 1)] = hexes("#e59a94")
        w = tag == "wool"
        out[w] *= (1 + .10 * sculpt.noise(p[w], .07 * s))[:, None]
    a.pattern = pattern
    a.speeds = dict(Walk=.7 * (.8 if lamb else 1), Run=2.6)
    a.clips = FOUR
    return a.fit()


def cow(name="Cow", base="#fffaf0", spots="#2f2b2e", calf=False):
    s = .62 if calf else 1.0
    a = Animal(name, .020 * s, 6500, 1024)
    b = a.body
    W = lambda *p: V(p, float) * s
    hc, hr = W(.90, 0, 1.14), W(.205, .195, .215) * (1.22 if calf else 1)
    trunk(a, W(-.56, 0, .92), W(.42, 0, .92), W(.50, 0, .98), W(.74, 0, 1.12), W(1.16, 0, 1.02), [W(-.70, 0, 1.08), W(-.80, 0, .78), W(-.80, 0, .48)])
    b.cone("body", W(-.02, 0, .86), W(.42, 0, .88), .375 * s, .345 * s, 1.0, .10 * s, tag="coat")
    b.cone("hips", W(-.46, 0, .88), W(-.02, 0, .86), .345 * s, .375 * s, 1.0, .10 * s, tag="coat")
    b.cone("neck", W(.44, 0, .94), W(.78, 0, 1.10), .25 * s, .17 * s, 1, .10 * s, tag="coat")
    b.ball("head", hc, hr, k=.05 * s, tag="head")
    b.ball("head", hc + W(.165, 0, -.115), W(.135, .165, .115), k=.03 * s, tag="muzzle")
    a.pair("ear", "head", hc + W(-.05, .17, .07), hc + W(-.07, .36, .03))
    b.ball("ear", hc + W(-.06, .275, .045), W(.045, .115, .060), k=.02 * s, mirror=True, tag="ear")
    if not calf:
        b.cone("head", hc + W(-.03, .10, .17), hc + W(-.02, .165, .265), .040 * s, .034 * s, 1, .015 * s, True, tag="horn")
        b.cone("head", hc + W(-.02, .165, .265), hc + W(.01, .155, .335), .034 * s, .016 * s, 1, .015 * s, True, tag="horn")
        b.ball("hips", W(-.30, 0, .52), W(.17, .16, .10), k=.03, tag="udder")
        b.cone("hips", W(-.24, .06, .45), W(-.24, .06, .40), .026, .022, 1, .01, True, tag="udder")
    b.ball("head", hc + W(.02, 0, .20), W(.09, .10, .055), k=.03 * s, tag="head")
    b.cone("tail0", W(-.72, 0, 1.08), W(-.81, 0, .78), .036 * s, .030 * s, 1, .02 * s, tag="coat")
    b.cone("tail1", W(-.81, 0, .78), W(-.80, 0, .58), .030 * s, .028 * s, 1, .02 * s, tag="coat")
    b.ball("tail1", W(-.80, 0, .50), W(.052, .052, .105), k=.015 * s, tag="tuft")
    for n, x in (("front", .36), ("hind", -.46)):
        J = a.leg(n, "body" if n == "front" else "hips", x * s, .215 * s, .70 * s, .34 * s, (.135 * s, .092 * s))
        b.cone(n + "1", J[1], J[2] + W(0, 0, .11), .092 * s, .082 * s, 1, .03 * s, True, tag="leg")
        b.cone(n + "1", J[2] + W(.006, 0, .095), J[2] + W(.014, 0, .055), .092 * s, .096 * s, 1, .008 * s, True, tag="hoof")
    if not calf:                                   # the bell
        b.ball("neck", W(.745, 0, .80), W(.060, .060, .070), k=.004, tag="bell")
        b.puck("neck", W(.745, 0, .745), (.072, .072), .012, .010, tag="bell")
        b.ball("neck", W(.735, 0, .875), W(.028, .05, .030), k=.004, tag="collar")
    a.eye(hc, hr, .036 * s * (1.15 if calf else 1), .74, .22)
    C = {k: hexes(v) for k, v in dict(base=base, spots=spots, pink="#f3a9a4", nostril="#a85f62", red="#d5433a", gold="#e9b53f").items()}
    a.colors = dict(coat=C["base"], head=C["base"], leg=C["base"], ear=C["spots"], muzzle=C["pink"], udder=C["pink"], horn=hexes("#ead9b0"), tuft=C["spots"], hoof=hexes("#3a3132"), collar=C["red"], bell=C["gold"])

    def pattern(p, n, tag, out):
        w = np.isin(tag, ("coat",))
        out[w & (sculpt.noise(p * [1, 1, .8] + [.31, 0, .1] + V([0, 1, 0]) * .13, .36 * s, 11) > .16)] = C["spots"]
        h = tag == "head"                         # dark patches around the eyes, a white blaze
        q = (p - hc) / hr
        out[h & (np.abs(q[:, 1]) > .30 + .14 * np.clip(-q[:, 2], -1, 1)) & (q[:, 2] > -.55)] = C["spots"]
        m = tag == "muzzle"
        d = np.hypot((np.abs(p[:, 1]) - .062 * s) / (.024 * s), (p[:, 2] - hc[2] + .075 * s) / (.018 * s))
        out[m & (d < 1) & (p[:, 0] > hc[0] + .2 * s)] = C["nostril"]
        z = p[:, 2] - hc[2] + .165 * s - 1.1 / s * p[:, 1] ** 2
        out[m & (np.abs(z) < .008 * s) & (np.abs(p[:, 1]) < .10 * s) & (p[:, 0] > hc[0] + .15 * s)] = C["nostril"]
        if not calf:                               # collar strap
            t = p @ (V([.24, 0, .16]) / np.hypot(.24, .16)) - V([.655, 0, 1.03]) @ (V([.24, 0, .16]) / np.hypot(.24, .16))
            out[(tag == "coat") & (np.abs(t) < .032) & (p[:, 0] > .4) & (p[:, 2] > .70)] = C["red"]
    a.pattern = pattern
    a.grow_head(hc, 1.18)
    a.speeds = dict(Walk=.8, Run=2.4)
    a.clips = FOUR
    return a.fit()


def horse(name="Horse", coat="#b5713a", mane="#f3dcae", s=1.0, harness=False, donkey=False):
    a = Animal(name, .020 * s, 7000, 1024)
    b = a.body
    W = lambda *p: V(p, float) * s
    hc, hr = W(.86, 0, 1.70), W(.185, .165, .185)
    trunk(a, W(-.54, 0, 1.12), W(.40, 0, 1.12), W(.46, 0, 1.24), W(.76, 0, 1.64), W(1.20, 0, 1.50), [W(-.70, 0, 1.28), W(-.84, 0, 1.04), W(-.86, 0, .66)])
    b.cone("body", W(0, 0, 1.06), W(.40, 0, 1.10), .340 * s, .335 * s, 1.0, .10 * s, tag="coat")
    b.cone("hips", W(-.44, 0, 1.12), W(0, 0, 1.06), .355 * s, .340 * s, 1.0, .10 * s, tag="coat")
    b.cone("neck", W(.42, 0, 1.18), W(.78, 0, 1.64), .27 * s, .150 * s, .92, .10 * s, tag="coat")
    b.ball("head", hc, hr, k=.05 * s, tag="head")
    b.cone("head", hc + W(.06, 0, -.03), hc + W(.235, 0, -.140), .140 * s, .118 * s, 1.0, .05 * s, tag="head")
    b.ball("head", hc + W(.255, 0, -.150), W(.105, .120, .105), k=.02 * s, tag="muzzle")
    e = .30 if donkey else .175
    a.pair("ear", "head", hc + W(-.05, .085, .13), hc + W(-.07, .125, .13 + e))
    b.cone("ear", hc + W(-.05, .085, .13), hc + W(-.065, .115, .13 + e * .6), .045 * s, .046 * s, 1, .02 * s, True, tag="coat")
    b.cone("ear", hc + W(-.065, .115, .13 + e * .6), hc + W(-.07, .122, .13 + e), .046 * s, .016 * s, 1, .02 * s, True, tag="coat")
    for i in range(8):                             # mane along the crest
        t = i / 7
        p = W(.33 + .40 * t, 0, 1.46 + .42 * t + .05 * np.sin(t * np.pi))
        g = (.085 if not donkey else .050) * s * (1 - .15 * abs(t - .5))
        b.ball("neck" if t < .85 else "head", p, (g, g * .72, g * 1.15), k=.014 * s, tag="mane")
        if not donkey:
            b.ball("neck" if t < .85 else "head", p + W(-.035, .085, -.10), (g * .8, g * .55, g * 1.35), k=.018 * s, tag="mane")
    if not donkey:
        for x, z, g in ((.02, .175, .085), (.10, .135, .062), (.145, .085, .045)):
            b.ball("head", hc + W(x, .02, z), (g * s, g * .95 * s, g * s), k=.02 * s, tag="mane")
        for p, q, u, w, n in ((W(-.74, 0, 1.28), W(-.86, 0, 1.04), .070, .098, "tail0"), (W(-.86, 0, 1.04), W(-.87, 0, .74), .098, .086, "tail1"), (W(-.87, 0, .74), W(-.82, 0, .56), .086, .025, "tail1")):
            b.cone(n, p, q, u * s, w * s, 1, .03 * s, tag="mane")
    else:
        b.cone("tail0", W(-.74, 0, 1.26), W(-.85, 0, 1.02), .036 * s, .030 * s, 1, .02 * s, tag="coat")
        b.cone("tail1", W(-.85, 0, 1.02), W(-.86, 0, .80), .030 * s, .028 * s, 1, .02 * s, tag="coat")
        b.ball("tail1", W(-.86, 0, .72), W(.05, .05, .11), k=.02 * s, tag="mane")
    for n, x in (("front", .35), ("hind", -.46)):
        J = a.leg(n, "body" if n == "front" else "hips", x * s, .185 * s, .90 * s, .47 * s, (.140 * s, .092 * s))
        b.cone(n + "1", J[1], J[2] + W(0, 0, .16), .090 * s, .080 * s, 1, .03 * s, True, tag="leg")
        if not donkey:                             # feathered feet
            b.cone(n + "1", J[2] + W(-.004, 0, .245), J[2] + W(.002, 0, .115), .086 * s, .118 * s, 1, .020 * s, True, tag="sock")
        b.cone(n + "1", J[2] + W(.008, 0, .100), J[2] + W(.018, 0, .055), .096 * s, .104 * s, 1, .008 * s, True, tag="hoof")
    if harness:
        ax = V([.42, 0, .50]) / np.hypot(.42, .50)
        side = V([-ax[2], 0, ax[0]])
        for q in np.linspace(0, 2 * np.pi, 22, endpoint=False):      # padded collar around the neck
            p = W(.545, 0, 1.285) + side * np.cos(q) * .315 * s + V([0, 1, 0]) * np.sin(q) * .262 * s
            b.ball("body", p, W(.060, .060, .060), k=.05 * s, tag="collar")
        b.cone("body", W(.46, .285, 1.12), W(.02, .345, 1.02), .032, .032, 1, .004, True, tag="strap")
        b.cone("hips", W(.02, .352, 1.02), W(-.52, .352, .98), .032, .032, 1, .004, True, tag="strap")
        b.ball("body", W(.06, 0, 1.405), W(.13, .20, .045), k=.012, tag="collar")
    a.eye(hc, hr, .034 * s, .80, .20)
    C = {k: hexes(v) for k, v in dict(coat=coat, mane=mane, muzzle="#8a5a3c" if not donkey else "#f3ece0", nostril="#4a2f28", strap="#5a3524", brass="#e9b53f", white="#fff6e6").items()}
    a.colors = dict(coat=C["coat"], head=C["coat"], leg=C["coat"], muzzle=C["muzzle"], mane=C["mane"], sock=C["white"], hoof=hexes("#4a3b35"), collar=hexes("#a3362f"), strap=C["strap"])

    def pattern(p, n, tag, out):
        q = (p - hc) / hr
        if not donkey:
            out[(tag == "head") & (np.abs(p[:, 1]) < (.040 - .012 * np.clip(q[:, 2], -1, 1)) * s) & (q[:, 0] > .2)] = C["white"]
        else:
            body = np.isin(tag, ("coat",)) & (p[:, 0] < .5 * s)
            out[body & (p[:, 2] < .86 * s) & (np.abs(p[:, 1]) < .24 * s)] = C["muzzle"]
            out[body & (np.abs(p[:, 1]) < .030 * s) & (p[:, 2] > 1.2 * s)] = C["mane"]
            out[body & (np.abs(p[:, 0] - .30 * s) < .030 * s) & (p[:, 2] > 1.05 * s)] = C["mane"]
        d = np.hypot((np.abs(p[:, 1]) - .050 * s) / (.018 * s), (p[:, 2] - hc[2] + .125 * s) / (.024 * s))
        out[(tag == "muzzle") & (d < 1) & (p[:, 0] > hc[0] + .3 * s)] = C["nostril"]
        z = p[:, 2] - hc[2] + .200 * s - 2.0 / s * p[:, 1] ** 2
        out[(tag == "muzzle") & (np.abs(z) < .0075 * s) & (np.abs(p[:, 1]) < .070 * s) & (p[:, 0] > hc[0] + .25 * s)] = C["nostril"]
        if harness:
            out[np.isin(tag, ("coat",)) & (np.abs(p[:, 0] - .06 * s) < .032 * s)] = C["strap"]
            out[np.isin(tag, ("coat",)) & (np.abs(p[:, 0] + .42 * s) < .026 * s) & (p[:, 2] > .98 * s)] = C["strap"]
            u = (p - hc) @ (V([.86, 0, -.5]))       # bridle
            out[(tag == "head") & (np.abs(u - .150 * s) < .014 * s)] = C["strap"]
            out[(tag == "head") & (np.abs(q[:, 0] + .28) < .085)] = C["strap"]
    a.pattern = pattern
    a.grow_head(hc, 1.25)
    a.speeds = dict(Walk=1.1, Run=3.6, Plough=.8)
    a.clips = FOUR + ["Plough"]
    return a.fit()


def pet(name, kind="dog", coat="#e9a04b", mark="#fff6e6", dark="#7a4a2a"):
    dog = kind == "dog"
    a = Animal(name, .0082 if dog else .0062, 4500)
    b = a.body
    s = 1.0 if dog else .74
    W = lambda *p: V(p, float) * s
    hc, hr = W(.285, 0, .565), W(.128, .142, .126)
    end = [W(-.24, 0, .37), W(-.32, 0, .47), W(-.36, 0, .60)] if dog else [W(-.24, 0, .36), W(-.38, 0, .44), W(-.40, 0, .66)]
    trunk(a, W(-.20, 0, .335), W(.14, 0, .345), W(.16, 0, .39), W(.23, 0, .50), W(.44, 0, .53), end)
    b.cone("body", W(-.02, 0, .325), W(.13, 0, .335), .118 * s, .128 * s, 1, .04 * s, tag="coat")
    b.cone("hips", W(-.18, 0, .33), W(-.02, 0, .325), .120 * s, .118 * s, 1, .04 * s, tag="coat")
    b.cone("neck", W(.14, 0, .38), W(.25, 0, .51), .100 * s, .088 * s, 1, .03 * s, tag="coat")
    b.ball("head", hc, hr, k=.02 * s, tag="head")
    if dog:
        b.ball("head", hc + W(.110, 0, -.040), W(.082, .068, .058), k=.025, tag="muzzle")
        b.ball("head", hc + W(.186, 0, -.012), W(.024, .030, .022), k=.004, tag="nose")
        a.pair("ear", "head", hc + W(-.02, .105, .085), hc + W(-.02, .175, -.06))
        b.cone("ear", hc + W(-.02, .100, .085), hc + W(-.02, .160, .030), .034, .040, 1, .012, True, tag="ear")
        b.cone("ear", hc + W(-.02, .160, .030), hc + W(-.015, .172, -.060), .040, .036, 1, .012, True, tag="ear")
        b.cone("tail0", end[0], end[1], .042, .046, 1, .015, tag="coat")
        b.cone("tail1", end[1], end[2], .046, .020, 1, .015, tag="tip")
        b.puck("neck", W(.200, 0, .432), (.112, .116), .020, .018, -38, .006, tag="scarf")
        b.cone("body", W(.262, 0, .400), W(.262, 0, .315), .046, .012, 1.3, .010, tag="scarf")
    else:
        b.ball("head", hc + W(.098, .026, -.042), W(.044, .044, .036), k=.010, mirror=True, tag="muzzle")
        b.ball("head", hc + W(.136, 0, -.018), W(.015, .020, .013), k=.004, tag="nose")
        a.pair("ear", "head", hc + W(-.005, .075, .085), hc + W(-.01, .105, .195))
        b.cone("ear", hc + W(-.010, .078, .080), hc + W(-.012, .104, .185), .054 * s, .012 * s, 1, .012, True, tag="ear")
        b.cone("tail0", end[0], end[1], .034 * s, .034 * s, 1, .015, tag="coat")
        b.cone("tail1", end[1], end[2], .034 * s, .032 * s, 1, .015, tag="tip")
    for n, x in (("front", .125), ("hind", -.175)):
        J = a.leg(n, "body" if n == "front" else "hips", x * s, .072 * s, .29 * s, .15 * s, (.062 * s, .044 * s))
        b.cone(n + "1", J[1], J[2] + W(0, 0, .040), .043 * s, .041 * s, 1, .012 * s, True, tag="leg")
        b.ball(n + "1", J[2] + W(.020, 0, .032), W(.058, .046, .034), k=.012 * s, mirror=True, tag="paw")
    a.eye(hc, hr, .021 * s * (1 if dog else 1.25), .56, .10)
    C = {k: hexes(v) for k, v in dict(coat=coat, mark=mark, dark=dark, red="#d5433a", pink="#ef8f92", black="#2a2224").items()}
    a.colors = dict(coat=C["coat"], head=C["coat"], leg=C["coat"], paw=C["mark"], muzzle=C["mark"], nose=C["black"] if dog else C["pink"], ear=C["dark"] if dog else C["coat"], tip=C["mark"] if dog else C["coat"], scarf=C["red"])

    def pattern(p, n, tag, out):
        q = (p - hc) / hr
        x, y, z = p.T
        body = tag == "coat"
        if dog:
            out[body & (x > .11) & (z < .42)] = C["mark"]
            out[body & (z < .255)] = C["mark"]
            out[body & (np.hypot((x + .04) / .13, (z - .47) / .13) < 1)] = C["dark"]
            out[(tag == "head") & (np.abs(y) < .024 + .016 * np.clip(-q[:, 2], 0, 1)) & (q[:, 0] > 0)] = C["mark"]
            out[(tag == "head") & (np.linalg.norm((p - V([.38, .075, .59])) / .058, axis=1) < 1)] = C["dark"]
            out[(tag == "tip") & (z < .53)] = C["coat"]
            out[(tag == "scarf") & (np.hypot((y / .026 + np.floor(z / .024) % 2 * .5) % 1 - .5, (z / .024) % 1 - .5) < .22)] = C["mark"]
        else:
            st = np.sin(x / (.062 * s) * 2 * np.pi) > .35
            out[body & st & (z > .31 * s) & (x < .16 * s)] = C["dark"]
            out[body & (z < .25 * s)] = C["mark"]
            out[body & (x > .15 * s) & (z < .43 * s)] = C["mark"]
            out[np.isin(tag, ("tip",)) & (np.sin(z / (.052 * s) * 2 * np.pi) > .3)] = C["dark"]
            out[(tag == "head") & (q[:, 2] > .45) & (np.abs(np.abs(y) - .030 * s) < .011 * s) & (q[:, 0] > -.2)] = C["dark"]
            out[(tag == "head") & (q[:, 2] > .45) & (np.abs(y) < .010 * s) & (q[:, 0] > -.2)] = C["dark"]
            out[(tag == "ear") & (n[:, 0] > .55)] = C["pink"]
        m = tag == "muzzle"
        zz = z - hc[2] + (.066 if dog else .058) * s - 6 / s * (np.abs(y) - (.0 if dog else .022 * s)) ** 2
        out[m & (np.abs(zz) < .0042 * s) & (np.abs(y) < .044 * s) & (x > hc[0] + .07 * s)] = C["black"]
    a.pattern = pattern
    a.speeds = dict(Walk=1.1, Run=4.2) if dog else dict(Walk=.8, Run=3.0)
    a.clips = FOUR + ["Sit"]
    return a.fit(.02)


def bird(name, s=1.0, base="#c9743a", wing="#a4532a", tail="#6d3a24", belly=None, head=None, comb="#dd3b34", bill="#f0a63a", leg="#f0a63a", kind="hen", ring=None):
    """kind: hen, rooster, duck or chick."""
    a = Animal(name, .0062 * s, 3500)
    a.kind = "bird"
    b = a.body
    W = lambda *p: V(p, float) * s
    duck, chick, cock = kind == "duck", kind == "chick", kind == "rooster"
    up = .05 if cock else 0
    hc = W(.135, 0, .405 + up) if not chick else W(.075, 0, .335)
    g = 1.15 if duck else 1.0
    hr = W(.074, .070, .074) * g if not chick else W(.105, .102, .100)
    a.bone("root", None, (0, 0, 0), (.05, 0, 0))
    a.bone("body", "root", W(0, 0, .215), W(.12, 0, .235))
    a.bone("neck", "body", W(.09, 0, .27), hc - W(.02, 0, .03))
    a.bone("head", "neck", hc - W(.02, 0, .03), hc + W(.12, 0, 0))
    a.bone("tail0", "body", W(-.12, 0, .26), W(-.24, 0, .36))
    b.ball("body", W(-.005, 0, .215), W(.165, .132, .125) if not chick else W(.125, .115, .110), tilt=-8, k=.03 * s, tag="body")
    if not chick:
        b.ball("body", W(.070, 0, .225), W(.105, .112, .110), k=.04 * s, tag="body")
        b.cone("neck", W(.085, 0, .27), hc, .090 * s, .062 * s * g, 1, .04 * s, tag="neck")
    b.ball("head", hc, hr, k=.02 * s, tag="head")
    if duck:
        b.ball("head", hc + W(.100, 0, -.020), W(.060, .044, .016), tilt=8, k=.008 * s, tag="bill")
        b.cone("tail0", W(-.13, 0, .24), W(-.215, 0, .300), .062 * s, .016 * s, 1.3, .03 * s, tag="tail")
    else:
        b.cone("head", hc + W(.060 if not chick else .085, 0, -.008), hc + W(.112 if not chick else .128, 0, -.020), .025 * s, .006 * s, 1, .006 * s, tag="bill")
    if kind in ("hen", "rooster"):
        k = 1.45 if cock else 1.0
        for x, z, r in ((.045, .070, .024), (.012, .086, .029), (-.024, .080, .025)):
            b.ball("head", hc + W(x, 0, z), W(r * k, .012 * k, r * k * 1.1), k=.006 * s, tag="comb")
        b.ball("head", hc + W(.062, .012, -.058), W(.014 * k, .010, .024 * k), k=.004 * s, mirror=True, tag="comb")
        if not cock:
            for y in (-.05, 0, .05):
                b.cone("tail0", W(-.11, y * .7, .255), W(-.205, y * 1.3, .350 - abs(y) * .5), .058 * s, .030 * s, .8, .02 * s, tag="tail")
        else:
            for y, l in ((0, 1.0), (.035, .92), (-.035, .92), (.065, .78), (-.065, .78)):
                q = [W(-.11, y * .6, .27), W(-.185, y, .27 + .16 * l), W(-.265, y * 1.2, .27 + .165 * l), W(-.325, y * 1.3, .27 + .070 * l)]
                for i, (r0, r1) in enumerate(((.040, .034), (.034, .028), (.028, .012))):
                    b.cone("tail0", q[i], q[i + 1], r0 * s, r1 * s, .8, .010 * s, tag="tail")
    if chick:
        b.cone("tail0", W(-.10, 0, .235), W(-.155, 0, .275), .040 * s, .014 * s, 1, .02 * s, tag="body")
        b.cone("head", hc + W(-.01, 0, .09), hc + W(-.03, 0, .135), .016 * s, .006 * s, 1, .010 * s, tag="head")
    y = .118 if not chick else .104
    a.pair("wing", "body", W(.055, y, .265), W(-.10, y + .005, .225))
    b.ball("wing", W(-.020, y, .232), W(.105, .028, .068) if not chick else W(.062, .024, .042), tilt=-14, k=.006 * s, mirror=True, tag="wing")
    J = a.leg("hind", "body", .012 * s, .055 * s, .130 * s, .072 * s, (.036 * s, .014 * s))
    b.cone("hind1", J[1], J[2] + W(0, 0, .016), .013 * s, .012 * s, 1, .004 * s, True, tag="leg")
    if duck:
        b.ball("hind1", J[2] + W(.030, 0, .012), W(.046, .036, .010), k=.006 * s, mirror=True, tag="leg")
    else:
        for t in (-30, 0, 30, 180):
            t = np.radians(t)
            b.cone("hind1", J[2] + W(0, 0, .012), J[2] + W(np.cos(t) * .052, np.sin(t) * .052, .010), .011 * s, .009 * s, 1, .004 * s, True, tag="leg")
    a.eye(hc, hr, (.0125 if not chick else .0165) * s, .80, .18)
    C = {k: hexes(v) for k, v in dict(base=base, wing=wing, tail=tail, comb=comb, bill=bill, leg=leg, head=head or base, belly=belly or base).items()}
    a.colors = dict(body=C["base"], neck=C["head"], head=C["head"], wing=C["wing"], tail=C["tail"], comb=C["comb"], bill=C["bill"], leg=C["leg"])

    def pattern(p, n, tag, out):
        x, y, z = p.T / s
        out[(tag == "body") & (z < .20) & (x > -.05)] = C["belly"]
        out[(tag == "leg") & (z > .072)] = C["belly"]
        w = tag == "wing"                          # three rows of big feathers
        u = (x + .12) / .052
        e = (z - .232 + .25 * (x + .02)) / .032
        out[w & (np.abs((e + .5) % 1 - .5 - .18 * np.cos(u * 2 * np.pi)) < .075)] = C["tail"]
        if kind == "hen":
            f = (tag == "neck") & (np.sin(np.arctan2(y, x - .1) * 9) > .55) & (z < .37)
            out[f] = C["tail"]
        if ring:
            out[(tag == "neck") & (z < .335)] = C["base"]
            out[(tag == "neck") & (np.abs(z - .322) < .014)] = hexes(ring)
    a.pattern = pattern
    a.speeds = dict(Walk=.45 * (.7 if chick else 1), Run=1.6)
    a.clips = FOUR + ["Flap"]
    return a.fit(.02)


HERD = {
    "Sheep": sheep,
    "SheepDark": lambda: sheep("SheepDark", "#7a6455", "#2f2826"),
    "Ram": lambda: sheep("Ram", "#efe0c0", "#6a5648", 1.12, horns=True),
    "Lamb": lambda: sheep("Lamb", "#fffaf0", "#f2d9c0", .60, lamb=True),
    "Cow": cow,
    "CowBrown": lambda: cow("CowBrown", "#fff3df", "#b0653a"),
    "Calf": lambda: cow("Calf", calf=True),
    "Horse": horse,
    "HorseHarness": lambda: horse("HorseHarness", harness=True),
    "Donkey": lambda: horse("Donkey", "#9a918c", "#4a4342", .74, donkey=True),
    "Dog": lambda: pet("Dog"),
    "Cat": lambda: pet("Cat", "cat", "#f0a24e", "#fff6e6", "#c96d28"),
    "CatGrey": lambda: pet("CatGrey", "cat", "#9aa0ab", "#fbfaf6", "#5d626e"),
    "Hen": lambda: bird("Hen"),
    "HenWhite": lambda: bird("HenWhite", 1, "#fff8ea", "#f3e4c8", "#d9c39c"),
    "Rooster": lambda: bird("Rooster", 1.18, "#b5482a", "#d98a32", "#1f6a5a", head="#f0a93c", kind="rooster"),
    "Chick": lambda: bird("Chick", .52, "#ffd84f", "#f5bf35", "#e5a92a", kind="chick"),
    "Duck": lambda: bird("Duck", 1.08, "#d9d2c4", "#a08a72", "#5a4a40", belly="#8a5236", head="#2f7d56", kind="duck", ring="#ffffff"),
}
