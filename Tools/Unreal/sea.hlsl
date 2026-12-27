// Colour of the sea in rgb and foam in a. WP is the world position in centimetres, T the time in seconds.
// ShoreMap holds the metres to the nearest land; AWYTerrain fills it. Art/Blender/terrain/preview.py has the same steps.
float2 p = WP.xy / 100.0;
float d = Texture2DSampleLevel(ShoreMap, ShoreMapSampler, p / 460.0 + 0.5, 0).r;
float far = saturate((max(abs(p.x), abs(p.y)) - 205.0) / 20.0);
d = lerp(d, 40.0, far);
float s = T * 0.35;
float w = sin(p.x * 0.31 + 1.3 * sin(p.y * 0.17 + s * 0.5) + s) * cos(p.y * 0.27 + 1.1 * sin(p.x * 0.21 - s * 0.4) - s * 0.7);
float w2 = sin(p.x * 0.83 + 2.0 * sin(p.y * 0.41 + s) - s) * cos(p.y * 0.71 + 2.0 * sin(p.x * 0.37 - s) + s);
float k = smoothstep(2.4, 6.5, d + w * 0.8);
float k2 = smoothstep(5.5, 17.0, d + w * 2.0);
float3 c = lerp(float3(0.10, 0.52, 0.62), float3(0.012, 0.20, 0.52), k);
c = lerp(c, float3(0.004, 0.068, 0.30), k2);
float lines = 1.0 - abs(sin(p.x * 0.16 + w * 1.9 + w2 * 0.5) * cos(p.y * 0.13 - w * 1.4));
float vein = smoothstep(0.90, 0.985, lines) * (0.10 + 0.22 * (1.0 - k2)) * (1.0 - far);
// Two lines of foam that roll towards the sand and back.
float roll = 0.28 * sin(T * 0.9 + p.x * 0.05 + p.y * 0.07);
float a = 1.0 - smoothstep(0.0, 0.42, abs(d - 2.75 - roll - 0.35 * w - 0.12 * w2));
float b = (1.0 - smoothstep(0.0, 0.30, abs(d - 4.5 - roll * 1.8 - 0.75 * w - 0.2 * w2))) * smoothstep(-0.3, 0.4, w2);
float foam = max(a, 0.62 * b);
c = lerp(c, float3(0.5, 0.85, 0.95), vein);
c = lerp(c, float3(0.93, 0.97, 0.98), foam);
return float4(c, foam);
