"""Writes the joints of all machines as a C++ table, so that the game needs no extra asset for them."""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "Source", "WineYard", "Machines", "MachineRigs.inl")
MOTION = {None: "None", "spin": "Spin", "steer": "Steer", "hinge": "Hinge", "slide": "Slide", "shake": "Shake"}


def f(x):
    return f"{x:g}f" if "." in f"{x:g}" or "e" in f"{x:g}" else f"{x:g}.f"


def write(table):
    parts, sockets, machines = [], [], []
    for name, r in sorted(table.items()):
        if name.startswith("Tool_"):
            continue            # held by people, nothing to drive
        p0, s0 = len(parts), len(sockets)
        index = {p["name"]: i for i, p in enumerate(r["parts"])}
        for p in r["parts"]:
            lo, hi = p.get("limits", (0, 0))
            radius = p.get("radius", 0)
            parts.append("{%s, %s, %d, %s, EWYMotion::%s, %s, %s, %s, %s}" % (
                f'TEXT("{p["name"]}")', f'TEXT("{p["mesh"]}")' if p["mesh"] else "nullptr", index[p["parent"]] if p["parent"] else -1,
                "{%s}" % ", ".join(map(f, p["at"])), MOTION[p.get("motion")], "{%s}" % ", ".join(map(f, p.get("axis", (0, 0, 1)))),
                f(lo), f(hi), f(radius if isinstance(radius, (int, float)) else 0)))
        for n, s in r["sockets"].items():
            sockets.append('{TEXT("%s"), %d, {%s}}' % (n, index[s["part"]], ", ".join(map(f, s["at"]))))
        machines.append('{TEXT("%s"), %d, %d, %d, %d}' % (name, p0, len(parts) - p0, s0, len(sockets) - s0))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="\n") as h:
        h.write("// Made by Art/Blender/machines/rig_table.py. Do not edit. Metres and degrees; a parent is an index within its machine.\n")
        for kind, var, rows in (("FWYPartDef", "MachineParts", parts), ("FWYSocketDef", "MachineSockets", sockets), ("FWYMachineDef", "Machines", machines)):
            h.write(f"static const {kind} {var}[] = {{\n" + "".join(f"\t{r},\n" for r in rows) + "};\n")
