"""Runs inside the Unreal editor after import_assets.py. Turns Art/Models/Characters into /Game/Generated/Characters:
SK_Human (skeleton SKEL_Human) with every A_<Clip>, all SK_Worker_n and SK_Visitor_n on that skeleton, and every animal
with its own skeleton and A_<Animal>_<Clip>. Only files that changed are imported again; -WYClean starts over.
"""
import hashlib, json, os, re
import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
MODELS = os.path.join(ROOT, "Art", "Models", "Characters")
BASE = "/Game/Generated/Characters"
TEMP = "/Game/Generated/Temp/Characters"
STAMP = os.path.join(ROOT, "Saved", "wineyard_characters.json")
VERSION = 1                                        # raise this when the import itself changes

lib, tools = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
problems = []

with open(os.path.join(ROOT, "Art", "Characters", "characters.json")) as f:
    INDEX = json.load(f)
try:
    with open(STAMP) as f: stamps = json.load(f)
except (OSError, ValueError):
    stamps = {}
if "-WYClean" in unreal.SystemLibrary.get_command_line(): stamps = {}


def put(thing, **values):
    """Sets what this engine version knows and reports the rest."""
    for k, v in values.items():
        try: thing.set_editor_property(k, v)
        except Exception as e: unreal.log_warning(f"WINEYARD CHARACTERS: {type(thing).__name__}.{k}: {e}")


def pipeline(skeleton, animations):
    p = unreal.InterchangeGenericAssetsPipeline()
    put(p.get_editor_property("material_pipeline"), import_materials=False)
    put(p.get_editor_property("material_pipeline").get_editor_property("texture_pipeline"), import_textures=True)
    put(p.get_editor_property("mesh_pipeline"), import_static_meshes=False, import_skeletal_meshes=True, create_physics_asset=False)
    put(p.get_editor_property("animation_pipeline"), import_animations=animations)
    shared = p.get_editor_property("common_skeletal_meshes_and_animations_properties")
    put(shared, import_only_animations=False)
    if skeleton: put(shared, skeleton=skeleton)
    return p


def move(asset, name):
    path = f"{BASE}/{name}"
    if lib.does_asset_exist(path): lib.delete_asset(path)
    if not lib.rename_loaded_asset(asset, path):
        problems.append(f"{name}: could not be moved")
        return None
    return lib.load_asset(path)


def master():
    """Painted figure: a picture or a plain colour, a little darker when wet."""
    path = f"{BASE}/M_Character"
    if lib.does_asset_exist(path): return lib.load_asset(path)
    m = tools.create_asset("M_Character", BASE, unreal.Material, unreal.MaterialFactoryNew())
    put(m, used_with_skeletal_mesh=True)
    node = lambda cls, y, **k: _node(m, cls, y, k)
    white = unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture")
    picture = node("TextureSampleParameter2D", 0, parameter_name="Picture", texture=white)
    tint = node("VectorParameter", 260, parameter_name="Colour", default_value=unreal.LinearColor(1, 1, 1, 1))
    rough = node("ScalarParameter", 460, parameter_name="Roughness", default_value=.65)
    mix = node("Multiply", 120)
    mel.connect_material_expressions(picture, "RGB", mix, "A")
    mel.connect_material_expressions(tint, "", mix, "B")
    mel.connect_material_property(mix, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    lib.save_loaded_asset(m)
    return m


def _node(m, cls, y, values):
    n = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), -700, y)
    put(n, **values)
    return n


PLAIN = dict(eye=((.022, .015, .013), .15), glint=((.95, .95, .92), .3), glasses=((.05, .035, .03), .3))


def instance(name, picture=None, colour=(1, 1, 1), rough=.65):
    path = f"{BASE}/{name}"
    mi = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name, BASE, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, MASTER)
    mel.set_material_instance_vector_parameter_value(mi, "Colour", unreal.LinearColor(*colour, 1))
    mel.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
    if picture: mel.set_material_instance_texture_parameter_value(mi, "Picture", picture)
    mel.update_material_instance(mi)
    lib.save_loaded_asset(mi)
    return mi


def dress(mesh, name, picture):
    slots = mesh.get_editor_property("materials")
    for s in slots:
        kind = str(s.get_editor_property("material_slot_name")).split(".")[0].rsplit("_", 1)[-1]
        if kind == "coat": mi = instance(f"MI_{name}", picture)
        elif kind in PLAIN: mi = instance(f"MI_Figure_{kind}", None, *PLAIN[kind])
        else: continue
        s.set_editor_property("material_interface", mi)
    mesh.set_editor_property("materials", slots)


def bring(file, name, skeleton=None, skeleton_name=None, clips=()):
    """Imports one glb and gives everything in it its final name."""
    path = os.path.join(MODELS, file)
    if not os.path.isfile(path): return problems.append(f"{file} is missing")
    with open(path, "rb") as f: key = hashlib.md5(f.read() + repr((VERSION, sorted(clips))).encode()).hexdigest()
    wanted = [f"{BASE}/{n}" for n in [name, *clips]]
    if stamps.get(name) == key and all(lib.does_asset_exist(w) for w in wanted): return
    temp = f"{TEMP}/{name}"
    if lib.does_directory_exist(temp): lib.delete_directory(temp)
    params = unreal.ImportAssetParameters()
    put(params, is_automated=True, replace_existing=True)
    pipe = pipeline(skeleton, bool(clips))
    params.set_editor_property("override_pipelines", [unreal.SoftObjectPath(pipe.get_path_name())])
    unreal.InterchangeManager.get_interchange_manager_scripted().import_asset(temp, unreal.InterchangeManager.create_source_data(path), params)
    found = [a for a in (lib.load_asset(q) for q in lib.list_assets(temp, True)) if a]
    of = lambda cls: [a for a in found if isinstance(a, cls)]
    bodies = of(unreal.SkeletalMesh)
    if len(bodies) != 1: return problems.append(f"{file}: found {len(bodies)} skeletal meshes")
    before = len(problems)
    if skeleton_name:
        bones = of(unreal.Skeleton)
        if len(bones) == 1: move(bones[0], skeleton_name)
        else: problems.append(f"{file}: found {len(bones)} skeletons")
    elif bodies[0].get_editor_property("skeleton") != skeleton: problems.append(f"{file}: did not take the shared skeleton")
    pictures = of(unreal.Texture2D)
    picture = move(pictures[0], f"T_{name[3:]}") if pictures else None
    if picture: lib.save_loaded_asset(picture)
    body = move(bodies[0], name)
    if body:
        dress(body, name[3:], picture)
        lib.save_loaded_asset(body)
    left = of(unreal.AnimSequence)
    for clip in clips:
        hit = next((a for a in left if re.search(re.escape(clip) + r"(?![A-Za-z0-9])", a.get_name())), None)
        if not hit:
            problems.append(f"{file}: no clip {clip}; the file gave {[a.get_name() for a in left][:6]}")
            continue
        left.remove(hit)
        done = move(hit, clip)
        if done: lib.save_loaded_asset(done)
    if skeleton_name: lib.save_asset(f"{BASE}/{skeleton_name}")
    lib.delete_directory(temp)
    if len(problems) == before: stamps[name] = key


def check():
    """The nose has to point to +X and the size has to be in centimetres."""
    body = lib.load_asset(f"{BASE}/SK_Horse")
    if body:
        b = body.get_bounds()
        x, z, r = b.origin.x, b.origin.z, b.box_extent
        if not (x > 5 and 90 < z < 150 and 80 < r.x < 160): problems.append(f"AXES OR SIZE ARE WRONG: horse centre {x:.0f}, {b.origin.y:.0f}, {z:.0f}, half size {r.x:.0f}, {r.y:.0f}, {r.z:.0f}")
    skeleton = lib.load_asset(f"{BASE}/SKEL_Human")
    try:
        pose = unreal.AnimPoseExtensions.get_reference_pose(skeleton)
        hand = unreal.AnimPoseExtensions.get_bone_pose(pose, "tool_r", unreal.AnimPoseSpaces.WORLD).translation
        if not (hand.y > 20 and 70 < hand.z < 120): problems.append(f"THE RIGHT HAND IS WRONG: {hand}")
    except Exception as e:
        unreal.log_warning(f"WINEYARD CHARACTERS: hand not checked: {e}")


def run():
    global MASTER
    MASTER = master()
    animals = INDEX["animals"]
    people = [f"SK_Worker_{i}" for i in range(len(INDEX["workers"]))] + [f"SK_Visitor_{i}" for i in range(len(INDEX["visitors"]))]
    with unreal.ScopedSlowTask(1 + len(people) + len(animals), "People and animals") as task:
        task.enter_progress_frame(1)
        bring("A_Human.glb", "SK_Human", None, "SKEL_Human", ["A_" + c for c in INDEX["clips"]])
        skeleton = lib.load_asset(f"{BASE}/SKEL_Human")
        for n in people:
            task.enter_progress_frame(1, n)
            if skeleton: bring(n + ".glb", n, skeleton)
        for n, clips in animals.items():
            task.enter_progress_frame(1, n)
            bring(f"SK_{n}.glb", f"SK_{n}", None, f"SKEL_{n}", [f"A_{n}_{c}" for c in clips])
    check()
    os.makedirs(os.path.dirname(STAMP), exist_ok=True)
    with open(STAMP, "w") as f: json.dump(stamps, f, indent=0)
    unreal.log(f"WINEYARD CHARACTERS: {len(people)} people, {len(animals)} animals, {len(problems)} problems")
    for p in problems: unreal.log_error("WINEYARD CHARACTERS: " + p)


run()
