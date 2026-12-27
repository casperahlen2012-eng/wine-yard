"""Runs inside the Unreal editor (see Tools/setup.bat). Makes M_Sea, the water around the tiles, used by AWYTerrain."""
import os
import unreal

FOLDER = "/Game/Generated/Terrain"
lib, tools, mel = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary
here = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Unreal")
problems = []

path = f"{FOLDER}/M_Sea"
m = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset("M_Sea", FOLDER, unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(m)
m.set_editor_property("tangent_space_normal", False)

row = 0
def node(cls, **props):
    global row
    row += 160
    n = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), -800, row)
    for k, v in props.items(): n.set_editor_property(k, v)
    return n
def custom(code, size, **inputs):
    pins = []
    for k in inputs:
        c = unreal.CustomInput(); c.set_editor_property("input_name", k); pins.append(c)
    n = node("Custom", code=code, output_type=getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{size}"), inputs=pins)
    for k, source in inputs.items():
        if not mel.connect_material_expressions(source, "", n, k): problems.append(f"could not connect {k}")
    return n
def out(prop, n):
    if not mel.connect_material_property(n, "", getattr(unreal.MaterialProperty, "MP_" + prop)): problems.append(f"no output {prop}")

pos, time = node("WorldPosition"), node("Time")
shore = node("TextureObjectParameter", parameter_name="ShoreMap", texture=lib.load_asset("/Engine/EngineResources/Black"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
with open(os.path.join(here, "sea.hlsl"), encoding="ascii") as f: code = f.read()
sea = custom(code, 4, WP=pos, T=time, ShoreMap=shore)
out("BASE_COLOR", custom("return C.rgb;", 3, C=sea))
out("ROUGHNESS", custom("return lerp(0.14, 0.7, C.a);", 1, C=sea))
out("SPECULAR", node("Constant", r=0.35))
out("NORMAL", custom("""float2 p = WP.xy / 100.0;
float x = cos(p.x * 1.1 + p.y * 0.5 + T * 1.3) + 0.6 * cos(p.x * 2.3 - p.y * 1.7 - T * 1.9) + 0.35 * cos(p.x * 4.7 + p.y * 3.1 + T * 2.6);
float y = cos(p.y * 1.3 - p.x * 0.4 - T * 1.1) + 0.6 * cos(p.y * 2.1 + p.x * 1.9 + T * 1.7) + 0.35 * cos(p.y * 5.1 - p.x * 2.7 - T * 2.4);
return normalize(float3(x * 0.035, y * 0.035, 1.0));""", 3, WP=pos, T=time))
problems += [str(e) for e in (mel.recompile_material(m) or [])]
lib.save_loaded_asset(m)
unreal.log(f"WINEYARD TERRAIN: sea made, {len(problems)} problems")
for p in problems: unreal.log_error("WINEYARD TERRAIN: " + p)
