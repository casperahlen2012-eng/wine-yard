"""Runs inside the Unreal editor after import_assets.py (see Tools/setup.bat). Makes the materials of AWYSky and
prepares its models. Everything goes to /Game/Generated/Sky."""
import unreal

BASE = "/Game/Generated"
lib, tools, mel = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary
problems = []

class Graph:
    def __init__(self, name, **props):
        path = f"{BASE}/Sky/{name}"
        if lib.does_asset_exist(path):
            self.m = lib.load_asset(path); mel.delete_all_material_expressions(self.m)
        else:
            self.m = tools.create_asset(name, f"{BASE}/Sky", unreal.Material, unreal.MaterialFactoryNew())
        for k, v in props.items():
            self.m.set_editor_property(k, v)
        self.name, self.y = name, 0
    def node(self, cls, **props):
        self.y += 140
        n = mel.create_material_expression(self.m, getattr(unreal, "MaterialExpression" + cls), -900, self.y)
        for k, v in props.items(): n.set_editor_property(k, v)
        return n
    def scalar(self, name, v=0.0): return self.node("ScalarParameter", parameter_name=name, default_value=v)
    def vector(self, name, v=(0, 0, 0)): return (self.node("VectorParameter", parameter_name=name, default_value=unreal.LinearColor(*v, 0)), "RGB")
    def link(self, src, node, pin):
        a, out = src if isinstance(src, tuple) else (src, "")
        if not mel.connect_material_expressions(a, out, node, pin): problems.append(f"{self.name}: could not connect {pin}")
    def custom(self, code, size, **inputs):
        pins = []
        for k in inputs:
            c = unreal.CustomInput(); c.set_editor_property("input_name", k); pins.append(c)
        n = self.node("Custom", code=code, output_type=getattr(unreal.CustomMaterialOutputType, f"CMOT_FLOAT{size}"), inputs=pins)
        for k, v in inputs.items(): self.link(v, n, k)
        return n
    def out(self, prop, src):
        a, pin = src if isinstance(src, tuple) else (src, "")
        if not mel.connect_material_property(a, pin, getattr(unreal.MaterialProperty, "MP_" + prop)): problems.append(f"{self.name}: no output {prop}")
    def done(self):
        for e in mel.recompile_material(self.m) or []: problems.append(f"{self.name}: {e}")
        lib.save_loaded_asset(self.m)

UNLIT, LIT = unreal.MaterialShadingModel.MSM_UNLIT, unreal.MaterialShadingModel.MSM_DEFAULT_LIT
SEE_THROUGH, SOLID, MASKED = unreal.BlendMode.BLEND_TRANSLUCENT, unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED

# ------------------------------------------------------------------ things that fall
# All copies of a model lie at the origin. Each has four random numbers, and this code gives it its place: a point in
# a box around Centre that stays where it is in the world when the camera moves, and moves along with Drift.
PLACE = """
float3 P = frac(RandA + Drift - Centre / Size);
float3 Edge = saturate(min(P, 1 - P) * 10);
float Keep = min(Edge.x, min(Edge.y, Edge.z)) * step(RandB, Amount);
float3 Pos = Centre + (P - 0.5) * Size;
"""
# On the ground instead: every copy lives for one short cycle and then starts again somewhere else.
LAND = """
float Cycle = Time * Rate + RandB * 7, Age = frac(Cycle), Turn = floor(Cycle);
float2 Q = frac(RandA.xy + frac(Turn * float2(0.7549, 0.5698)) - Centre.xy / Size.xy);
float2 Side = saturate(min(Q, 1 - Q) * 10);
float Keep = min(Side.x, Side.y) * step(RandA.z, Amount);
float3 Pos = float3(Centre.xy + (Q - 0.5) * Size.xy, Ground);
"""
VIEW = """
float Dist = distance(Cam, Pos);
Keep *= smoothstep(200, 700, Dist);
float3 View = (Cam - Pos) / max(Dist, 1);
"""
# How large it is: its own size, but never less than a few pixels.
RAIN = PLACE + VIEW + """
float3 Across = normalize(cross(Fall, View) + 1e-4);
float Wide = max(1.6, Dist * Pixel * 1.7), Long = max(45, Dist * 0.011) * (0.75 + 0.5 * RandB);
return Pos + (Across * L.y * 0.01 * Wide + Fall * L.z * 0.01 * Long) * Keep - L;"""
SNOW = PLACE + VIEW + """
Pos.xy += sin(Time * (0.7 + RandA.yx) + RandA.xy * 40) * 45;
float Big = max(5 + 5 * RandB, Dist * Pixel * 2.4);
return Pos + L * 0.01 * Big * Keep - L;"""
HAIL = PLACE + VIEW + "return Pos + L * 0.01 * max(6 + 4 * RandB, Dist * Pixel * 2) * Keep - L;"
SPIN = """
float A = Time * (1.0 + 1.6 * RandA.x) + RandA.y * 40, B = sin(Time * (1.3 + RandA.z) + RandA.x * 40) * 1.2;
float3 S = float3(L.x * cos(A) - L.y * sin(A), L.x * sin(A) + L.y * cos(A), L.z);
S = float3(S.x, S.y * cos(B) - S.z * sin(B), S.y * sin(B) + S.z * cos(B));
Pos.xy += sin(Time * (0.8 + RandA.yx) + RandA.xy * 40) * 70;
return Pos + S * 0.01 * max(BigAs * (0.75 + 0.5 * RandA.x), Dist * Pixel * 4) * Keep - L;"""
MOTE = PLACE + VIEW + """
Pos += sin(Time * (0.35 + 0.4 * RandA.yzx) + RandA * 40) * float3(90, 90, 40);
return Pos + L * 0.01 * max(2.5, Dist * Pixel * lerp(1.4, 2.6, Night)) * Keep - L;"""
SPLASH = LAND + VIEW + "return Pos + float3(L.xy * (0.25 + Age), L.z * 5 * Age * (1 - Age)) * 0.01 * max(26, Dist * Pixel * 7) * Keep - L;"
BOUNCE = LAND + VIEW + """
float Up = saturate(Age * 1.7);
Pos.xy += (RandA.yx - 0.5) * 90 * Up;
Pos.z += 160 * Up * (1 - Up) + 4;
return Pos + L * 0.01 * max(8, Dist * Pixel * 2) * Keep * saturate((1 - Age) * 6) - L;"""

def falling(name, code, blend, colour, opacity=None, lit=False, land=0.0, **extra):
    g = Graph(name, blend_mode=blend, shading_model=LIT if lit else UNLIT, two_sided=True, used_with_instanced_static_meshes=True, tangent_space_normal=not lit)
    rand_a = g.node("PerInstanceCustomData3Vector", data_index=0)
    rand_b = g.node("PerInstanceCustomData", data_index=3, const_default_value=0.5)
    time = g.node("Time")
    pins = dict(L=g.node("WorldPosition", world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS),
                Cam=g.node("CameraPositionWS"), RandA=rand_a, RandB=rand_b, Time=time, Centre=g.vector("Centre"), Size=g.vector("Size", (4000, 4000, 4000)),
                Amount=g.scalar("Amount", 1), Pixel=g.scalar("Pixel", 0.0006))
    if land:
        pins.update(Ground=g.scalar("Ground"), Rate=g.node("Constant", r=land))
    else:
        # The place in the frame before tells the anti-aliasing how fast things move.
        switch = g.node("PreviousFrameSwitch")
        names = [str(n) for n in mel.get_material_expression_input_names(switch)]
        g.link(g.vector("Drift"), switch, names[0]); g.link(g.vector("DriftBefore"), switch, names[1])
        pins.update(Drift=switch)
    if code is RAIN: pins.update(Fall=g.vector("Fall", (0, 0, -1)))
    if "BigAs" in code: pins.update(BigAs=g.scalar("BigAs", 30))
    glow, night = g.scalar("Glow", 1), g.scalar("Night")
    if "Night" in code: pins.update(Night=night)
    g.out("WORLD_POSITION_OFFSET", g.custom(code, 3, **pins))
    paint = g.custom(colour, 3, R=rand_b, Q=rand_a, Glow=glow, Night=night, Time=time)
    g.out("BASE_COLOR" if lit else "EMISSIVE_COLOR", paint)
    if lit:
        g.out("NORMAL", g.node("Constant3Vector", constant=unreal.LinearColor(0, 0, 1, 0)))
        g.out("ROUGHNESS", g.node("Constant", r=0.8))
    if opacity:
        g.out("OPACITY", g.custom(opacity, 1, UV=g.node("TextureCoordinate"), R=rand_b, Time=time))
    g.done()

def things():
    falling("M_SkyRain", RAIN, SEE_THROUGH, "return float3(0.72, 0.86, 1.0) * 0.75 * Glow;", "return 0.5 * saturate(UV.y * 4) * saturate((1 - UV.y) * 1.6);")
    falling("M_SkySplash", SPLASH, SEE_THROUGH, "return float3(0.80, 0.91, 1.0) * 0.8 * Glow;", "float a = frac(Time * 1.8 + R * 7); return 0.6 * (1 - a) * saturate(a * 8);", land=1.8)
    falling("M_SkySnow", SNOW, SOLID, "return float3(0.90, 0.93, 0.98);", lit=True)
    falling("M_SkyHail", HAIL, SOLID, "return float3(0.82, 0.90, 0.97);", lit=True)
    falling("M_SkyBounce", BOUNCE, SOLID, "return float3(0.86, 0.92, 0.97);", lit=True, land=0.7)
    falling("M_SkyLeaf", PLACE + VIEW + SPIN, SOLID, "return R < 0.4 ? float3(0.80, 0.36, 0.05) : R < 0.75 ? float3(0.86, 0.58, 0.09) : float3(0.62, 0.10, 0.04);", lit=True)
    falling("M_SkyPetal", PLACE + VIEW + SPIN, SOLID, "return lerp(float3(0.93, 0.52, 0.64), float3(0.96, 0.86, 0.89), R);", lit=True)
    falling("M_SkyMote", MOTE, SEE_THROUGH, """float Blink = pow(saturate(sin(Time * (0.8 + Q.x) + Q.y * 40)), 3);
return lerp(float3(1.0, 0.82, 0.48) * 1.3, float3(0.80, 1.0, 0.30) * 9 * Blink, Night) * Glow;""", "return 0.75;")

# ------------------------------------------------------------------ clouds, lightning, shadows of clouds
def cloud():
    """Soft white puffs. They fade in the middle of the picture, so that they frame the estate and never hide it."""
    g = Graph("M_SkyCloud", blend_mode=MASKED, shading_model=LIT, dither_opacity_mask=True, two_sided=False)
    gloom, glow = g.scalar("Gloom"), g.scalar("Glow", 1)
    g.out("BASE_COLOR", g.custom("return lerp(float3(0.92, 0.92, 0.94), float3(0.40, 0.43, 0.50), Gloom);", 3, Gloom=gloom))
    # Light goes through a cloud, so its shaded side is never dark.
    g.out("EMISSIVE_COLOR", g.custom("return lerp(float3(1.0, 0.95, 0.92), float3(0.45, 0.50, 0.60), Gloom) * Glow * 0.28;", 3, Gloom=gloom, Glow=glow))
    g.out("ROUGHNESS", g.node("Constant", r=1.0)); g.out("SPECULAR", g.node("Constant", r=0.0))
    g.out("OPACITY_MASK", g.custom("""float2 c = abs(UV - 0.5) * 2;
return Shown * smoothstep(0.55, 1.0, max(c.x, c.y)) * 0.92 * smoothstep(1500, 4000, Depth);""", 1,
        UV=(g.node("ScreenPosition"), "ViewportUV"), Shown=g.scalar("Shown", 1), Depth=g.node("PixelDepth")))
    g.done()

def bolt():
    g = Graph("M_SkyBolt", blend_mode=unreal.BlendMode.BLEND_ADDITIVE, shading_model=UNLIT, two_sided=False)
    g.out("EMISSIVE_COLOR", g.custom("return float3(1.0, 0.90, 0.55) * Glow * Flash * 7;", 3, Glow=g.scalar("Glow", 1), Flash=g.scalar("Flash")))
    g.done()

def shadows():
    g = Graph("M_SkyShadows", material_domain=unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    tex = lib.load_asset(f"{BASE}/Textures/T_SkyClouds_M")
    if not tex: return problems.append("T_SkyClouds_M is missing")
    uv = g.custom("return (P.xy * 0.01 - Drift.xy) / 240;", 2, P=g.node("WorldPosition"), Drift=g.vector("Drift"))
    t = g.node("TextureSample", texture=tex, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    g.link(uv, t, "UVs")
    g.out("EMISSIVE_COLOR", g.custom("float c = 1 - Cover; return 1 - Strength * smoothstep(c - 0.10, c + 0.10, Map);", 1, Map=(t, "R"), Cover=g.scalar("Cover", 0.25), Strength=g.scalar("Strength", 0.5)))
    g.done()

# ------------------------------------------------------------------ the lens
def lens():
    """Sharp around the point that the camera looks at and soft nearer and farther away, like a photo of a model
    village. Also the rainbow, and the trembling air of a heat wave."""
    g = Graph("M_SkyLens", material_domain=unreal.MaterialDomain.MD_POST_PROCESS, blendable_location=unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_BLOOM)
    here = g.node("SceneTexture", scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    depth = g.node("SceneTexture", scene_texture_id=unreal.SceneTextureId.PPI_SCENE_DEPTH)
    g.out("EMISSIVE_COLOR", g.custom("""
float2 UV = GetDefaultSceneTextureUV(Parameters, 14);
float D = max(Depth.r, 1);
if (Shimmer > 0.01)
    UV += float2(sin(UV.y * 190 + Time * 5) + sin(UV.y * 73 - Time * 3.1), 0) * 0.00035 * Shimmer * saturate(D / Focus - 0.6);
float Soft = smoothstep(0.09, 0.45, abs(1 - Focus / D)) * Blur;
float3 C = SceneTextureLookup(UV, 14, true).rgb;
if (Soft > 0.02)
{
    float Aspect = View.ViewSizeAndInvSize.y * View.ViewSizeAndInvSize.z;
    float3 Sum = C; float W = 1;
    for (int i = 1; i <= 28; i++)
    {
        float r = sqrt(i / 28.0), a = i * 2.39996;
        float3 S = SceneTextureLookup(ClampSceneTextureUV(UV + float2(cos(a) * Aspect, sin(a)) * r * Soft * 0.0068, 14), 14, true).rgb;
        Sum += S; W += 1;
    }
    C = Sum / W;
}
if (Rainbow > 0.01)
{
    float3 Ray = normalize(P - Cam);
    float Angle = degrees(acos(clamp(dot(Ray, -Sun), -1, 1)));
    float3 Bow = exp(-pow((Angle - float3(42.2, 41.2, 40.0)) / 0.75, 2)) + 0.3 * exp(-pow((Angle - float3(50.6, 51.8, 53.2)) / 1.0, 2));
    C += Bow * Rainbow * Glow * 0.30 * saturate(D / 9000);
}
return C;""", 3, Here=(here, "Color"), Depth=(depth, "Color"), P=g.node("WorldPosition"), Cam=g.node("CameraPositionWS"), Time=g.node("Time"), Sun=g.vector("Sun", (0, 0, 1)),
        Focus=g.scalar("Focus", 9000), Blur=g.scalar("Blur", 1), Shimmer=g.scalar("Shimmer"), Rainbow=g.scalar("Rainbow"), Glow=g.scalar("Glow", 1)))
    g.done()

# ------------------------------------------------------------------ models
def models():
    editor = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for name in ("Cloud1", "Cloud2", "Cloud3", "Bolt", "Drop", "Flake", "Hail", "Leaf", "Petal", "Splash"):
        mesh = lib.load_asset(f"{BASE}/Meshes/SM_Sky{name}")
        if not mesh: problems.append(f"SM_Sky{name} is missing"); continue
        s = editor.get_nanite_settings(mesh)
        if s.enabled: s.enabled = False; editor.set_nanite_settings(mesh, s, True)
        if name[:5] != "Cloud" and name != "Bolt":
            # The copies are placed by the material, so the engine has to think that they are everywhere.
            wide = unreal.Vector(80000, 80000, 80000)
            mesh.set_editor_property("positive_bounds_extension", wide); mesh.set_editor_property("negative_bounds_extension", wide)
        lib.save_loaded_asset(mesh, False)

for step in (things, cloud, bolt, shadows, lens, models):
    try: step()
    except Exception as e: problems.append(f"{step.__name__}: {e}")
unreal.log(f"WINEYARD SKY: {len(problems)} problems")
for p in problems: unreal.log_error("WINEYARD SKY: " + p)
