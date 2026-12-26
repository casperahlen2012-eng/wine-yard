"""Runs inside the Unreal editor (see Tools/setup.bat). Turns Art/ into assets under /Game/Generated.

Only files that changed since the last run are imported again. Pass -WYClean to start over.
"""
import glob, hashlib, json, os, sys
import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
ART = os.path.join(ROOT, "Art")
BASE = "/Game/Generated"
STAMP = os.path.join(ROOT, "Saved", "wineyard_import.json")
sys.path.insert(0, os.path.join(ART, "Blender"))
from looks import LOOKS

lib, tools = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
problems = []

def digest(*parts):
    h = hashlib.md5()
    for p in parts:
        if isinstance(p, str) and os.path.isfile(p):
            with open(p, "rb") as f: h.update(f.read())
        else: h.update(repr(p).encode())
    return h.hexdigest()

try:
    with open(STAMP) as f: stamps = json.load(f)
except (OSError, ValueError):
    stamps = {}
if "-WYClean" in unreal.SystemLibrary.get_command_line(): stamps = {}

def fresh(path, key):
    return stamps.get(path) == key and lib.does_asset_exist(path)

# ------------------------------------------------------------------ textures
def texture(file):
    name = os.path.splitext(os.path.basename(file))[0]
    path, key = f"{BASE}/Textures/{name}", digest(file, 1)
    if fresh(path, key): return
    t = unreal.AssetImportTask()
    for k, v in dict(filename=file, destination_path=f"{BASE}/Textures", destination_name=name, automated=True, replace_existing=True, save=False).items():
        t.set_editor_property(k, v)
    tools.import_asset_tasks([t])
    a = lib.load_asset(path)
    if not a: return problems.append(f"texture {name} was not imported")
    if name.endswith("_N"):
        a.set_editor_property("srgb", False); a.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
    elif name.endswith("_M"):
        a.set_editor_property("srgb", False); a.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    lib.save_loaded_asset(a); stamps[path] = key

# ------------------------------------------------------------------ materials
class Graph:
    """Short way to write a material graph. Most of the work happens in Custom nodes with plain HLSL."""
    def __init__(self, name, shading="default", two_sided=False):
        path = f"{BASE}/Materials/{name}"
        if lib.does_asset_exist(path):
            self.m = lib.load_asset(path); mel.delete_all_material_expressions(self.m)
        else:
            self.m = tools.create_asset(name, f"{BASE}/Materials", unreal.Material, unreal.MaterialFactoryNew())
        self.m.set_editor_property("two_sided", two_sided)
        self.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE if shading == "foliage" else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
        for use in ("used_with_nanite", "used_with_instanced_static_meshes", "used_with_skeletal_mesh"):
            try: self.m.set_editor_property(use, True)
            except Exception as e: unreal.log_warning(f"{use}: {e}")
        self.y = 0
    def node(self, cls, **props):
        self.y += 140
        n = mel.create_material_expression(self.m, getattr(unreal, "MaterialExpression" + cls), -900, self.y)
        for k, v in props.items(): n.set_editor_property(k, v)
        return n
    def scalar(self, name, v): return self.node("ScalarParameter", parameter_name=name, default_value=v)
    def colour(self, name, v): return self.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*v, 1))
    def world(self, name): return self.node("CollectionParameter", collection=MPC, parameter_name=name)
    def photo(self, name, tex, uv, kind="COLOR"):
        n = self.node("TextureSampleParameter2D", parameter_name=name, texture=lib.load_asset(f"{BASE}/Textures/{tex}"), sampler_type=getattr(unreal.MaterialSamplerType, "SAMPLERTYPE_" + kind))
        mel.connect_material_expressions(uv, "", n, "UVs")
        return n
    def custom(self, code, size, **inputs):
        n = self.node("Custom", code=code, output_type=getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{size}"), inputs=[self._input(k) for k in inputs])
        for k, v in inputs.items():
            src, pin = v if isinstance(v, tuple) else (v, "")
            if not mel.connect_material_expressions(src, pin, n, k): problems.append(f"{self.m.get_name()}: could not connect {k}")
        return n
    @staticmethod
    def _input(name):
        c = unreal.CustomInput(); c.set_editor_property("input_name", name); return c
    def out(self, prop, node, pin=""):
        if not mel.connect_material_property(node, pin, getattr(unreal.MaterialProperty, "MP_" + prop)): problems.append(f"{self.m.get_name()}: no output {prop}")
    def done(self):
        mel.recompile_material(self.m); lib.save_loaded_asset(self.m); return self.m

NOISE = """
float3 q = P * Scale; float3 i = floor(q), f = frac(q); f = f * f * (3 - 2 * f);
#define H(a) frac(sin(dot(a, float3(127.1, 311.7, 74.7))) * 43758.5453)
return lerp(lerp(lerp(H(i), H(i + float3(1,0,0)), f.x), lerp(H(i + float3(0,1,0)), H(i + float3(1,1,0)), f.x), f.y),
            lerp(lerp(H(i + float3(0,0,1)), H(i + float3(1,0,1)), f.x), lerp(H(i + float3(0,1,1)), H(i + float3(1,1,1)), f.x), f.y), f.z);
"""
def noise(g, pos, scale):
    return g.custom(NOISE, 1, P=pos, Scale=g.node("Constant", r=scale))

def make_collection():
    path = f"{BASE}/Materials/MPC_World"
    # The collection is changed in place, so that the materials which use it stay valid.
    c = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset("MPC_World", f"{BASE}/Materials", unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    rows = list(c.get_editor_property("scalar_parameters")); known = {str(r.get_editor_property("parameter_name")) for r in rows}
    for name, v in dict(Autumn=0, Leaf=1, Wetness=0, Snow=0, Dryness=0, Wind=0.35, Frost=0, Night=0).items():
        if name in known: continue
        p = unreal.CollectionScalarParameter(); p.set_editor_property("parameter_name", name); p.set_editor_property("default_value", v); rows.append(p)
    c.set_editor_property("scalar_parameters", rows)
    lib.save_loaded_asset(c)
    return c

def solid(name, textured, extra=""):
    g = Graph(name)
    uv, pos, nrm = g.node("TextureCoordinate"), g.node("WorldPosition"), g.node("VertexNormalWS")
    tint, rough, metal = g.colour("Colour", (.5, .5, .5)), g.scalar("Roughness", .8), g.scalar("Metallic", 0)
    big, wet, snow, frost = noise(g, pos, 0.004), g.world("Wetness"), g.world("Snow"), g.world("Frost")
    if textured:
        size, vary = g.scalar("Size", 2), g.scalar("PieceVariation", 0)
        st = g.custom("return UV / Size;", 2, UV=uv, Size=size)
        d, n, m = g.photo("Photo", "T_Stone_D", st), g.photo("Normal", "T_Stone_N", st, "NORMAL"), g.photo("Mask", "T_Stone_M", st, "MASKS")
        # Tiles carry a random jump of up to 60 m in their UVs: use it to give each its own shade.
        base = g.custom("""float2 c = floor(UV / 1.5); float r = frac(sin(dot(c, float2(12.9898, 78.233))) * 43758.5453);
float3 piece = lerp(float3(1,1,1), lerp(float3(0.62,0.60,0.58), float3(1.28,1.12,0.96), r), Vary);
return D * Tint * piece * lerp(0.82, 1.12, Big);""", 3, D=(d, "RGB"), Tint=tint, UV=uv, Vary=vary, Big=big)
        mask, rgh = (m, "RGB"), g.custom("return saturate(M.g * Rough * 1.15);", 1, M=(m, "RGB"), Rough=rough)
        ao = g.custom("return M.r;", 1, M=mask); g.out("AMBIENT_OCCLUSION", ao); g.out("NORMAL", n, "RGB")
        mtl = g.custom("return M.b * step(0.01, Metal);", 1, M=mask, Metal=metal)
    else:
        base, rgh, mtl = g.custom("return Tint * lerp(0.9, 1.08, Big);", 3, Tint=tint, Big=big), rough, metal
    cover = g.custom("return saturate((N.z - 0.45) * 3) * saturate(max(Snow * 1.6 - Big * 0.6, Frost * (0.25 + 0.3 * Big)));", 1, N=nrm, Snow=snow, Big=big, Frost=frost)
    g.out("BASE_COLOR", g.custom("return lerp(B * lerp(1, 0.62, Wet * saturate(N.z + 0.55) * (1 - Metal)), float3(0.84, 0.87, 0.92), C);", 3, B=base, Wet=wet, N=nrm, Metal=mtl, C=cover))
    g.out("ROUGHNESS", g.custom("return lerp(lerp(R, R * 0.42, Wet * saturate(N.z + 0.4)), 0.75, C);", 1, R=rgh, Wet=wet, N=nrm, C=cover)); g.out("METALLIC", mtl)
    return g.done()

WIND = """
float t = Time * (1.0 + Wind);
float gust = sin(P.x * 0.0021 + P.y * 0.0013 - t * 1.3) * 0.5 + 0.5;
float a = sin(P.x * 0.031 + P.z * 0.043 + t * 3.1), b = sin(P.y * 0.037 + P.z * 0.029 + t * 2.6), c = sin((P.x + P.y) * 0.053 + t * 4.3);
return float3(a, b, c * 0.6) * Amount * Wind * (0.35 + gust);
"""
def leaf(name, textured, autumn):
    g = Graph(name, "foliage", True)
    pos, nrm = g.node("WorldPosition"), g.node("VertexNormalWS")
    tint, rough = g.colour("Colour", (.1, .2, .05)), g.scalar("Roughness", .6)
    rnd = g.node("PerInstanceRandom"); fine, big = noise(g, pos, 0.05), noise(g, pos, 0.0045)
    sick, red = g.node("PerInstanceCustomData", data_index=0, const_default_value=0.0), g.node("PerInstanceCustomData", data_index=1, const_default_value=0.35)
    snow, dry = g.world("Snow"), g.world("Dryness")
    base = g.custom("return D * Tint;", 3, D=(g.photo("Photo", "T_VineLeaf", g.node("TextureCoordinate")), "RGB"), Tint=tint) if textured else tint
    turn = g.world("Autumn") if autumn else g.node("Constant", r=0.0)
    col = g.custom("""float lum = dot(B, float3(0.35, 0.5, 0.15));
float3 c = B * lerp(0.78, 1.22, Fine) * lerp(0.9, 1.1, Rnd);
c = lerp(c, lum * float3(3.0, 2.3, 0.45), saturate(Sick * 1.2 * Fine + Sick * 0.3));
float3 gold = lum * float3(4.2, 2.5, 0.35), crimson = lum * float3(3.4, 0.55, 0.28), brown = lum * float3(1.9, 1.05, 0.4);
float t = saturate(Turn * 1.7 - Fine * 0.5 - Big * 0.35);
c = lerp(c, lerp(lerp(gold, crimson, saturate(Red + (Fine - 0.5) * 0.7)), brown, saturate(Turn * 1.4 - 0.9)), t);
c = lerp(c, lum * float3(2.4, 2.0, 0.8), Dry * 0.45);
return c;""", 3, B=base, Fine=fine, Rnd=rnd, Sick=sick, Turn=turn, Big=big, Red=red, Dry=dry)
    cover = g.custom("return saturate((abs(N.z) - 0.3) * 2) * saturate(max(Snow * 1.3 - Fine * 0.5, Frost * (0.2 + 0.4 * Fine)));", 1, N=nrm, Snow=snow, Fine=fine, Frost=g.world("Frost"))
    g.out("BASE_COLOR", g.custom("return lerp(C, float3(0.82, 0.85, 0.9), S);", 3, C=col, S=cover)); g.out("ROUGHNESS", rough)
    g.out("SUBSURFACE_COLOR", g.custom("return C * float3(0.9, 1.0, 0.45) * (1 - S);", 3, C=col, S=cover))
    g.out("WORLD_POSITION_OFFSET", g.custom(WIND, 3, P=pos, Time=g.node("Time"), Wind=g.world("Wind"), Amount=g.scalar("Sway", 2.0)))
    return g.done()

def grape():
    g = Graph("M_Grape")
    ripe, red = g.node("PerInstanceCustomData", data_index=0, const_default_value=1.0), g.node("PerInstanceCustomData", data_index=1, const_default_value=1.0)
    n = noise(g, g.node("WorldPosition"), 0.45)
    g.out("BASE_COLOR", g.custom("""float r = saturate(Ripe * 1.5 - N * 0.5);
float3 green = float3(0.13, 0.22, 0.05), dark = lerp(float3(0.045, 0.012, 0.06), float3(0.10, 0.09, 0.16), N * 0.6), gold = float3(0.36, 0.31, 0.07);
return lerp(green, lerp(gold, dark, Red), r);""", 3, Ripe=ripe, Red=red, N=n))
    g.out("ROUGHNESS", g.custom("return 0.32 + 0.25 * N;", 1, N=n))
    return g.done()

def glass():
    g = Graph("M_Glass"); g.out("BASE_COLOR", g.colour("Colour", (.02, .03, .035))); g.out("ROUGHNESS", g.scalar("Roughness", .06)); g.out("SPECULAR", g.node("Constant", r=0.9))
    # Some windows light up at night, each with its own strength.
    room = g.custom("float3 c = floor(P / 170); return frac(sin(dot(c, float3(12.9, 78.2, 37.7))) * 43758.5);", 1, P=g.node("WorldPosition"))
    g.out("EMISSIVE_COLOR", g.custom("return float3(1, 0.55, 0.2) * Night * step(0.45, Room) * (0.6 + Room) * Lit;", 3, Night=g.world("Night"), Room=room, Lit=g.scalar("Lit", 0))); return g.done()
def water():
    g = Graph("M_Water"); pos, t = g.node("WorldPosition"), g.node("Time")
    g.out("BASE_COLOR", g.colour("Colour", (.02, .05, .05))); g.out("ROUGHNESS", g.scalar("Roughness", .04)); g.out("SPECULAR", g.node("Constant", r=0.8))
    g.out("NORMAL", g.custom("float a = cos(P.x * 0.09 + T * 1.7) + cos(P.x * 0.05 + P.y * 0.07 - T * 1.2), b = cos(P.y * 0.08 - T * 1.5) + cos(P.y * 0.06 - P.x * 0.06 + T * 1.9); return normalize(float3(a * 0.03, b * 0.03, 1));", 3, P=pos, T=t)); return g.done()
def glow():
    g = Graph("M_Glow"); c = g.colour("Colour", (1, .8, .5)); g.out("BASE_COLOR", c); g.out("EMISSIVE_COLOR", g.custom("return C * S * (0.04 + Night);", 3, C=c, S=g.scalar("Strength", 6.0), Night=g.world("Night"))); return g.done()

def materials():
    global MPC
    MPC = make_collection()
    key = digest(os.path.abspath(__file__))
    build = {"M_Solid": lambda n: solid(n, False), "M_Photo": lambda n: solid(n, True), "M_Leaf": lambda n: leaf(n, False, True), "M_LeafPhoto": lambda n: leaf(n, True, True),
             "M_Still": lambda n: leaf(n, False, False), "M_StillPhoto": lambda n: leaf(n, True, False), "M_Grape": lambda n: grape(), "M_Glass": lambda n: glass(), "M_Water": lambda n: water(), "M_Glow": lambda n: glow()}
    for name, make in build.items():
        path = f"{BASE}/Materials/{name}"
        if not fresh(path, key): make(name); stamps[path] = key
    for slot, look in LOOKS.items():
        photo, size, colour, rough, metal = look[:5]; kind = look[5] if len(look) > 5 else "solid"
        parent = {"solid": "M_Photo" if photo else "M_Solid", "leaf": "M_LeafPhoto" if photo else "M_Leaf", "still": "M_StillPhoto" if photo else "M_Still", "grape": "M_Grape", "glass": "M_Glass", "water": "M_Water", "glow": "M_Glow"}[kind]
        path, k = f"{BASE}/Materials/MI_{slot}", digest(look, parent, 3)
        if fresh(path, k): continue
        mi = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(f"MI_{slot}", f"{BASE}/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, lib.load_asset(f"{BASE}/Materials/{parent}"))
        mel.set_material_instance_vector_parameter_value(mi, "Colour", unreal.LinearColor(*colour, 1)); mel.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
        if kind == "solid": mel.set_material_instance_scalar_parameter_value(mi, "Metallic", metal)
        if slot == "Glass": mel.set_material_instance_scalar_parameter_value(mi, "Lit", 1.5)
        if photo and kind == "solid":
            mel.set_material_instance_scalar_parameter_value(mi, "Size", size)
            if slot == "RoofTile": mel.set_material_instance_scalar_parameter_value(mi, "PieceVariation", 1)
            for p, s in (("Photo", "D"), ("Normal", "N"), ("Mask", "M")):
                t = lib.load_asset(f"{BASE}/Textures/T_{photo}_{s}")
                if t: mel.set_material_instance_texture_parameter_value(mi, p, t)
                else: problems.append(f"{slot}: T_{photo}_{s} is missing")
        elif photo:
            mel.set_material_instance_texture_parameter_value(mi, "Photo", lib.load_asset(f"{BASE}/Textures/{os.path.splitext(photo)[0]}"))
        mel.update_material_instance(mi); lib.save_loaded_asset(mi); stamps[path] = k

# ------------------------------------------------------------------ models
def make_pipeline():
    p = unreal.InterchangeGenericAssetsPipeline()
    p.material_pipeline.set_editor_property("import_materials", False)
    p.material_pipeline.texture_pipeline.set_editor_property("import_textures", False)
    p.mesh_pipeline.set_editor_property("import_skeletal_meshes", False)
    p.mesh_pipeline.set_editor_property("combine_static_meshes", True)
    p.mesh_pipeline.set_editor_property("collision", False)
    return p

def model(file):
    name = os.path.splitext(os.path.basename(file))[0]
    path, key = f"{BASE}/Meshes/{name}", digest(file, 3)
    if not fresh(path, key):
        temp = f"{BASE}/Temp/{name}"
        if lib.does_directory_exist(temp): lib.delete_directory(temp)
        params = unreal.ImportAssetParameters(); params.is_automated = True; params.replace_existing = True
        params.override_pipelines = [unreal.SoftObjectPath(PIPE.get_path_name())]
        manager = unreal.InterchangeManager.get_interchange_manager_scripted()
        manager.import_asset(temp, unreal.InterchangeManager.create_source_data(file), params)
        found = [a for a in (lib.load_asset(q) for q in lib.list_assets(temp, True)) if isinstance(a, unreal.StaticMesh)]
        if len(found) != 1: return problems.append(f"model {name}: found {len(found)} meshes")
        if lib.does_asset_exist(path): lib.delete_asset(path)
        if not lib.rename_loaded_asset(found[0], path): return problems.append(f"model {name}: could not be moved")
        lib.delete_directory(temp)
        mesh = lib.load_asset(path)
        s = meshes.get_nanite_settings(mesh); s.enabled = True
        leafy = any(k in str(m.material_slot_name) for m in mesh.static_materials for k in ("Leaf", "Grass", "Lavender", "Flower", "Poppy"))
        if leafy:
            try: s.shape_preservation = unreal.NaniteShapePreservation.PRESERVE_AREA
            except Exception: s.set_editor_property("preserve_area", True)
        meshes.set_nanite_settings(mesh, s, True)
        stamps[path] = key
    mesh = lib.load_asset(path)
    slots = mesh.static_materials; changed = False
    for i, sl in enumerate(slots):
        slot = str(sl.material_slot_name).split(".")[0]
        mi = lib.load_asset(f"{BASE}/Materials/MI_{slot}") if slot in LOOKS else None
        if not mi: problems.append(f"model {name}: no look for slot {slot}")
        elif sl.material_interface != mi: mesh.set_material(i, mi); changed = True
    lib.save_loaded_asset(mesh, not changed)

def check_axes():
    b = lib.load_asset(f"{BASE}/Meshes/SM_AxisCheck").get_bounding_box()
    got = [round(v) for v in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)]
    if got != [0, 0, 0, 300, 200, 100]: problems.append(f"AXES ARE WRONG: the check box is {got}, expected [0, 0, 0, 300, 200, 100]")

def level():
    path = f"{BASE}/Maps/Domaine"
    if not lib.does_asset_exist(path): unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level(path)

def run():
    global PIPE
    for f in sorted(glob.glob(os.path.join(ART, "Textures", "T_*.*"))): texture(f)
    materials()
    PIPE = make_pipeline()
    files = sorted(glob.glob(os.path.join(ART, "Models", "**", "SM_*.glb"), recursive=True))
    names = [os.path.basename(f) for f in files]
    for n in {n for n in names if names.count(n) > 1}: problems.append(f"two models are called {n}")
    with unreal.ScopedSlowTask(len(files), "Models") as task:
        for f in files: task.enter_progress_frame(1, os.path.basename(f)); model(f)
    check_axes(); level()
    os.makedirs(os.path.dirname(STAMP), exist_ok=True)
    with open(STAMP, "w") as f: json.dump(stamps, f, indent=0)
    unreal.log(f"WINEYARD IMPORT: {len(files)} models, {len(LOOKS)} materials, {len(problems)} problems")
    for p in problems: unreal.log_error("WINEYARD IMPORT: " + p)

run()
