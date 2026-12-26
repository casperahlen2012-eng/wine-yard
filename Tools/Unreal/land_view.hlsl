// Runs over the whole picture, before depth of field. Everything is drawn on the ground by its place in the world, in metres.
// Inputs: Scene, WP, Depth, Exposure, TileTex, PlotTex, Sale, SiteBox, SiteState, HoverBox, HoverMore, ChosenBox, ChosenMore, Veil
struct FLand
{
	// Distance to the edge of a box with round corners. Negative inside.
	float Box(float2 p, float2 centre, float2 halfSize, float radius)
	{
		float2 d = abs(p - centre) - halfSize + radius;
		return length(max(d, 0)) + min(max(d.x, d.y), 0) - radius;
	}
	// A line of a given half width along the edge of a shape, never thinner than a pixel or so.
	float Edge(float d, float width, float pixel) { return saturate((width + pixel * 1.5 - abs(d)) / (pixel * 1.5)); }
};
FLand L;
float3 c = Scene.rgb;
float metres = Depth.x * 0.01;
if (metres > 3000) return c;                    // the sky
float2 p = WP.xy * 0.01;
float pixel = max(metres * 0.0006, 0.004);      // about one pixel on the ground
float thick = max(0.07, metres * 0.0011);        // lines stay readable from high up
float bright = Exposure.x > 1e-6 ? 1.0 / Exposure.x : 1.0;     // light that looks the same by day and by night

// Land that is not yours lies a little greyer and cooler.
float outside = length(max(abs(p) - 300, 0));
float mine = Texture2DSampleLevel(TileTex, TileTexSampler, (p + 300) / 600, 0).r * saturate(1 - outside / 16);
float sale = L.Box(p, Sale.xy, 50, 0.5);
float glow = Sale.z * (1 - smoothstep(-1, 1, sale));
float wild = Veil.w * (1 - mine) * (1 - 0.8 * glow);
float grey = dot(c, float3(0.2126, 0.7152, 0.0722));
c = lerp(c, lerp(grey.xxx, c, 0.45) * Veil.rgb, wild);

// The edge of the land while it opens up.
float opening = mine * (1 - mine) * 4;
float3 warm = float3(1.0, 0.72, 0.34), cream = float3(1.0, 0.93, 0.78), leaf = float3(0.50, 0.86, 0.34), red = float3(0.95, 0.20, 0.12);

// Land for sale under the cursor.
float3 saleTint = lerp(red, warm, Sale.w);
c += saleTint * bright * Sale.z * (0.55 * L.Edge(sale, thick * 2.2, pixel) + 0.10 * exp(-abs(sale) * 0.35) * step(sale, 0));

// Fields. One texel for each field of 20 metres: hover, chosen, possible, not possible.
if (max(abs(p.x), abs(p.y)) < 300)
{
	float2 cell = floor((p + 300) / 20);
	float4 lit = PlotTex.Load(int3(cell, 0));
	if (dot(lit, 1) > 0.004)
	{
		float2 q = p - (cell * 20 - 290);
		float d = L.Box(q, 0, 9.1, 1.2);
		float inside = 1 - smoothstep(-pixel, pixel, d);
		float edge = L.Edge(d + thick, thick, pixel);
		float inner = exp(-max(-d, 0) * 0.9) * inside;      // a soft glow just within the line
		float3 job = leaf * lit.b + red * lit.a;
		c = lerp(c, dot(c, float3(0.3, 0.6, 0.1)) * (0.6 + 1.6 * job), inside * 0.34 * saturate(lit.b + lit.a));
		c += bright * (edge * (cream * (0.28 * lit.r + 0.75 * lit.g) + job * 0.6) + inner * (cream * (0.03 * lit.r + 0.07 * lit.g) + job * 0.06));
	}
}

// Around buildings and people.
float h = L.Box(p, HoverBox.xy, HoverBox.zw, HoverMore.x), s = L.Box(p, ChosenBox.xy, ChosenBox.zw, ChosenMore.x);
c += cream * bright * (0.35 * HoverMore.y * L.Edge(h, thick, pixel) + 0.8 * ChosenMore.y * L.Edge(s, thick * 1.3, pixel));

// The place for a new building, with a grid of whole metres around it.
if (SiteState.x > 0.5)
{
	float3 tint = lerp(red, leaf, SiteState.y);
	float b = L.Box(p, SiteBox.xy, SiteBox.zw + 0.6, 0.6);
	float2 g = abs(frac(p + 0.5) - 0.5);
	float grid = 1 - smoothstep(0.012, 0.012 + pixel, min(g.x, g.y));
	c += bright * (tint * 0.7 * L.Edge(b, thick * 1.2, pixel) + cream * 0.10 * grid * exp(-max(b, 0) * 0.28) * step(0, b) * saturate(1 - metres / 160));
	c = lerp(c, dot(c, float3(0.3, 0.6, 0.1)) * (0.5 + 1.8 * tint), (1 - smoothstep(-pixel, pixel, b)) * lerp(0.6, 0.12, SiteState.y));
}
return c + warm * bright * opening * 0.05;
