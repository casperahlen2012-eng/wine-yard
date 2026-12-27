"""Runs inside the Unreal editor after import_assets.py. Gives the slot EqLabels a material with cut-out edges."""
import unreal

BASE = "/Game/Generated"
lib, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary


def label_material():
    path, sheet = f"{BASE}/Equipment/M_EqLabel", lib.load_asset(f"{BASE}/Textures/T_EqLabels")
    if not sheet:
        return unreal.log_error("WINEYARD EQUIPMENT: T_EqLabels is missing")
    if lib.does_asset_exist(path):
        m = lib.load_asset(path)
        mel.delete_all_material_expressions(m)
    else:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_EqLabel", f"{BASE}/Equipment", unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    for use in ("used_with_nanite", "used_with_instanced_static_meshes"):
        m.set_editor_property(use, True)
    photo = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -500, 0)
    photo.set_editor_property("parameter_name", "Photo")
    photo.set_editor_property("texture", sheet)
    rough = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -500, 300)
    rough.set_editor_property("parameter_name", "Roughness")
    rough.set_editor_property("default_value", 0.7)
    ok = mel.connect_material_property(photo, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    ok &= mel.connect_material_property(photo, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    ok &= mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    if not ok:
        unreal.log_error("WINEYARD EQUIPMENT: M_EqLabel is not connected")
    mel.recompile_material(m)
    lib.save_loaded_asset(m)

    instance = lib.load_asset(f"{BASE}/Materials/MI_EqLabels")
    if not instance:
        return unreal.log_error("WINEYARD EQUIPMENT: MI_EqLabels is missing")
    mel.set_material_instance_parent(instance, m)
    mel.set_material_instance_texture_parameter_value(instance, "Photo", sheet)
    mel.update_material_instance(instance)
    lib.save_loaded_asset(instance)
    unreal.log("WINEYARD EQUIPMENT: labels ready")


label_material()
