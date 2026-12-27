"""Picture of the miniature world, made in Blender, for the makers only. House and vines are simple stand-ins.

    python Art/Blender/terrain/preview.py out.png [near|start|world|water] [width]
"""
import ctypes, glob, math, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import bpy
from mathutils import Matrix, Vector
from kit import MODELS, Mesh, material, rot
CORE = os.path.join(HERE, "..", "..", "..", "Source", "WineYard", "Core")

SHIM = r'''
#include "WineLand.h"
using namespace wy; extern "C" {
int count() { return HexCount; } int index(int q, int r) { return hexIndex({q, r}); } int land(int q, int r) { return isLand({q, r}); }
void shore(int n, const float* x, const float* y, float* o) { for (int i = 0; i < n; i++) o[i] = shoreDistance(x[i], y[i]); }
const char* prop(int p) { return name((Prop)p); }
static int copy(const std::vector<Scenery>& s, float* o) { int n = 0; for (auto& c : s) for (float f : {(float)c.prop, c.x, c.y, c.z, c.yaw, c.scale}) o[n++] = f; return n / 6; }
int dress(int q, int r, int d, float* o) { return copy(scenery({q, r}, (Dress)d), o); } int water(float* o) { return copy(waterside(), o); } }
'''
def core():
    d = tempfile.mkdtemp(); open(d + "/s.cpp", "w").write(SHIM)
    subprocess.check_call(["g++", "-std=c++17", "-O2", "-shared", "-fPIC", "-I", CORE, d + "/s.cpp", os.path.join(CORE, "WineLand.cpp"), "-o", d + "/l.so"])
    L = ctypes.CDLL(d + "/l.so"); L.prop.restype = ctypes.c_char_p; return L
L = core(); FP = ctypes.POINTER(ctypes.c_float); ptr = lambda a: a.ctypes.data_as(FP)
def things(f, *a): b = np.empty(60000, np.float32); n = f(*a, ptr(b)); return b[:n * 6].reshape(n, 6).copy()
centre = lambda q, r: (18.0 * q, 20.7846 * (r + q / 2))
STEP = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]

meshes = {}
def load(name):
    if name not in meshes:
        before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=glob.glob(f"{MODELS}/**/{name}.glb", recursive=True)[0]); new = [o for o in bpy.data.objects if o not in before]
        ob = next(o for o in new if o.type == "MESH"); me = ob.data; me.transform(ob.matrix_world)
        for i, m in enumerate(me.materials):
            slot = m.name.split(".")[0]
            if not m.get("ours"): m.name = "imported"
            me.materials[i] = material(slot); me.materials[i]["ours"] = True
        for o in new: bpy.data.objects.remove(o)
        meshes[name] = me
    return meshes[name]

def place(name, x, y, z=0.0, yaw=0.0, s=1.0):
    o = bpy.data.objects.new("i", load(name)); o.matrix_world = Matrix.Translation((x, -y, z)) @ Matrix.Rotation(-math.radians(yaw), 4, "Z") @ Matrix.Diagonal((s, s, s, 1)); bpy.context.scene.collection.objects.link(o)

def smooth(a, b, v): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def sea(size=2048, half=230.0):
    """Follows the HLSL of M_Sea in Tools/Unreal/landscape_setup.py."""
    a = (np.arange(size, dtype=np.float32) + 0.5) / size * 2 * half - half; Y, X = np.meshgrid(a, a, indexing="ij"); d = np.empty(X.size, np.float32); xx, yy = X.ravel().copy(), Y.ravel().copy(); L.shore(X.size, ptr(xx), ptr(yy), ptr(d)); d = d.reshape(X.shape)
    w = np.sin(X * 0.31 + 1.3 * np.sin(Y * 0.17)) * np.cos(Y * 0.27 + 1.1 * np.sin(X * 0.21)); w2 = np.sin(X * 0.83 + 2 * np.sin(Y * 0.41)) * np.cos(Y * 0.71 + 2 * np.sin(X * 0.37))
    col = lambda *c: np.array(c, np.float32)
    k = smooth(2.4, 6.5, d + w * 0.8)[..., None]; k2 = smooth(5.5, 17, d + w * 2)[..., None]
    c = col(0.10, 0.52, 0.62) * (1 - k) + col(0.012, 0.20, 0.52) * k; c = c * (1 - k2) + col(0.004, 0.068, 0.30) * k2
    vein = smooth(0.90, 0.985, 1 - np.abs(np.sin(X * 0.16 + w * 1.9 + w2 * 0.5) * np.cos(Y * 0.13 - w * 1.4)))[..., None] * (0.10 + 0.22 * (1 - k2))
    foam = np.maximum(1 - smooth(0.0, 0.42, np.abs(d - 2.75 - 0.35 * w - 0.12 * w2)), 0.62 * (1 - smooth(0.0, 0.30, np.abs(d - 4.5 - 0.75 * w - 0.2 * w2))) * smooth(-0.3, 0.4, w2))[..., None]
    c = c + (col(0.5, 0.85, 0.95) - c) * vein; c = c + (col(0.93, 0.97, 0.98) - c) * foam
    p = f"/tmp/sea{os.getpid()}.png"; Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[::-1][::-1]).save(p, compress_level=1)
    m = bpy.data.materials.new("Sea"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.16; b.inputs["Specular IOR Level"].default_value = 0.35
    g = nt.nodes.new("ShaderNodeNewGeometry"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (0.5, 0.5, 0); mp.inputs["Scale"].default_value = (0.5 / half, 0.5 / half, 0)
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p); t.extension = "EXTEND"; n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 0.55; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = 0.25; bp.inputs["Strength"].default_value = 0.35
    nt.links.new(g.outputs["Position"], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], b.inputs["Base Color"]); nt.links.new(g.outputs["Position"], n.inputs["Vector"]); nt.links.new(n.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    me = bpy.data.meshes.new("sea"); s = 1500; me.from_pydata([(-s, -s, -1), (s, -s, -1), (s, s, -1), (-s, s, -1)], [], [(0, 1, 2, 3)]); me.materials.append(m); bpy.context.scene.collection.objects.link(bpy.data.objects.new("sea", me))

def stand_ins(home, fields):
    M = Mesh("house"); M.box((0, 0, 1.45), (6.4, 5.4, 2.9), "BoatWhite", None, 0.05); M.box((0, 0, 0.2), (6.7, 5.7, 0.5), "HexStone", None, 0.05)
    for s in (-1, 1): M.box((0, s * 1.62, 3.72), (7.3, 3.95, 0.24), "ToyRoof", rot(s * -33, 0, 0), 0.05)
    for s in (-1, 1): M.add([[s * 3.2, -2.7, 2.9], [s * 3.2, 2.7, 2.9], [s * 3.2, 0, 4.65]], [[0, 1, 2]], "BoatWhite"); M.add([[s * 3.2, -2.7, 2.9], [s * 3.2, 2.7, 2.9], [s * 3.2, 0, 4.65]], [[2, 1, 0]], "BoatWhite")
    M.box((1.8, 0.9, 4.7), (0.8, 0.8, 2.0), "HexStoneCap", None, 0.05); M.box((-3.25, 0, 1.15), (0.12, 1.1, 2.0), "ToyWood", None, 0.03)
    for y in (-1.7, 1.7): M.box((-3.25, y, 1.6), (0.12, 0.9, 1.0), "PetalBlue", None, 0.02)
    T = Mesh("h"); T.merge(M, (*centre(*home), 0)); T.build()
    from scenery import blob, FINE
    r = np.random.default_rng(1); V = Mesh("v")
    for f in fields:
        cx, cy = centre(*f)
        for y in (-6.5, -3.9, -1.3, 1.3, 3.9, 6.5):
            for x in np.arange(-(9.0 - abs(y) * 0.577), 9.0 - abs(y) * 0.577, 1.5):
                V.box((cx + x, cy + y, 0.9), (0.10, 0.10, 1.5), "ToyWoodDark"); blob(V, (cx + x, cy + y, 1.25), (0.62, 0.42, 0.50), "CrownLeaf", r, 0.08, FINE)
                for k in range(3): V.box((cx + x + r.uniform(-0.4, 0.4), cy + y + r.choice([-0.36, 0.36]), 0.95), (0.16, 0.14, 0.30), "PetalLilac", None, 0.05)
    if fields: V.build()

VIEWS = {"near": ((0, 4, 0), 78, 22, 40), "start": ((4, 2, 0), 135, 20, 42), "world": ((8, 8, 0), 330, 18, 40), "water": ((32, 6, -1), 62, 35, 30)}
def main(out, view="start", width=1400):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    from looks import LOOKS; LOOKS["ToyRoof"] = (None, 1, (0.62, 0.17, 0.055), 0.7, 0)
    home, field, meadow = [(0, 0)], [(0, 1), (-1, 1), (1, -1)], [(1, 0), (-1, 0)]; own = set(home + field + meadow)
    sea(); land = [(q, r) for q in range(-7, 8) for r in range(-7, 8) if L.index(q, r) >= 0 and L.land(q, r)]
    isl = lambda q, r: L.index(q, r) >= 0 and bool(L.land(q, r)); ends, corners = set(), {}
    for q, r in land:
        x, y = centre(q, r); mine = (q, r) in own; place("SM_HexGrass" if mine else "SM_HexWild", x, y)
        kind = 0 if not mine else 3 if (q, r) in field else 2 if (q, r) in home else 1
        for p, a, b, z, w, s in things(L.dress, q, r, kind): place(L.prop(int(p)).decode(), a, b, z, w, s)
        if kind == 3: place("SM_HexField", x, y)
        for s, (dq, dr) in enumerate(STEP):
            n = (q + dq, r + dr); yaw = 30 + 60 * s; prev = (q + STEP[s - 1][0], r + STEP[s - 1][1])
            if not isl(*n):
                place("SM_HexWall", x, y, 0, yaw); place("SM_HexBeach", x, y, 0, yaw)
                if not isl(*prev): place("SM_HexBeachCorner", x, y, 0, 60 * s)
            elif mine and n in own and s < 3: place("SM_HexPath", x, y, 0, yaw)
            if mine and n in own: ends.update({(round(x + 12 * math.cos(math.radians(60 * k)), 1), round(y + 12 * math.sin(math.radians(60 * k)), 1)) for k in (s, s + 1)})
            if kind == 3: place("SM_HexFenceOpen" if n in own else "SM_HexFence", x, y, 0, yaw)
            if isl(*n) != isl(*prev) or not isl(*n): corners[round(x + 12 * math.cos(math.radians(60 * s)), 1), round(y + 12 * math.sin(math.radians(60 * s)), 1)] = 60 * s
    for (x, y), a in corners.items(): place("SM_HexWallCorner", x - 12 * math.cos(math.radians(a)), y - 12 * math.sin(math.radians(a)), 0, a)
    for x, y in ends: place("SM_HexPathEnd", x - 12, y)
    for p, a, b, z, w, s in things(L.water): place(L.prop(int(p)).decode(), a, b, z, w, s)
    stand_ins(home[0], field)
    target, dist, yaw, pitch = VIEWS[view]; y, p = math.radians(yaw), math.radians(pitch); d = np.array([math.cos(y) * math.cos(p), math.sin(y) * math.cos(p), -math.sin(p)]); eye = np.array(target) - d * dist
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.render.resolution_x, sc.render.resolution_y = width, width * 9 // 16
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - High Contrast"; sc.view_settings.exposure = 0.45
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.50, 0.66, 0.95, 1); bg.inputs[1].default_value = 0.62
    s = bpy.data.lights.new("sun", "SUN"); s.energy = 5.0; s.angle = 0.03; s.color = (1, 0.82, 0.56); so = bpy.data.objects.new("sun", s); so.rotation_euler = (math.radians(50), 0, math.radians(-150)); sc.collection.objects.link(so)
    cam = bpy.data.cameras.new("c"); cam.lens = 50; cam.clip_end = 5000; cam.dof.use_dof = True; cam.dof.focus_distance = dist; cam.dof.aperture_fstop = 50 / 1000 * dist / 90 / (0.0105 * dist)
    co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; co.location = eye * [1, -1, 1]; co.rotation_euler = Vector(d * [1, -1, 1]).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = out; bpy.ops.render.render(write_still=True)

if __name__ == "__main__": main(sys.argv[1], *(sys.argv[2:3] or ["start"]), int(sys.argv[3]) if len(sys.argv) > 3 else 1400)
