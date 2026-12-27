"""Reads the output of equipment_test and checks it against Art/Models: every model exists, has known slots,
stands inside the winery room and clear of its walkway, and does not stand in another machine."""
import glob, json, math, os, struct, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "Art", "Blender"))
from looks import LOOKS

def load(path):
    data = open(path, "rb").read()
    doc = json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]])
    boxes = [doc["accessors"][p["attributes"]["POSITION"]] for m in doc["meshes"] for p in m["primitives"]]
    lo, hi = [min(b["min"][i] for b in boxes) for i in range(3)], [max(b["max"][i] for b in boxes) for i in range(3)]
    # glTF has Y up; game x = glTF x, game y = glTF z
    return (lo[0], hi[0], lo[2], hi[2], lo[1], hi[1]), [m["name"] for m in doc.get("materials", [])]

models = {os.path.basename(p)[:-4]: load(p) for p in glob.glob(os.path.join(ROOT, "Art/Models/Equipment/*.glb"))}
problems = [f"{n}: slot {s} has no look" for n, (_, slots) in models.items() for s in slots or ["(none)"] if s not in LOOKS]
# The winery room as agreed with the estate buildings: x -5..5, y -8..8, low beams from 4 m, door in the left wall.
ROOM = (-4.98, 4.98, -7.99, 7.99, -0.05, 4.0)
WALKWAY = (-2.0, -0.5, -8, 8)

def overlap(a, b, slack=0.02):
    return all(min(a[i + 1], b[i + 1]) - max(a[i], b[i]) > slack for i in range(0, min(len(a), len(b)), 2))

state, placed = "", []
def finish():
    for i, (n, b) in enumerate(placed):
        if overlap(b, WALKWAY):
            problems.append(f"{state}: {n} blocks the walkway")
        if any(b[k] < ROOM[k] or b[k + 1] > ROOM[k + 1] for k in (0, 2, 4)):
            problems.append(f"{state}: {n} sticks out of the room {[round(v, 2) for v in b]}")
        problems.extend(f"{state}: {n} stands in {o}" for o, c in placed[:i] if overlap(b, c))

for line in sys.stdin:
    word = line.split()
    if word[0] == "state":
        finish(); state, placed = word[1], []
        continue
    name, x, y, z, yaw, motion = word[0], *map(float, word[1:])
    if name not in models:
        problems.append(f"{state}: {name} does not exist"); continue
    b, t = models[name][0], math.radians(round(yaw / 90) * 90)
    pts = [(x + px * math.cos(t) - py * math.sin(t), y + px * math.sin(t) + py * math.cos(t)) for px in b[:2] for py in b[2:4]]
    top = b[5] - (0.07 if "_Grapes" in name else 0)   # the heap of grapes may reach into the crate on top
    box = (min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts), z + b[4], z + top)
    if motion == 0 and "Rack" not in name:           # moving parts belong inside their machine, and racks nest
        placed.append((name, box))
finish()
print("\n".join(problems) or f"equipment: {len(models)} models, no problems")
sys.exit(bool(problems))
