#include "Placement.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>

namespace wy
{
static constexpr float DripCost = 140.f;           // the same as in Sim::buyDrip

Box houseBox() { return {62, 0, 7, 13.5f, 11}; }   // the same as in WineSim.cpp
Box barnBox() { return {42, -29, 9, 6, 7}; }

static float heightOf(Building b)
{
	static const float h[] = {7, 6, 7.5f, 11, 6, 5, 1.5f, 1.6f, 6, 2, 3};
	static_assert(sizeof h / sizeof h[0] == (int)Building::Count, "give every building a height");
	return h[(int)b];
}

Site usualSite(Building b) { return {info(b).x, info(b).y, 0}; }
std::vector<Site> usualSites()
{
	std::vector<Site> all;
	for (int b = 0; b < (int)Building::Count; b++) all.push_back(usualSite((Building)b));
	return all;
}
Box boxOf(Building b, const Site& s)
{
	const BuildingInfo& i = info(b);
	return s.turn & 1 ? Box{s.x, s.y, i.halfY, i.halfX, heightOf(b)} : Box{s.x, s.y, i.halfX, i.halfY, heightOf(b)};
}

/// Distance along the ray to an upright box, or -1.
static float hitBox(const Ray& r, float x, float y, float z, float hx, float hy, float height)
{
	const float from[] = {r.from.x, r.from.y, r.from.z}, dir[] = {r.dir.x, r.dir.y, r.dir.z};
	const float lo[] = {x - hx, y - hy, z}, hi[] = {x + hx, y + hy, z + height};
	float enter = 0, leave = 1e9f;
	for (int a = 0; a < 3; a++)
	{
		if (std::fabs(dir[a]) < 1e-6f) { if (from[a] < lo[a] || from[a] > hi[a]) return -1; continue; }
		float t0 = (lo[a] - from[a]) / dir[a], t1 = (hi[a] - from[a]) / dir[a];
		if (t0 > t1) std::swap(t0, t1);
		enter = std::fmax(enter, t0); leave = std::fmin(leave, t1);
	}
	return enter <= leave ? enter : -1;
}

Pick pick(const Sim& sim, const std::vector<Site>& sites, const Ray& ray, float slack)
{
	Pick best;
	float bestT = 1e9f;
	Vec3 ground;
	if (hitTerrain(ray, ground))
	{
		best.at = ground;
		bestT = (ground.x - ray.from.x) * ray.dir.x + (ground.y - ray.from.y) * ray.dir.y + (ground.z - ray.from.z) * ray.dir.z;
		const int tile = tileAt(ground.x, ground.y), plot = Sim::plotAt(ground.x, ground.y);
		if (sim.plotOwned(plot)) { best.kind = PickKind::Plot; best.index = plot; }
		else if (tile >= 0 && sim.canBuyTile(tile % GridTiles, tile / GridTiles)) { best.kind = PickKind::TileForSale; best.index = tile; }
		else best.kind = PickKind::Outside;
	}
	auto consider = [&](PickKind kind, int index, float t)
	{
		if (t < 0 || t >= bestT) return;
		bestT = t;
		best.kind = kind; best.index = index;
		best.at = {ray.from.x + ray.dir.x * t, ray.from.y + ray.dir.y * t, ray.from.z + ray.dir.z * t};
	};
	auto solid = [&](PickKind kind, int index, const Box& b) { consider(kind, index, hitBox(ray, b.x, b.y, terrainHeight(b.x, b.y) - 0.5f, b.hx, b.hy, b.height + 0.5f)); };
	solid(PickKind::House, 0, houseBox());
	solid(PickKind::Barn, 0, barnBox());
	for (int b = 0; b < (int)Building::Count; b++)
		if (sim.has((Building)b)) solid(PickKind::Building, b, boxOf((Building)b, sites[b]));
	for (int i = 0; i < (int)sim.workers.size(); i++)
	{
		const Worker& w = sim.workers[i];
		// Vines hide people from the ray but not from the player, so people win from the field they stand in.
		consider(PickKind::Worker, i, hitBox(ray, w.x, w.y, terrainHeight(w.x, w.y), 0.3f + slack, 0.3f + slack, 1.8f + slack));
	}
	return best;
}

// ---------------------------------------------------------------- buildings

std::vector<int> plotsUnder(const Box& b)
{
	std::vector<int> out;
	for (int py = 0; py < GridPlots; py++) for (int px = 0; px < GridPlots; px++)
	{
		float x, y;
		Sim::plotCentre(py * GridPlots + px, x, y);
		if (std::fabs(x - b.x) < PlotSize * 0.5f + b.hx - 0.01f && std::fabs(y - b.y) < PlotSize * 0.5f + b.hy - 0.01f) out.push_back(py * GridPlots + px);
	}
	return out;
}

Site snapSite(Building b, float x, float y, int turn)
{
	Site s{std::round(x), std::round(y), ((turn % 4) + 4) % 4};
	const Box box = boxOf(b, s);
	auto inside = [](float v, float half)
	{
		// Keep the lanes between the fields free where the building fits in one field.
		const float room = PlotSize * 0.5f - 0.7f - half;
		if (room < 0) return v;
		const float centre = (std::floor(v / PlotSize) + 0.5f) * PlotSize;
		return std::fmin(std::fmax(v, centre - room), centre + room);
	};
	s.x = inside(s.x, box.hx); s.y = inside(s.y, box.hy);
	return s;
}

std::string siteProblem(const Sim& sim, const std::vector<Site>& sites, Building b, const Site& s)
{
	if (sim.has(b)) return "Dit gebouw staat er al.";
	const Box box = boxOf(b, s);
	for (float x : {box.x - box.hx, box.x + box.hx}) for (float y : {box.y - box.hy, box.y + box.hy})
	{
		const int tile = tileAt(x, y);
		if (tile < 0 || !sim.owned(tile % GridTiles, tile / GridTiles)) return "Dit stuk grond is niet van jou.";
	}
	auto near = [&](const Box& o, float gap) { return std::fabs(box.x - o.x) < box.hx + o.hx + gap && std::fabs(box.y - o.y) < box.hy + o.hy + gap; };
	if (near(houseBox(), 2.f)) return "Hier staat het wijnhuis.";
	if (near(barnBox(), 2.f)) return "Hier staat de oude schuur.";
	for (int o = 0; o < (int)Building::Count; o++)
		if (sim.has((Building)o) && near(boxOf((Building)o, sites[o]), 1.5f)) return std::string("Te dicht bij: ") + info((Building)o).name + ".";
	for (int p : plotsUnder(box))
	{
		if (sim.plots[p].planted()) return "Hier staan wijnstokken.";
		if (sim.plots[p].state == PlotState::Overgrown) return "Ruim eerst het struikgewas.";
		if (sim.jobForPlot(p)) return "Hier wordt al gewerkt.";
	}
	float low = 1e9f, high = -1e9f;
	for (int i = 0; i < 25; i++)
	{
		const float h = terrainHeight(box.x + box.hx * ((float)(i % 5) * 0.5f - 1.f), box.y + box.hy * ((float)(i / 5) * 0.5f - 1.f));
		low = std::fmin(low, h); high = std::fmax(high, h);
	}
	if (high - low > 1.2f) return "De grond is hier te steil.";
	if (sim.money < info(b).cost)
	{
		char text[64];
		std::snprintf(text, sizeof text, "Je hebt €%d nodig.", (int)std::lround(info(b).cost));
		return text;
	}
	return "";
}

// ---------------------------------------------------------------- fields

std::vector<int> plotsBetween(float ax, float ay, float bx, float by)
{
	auto cell = [](float v) { return std::min(GridPlots - 1, std::max(0, (int)std::floor((v + WorldHalf) / PlotSize))); };
	const int x0 = cell(ax), y0 = cell(ay), x1 = cell(bx), y1 = cell(by), sx = x1 < x0 ? -1 : 1, sy = y1 < y0 ? -1 : 1;
	std::vector<int> out;
	for (int y = y0;; y += sy)
	{
		for (int x = x0;; x += sx) { out.push_back(y * GridPlots + x); if (x == x1) break; }
		if (y == y1) break;
	}
	auto steps = [&](int p) { return std::abs(p % GridPlots - x0) + std::abs(p / GridPlots - y0); };
	std::stable_sort(out.begin(), out.end(), [&](int a, int b) { return steps(a) < steps(b); });
	return out;
}

Brush previewOrder(const Sim& sim, Task t, const std::vector<int>& plots, Variety v, bool cutting)
{
	Brush out;
	const float each = info(t).materialCost + (t == Task::Plant ? sim.seedPrice(v, cutting) : 0.f);
	for (int p : plots)
	{
		if (!sim.plotOwned(p) || sim.plots[p].state == PlotState::Blocked) continue;
		std::string why = sim.canOrder(t, p, v, cutting);
		if (why.empty() && out.cost + each > sim.money + 0.001f) why = "Je hebt niet genoeg geld voor meer velden.";
		if (why.empty()) { out.doable.push_back(p); out.cost += each; continue; }
		out.refused.push_back(p);
		if (out.why.empty()) out.why = why;
	}
	if (!out.doable.empty()) out.why.clear();
	else if (out.why.empty()) out.why = "Hier liggen geen velden van jou.";
	return out;
}
Brush applyOrder(Sim& sim, Task t, const std::vector<int>& plots, Variety v, bool cutting)
{
	Brush out = previewOrder(sim, t, plots, v, cutting);
	for (int p : out.doable) sim.order(t, p, v, cutting);
	return out;
}
Brush previewDrip(const Sim& sim, const std::vector<int>& plots)
{
	Brush out;
	for (int p : plots)
	{
		if (!sim.plotOwned(p) || sim.plots[p].state == PlotState::Blocked) continue;
		const char* why = !sim.has(Building::WaterTower) ? "Je hebt eerst een watertoren nodig." : !sim.plots[p].planted() ? "Leg druppelslangen in een beplant veld."
			: sim.plots[p].drip ? "Hier liggen al druppelslangen." : out.cost + DripCost > sim.money + 0.001f ? "Je hebt €140 per veld nodig." : nullptr;
		if (!why) { out.doable.push_back(p); out.cost += DripCost; continue; }
		out.refused.push_back(p);
		if (out.why.empty()) out.why = why;
	}
	if (!out.doable.empty()) out.why.clear();
	else if (out.why.empty()) out.why = "Hier liggen geen velden van jou.";
	return out;
}
Brush applyDrip(Sim& sim, const std::vector<int>& plots)
{
	Brush out = previewDrip(sim, plots);
	for (int p : out.doable) sim.buyDrip(p);
	return out;
}

// ---------------------------------------------------------------- tiles

int tileAt(float x, float y)
{
	const int tx = (int)std::floor((x + WorldHalf) / TileSize), ty = (int)std::floor((y + WorldHalf) / TileSize);
	return tx < 0 || ty < 0 || tx >= GridTiles || ty >= GridTiles ? -1 : ty * GridTiles + tx;
}
void tileCentre(int tile, float& x, float& y)
{
	x = (tile % GridTiles + 0.5f) * TileSize - WorldHalf;
	y = (tile / GridTiles + 0.5f) * TileSize - WorldHalf;
}
std::vector<int> tilesForSale(const Sim& sim)
{
	std::vector<int> out;
	for (int i = 0; i < GridTiles * GridTiles; i++) if (sim.canBuyTile(i % GridTiles, i / GridTiles)) out.push_back(i);
	return out;
}

std::vector<Loop> estateOutline(const Sim& sim)
{
	// Directions: 0 +x, 1 +y, 2 -x, 3 -y. An edge starts at a corner and has your land on the side of direction d + 1.
	constexpr int N = GridTiles + 1;
	const int stepX[] = {1, 0, -1, 0}, stepY[] = {0, 1, 0, -1};
	auto edge = [&](int cx, int cy, int d)
	{
		// The two tiles beside the edge that leaves corner (cx, cy) in direction d.
		static const int in[4][2] = {{0, 0}, {-1, 0}, {-1, -1}, {0, -1}}, out[4][2] = {{0, -1}, {0, 0}, {-1, 0}, {-1, -1}};
		return sim.owned(cx + in[d][0], cy + in[d][1]) && !sim.owned(cx + out[d][0], cy + out[d][1]);
	};
	std::vector<uint8_t> used(N * N * 4, 0);
	std::vector<Loop> loops;
	for (int start = 0; start < N * N * 4; start++)
	{
		int cx = start / 4 % N, cy = start / 4 / N, d = start % 4;
		if (used[start] || !edge(cx, cy, d)) continue;
		// Begin at a corner of the shape, not halfway along a side.
		if (edge(cx - stepX[d], cy - stepY[d], d)) continue;
		Loop loop;
		int last = -1;
		while (!used[(cy * N + cx) * 4 + d])
		{
			used[(cy * N + cx) * 4 + d] = 1;
			if (d != last) { loop.xy.push_back(cx * TileSize - WorldHalf); loop.xy.push_back(cy * TileSize - WorldHalf); last = d; }
			cx += stepX[d]; cy += stepY[d];
			// Turn towards your own land first, so tiles that only touch at a corner get their own loop.
			for (int turn : {1, 0, 3}) if (edge(cx, cy, (d + turn) % 4)) { d = (d + turn) % 4; break; }
		}
		loops.push_back(loop);
	}
	return loops;
}

ViewLimits estateLimits(const Sim& sim, float margin)
{
	ViewLimits l;
	l.minX = l.minY = WorldHalf; l.maxX = l.maxY = -WorldHalf;
	for (int i = 0; i < GridTiles * GridTiles; i++)
	{
		if (!sim.tiles[i]) continue;
		float x, y;
		tileCentre(i, x, y);
		l.minX = std::fmin(l.minX, x - TileSize / 2); l.maxX = std::fmax(l.maxX, x + TileSize / 2);
		l.minY = std::fmin(l.minY, y - TileSize / 2); l.maxY = std::fmax(l.maxY, y + TileSize / 2);
	}
	l.minX -= margin; l.minY -= margin; l.maxX += margin; l.maxY += margin;
	l.farthest = std::fmin(std::fmax(l.maxX - l.minX, l.maxY - l.minY) * 1.75f, 800.f);
	return l;
}
}
