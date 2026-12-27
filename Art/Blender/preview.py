"""Studio pictures of finished models, for checking and for showing. Not used by the game.

shoot([(mesh, (x, y)), ...], "out.png", target, distance): photo materials with normal and roughness maps, sky and sun.
"""
import math, os, sys
import numpy as np
import bpy
import kit
from looks import LOOKS

def material(name):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = PLAIN(name); photo, size, colour, rough, metal = LOOKS[name][:5]; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    if photo and "." not in photo:
        sc = next(n for n in nt.nodes if n.type == "VECT_MATH")
        def tex(kind):
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(kit.TEXTURES, f"T_{photo}_{kind}.jpg"), check_existing=True)
            t.image.colorspace_settings.name = "Non-Color"; nt.links.new(sc.outputs[0], t.inputs[0]); return t
        sep = nt.nodes.new("ShaderNodeSeparateColor"); flip = nt.nodes.new("ShaderNodeMath"); flip.operation = "SUBTRACT"; flip.inputs[0].default_value = 1
        com = nt.nodes.new("ShaderNodeCombineColor"); nor = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex("N").outputs[0], sep.inputs[0]); nt.links.new(sep.outputs[0], com.inputs[0]); nt.links.new(sep.outputs[1], flip.inputs[1])
        nt.links.new(flip.outputs[0], com.inputs[1]); nt.links.new(sep.outputs[2], com.inputs[2]); nt.links.new(com.outputs[0], nor.inputs["Color"]); nt.links.new(nor.outputs[0], b.inputs["Normal"])
    if name in ("GlassClear",): b.inputs["Alpha"].default_value = 0.25
    if name in ("Lamp", "WindowWarm"): b.inputs["Emission Color"].default_value = (*colour, 1); b.inputs["Emission Strength"].default_value = 5 if name == "Lamp" else 0.6
    return m

PLAIN = kit.material
kit.material = material

def shoot(models, path, target=(0, 0, 2), distance=30, yaw=35, pitch=38, size=(1100, 800), samples=20, ground="Grass", sun_from=215, threads=0):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for m, at in models: kit.Mesh("p").merge(m, (*at, 0)[:3]).build()
    for i, g in enumerate([] if ground is None else ground if isinstance(ground, list) else [(ground, 80, 80)]):
        slot = "Ground" if g[0] == "Grass" else g[0]
        kit.Mesh("g").add([[-g[1], -g[2], i * .012], [g[1], -g[2], i * .012], [g[1], g[2], i * .012], [-g[1], g[2], i * .012]], [[0, 1, 2, 3]], slot).build()
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
    if threads: sc.render.threads_mode = "FIXED"; sc.render.threads = threads
    sc.render.resolution_x, sc.render.resolution_y = size; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = 0.25
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[1].default_value = 0.8; bg.inputs[0].default_value = (0.50, 0.66, 0.95, 1)
    s = bpy.data.lights.new("sun", "SUN"); s.energy = 4.6; s.angle = 0.012; s.color = (1, 0.88, 0.70); so = bpy.data.objects.new("sun", s); sc.collection.objects.link(so)
    from mathutils import Vector
    def aim(ob, yaw, pitch):
        y, p = math.radians(yaw), math.radians(pitch); d = np.array([math.cos(y) * math.cos(p), math.sin(y) * math.cos(p), -math.sin(p)])
        ob.rotation_euler = Vector(d * [1, -1, 1]).to_track_quat("-Z", "Y").to_euler(); return d
    aim(so, sun_from - 180, 42)
    c = bpy.data.cameras.new("c"); c.lens = 45; c.clip_end = 5000; co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); sc.camera = co
    d = aim(co, yaw, pitch); co.location = (np.asarray(target, float) - d * distance) * [1, -1, 1]
    sc.render.filepath = os.path.abspath(path); bpy.ops.render.render(write_still=True)
