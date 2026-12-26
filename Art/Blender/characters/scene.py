"""Blender side: turns numpy parts into skinned objects and renders previews."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = 30
    s.unit_settings.system = "METRIC"
    return s


def image(path, data=False):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = "Non-Color" if data else "sRGB"
    return img


def material(name, color=None, normal=None, tint=(1, 1, 1), rough=0.8, alpha=None, two_sided=False, normal_strength=1.0, metal=0.0, attribute=None, sheen=0.0):
    """Principled material with plain texture inputs, so it survives the trip through glTF."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    if color:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = image(color)
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha:
            nt.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
    else:
        bsdf.inputs["Base Color"].default_value = (*tint, 1)
    if normal:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = image(normal, data=True)
        n = nt.nodes.new("ShaderNodeNormalMap")
        n.inputs["Strength"].default_value = normal_strength
        nt.links.new(t.outputs["Color"], n.inputs["Color"])
        nt.links.new(n.outputs["Normal"], bsdf.inputs["Normal"])
    m.use_backface_culling = not two_sided
    return m


def mesh_object(name, parts, materials, bones):
    """One object from many parts; each part's material becomes a slot."""
    verts, faces, uvs, slots, start = [], [], [], [], 0
    order = []
    for p in parts:
        if not p.faces:
            continue
        if p.material not in order:
            order.append(p.material)
        verts.append(p.v)
        faces += [[int(i) + start for i in f] for f in p.faces]
        uvs += [np.asarray(u) for u in p.uv]
        slots += [order.index(p.material)] * len(p.faces)
        start += len(p.v)
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.concatenate(verts).tolist(), [], faces)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(uvs).ravel())
    for m in order:
        me.materials.append(materials[m])
    me.polygons.foreach_set("material_index", slots)
    me.polygons.foreach_set("use_smooth", [True] * len(faces))
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    w = np.concatenate([p.w for p in parts if p.faces])
    for b, n in enumerate(bones):
        rows = np.nonzero(w[:, b] > 1e-4)[0]
        if len(rows):
            g = ob.vertex_groups.new(name=n)
            for i in rows:
                g.add([int(i)], float(w[i, b]), "REPLACE")
    return ob


def armature(name, bones, parents, frames, lengths):
    """frames: 4x4 rest matrix per bone in object space."""
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for i, n in enumerate(bones):
        e = arm.edit_bones.new(n)
        e.head = (0, 0, 0)
        e.tail = (0, max(lengths[i], 0.01), 0)
        e.matrix = Matrix(frames[i].tolist())
        if parents[i] >= 0:
            e.parent = arm.edit_bones[bones[parents[i]]]
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in ob.pose.bones:
        b.rotation_mode = "QUATERNION"
    return ob


def bind(mesh, arm):
    mesh.parent = arm
    mesh.modifiers.new("Armature", "ARMATURE").object = arm


def studio(sun=(0.6, 0.5, 0.9), ground=(0.33, 0.3, 0.2)):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = 24
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 4
    s.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.7, 0.95, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    s.world = w
    l = bpy.data.lights.new("Sun", "SUN")
    l.energy, l.angle, l.color = 3.6, 0.02, (1, 0.93, 0.82)
    o = bpy.data.objects.new("Sun", l)
    o.rotation_euler = Vector(sun).to_track_quat("Z", "Y").to_euler()
    s.collection.objects.link(o)
    me = bpy.data.meshes.new("Ground")
    me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new("Ground", me)
    me.materials.append(material("Ground", tint=ground, rough=1))
    s.collection.objects.link(g)


def shot(path, eye, target, size=(900, 900), lens=60, samples=24):
    s = bpy.context.scene
    cam = s.camera
    if not cam:
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        s.collection.objects.link(cam)
        s.camera = cam
    cam.data.lens = lens
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x, s.render.resolution_y = size
    s.cycles.samples = samples
    s.render.filepath = path
    s.render.image_settings.file_format = "JPEG" if path.endswith("jpg") else "PNG"
    bpy.ops.render.render(write_still=True)
