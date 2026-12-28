"""The cast as cute miniature figures: big heads, chunky limbs, clear colours.

They use the shared skeleton of rig.py, so every clip of clips.py fits. Shapes are soft solids that melt
together (sculpt.py); clothes are painted on afterwards, with a little relief at the edges.
"""
import numpy as np

import rig
from sculpt import Body

V = np.array


def hexes(s):
    """'#rrggbb' to linear light."""
    c = V([int(s[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


C = {k: hexes(v) for k, v in dict(
    fair="#ffcfa6", tan="#e8b088", olive="#cf9468", brown="#9c6240", dark="#6f4229",
    blue="#3f73b8", navy="#2f4474", sky="#8fbfe0", denim="#5b86b5", white="#f7f1e3", cream="#ecdcb6", straw="#ecc25c", straw2="#f5d98c",
    red="#d5433a", wine="#8e2b48", coral="#ee7f62", orange="#ef9a3d", ochre="#dfab3c", yellow="#f7d560", green="#5f9a4c", forest="#3e6b47", mint="#9fd0a0",
    olivegreen="#7f8f45", teal="#3a8d90", khaki="#c1a36d", earth="#7d5a3c", grey="#8d8f94", charcoal="#44464f", black="#2b2a30", pink="#f0a1b2", lilac="#ad8fcb",
    hairbrown="#6b4226", hairdark="#33251f", blond="#e8bd62", ginger="#cf6a2c", silver="#c9c7c2", snow="#f3f0ea", chestnut="#8a4b2a").items()}


def person(skin="fair", hair="hairbrown", style="short", hat=None, hat_color="straw", band="red", top="white", pattern=None, top2="red", sleeves="long", bottom="denim",
           outfit="trousers", over=None, shoes="earth", boots=None, beard=None, brows=None, scarf=None, apron=None, gloves=None, glasses=False, round_=1.0, tall=1.70, head=1.0, role="worker", name=""):
    return dict(locals())


# The order of the workers is Worker.look; 0 is the player.
WORKERS = [
    person(name="Jij", skin="tan", hair="hairbrown", style="short", hat="straw", band="wine", top="white", outfit="trousers", over="vest", top2="ochre", bottom="denim", tall=1.76, shoes="earth"),
    person(name="Marcel", skin="fair", hair="snow", style="short", hat="beret", hat_color="navy", top="white", pattern="stripes", top2="navy", sleeves="short", outfit="dungarees", bottom="blue", beard="moustache", round_=1.12, shoes="black", tall=1.66),
    person(name="Lucie", skin="tan", hair="chestnut", style="ponytail", hat="straw", band="white", top="coral", sleeves="short", bottom="khaki", gloves="cream", tall=1.64),
    person(name="Karim", skin="olive", hair="hairdark", style="short", hat="flatcap", hat_color="charcoal", top="cream", over="jacket", top2="blue", bottom="earth", beard="full", tall=1.74, shoes="black"),
    person(name="Odette", skin="fair", hair="silver", style="bun", hat="headscarf", hat_color="red", top="white", pattern="dots", top2="sky", outfit="skirt", bottom="navy", apron="cream", round_=1.15, tall=1.54),
    person(name="Thomas", skin="fair", hair="blond", style="short", hat="cap", hat_color="green", top="mint", sleeves="short", bottom="khaki", boots="forest", tall=1.82),
    person(name="Aminata", skin="dark", hair="hairdark", style="bun", hat="headscarf", hat_color="teal", top="yellow", sleeves="short", bottom="denim", boots="red", tall=1.68),
    person(name="Jean", skin="tan", hair="silver", style="short", hat="straw", band="earth", top="white", pattern="check", top2="red", bottom="earth", boots="black", beard="full", scarf="navy", round_=1.22, tall=1.70),
    person(name="Ines", skin="tan", hair="hairdark", style="braids", hat="straw", band="blue", top="white", pattern="stripes", top2="blue", sleeves="short", bottom="denim", apron="green", tall=1.60),
    person(name="Pedro", skin="olive", hair="hairdark", style="short", hat="straw", band="black", top="red", sleeves="short", outfit="dungarees", bottom="olivegreen", boots="forest", beard="moustache", gloves="khaki", round_=1.1, tall=1.62),
    person(name="Chloe", skin="fair", hair="hairdark", style="bob", hat=None, top="white", outfit="skirt", bottom="charcoal", apron="wine", tall=1.58, shoes="black"),
    person(name="Henri", skin="fair", hair="silver", style="short", hat="flatcap", hat_color="khaki", top="sky", over="jacket", top2="olivegreen", bottom="charcoal", beard="moustache", scarf="red", tall=1.74),
    person(name="Fatou", skin="brown", hair="hairdark", style="puffs", hat="straw", band="orange", top="orange", pattern="dots", top2="yellow", outfit="skirt", bottom="teal", round_=1.12, tall=1.62),
]
VISITORS = [
    person(role="visitor", name="Dame met zonnehoed", skin="fair", hair="blond", style="long", hat="sunhat", hat_color="straw2", band="pink", top="pink", pattern="dots", top2="white", sleeves="short", outfit="skirt", bottom="pink", shoes="white", tall=1.66),
    person(role="visitor", name="Heer in pak", skin="tan", hair="silver", style="short", top="white", over="jacket", top2="khaki", bottom="khaki", glasses=True, shoes="earth", round_=1.12, tall=1.72),
    person(role="visitor", name="Vrouw met bril", skin="fair", hair="chestnut", style="bob", top="teal", outfit="skirt", bottom="teal", glasses=True, scarf="yellow", shoes="wine", tall=1.60),
    person(role="visitor", name="Man met streepjeshemd", skin="dark", hair="hairdark", style="afro", top="white", pattern="vertical", top2="sky", bottom="khaki", shoes="earth", tall=1.80),
    person(role="visitor", name="Man met boater", skin="fair", hair="hairdark", style="short", hat="boater", hat_color="cream", band="navy", top="navy", sleeves="short", bottom="cream", shoes="white", glasses=True, tall=1.66),
    person(role="visitor", name="Meisje", skin="fair", hair="ginger", style="braids", top="yellow", sleeves="short", outfit="dungarees", bottom="denim", shoes="red", tall=1.15, head=1.14),
]

HC = V([.035, 0, 1.690])                            # centre of the head
HR = V([.248, .258, .235])


NECK = V([.0, 0, 1.455])                            # the head grows from here
BIG = 1.40


def grow(p):
    return NECK + (p - NECK) * BIG


def build(c):
    """Shapes, a paint function and eyes for one figure."""
    b = Body()
    names, _, J, T = rig.skeleton()
    j = lambda n: J[names.index(n)]
    g = c["round_"]
    dress = c["outfit"] == "skirt"
    top, low = "top", "bottom"
    over = c["over"]
    if over:
        top = "over"
    # ---- trunk
    b.cone("spine_01", (.0, 0, .985), (.0, 0, 1.10), .160 * g, .150 * g, 1.12, .05, tag="trunk")
    b.cone("spine_03", (.0, 0, 1.10), (.0, 0, 1.285), .150 * (g * .6 + .4), .118, 1.18, .05, tag="trunk")
    if g > 1.05:
        b.ball("spine_01", (.055, 0, 1.02), (.135 * g, .155 * g, .135 * g), k=.06, tag="trunk")
    b.ball("pelvis", (-.005, 0, .905), (.160 * g, .180 * g, .120), k=.05, tag="hips")
    b.cone("neck_01", (.0, 0, 1.36), (.03, 0, 1.52), .072, .070, 1, .02, tag="skin")
    # ---- arms, rest pose as in the skeleton
    ua, la, ha, m1, m3 = j("upperarm_l"), j("lowerarm_l"), j("hand_l"), j("middle_01_l"), j("middle_03_l")
    b.cone("clavicle", (.0, .06, 1.300), ua, .085, .078, 1, .05, True, tag=top)
    b.cone("upperarm", ua, la, .078, .070, 1, .03, True, tag=top)
    fore = "skin" if c["sleeves"] == "short" and not over else top
    b.cone("lowerarm", la, ha - (ha - la) * .10, .066 if fore != "skin" else .054, .060 if fore != "skin" else .046, 1, .010 if fore == "skin" else .02, True, tag=fore)
    if fore == "skin":
        b.cone("upperarm", la - (la - ua) * .22, la - (la - ua) * .02, .078, .080, 1, .006, True, tag=top)
    else:
        b.cone("lowerarm", ha - (ha - la) * .26, ha - (ha - la) * .10, .066, .068, 1, .006, True, tag="cuff")
    hand = "glove" if c["gloves"] else "skin"
    b.ball("hand", ha + (m1 - ha) * .55, (.058, .050, .058), k=.012, mirror=True, tag=hand)
    b.cone("middle_01", m1 - (m1 - ha) * .1, m1 + (m3 - m1) * .55, .046, .042, 1, .016, True, tag=hand)
    b.cone("middle_02", m1 + (m3 - m1) * .55, m3, .042, .036, 1, .016, True, tag=hand)
    t1, t3 = j("thumb_01_l"), j("thumb_03_l")
    b.cone("thumb_01", t1 + (ha - t1) * .1, t3, .028, .023, 1, .012, True, tag=hand)
    # ---- legs
    th, ca, fo, ba = j("thigh_l"), j("calf_l"), j("foot_l"), j("ball_l")
    if dress:
        b.cone("skirt", (.0, 0, .93), (.012, 0, .60), .160 * g, .262, 1.04, .03, tag="skirt")
        b.puck("skirt", (.012, 0, .435), (.300, .310), .110, .018, k=.03, tag="skirt", taper=.10)
        b.cone("thigh", th, ca, .070, .062, 1, .01, True, tag="skin")
        b.cone("calf", ca, fo + [0, 0, .03], .060, .046, 1, .01, True, tag="skin")
        b.cone("calf", fo + (ca - fo) * .18, fo + [0, 0, .02], .052, .054, 1, .006, True, tag="sock")
    else:
        b.cone("thigh", th - [0, .008, 0], ca, .108 * (g * .5 + .5), .088, 1, .03, True, tag=low)
        b.cone("calf", ca, fo + [0, 0, .06], .088, .080, 1, .03, True, tag=low)
        if not c["boots"]:
            b.cone("calf", fo + [0, 0, .085], fo + [0, 0, .060], .086, .088, 1, .006, True, tag="hem")
    shoe = "boot" if c["boots"] else "shoe"
    b.ball("foot", (.060, fo[1] + .003, .052), (.118, .078, .060), k=.02, mirror=True, tag=shoe)
    b.ball("ball", (.128, fo[1] + .006, .046), (.076, .078, .052), k=.03, mirror=True, tag=shoe)
    if c["boots"]:
        b.cone("calf", fo + (ca - fo) * .62, fo + [0, 0, .02], .100, .086, 1, .010, True, tag="boot")
        b.cone("calf", fo + (ca - fo) * .66, fo + (ca - fo) * .62, .104, .106, 1, .004, True, tag="bootrim")
    # ---- head
    s = c["head"]
    up = V([0, 0, .235 * (s - 1)])
    H = lambda x, y, z: V([x, y, z]) * s + V([.035, 0, 1.690]) + up
    R = lambda *r: V(r) * s
    b.ball("head", H(0, 0, 0), HR * s, k=.03, tag="skin")
    b.ball("head", H(.030, 0, -.085), R(.215, .232, .150), k=.05, tag="skin")
    b.ball("head", H(-.01, .252, -.045), R(.034, .030, .046), k=.012, mirror=True, tag="ear")
    b.ball("head", H(.252, 0, -.050), R(.030, .034, .028), k=.012, tag="nose")
    st, hatted = c["style"], c["hat"]
    if hatted != "headscarf":
        b.ball("head", H(-.036, 0, .045 if not hatted else -.010), R(.256, .274, .238 if not hatted else .215), k=.012, tag="hair")
        b.ball("head", H(-.085, 0, -.040), R(.195, .250, .185), k=.02, tag="hair")
    if st == "short" and not hatted:
        for y, z, r in ((.10, .185, .085), (-.02, .200, .090), (-.13, .175, .075)):
            b.ball("head", H(.130, y, z), R(r * 1.1, r, r * .62), tilt=28, k=.02, tag="hair")
    if st in ("bun",) and hatted != "headscarf":
        b.ball("head", H(-.200, 0, .165 if not hatted else -.05), R(.090, .095, .090), k=.01, tag="hair")
    if st == "bob":
        b.ball("head", H(-.075, 0, -.090), R(.205, .278, .180), k=.03, tag="hair")
        b.ball("head", H(.055, .222, -.080), R(.095, .055, .150), k=.03, mirror=True, tag="hair")
        for y in (-.135, -.045, .045, .135):
            b.ball("head", H(.175 - abs(y) * .35, y, .125), R(.060, .062, .060), tilt=40, k=.012, tag="hair")
    if st == "long":
        b.cone("head", H(-.115, 0, -.05), H(-.135, 0, -.36), .215 * s, .150 * s, 1.18, .04, tag="hair")
        b.ball("head", H(.040, .228, -.110), R(.080, .050, .190), k=.03, mirror=True, tag="hair")
        b.ball("head", H(.140, .100, .135), R(.090, .105, .070), tilt=35, k=.02, mirror=True, tag="hair")
    if st == "ponytail":
        b.ball("head", H(-.262, 0, -.030), R(.045, .045, .045), k=.006, tag="tie")
        b.cone("head", H(-.290, 0, -.050), H(-.345, 0, -.200), .060 * s, .074 * s, 1, .010, tag="hair")
        b.cone("head", H(-.345, 0, -.200), H(-.320, 0, -.350), .074 * s, .022 * s, 1, .03, tag="hair")
        b.ball("head", H(.130, .110, .130), R(.095, .110, .065), tilt=35, k=.02, mirror=True, tag="hair")
    if st == "braids":
        for i, (y, z, r) in enumerate(((.262, -.120, .050), (.285, -.190, .048), (.288, -.255, .044), (.282, -.315, .038))):
            b.ball("head", H(-.005, y, z), R(r, r, r * .92), k=.006, mirror=True, tag="hair")
        b.ball("head", H(-.005, .278, -.355), R(.026, .026, .018), k=.004, mirror=True, tag="tie")
        b.ball("head", H(-.005, .276, -.395), R(.032, .032, .034), k=.004, mirror=True, tag="hair")
        b.ball("head", H(.130, .110, .130), R(.095, .115, .065), tilt=35, k=.02, mirror=True, tag="hair")
    if st == "afro":
        for x, y, z in ((-.05, 0, .17), (-.05, .17, .10), (-.05, -.17, .10), (.08, .09, .19), (.08, -.09, .19), (-.19, .08, .05), (-.19, -.08, .05), (-.13, .19, -.05), (-.13, -.19, -.05), (-.14, 0, .15)):
            b.ball("head", H(x, y, z), R(.135, .135, .125), k=.03, tag="hair")
    if st == "puffs":
        b.ball("head", H(-.090, .262, -.090), R(.092, .092, .092), k=.008, mirror=True, tag="hair")
    # ---- beards
    if c["beard"] == "full":
        b.ball("head", H(.072, 0, -.150), R(.196, .226, .128), k=.02, tag="beard")
        b.ball("head", H(.110, 0, -.225), R(.120, .130, .085), k=.03, tag="beard")
    if c["beard"]:
        b.cone("head", H(.250, .012, -.092), H(.222, .100, -.112), .026 * s, .015 * s, 1, .008, True, tag="beard")
        b.ball("head", H(.205, .128, -.098), R(.016, .018, .016), k=.012, mirror=True, tag="beard")
    # ---- hats
    if hatted in ("straw", "sunhat", "boater"):
        r = dict(straw=.360, sunhat=.400, boater=.325)[hatted]
        tl = -6
        b.puck("head", H(-.012, 0, .118), (r * s, r * s), .013, .012, tl, .008, tag="hat")
        if hatted == "sunhat":
            b.ball("head", H(-.012, 0, .150), R(.285, .295, .175), k=.02, tilt=tl, tag="hat")
        else:
            b.puck("head", H(-.022, 0, .195), (.268 * s, .280 * s), .085, .035 if hatted == "straw" else .012, tl, .012, tag="hat", taper=.10 if hatted == "straw" else .0)
        b.puck("head", H(-.015, 0, .150), (.290 * s, .302 * s) if hatted != "sunhat" else (.300 * s, .310 * s), .023, .008, tl, .003, tag="band")
    if hatted == "beret":
        b.ball("head", H(-.045, .030, .165), R(.305, .310, .100), tilt=-13, k=.012, tag="hat")
        b.puck("head", H(-.020, 0, .108), (.268 * s, .280 * s), .022, .012, -9, .012, tag="hat")
        b.cone("head", H(-.065, .035, .255), H(-.070, .035, .300), .012, .010, 1, .006, tag="hat")
    if hatted == "flatcap":
        b.ball("head", H(-.020, 0, .140), R(.290, .292, .130), tilt=6, k=.02, tag="hat")
        b.ball("head", H(.205, 0, .098), R(.130, .170, .026), tilt=14, k=.008, tag="visor")
    if hatted == "cap":
        b.ball("head", H(-.022, 0, .078), R(.272, .284, .232), k=.01, tag="hat")
        b.ball("head", H(.250, 0, .098), R(.145, .165, .020), tilt=10, k=.006, tag="visor")
        b.ball("head", H(-.022, 0, .312), R(.022, .022, .014), k=.004, tag="visor")
    if hatted == "headscarf":
        b.ball("head", H(-.040, 0, .042), R(.268, .284, .250), k=.012, tag="hat")
        b.ball("head", H(-.090, 0, -.060), R(.200, .256, .190), k=.02, tag="hat")
        b.ball("head", H(-.262, 0, -.165), R(.050, .055, .045), k=.006, tag="hat")
        for y in (1, -1):
            b.cone("head", H(-.285, y * .02, -.180), H(-.330, y * .085, -.290), .026, .040, 1, .01, tag="hat")
    # ---- scarf, straps, collar
    if c["scarf"]:
        b.puck("spine_03", (.012, 0, 1.385), (.142, .150), .036, .034, -8, .01, tag="scarf")
        b.ball("spine_03", (.150, .03, 1.350), (.036, .038, .034), k=.006, tag="scarf")
        b.cone("spine_03", (.150, .040, 1.335), (.160, .075, 1.215), .024, .040, 1, .006, tag="scarf")
        b.cone("spine_03", (.152, .020, 1.335), (.166, .000, 1.240), .022, .034, 1, .006, tag="scarf")
    elif top != "top" or c["pattern"] in ("check", "vertical") or (c["sleeves"] == "long"):
        b.puck("spine_03", (.008, 0, 1.378), (.108, .114), .022, .014, -10, .004, tag="collar")

    # ---- the toy proportions: everything on the head bone grows
    on_head = V([q[0] == "head" for q in b.shapes])
    for i in np.nonzero(on_head)[0]:
        q = list(b.shapes[i])
        q[2] = grow(q[2])
        if q[1] == "cone":
            q[3], q[4], q[5] = grow(q[3]), q[4] * BIG, q[5] * BIG
        else:
            q[4] = q[4] * BIG
            if q[1] == "puck":
                q[5] = (q[5][0] * BIG, q[5][1])
        b.shapes[i] = tuple(q)

    # ------------------------------------------------ paint
    col = {k: C.get(c[k], C["white"]) for k in ("skin", "hair", "hat_color", "band", "top", "top2", "bottom", "shoes")}
    beard = C["silver"] if c["hair"] == "silver" else col["hair"]
    apron, scarf = C.get(c["apron"]), C.get(c["scarf"])
    bib_low, bib_high = .96, 1.235

    def masks(p):
        """Pieces that lie on top of the clothes: dungaree bib, straps, apron, pockets."""
        x, y, z = p.T
        front = x > .02
        m = {}
        trunk = (z > .84) & (z < 1.40) & (np.abs(y) < .24 * g) & (np.hypot(y, z - 1.33) > 0)
        if c["outfit"] == "dungarees":
            m["bib"] = trunk & ((z < bib_low + .03) | (front & (np.abs(y) < .105) & (z < bib_high)))
            m["strap"] = trunk & (np.abs(np.abs(y) - .082 - .02 * (z - 1.2)) < .021) & (z >= bib_low) & ~(front & (z < bib_high - .03))
            m["button"] = trunk & front & (np.hypot(np.abs(y) - .082, z - (bib_high - .028)) < .016)
            m["pocket"] = trunk & front & (np.abs(y) < .058) & (z > 1.10) & (z < 1.175)
        if apron is not None:
            wide = .125 + .10 * np.clip((1.14 - z) / .12, 0, 1)
            m["apron"] = front & (np.abs(y) < wide) & (z > (.42 if dress else .60)) & (z < 1.24) & (np.abs(y) < .235)
            m["tie"] = (np.abs(z - 1.025) < .017) & (np.abs(y) < .24 * g) & trunk
            m["strap"] = trunk & (np.abs(np.abs(y) - .085) < .015) & (z > 1.02) & ~(front & (z < 1.24))
            m["apocket"] = m["apron"] & (np.abs(y) < .095) & (z > .80) & (z < .905)
        if over == "jacket":
            m["open"] = trunk & front & (np.abs(y) < .030 + .16 * np.clip(z - 1.16, 0, 1)) & (z > .90)
            m["jpocket"] = trunk & front & (np.abs(np.abs(y) - .105) < .040) & (((z > .985) & (z < 1.050)) | ((z > 1.165) & (z < 1.215)))
        if over == "vest":
            m["open"] = trunk & front & (np.abs(y) < .040 + .22 * np.clip(z - 1.14, 0, 1)) & (z > .93)
            m["vbutton"] = trunk & front & (np.abs(np.abs(y) - .062) < .010) & (np.abs((z - 1.0) % .055 - .0275) < .010) & (z < 1.13) & (z > .97)
        return m

    def relief(p):
        m = masks(p)
        h = np.zeros(len(p))
        for k, d in (("bib", .007), ("strap", .009), ("button", .014), ("pocket", .011), ("apron", .008), ("tie", .010), ("apocket", .012), ("jpocket", .007), ("vbutton", .008)):
            if k in m:
                h = np.maximum(h, m[k] * d)
        if "open" in m:
            h -= m["open"] * .008
        x, y, z = p.T
        if dress:                                  # soft pleats
            a = np.arctan2(y, x)
            h += .011 * np.sin(a * 11) * np.clip((.86 - z) / .35, 0, 1) * (z > .30) * (np.hypot(x, y) > .16)
        return h

    def fabric(p, base, other, pattern):
        x, y, z = p.T
        a = np.arctan2(y, x) * .20
        out = np.broadcast_to(base, p.shape).copy()
        limb = np.abs(y) > .20
        run = np.where(limb, np.abs(y) * .67 - z * .74, z)
        if pattern == "stripes":
            out[np.sin(run / .056 * 2 * np.pi) > .25] = other
        elif pattern == "vertical":
            out[np.sin(np.where(limb, x, a) / .044 * 2 * np.pi) > .45] = other
        elif pattern == "check":
            u, v = np.sin(np.where(limb, x, a) / .066 * 2 * np.pi) > 0, np.sin(run / .066 * 2 * np.pi) > 0
            t = (u * .5 + v * .5)[:, None]
            out = out * (1 - t) + other * t
        elif pattern == "dots":
            q = np.where(limb, x, a) / .058
            r = run / .050
            odd = np.floor(r) % 2 * .5
            d = np.hypot((q + odd) % 1 - .5, r % 1 - .5)
            out[d < .24] = other
        return out

    def paint(p, n):
        i = b.nearest(p)
        tag = V(b.tags, object)[i]
        p = np.where(on_head[i][:, None], NECK + (p - NECK) / BIG, p)        # the head is painted at its first size
        x, y, z = p.T
        out = np.broadcast_to(col["skin"], p.shape).copy()
        shirt = fabric(p, col["top"], col["top2"] if c["pattern"] else col["top"], c["pattern"])
        coat = np.broadcast_to(col["top2"], p.shape)
        waist = .955 + .02 * (g - 1)
        is_ = lambda t: tag == t

        def put(mask, value):
            out[mask] = value[mask] if np.ndim(value) == 2 else value
        put(is_("trunk") | is_("top"), shirt)
        low_trunk = (is_("trunk") | is_("hips")) & (z < waist)
        put(is_("hips"), col["bottom"])
        put(low_trunk, col["bottom"])
        if not dress and c["outfit"] == "trousers":
            put((is_("trunk") | is_("hips")) & (np.abs(z - waist + .014) < .017), C["earth"])
            put((is_("trunk") | is_("hips")) & (np.abs(z - waist + .014) < .021) & (np.abs(y) < .022) & (x > 0), C["ochre"])
        if over == "jacket":
            put(is_("over") | ((is_("trunk") | is_("hips")) & (z > .905)), coat)
        if over == "vest":
            put(is_("over"), shirt)
            put((is_("trunk") | is_("hips")) & (z > .93), coat)
        put(is_("bottom"), col["bottom"])
        put(is_("hem"), col["bottom"] * 1.35 + .02)
        put(is_("skirt"), fabric(p, col["bottom"], col["top2"], "dots") if c["bottom"] == c["top"] and c["pattern"] else col["bottom"])
        put(is_("cuff"), (col["top2"] if over == "jacket" else col["top"]) * .80)
        put(is_("collar"), col["top"] * 1.08 if over != "jacket" else col["top2"] * .82)
        put(is_("glove"), C.get(c["gloves"], C["cream"]))
        put(is_("sock"), C["white"])
        put(is_("shoe"), col["shoes"])
        put(is_("shoe") & (z < .020), col["shoes"] * .45)
        if c["boots"]:
            put(is_("boot"), C[c["boots"]])
            put(is_("bootrim"), C[c["boots"]] * .65)
            put(is_("boot") & (z < .020), C[c["boots"]] * .4)
        put(is_("hair"), col["hair"])
        put(is_("beard"), beard * 1.02)
        put(is_("tie"), C["red"] if c["hair"] != "ginger" else C["teal"])
        hat = col["hat_color"]
        put(is_("hat") | is_("visor"), hat)
        put(is_("visor"), hat * .78)
        if hatted in ("straw", "sunhat", "boater"):  # braided rings
            r = np.hypot(x - .02, y)
            flat = np.abs(n[:, 2]) > .6
            w = np.sin(np.where(flat, r, z) / .024 * 2 * np.pi) > .2
            put(is_("hat") & w, hat * .84)
        if hatted == "headscarf":
            q = p / .062
            d = np.hypot((q[:, 1] + np.floor(q[:, 2]) % 2 * .5) % 1 - .5, q[:, 2] % 1 - .5)
            put(is_("hat") & (d < .20), C["white"])
        put(is_("band"), col["band"])
        if scarf is not None:
            put(is_("scarf"), scarf)
        m = masks(p)
        cloth = is_("trunk") | is_("hips") | is_("top") | is_("over") | is_("skirt") | is_("bottom")
        lap = lambda k, value: put(m[k] & cloth, value) if k in m else None
        if over:
            lap("open", shirt)
            lap("jpocket", col["top2"] * .80)
            lap("vbutton", C["earth"])
        if "open" in m:
            put(m["open"] & cloth & (np.abs(y) < .008) & (np.abs(z % .055 - .027) < .008), C["earth"])
        lap("bib", col["bottom"])
        lap("strap", col["bottom"] * .88 if apron is None else apron * .85)
        lap("pocket", col["bottom"] * .82)
        lap("button", C["yellow"])
        lap("tie", apron * .85 if apron is not None else 0)
        lap("apron", apron)
        lap("apocket", apron * .84 if apron is not None else 0)
        # ---- face
        q = (p - (V([.035, 0, 1.690]) + up)) / s
        face = (is_("skin") | is_("nose") | is_("ear")) & (z > 1.45)
        warm = col["skin"] * V([1.0, .60, .55]) + V([.06, 0, 0])
        cheek = np.clip(1 - np.hypot(np.abs(q[:, 1]) - .150, q[:, 2] + .070) / .052, 0, 1) * (q[:, 0] > .05)
        t = (np.clip(cheek * 2.2, 0, 1) * .62 * face)[:, None]
        out = out * (1 - t) + warm * t
        put(is_("nose"), col["skin"] * .55 + warm * .45)
        smile = (np.abs(q[:, 2] + .132 - 7.5 * q[:, 1] ** 2) < .0085) & (np.abs(q[:, 1]) < .062) & (q[:, 0] > .1) & (is_("skin") if c["beard"] != "full" else is_("beard"))
        put(smile, col["skin"] * V([.42, .20, .18]))
        brow = (np.abs(q[:, 2] - .078 + 9 * (np.abs(q[:, 1]) - .102) ** 2) < .0085) & (np.abs(np.abs(q[:, 1]) - .102) < .034) & (q[:, 0] > .1) & is_("skin")
        put(brow, (beard if c["beard"] else col["hair"]) * .85)
        # soft shading: undersides and folds a little darker, like a painted miniature
        shade = 1 - .13 * np.clip(-n[:, 2], 0, 1) + .05 * np.clip(n[:, 2], 0, 1)
        return np.clip(out * shade[:, None], 0, 1), np.zeros(len(p)), .62
    eyes = [(grow(H(.232, y * .095, .005)), R(.020, .023, .034) * BIG) for y in (1, -1)]
    return dict(body=b, relief=(relief, .03), paint=paint, eyes=eyes, glasses=[grow(H(.262, y * .098, .003)) for y in (1, -1)] if c["glasses"] else None, scale=c["tall"] / 1.70)


def weights(shapes, p, bones):
    """Skin weights; a skirt hangs from the hips and follows both thighs."""
    names = bones + ["skirt"]
    w = shapes.bones_at(p, names, sharp=5, soft=.010)
    k = w[:, -1].copy()
    w = w[:, :-1]
    if k.max() > 0:
        t = np.clip((.90 - p[:, 2]) / .45, 0, 1) * .80
        side = np.clip(.5 + p[:, 1] / .24, 0, 1)
        side = side * side * (3 - 2 * side)
        w[:, bones.index("pelvis")] += k * (1 - t)
        w[:, bones.index("thigh_l")] += k * t * side
        w[:, bones.index("thigh_r")] += k * t * (1 - side)
    return w / w.sum(1, keepdims=True)
