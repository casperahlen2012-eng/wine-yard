// Runs over the whole picture, before depth of field. Draws on the ground by its place in the world, in metres.
// Inputs: Scene, WP, Depth, Exposure, TileTex, HoverRing, ChosenRing
struct FLand
{
	// Distance to the edge of a hexagon with corners on x. Negative inside.
	float Hex(float2 p, float halfWidth)
	{
		p = abs(p);
		return max(p.y, dot(p, float2(0.8660254, 0.5))) - halfWidth;
	}
	// A line of a given half width along the edge of a shape, never thinner than a pixel or so.
	float Edge(float d, float width, float pixel) { return saturate((width + pixel * 1.5 - abs(d)) / (pixel * 1.5)); }
};
FLand L;
float3 c = Scene.rgb;
float metres = Depth.x * 0.01;
if (metres > 1500) return c;
float2 p = WP.xy * 0.01;
float pixel = max(metres * 0.0005, 0.004);      // about one pixel on the ground
float bright = Exposure.x > 1e-6 ? 1.0 / Exposure.x : 1.0;   // light that looks the same by day and by night
float3 cream = float3(1.0, 0.94, 0.80), leaf = float3(0.46, 0.92, 0.36), red = float3(1.0, 0.27, 0.18);

// Which cell this is, as in Core/HexGrid.h.
float q = p.x / 18.0, r = p.y / 20.784610 - q * 0.5, s = -q - r;
float3 cube = round(float3(q, r, s)), off = abs(cube - float3(q, r, s));
if (off.x > off.y && off.x > off.z) cube.x = -cube.y - cube.z;
else if (off.y > off.z) cube.y = -cube.x - cube.z;

// One texel for each cell: hover, chosen, possible, not possible.
if (max(abs(cube.x), abs(cube.y)) < 31.5)
{
	float4 lit = TileTex.Load(int3(int2(cube.xy) + 32, 0));
	if (dot(lit, 1) > 0.004)
	{
		float2 at = p - float2(18.0 * cube.x, 20.784610 * (cube.y + cube.x * 0.5));
		float d = L.Hex(at, 9.75);
		float inside = 1 - smoothstep(-pixel, pixel, d);
		float width = max(0.16, metres * 0.0016);
		float edge = L.Edge(d + width, width, pixel);
		float inner = exp(min(d, 0) * 0.55) * inside;       // a soft glow within the line
		float3 job = leaf * lit.b + red * lit.a;
		c = lerp(c, dot(c, float3(0.3, 0.6, 0.1)) * (0.55 + 1.5 * job), inside * 0.38 * saturate(lit.b + lit.a));
		c += bright * (edge * (cream * (0.45 * lit.r + 0.95 * lit.g) + job * 0.7) + inner * (cream * (0.05 * lit.r + 0.10 * lit.g) + job * 0.08));
	}
}

// Rings around people: x, y, radius, strength.
float thick = max(0.07, metres * 0.0011);
c += cream * bright * (0.4 * HoverRing.w * L.Edge(length(p - HoverRing.xy) - HoverRing.z, thick, pixel)
	+ 0.95 * ChosenRing.w * L.Edge(length(p - ChosenRing.xy) - ChosenRing.z, thick * 1.3, pixel));
return c;
