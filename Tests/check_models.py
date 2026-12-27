"""Checks every glb in Art/Models: slot names present and known, no pictures inside, unique names."""
import glob, json, os, struct, sys
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Art")
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(root, "Blender"))
from looks import LOOKS
bad, seen = [], set()
files = glob.glob(os.path.join(root, "Models", "**", "SM_*.glb"), recursive=True)
for f in files:
    n = os.path.basename(f)
    with open(f, "rb") as h:
        h.seek(12)
        size, _ = struct.unpack("<II", h.read(8))
        d = json.loads(h.read(size))
    if n in seen: bad.append(f"{n}: exists twice")
    seen.add(n)
    if d.get("images"): bad.append(f"{n}: has pictures inside")
    if any("material" not in p for m in d["meshes"] for p in m["primitives"]): bad.append(f"{n}: a part has no slot")
    bad += [f"{n}: unknown slot {m.get('name')}" for m in d.get("materials", []) if m.get("name") not in LOOKS]
    if os.path.getsize(f) > 10e6: bad.append(f"{n}: larger than 10 MB")
print(f"{len(files)} models, {len(bad)} problems", *bad, sep="\n")
sys.exit(bool(bad))
