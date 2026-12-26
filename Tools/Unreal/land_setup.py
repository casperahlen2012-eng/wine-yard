"""Runs inside the Unreal editor (see setup.bat). Makes the overlay that lights up fields, borders and building places:
MI_LandView, used by AWYLand. The drawing itself is in land_view.hlsl."""
import os
import unreal

FOLDER = "/Game/Generated/Materials"
lib, tools, mel = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary
here = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Unreal")
problems = []

def asset(name, cls, factory):
    path = f"{FOLDER}/{name}"
    return lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name, FOLDER, cls, factory)

m = asset("M_LandView", unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(m)
m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_DOF)

row = 0
def node(cls, **props):
    global row
    row += 160
    n = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), -800, row)
    for k, v in props.items(): n.set_editor_property(k, v)
    return n
def vector(name, value=(0, 0, 0, 0)):
    return node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*value)), "RGBA"
def texture(name):
    # AWYLand fills these while the game runs.
    return node("TextureObjectParameter", parameter_name=name, texture=lib.load_asset("/Engine/EngineResources/Black"),
                sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), ""

inputs = {
    "Scene": (node("SceneTexture", scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0), "Color"),
    "WP": (node("WorldPosition"), ""),
    "Depth": (node("SceneTexture", scene_texture_id=unreal.SceneTextureId.PPI_SCENE_DEPTH), "Color"),
    "Exposure": (node("EyeAdaptation"), ""),
    "TileTex": texture("Tiles"), "PlotTex": texture("Plots"),
    "Sale": vector("Sale"), "SiteBox": vector("SiteBox"), "SiteState": vector("SiteState"),
    "HoverBox": vector("HoverBox"), "HoverMore": vector("HoverMore"), "ChosenBox": vector("ChosenBox"), "ChosenMore": vector("ChosenMore"),
    "Veil": vector("Veil", (0.66, 0.72, 0.80, 0.85)),
}
def pin(name):
    c = unreal.CustomInput(); c.set_editor_property("input_name", name); return c

with open(os.path.join(here, "land_view.hlsl"), encoding="ascii") as f: code = f.read()
draw = node("Custom", code=code, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description="LandView", inputs=[pin(k) for k in inputs])
for name, (source, output) in inputs.items():
    if not mel.connect_material_expressions(source, output, draw, name): problems.append(f"could not connect {name}")
if not mel.connect_material_property(draw, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR): problems.append("no output")
problems += [str(e) for e in (mel.recompile_material(m) or [])]
lib.save_loaded_asset(m)

mi = asset("MI_LandView", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
mel.set_material_instance_parent(mi, m)
mel.update_material_instance(mi)
lib.save_loaded_asset(mi)
unreal.log(f"WINEYARD LAND: overlay made, {len(problems)} problems")
for p in problems: unreal.log_error("WINEYARD LAND: " + p)
