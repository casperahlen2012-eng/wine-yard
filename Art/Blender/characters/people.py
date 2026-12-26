"""The cast: who they are, what they wear, and how one person is put together."""
import numpy as np

import cloth
import human
import scene
import wear

BLUE, INK, WHITE, CREAM = (.23, .36, .58), (.13, .17, .27), (.90, .89, .85), (.84, .78, .65)
KHAKI, BROWN, OLIVE, GREY = (.55, .47, .34), (.33, .24, .17), (.31, .34, .22), (.42, .42, .42)
RED, WINE, OCHRE, SAGE, SKY = (.62, .13, .11), (.40, .10, .17), (.74, .52, .20), (.50, .58, .45), (.58, .70, .82)
BLACK, DENIM = (.09, .09, .10), (.30, .40, .55)
HAIR = dict(brown=(.24, .15, .09), dark=(.085, .06, .05), blond=(.62, .46, .27), grey=(.55, .54, .52), white=(.80, .79, .76), red=(.45, .19, .08), chestnut=(.34, .19, .10))
TAN, FAIR = (.93, .84, .76), (1.0, .95, .90)

M, F = "outfit_male_", "outfit_female_"


def work(color, keep=0.9):
    return dict(color=color, keep=keep)


# Workers come first; the order is Worker.look. "self" is the player.
CAST = {
    # ---- the player, who inherited the estate
    "Self": dict(tall=1.80, shape=dict(age=.52, muscle=.6, weight=.45), outfit=M + "casualsuit03", skin="skin_young_caucasian_male", tone=TAN, hair="hair_short04", hair_color="brown", eyes="green",
                 paint=dict(top=dict(color=(.86, .84, .78), stripe=(.86, .84, .78)), bottom=work(DENIM)), shoes=BROWN, wear=[("hat", "straw", (.86, .70, .42), dict(brim=.075, band=WINE))]),
    # ---- workers
    "Marcel": dict(tall=1.70, shape=dict(age=.93, muscle=.45, weight=.62), outfit=M + "worksuit01", skin="skin_old_caucasian_male", tone=TAN, hair="hair_short02", hair_color="white", eyes="blue",
                   paint=dict(top=dict(color=WHITE, breton=INK, along="x", count=52), bottom=work((.24, .37, .60))), shoes=BLACK, wear=[("beret", "wool", INK, {}), ("beard", None, "white", dict(kind="moustache"))]),
    "Lucie": dict(tall=1.69, shape=dict(gender=0, age=.54, muscle=.55, weight=.45), outfit=F + "casualsuit01", skin="skin_young_caucasian_female", tone=TAN, hair="hair_ponytail01", hair_color="chestnut", eyes="brown",
                  paint=dict(top=dict(color=(.72, .30, .22)), bottom=work(KHAKI)), shoes=BROWN, wear=[("hat", "straw", (.90, .76, .50), dict(brim=.095, band=(.95, .93, .88), droop=.02)), ("gloves", "canvas", (.80, .70, .50), {})]),
    "Karim": dict(tall=1.79, shape=dict(age=.60, muscle=.72, weight=.5, race={"caucasian": .6, "african": .4}), outfit=M + "casualsuit05", skin="skin_middleage_asian_male", tone=(.80, .68, .58), hair="hair_short04", hair_color="dark", eyes="darkbrown",
                  paint=dict(jacket=work((.22, .35, .58)), top=dict(color=CREAM, stripe=CREAM), bottom=work((.36, .33, .30))), shoes=BLACK, wear=[("cap", "wool", (.36, .33, .29), dict(flat=True)), ("beard", None, "dark", dict(kind="beard"))]),
    "Odette": dict(bare=True, tall=1.60, shape=dict(gender=0, age=.88, muscle=.45, weight=.66), outfit=F + "elegantsuit01", skin="skin_old_caucasian_female", tone=FAIR, hair="hair_rehmanpolanski_hair_bun_brown", hair_color="grey", eyes="grey",
                   paint=dict(top=dict(color=(.88, .86, .82), stripe=(.36, .47, .66)), bottom=work((.24, .27, .36))), shoes=BROWN, wear=[("headscarf", "canvas", (.70, .16, .14), {}), ("apron", "canvas", (.80, .76, .66), dict(bib=False, length=.50))]),
    "Thomas": dict(tall=1.86, shape=dict(age=.5, muscle=.62, weight=.42), outfit=M + "casualsuit06", skin="skin_young_caucasian_male", tone=FAIR, hair="hair_short01", hair_color="blond", eyes="blue",
                   paint=dict(top=dict(color=SAGE), bottom=work((.40, .38, .33))), shoes=BROWN, boots=(.20, .24, .16), wear=[("cap", "canvas", (.30, .37, .27), {})]),
    "Aminata": dict(tall=1.74, shape=dict(gender=0, age=.53, muscle=.62, weight=.48, race={"african": 1.0}), outfit=F + "casualsuit01", skin="skin_young_african_female", tone=(1, 1, 1), hair="hair_rehmanpolanski_hair_bun_brown", hair_color="dark", eyes="darkbrown",
                    paint=dict(top=dict(color=OCHRE), bottom=work((.28, .36, .50))), shoes=BLACK, boots=(.34, .16, .13), wear=[("headscarf", "canvas", (.18, .42, .46), {})]),
    "Jean": dict(tall=1.76, shape=dict(age=.74, muscle=.55, weight=.78), outfit=M + "casualsuit03", skin="skin_middleage_caucasian_male", tone=TAN, hair="hair_short02", hair_color="grey", eyes="brown",
                 paint=dict(top=dict(color=(.92, .90, .86), check=(.62, .17, .15), count=58), bottom=work((.40, .33, .25))), shoes=BROWN, boots=(.13, .13, .14), wear=[("hat", "straw", (.78, .62, .38), dict(brim=.10, droop=.018, seed=4)), ("neckerchief", "canvas", (.20, .28, .45), {}), ("beard", None, "grey", dict(kind="beard"))]),
    "Ines": dict(tall=1.66, shape=dict(gender=0, age=.60, muscle=.5, weight=.56), outfit=F + "casualsuit01", skin="skin_middleage_caucasian_female", tone=TAN, hair="hair_rehmanpolanski_hair_bun_brown", hair_color="dark", eyes="brown",
                 paint=dict(top=dict(color=WHITE, breton=(.16, .22, .40), along="x", count=40), bottom=work((.24, .32, .46))), shoes=BLACK, wear=[("hat", "straw", (.84, .68, .42), dict(brim=.11, droop=.028, band=(.22, .30, .48), seed=6)), ("apron", "canvas", (.33, .42, .32), dict(bib=True))]),
    "Pedro": dict(tall=1.71, shape=dict(age=.62, muscle=.8, weight=.6), outfit=M + "worksuit01", skin="skin_middleage_caucasian_male", tone=(.84, .72, .62), hair="hair_short04", hair_color="dark", eyes="brown",
                  paint=dict(top=dict(color=(.60, .20, .16)), bottom=work((.33, .37, .24))), shoes=BROWN, boots=(.17, .20, .15), wear=[("hat", "straw", (.90, .74, .46), dict(brim=.115, droop=.01, band=BLACK, seed=9)), ("beard", None, "dark", dict(kind="moustache")), ("gloves", "canvas", (.72, .62, .44), {})]),
    "Chloe": dict(bare=True, tall=1.63, shape=dict(gender=0, age=.5, muscle=.5, weight=.4, race={"asian": 1.0}), outfit=F + "elegantsuit01", skin="skin_young_asian_female", tone=FAIR, hair="hair_ponytail01", hair_color="dark", eyes="darkbrown",
                  paint=dict(top=dict(color=WHITE, stripe=WHITE), bottom=work((.16, .16, .18))), shoes=BLACK, wear=[("apron", "canvas", WINE, dict(bib=True))]),
    "Henri": dict(tall=1.80, shape=dict(age=.82, muscle=.5, weight=.5), outfit=M + "casualsuit05", skin="skin_old_caucasian_male", tone=TAN, hair="hair_short02", hair_color="grey", eyes="grey",
                  paint=dict(jacket=work((.42, .36, .26)), top=dict(color=SKY, stripe=(.85, .88, .90)), bottom=work((.27, .27, .29))), shoes=BROWN, wear=[("cap", "wool", (.42, .36, .28), dict(flat=True)), ("neckerchief", "canvas", (.62, .14, .12), {}), ("beard", None, "grey", dict(kind="moustache"))]),
    "Fatou": dict(bare=True, tall=1.68, shape=dict(gender=0, age=.68, muscle=.55, weight=.68, race={"african": 1.0}), outfit=F + "elegantsuit01", skin="skin_middleage_african_female", tone=(1, 1, 1), hair="hair_rehmanpolanski_hair_bun_brown", hair_color="dark", eyes="darkbrown",
                  paint=dict(top=dict(color=(.80, .42, .18), stripe=(.92, .72, .30)), bottom=work((.18, .30, .34))), shoes=BROWN, wear=[("hat", "straw", (.92, .80, .56), dict(brim=.10, droop=.02, band=(.80, .42, .18), seed=2))]),
    # ---- visitors
    "VisitorDress": dict(bare=True, role="visitor", tall=1.72, shape=dict(gender=0, age=.51, muscle=.45, weight=.42), outfit="outfit_toigo_dress_with_tiered_skirt", skin="skin_young_caucasian_female", tone=FAIR, hair="hair_long01", hair_color="blond", eyes="blue",
                         paint={}, shoes=(.75, .62, .45), wear=[("hat", "straw", (.94, .84, .62), dict(brim=.13, droop=.03, band=(.80, .30, .38), seed=8))]),
    "VisitorSuit": dict(role="visitor", tall=1.79, shape=dict(age=.72, muscle=.5, weight=.62), outfit=M + "elegantsuit01", skin="skin_middleage_caucasian_male", tone=FAIR, hair="hair_culturalibre_hair_02", hair_color="grey", eyes="blue",
                        paint=dict(jacket=work((.60, .54, .42), 1.0), bottom=work((.55, .50, .40), 1.0)), shoes=BLACK, wear=[("glasses", "rubber", BLACK, {})]),
    "VisitorWoman": dict(bare=True, role="visitor", tall=1.67, shape=dict(gender=0, age=.72, muscle=.45, weight=.58), outfit="outfit_toigo_halter_dress_midi", skin="skin_middleage_caucasian_female", tone=FAIR, hair="hair_toigo_inverted_bob", hair_color="chestnut", eyes="green",
                         paint=dict(top=work((.17, .33, .42), .8)), shoes=BLACK, wear=[("glasses", "rubber", (.35, .12, .10), {})]),
    "VisitorMan": dict(role="visitor", tall=1.86, shape=dict(age=.55, muscle=.55, weight=.45, race={"african": 1.0}), outfit=M + "casualsuit03", skin="skin_young_african_male", tone=(1, 1, 1), hair="hair_afro01", hair_color="dark", eyes="darkbrown",
                       paint=dict(top=dict(color=(.88, .90, .93), stripe=(.40, .55, .75)), bottom=work((.66, .59, .46))), shoes=(.55, .38, .22), wear=[]),
    "VisitorAsian": dict(role="visitor", tall=1.71, shape=dict(age=.66, muscle=.45, weight=.5, race={"asian": 1.0}), outfit=M + "casualsuit06", skin="skin_middleage_asian_male", tone=FAIR, hair="hair_short01", hair_color="dark", eyes="darkbrown",
                         paint=dict(top=dict(color=(.17, .24, .38)), bottom=work((.62, .57, .47))), shoes=(.80, .80, .78), wear=[("hat", "straw", (.93, .90, .80), dict(brim=.045, crown=.10, pinch=.02, droop=.0, band=BLACK, wave=.001)), ("glasses", "rubber", BLACK, {})]),
    "VisitorGirl": dict(role="visitor", tall=1.28, shape=dict(gender=0, age=.19, muscle=.5, weight=.45), outfit=F + "casualsuit01", skin="skin_young_caucasian_female", tone=FAIR, hair="hair_ponytail01", hair_color="red", eyes="green",
                        paint=dict(top=dict(color=(.95, .80, .35)), bottom=work((.45, .55, .70))), shoes=(.85, .85, .83), wear=[]),
}
WORKERS = [n for n, c in CAST.items() if n != "Self" and "role" not in c]
VISITORS = [n for n, c in CAST.items() if c.get("role") == "visitor"]


def assemble(name):
    """All parts of a person on the shared skeleton: (parts, materials, scale that gives their real height)."""
    c = CAST[name]
    names = human.rig_def()[0]
    mh = human.shape(**c["shape"])
    k = names.index("head")
    mh = mh * (human.reference()[0][k, 2] / human.joints_of(mh)[0][k, 2])
    hidden, parts, mats = set(), [], {}

    def put(file, material, part_name=None):
        p, d = human.proxy(file, mh, material, part_name)
        parts.append(p)
        hidden.update(d.tolist())

    outfit = c["outfit"]
    put(outfit, "outfit")
    mats["outfit"] = lambda: scene.material("outfit", cloth.paint(name + "_outfit", outfit, **c["paint"]), cloth.normal(outfit), rough=.88, two_sided=True)
    if c.get("shoes"):
        put("shoes_shoes01", "shoes")
        mats["shoes"] = lambda: scene.material("shoes", cloth.shoes(name + "_shoes", "shoes01", c.get("boots") or c["shoes"]), rough=.45 if c.get("boots") else .6)
        sock = parts[-1]
        if c.get("bare"):                          # shoes without socks: the ankle stays visible
            sock.keep(sock.centers()[:, 2] - sock.v[:, 2].min() < 0.105)
            low = human.to_blender(mh)[:, 2]
            hidden = {i for i in hidden if not 0.07 < low[i] < 0.35}
    put(c["hair"], "hair")
    color = HAIR[c["hair_color"]]
    mats["hair"] = lambda: scene.material("hair", cloth.hair(name + "_hair", c["hair"], color), alpha=True, two_sided=True, rough=.6)
    put("eyes_low-poly", "eyes")
    mats["eyes"] = lambda: scene.material("eyes", cloth.src.texture(f"eyes_{c['eyes']}.png"), rough=.12)
    put("eyebrows_eyebrow001" if c["shape"].get("gender", 1) else "eyebrows_eyebrow006", "brows")
    brow = tuple(x * .8 for x in color)
    mats["brows"] = lambda: scene.material("brows", cloth.hair(name + "_brows", "eyebrows_eyebrow001" if c["shape"].get("gender", 1) else "eyebrows_eyebrow006", brow, 256), alpha=True, two_sided=True)
    parts.append(human.body(mh, hidden, "skin"))
    mats["skin"] = lambda: scene.material("skin", cloth.skin(name + "_skin", c["skin"], c["tone"], 1024, .5), rough=.55)

    head, rot, joints = human.conform(mh)
    for p in parts:
        p.v = human.skin(p.v, p.w, head, rot, joints)

    hd = wear.Head(parts)
    eyes = next(p for p in parts if p.name.startswith("eyes"))
    hd.eye_y = float(np.abs(eyes.v[:, 1]).mean())
    hd.front = float(eyes.v[:, 0].max())
    b = names.index("head")
    if c.get("shoes") and not c.get("bare"):       # socks sit close to the leg, inside the trousers
        for s, k in (("l", 1), ("r", -1)):
            z = np.clip((sock.v[:, 2] - .085) / .04, 0, 1) * (sock.v[:, 1] * k > 0)
            ankle, knee = joints[names.index("foot_" + s)], joints[names.index("calf_" + s)]
            axis = ankle + (knee - ankle) * ((sock.v[:, 2] - ankle[2]) / (knee[2] - ankle[2]))[:, None]
            sock.v[:, :2] += (axis - sock.v)[:, :2] * (z * .38)[:, None]
    teeth = np.concatenate([human.groups()["helper-lower-teeth"], human.groups()["helper-upper-teeth"]])
    mv = human.to_blender(mh)[teeth].mean(0, keepdims=True)
    mouth = ((mv - head[b]) @ rot[b].T + joints[b])[0]
    lips = hd.verts[(np.abs(hd.verts[:, 2] - mouth[2]) < .006) & (np.abs(hd.verts[:, 1]) < .006)]
    hd.mouth = np.array([lips[:, 0].max(), 0, mouth[2]])
    if c.get("boots"):
        parts += wear.boots(parts, joints, names, "boots")
        t = cloth.tinted(name + "_boots", "rubber", c["boots"], 128)
        mats["boots"] = lambda: scene.material("boots", *t, rough=.38)
    for i, (kind, stuff, tint, args) in enumerate(c["wear"]):
        key = f"{kind}"
        args = dict(args)
        if kind == "beard":
            parts += wear.beard(parts, hd, key, **args)
            mats[key] = lambda tint=tint: scene.material("beard", *cloth.tinted(name + "_beard", "strands", tuple(min(1, x * 1.25) for x in HAIR[tint]), 128), two_sided=True, rough=.7)
            continue
        if kind in ("hat", "beret", "cap", "headscarf"):
            wear.tuck_hair(parts, hd)
        if kind == "hat":
            band = args.pop("band", None)
            parts += wear.hat(hd, key, band="band" if band else None, **args)
            if band:
                mats["band"] = lambda band=band: scene.material("band", *cloth.tinted(name + "_band", "canvas", band, 128))
        elif kind == "beret":
            parts += wear.beret(hd, key)
        elif kind == "cap":
            parts += wear.cap(hd, key, **args)
        elif kind == "headscarf":
            parts += wear.headscarf(parts, hd, key)
        elif kind == "apron":
            parts += wear.apron(parts, joints, names, key, **args)
        elif kind == "neckerchief":
            parts += wear.neckerchief(parts, joints, names, key)
        elif kind == "gloves":
            parts += wear.gloves(parts, names, key)
        elif kind == "glasses":
            parts += wear.glasses(hd, key)
        mats[key] = lambda kind=kind, stuff=stuff, tint=tint: scene.material(kind, *cloth.tinted(name + "_" + kind, stuff, tint, 512 if stuff == "straw" else 256), rough=.85 if stuff != "rubber" else .3, two_sided=True)
    feet = [names.index(n) for n in ("foot_l", "foot_r", "ball_l", "ball_r")]
    low = min(p.v[:, 2].min() for p in parts)
    for p in parts:
        p.w = human.limit_weights(p.w)
        p.v[:, 2] -= low * p.w[:, feet].sum(1)     # soles on the ground
    used = {p.material for p in parts if p.faces}
    return parts, {k: v for k, v in mats.items() if k in used}, c["tall"] / hd.top
