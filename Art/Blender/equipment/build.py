"""Makes all winemaking equipment.

Usage: python3 build.py [part of a name ...]     (pip install bpy)
Writes Art/Models/Equipment/SM_*.glb.
"""
import sys

import bottling
import cellar
import presses
import vessels

MODULES = [presses, vessels, cellar, bottling]

if __name__ == "__main__":
    total = 0
    for module in MODULES:
        for m in module.everything():
            if len(sys.argv) > 1 and not any(w.lower() in m.name.lower() for w in sys.argv[1:]):
                continue
            m.export()
            for x in (m, *m.parts):
                lo, hi = x.bounds()
                total += x.triangles()
                print(f"{x.name:34} {x.triangles():7} triangles  {hi[0] - lo[0]:.2f} wide {hi[1] - lo[1]:.2f} deep {hi[2] - lo[2]:.2f} high", flush=True)
    print(total, "triangles in all")
