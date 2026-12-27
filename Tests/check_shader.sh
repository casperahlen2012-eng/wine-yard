#!/bin/sh
# Checks the overlay shader for mistakes without Unreal. Needs glslang-tools.
cd "$(dirname "$0")" && {
	echo 'Texture2D TileTex; SamplerState TileTexSampler; Texture2D PlotTex; SamplerState PlotTexSampler;'
	echo '#define Texture2DSampleLevel(t, s, uv, l) t.SampleLevel(s, uv, l)'
	# glslang takes a struct inside a function for recursion, so here it goes in front.
	sed -n '/^struct/,/^};/p' ../Tools/Unreal/land_view.hlsl
	echo 'float3 LandView(float4 Scene, float3 WP, float4 Depth, float Exposure, float4 HoverRing, float4 ChosenRing) {'
	sed '/^struct/,/^};/d' ../Tools/Unreal/land_view.hlsl
	echo '}'
	echo 'cbuffer C { float4 S, D, a, b; float3 W; float X; }'
	echo 'float4 main() : SV_Target { return float4(LandView(S, W, D, X, a, b), 1); }'
} > /tmp/land_view.frag.hlsl && glslangValidator -D -S frag -e main -V -o /tmp/land_view.spv /tmp/land_view.frag.hlsl && echo "shader: all good"
