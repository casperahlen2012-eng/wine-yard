#include "WineLand.h"
#include <cmath>
#include <cstdlib>
#include <set>
#include <utility>

namespace wy
{
namespace
{
constexpr float Pi = 3.14159265f;

/// Small fixed random stream, so that scenery never moves between two visits.
struct Dice
{
	uint32_t s;
	explicit Dice(uint32_t seed) : s(seed * 2654435761u + 77u) { if (!s) s = 1; for (int i = 0; i < 4; i++) next(); }
	uint32_t next() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
	float in(float a, float b) { return a + (b - a) * (float)(next() % 10000u) / 9999.f; }
	int pick(int n) { return (int)(next() % (uint32_t)n); }
};

/// Tiles between two tiles.
int apart(int a, int b)
{
	const int q = Sim::qOf(a) - Sim::qOf(b), r = Sim::rOf(a) - Sim::rOf(b);
	return (std::abs(q) + std::abs(r) + std::abs(q + r)) / 2;
}
/// Water with land on several sides: a river or a narrow bay, where the sea has no waves.
bool nearRiver(const Sim& sim, int tile)
{
	int shores = 0;
	for (int s = 0; tile >= 0 && s < 6; s++) shores += isLand(sim, Sim::neighbour(tile, s));
	return shores > 2;
}
bool owned(const Sim& sim, int tile) { return tile >= 0 && sim.tiles[tile].owned; }
}

bool isLand(const Sim& sim, int tile) { return Sim::valid(tile) && sim.tiles[tile].ground != Ground::Water; }

std::vector<Bridge> bridges(const Sim& sim)
{
	std::vector<Bridge> out;
	const auto good = [&](int t) { return isLand(sim, t) && sim.tiles[t].ground == Ground::Land; };
	const int home = Sim::index(0, 0);
	// From the house outwards, so that the first bridge is the nearest one.
	for (int ring = 2; ring < WorldRadius; ring++) for (int i = 0; i < TileCount; i++)
	{
		if (!Sim::valid(i) || apart(i, home) != ring || isLand(sim, i)) continue;
		for (int s = 0; s < 3; s++)
		{
			const int a = Sim::neighbour(i, s), b = Sim::neighbour(i, s + 3);
			if (a < 0 || b < 0 || !good(a) || !good(b)) continue;
			// Both banks have to be banks of a river: water on either side of the bridge.
			if (isLand(sim, Sim::neighbour(i, s + 1)) && isLand(sim, Sim::neighbour(i, s + 2)) && isLand(sim, Sim::neighbour(i, (s + 4) % 6)) && isLand(sim, Sim::neighbour(i, (s + 5) % 6))) continue;
			bool room = true;
			for (const Bridge& o : out) room &= apart(o.over, i) > 3;
			if (!room) continue;
			const bool near = apart(b, home) < apart(a, home);
			out.push_back(near ? Bridge{i, b, a, s} : Bridge{i, a, b, s + 3});
			break;
		}
	}
	return out;
}

ShoreMap::ShoreMap(const Sim& sim) : close(TileCount), land(TileCount)
{
	for (int i = 0; i < TileCount; i++) land[i] = isLand(sim, i);
	for (int i = 0; i < TileCount; i++)
	{
		if (!land[i]) continue;
		for (int s = 0; s < 6; s++)
		{
			const int n = Sim::neighbour(i, s);
			if (n >= 0 && land[n]) continue;
			Side side;
			Sim::corner(i, s, side.ax, side.ay);
			Sim::corner(i, (s + 1) % 6, side.bx, side.by);
			for (int k = 0; k < TileCount; k++) if (Sim::valid(k) && apart(i, k) <= 3) close[k].push_back(side);
		}
	}
}

float ShoreMap::distance(float x, float y) const
{
	const int here = Sim::tileAt(x, y);
	if (here < 0) return 40.f;
	float best = 40.f;
	for (const Side& s : close[here])
	{
		const float ex = s.bx - s.ax, ey = s.by - s.ay;
		const float t = std::fmin(std::fmax(((x - s.ax) * ex + (y - s.ay) * ey) / (ex * ex + ey * ey), 0.f), 1.f);
		best = std::fmin(best, std::hypot(x - s.ax - ex * t, y - s.ay - ey * t));
	}
	return land[here] ? -best : best;
}

const char* name(Prop p)
{
	static const char* n[] = {"SM_PineA", "SM_PineB", "SM_RoundTreeA", "SM_RoundTreeB", "SM_Birch", "SM_CypressSmall", "SM_BushA", "SM_BushB",
		"SM_FlowersRed", "SM_FlowersWhite", "SM_FlowersBlue", "SM_Sunflowers", "SM_LavenderBed", "SM_GrassClump", "SM_CuteRockA", "SM_CuteRockB",
		"SM_Stump", "SM_LogPile", "SM_Mushrooms", "SM_Pier", "SM_MooringPosts", "SM_RowBoat", "SM_WoodBridge", "SM_ReedClump", "SM_WaterLilies"};
	static_assert(sizeof(n) / sizeof(n[0]) == (size_t)Prop::Count, "one mesh per prop");
	return n[(int)p];
}

std::vector<Scenery> scenery(const Sim& sim, int tile)
{
	std::vector<Scenery> out;
	if (!isLand(sim, tile)) return out;
	const Tile& t = sim.tiles[tile];
	float cx, cy;
	Sim::centre(tile, cx, cy);
	Dice d((uint32_t)tile * 2u + t.owned);
	const auto flowers = [&] { return (Prop)((int)Prop::FlowersRed + d.pick(3)); };
	if (t.owned)
	{
		for (int c = 0; c < 6; c++)
		{
			const int roll = d.pick(5);
			const float a = Pi / 3 * c + d.in(-0.04f, 0.04f), q = t.field() ? 10.05f : 10.15f, yaw = d.in(0, 360);
			if (roll > 2) continue;
			out.push_back({t.field() || roll == 0 ? Prop::GrassClump : roll == 1 ? flowers() : Prop::BushA, cx + q * std::cos(a), cy + q * std::sin(a), 0, yaw, roll == 0 ? 1.f : 0.62f});
		}
		return out;
	}

	// A spot is free when nothing bigger stands on it and it keeps clear of the sides, where paths come.
	const auto put = [&](Prop p, float x, float y, float room, float scale) {
		for (int s = 0; s < 6; s++)
		{
			const float a = Pi / 6 + Pi / 3 * s;
			if (x * std::cos(a) + y * std::sin(a) > HexApothem - 0.9f - room) return false;
		}
		for (const Scenery& o : out)
			if (std::hypot(o.x - cx - x, o.y - cy - y) < room + (o.prop <= Prop::Cypress ? 1.7f : 0.7f)) return false;
		out.push_back({p, cx + x, cy + y, 0, d.in(0, 360), scale * d.in(0.88f, 1.14f)});
		return true;
	};
	const auto scatter = [&](Prop p, int count, float from, float to, float room, float scale) {
		for (int tries = 0; count > 0 && tries < 60; tries++)
		{
			const float a = d.in(0, 2 * Pi), q = std::sqrt(d.in(from * from, to * to));
			if (put(p, q * std::cos(a), q * std::sin(a), room, scale)) count--;
		}
	};
	if (t.ground == Ground::Rock)                              // cannot be bought, so it has to look like it
	{
		scatter(Prop::RockA, 1, 0, 2, 2.6f, 2.5f); scatter(Prop::RockA, 3, 3, 8, 1.9f, 1.6f); scatter(Prop::RockB, 5, 2, 9, 0.8f, 1.3f);
		scatter(Prop::PineB, 2, 5, 9, 1.3f, 1); scatter(Prop::GrassClump, 6, 0, 10, 0.3f, 1);
		return out;
	}
	const int mood = d.pick(5);
	if (mood < 2)                                              // pine wood
	{
		scatter(Prop::PineA, 5 + d.pick(3), 0, 10, 1.5f, 1); scatter(Prop::PineB, 4 + d.pick(3), 0, 10, 1.3f, 1);
		scatter(Prop::Mushrooms, 2, 2, 9, 0.4f, 1); scatter(Prop::Stump, 1, 3, 9, 0.8f, 1);
	}
	else if (mood == 2)                                        // leafy wood
	{
		scatter(Prop::TreeA, 4 + d.pick(2), 0, 10, 1.7f, 1); scatter(Prop::TreeB, 3, 0, 10, 1.4f, 1); scatter(Prop::Birch, 3, 0, 10, 1.1f, 1);
		scatter(Prop::BushA, 3, 2, 10, 0.8f, 1); scatter(Prop::Logs, 1, 2, 8, 1.2f, 1);
	}
	else if (mood == 3)                                        // flower meadow
	{
		scatter(Prop::Birch, 2, 5, 9, 1.1f, 1); scatter(Prop::TreeB, 1, 5, 9, 1.4f, 1);
		for (int i = 0; i < 7; i++) scatter(flowers(), 1, 0, 9, 0.6f, 1);
		scatter(d.pick(2) ? Prop::Lavender : Prop::Sunflowers, 2, 1, 8, 0.7f, 1); scatter(Prop::BushB, 2, 3, 9, 0.8f, 1);
	}
	else                                                       // open wood with a dry corner
	{
		scatter(Prop::RockB, 3, 0, 9, 0.8f, 1); scatter(Prop::PineB, 2, 3, 9, 1.3f, 1); scatter(Prop::Cypress, 3, 2, 9, 0.8f, 1);
		scatter(Prop::TreeB, 1, 2, 9, 1.4f, 1); scatter(Prop::BushA, 2, 2, 9, 0.8f, 1); scatter(flowers(), 2, 2, 9, 0.6f, 1);
	}
	scatter(Prop::GrassClump, 9, 0, 10, 0.3f, 1);
	return out;
}

std::vector<Scenery> waterside(const Sim& sim)
{
	std::vector<Scenery> out;
	const std::vector<Bridge> crossings = bridges(sim);
	for (const Bridge& b : crossings)
	{
		float x, y;
		Sim::centre(b.over, x, y);
		out.push_back({Prop::Bridge, x, y, 0, 30.f + 60.f * b.side, 1});
	}
	for (int i = 0; i < TileCount; i++)
	{
		if (!isLand(sim, i)) continue;
		float cx, cy;
		Sim::centre(i, cx, cy);
		Dice d((uint32_t)i + 5000u);
		for (int s = 0; s < 6; s++)
		{
			const int n = Sim::neighbour(i, s);
			const int roll = d.pick(12);
			const float t = d.in(-3.5f, 3.5f), far = d.in(0, 1), scale = d.in(0.9f, 1.1f), turn = d.in(-25, 25);
			bool bridge = false;
			for (const Bridge& b : crossings) bridge |= b.over == n;
			if (isLand(sim, n) || bridge) continue;
			const float yaw = 30.f + 60.f * s, a = yaw * Pi / 180.f, nx = std::cos(a), ny = std::sin(a);
			const auto put = [&](Prop p, float outwards, float along, float z, float yw) {
				out.push_back({p, cx + nx * (HexApothem + outwards) - ny * along, cy + ny * (HexApothem + outwards) + nx * along, z, yw, scale});
			};
			const bool river = nearRiver(sim, n);
			if (roll == 0) { put(Prop::Pier, 0.f, t * 0.5f, 0, yaw); out.back().scale = 1; if (far > 0.4f) put(Prop::Boat, 5.6f, t * 0.5f + 2.6f, WaterLevel, yaw + turn); }
			else if (roll < 3) put(Prop::Posts, 3.6f + far, t, WaterLevel, yaw + turn * 5);
			else if (roll < 6) put(Prop::RockB, 1.8f + 1.6f * far, t, WaterLevel + 0.05f, turn * 7);
			else if (roll < 8 && river) { put(Prop::Reeds, 2.7f, t, WaterLevel - 0.2f, turn * 7); put(Prop::Reeds, 3.1f, t + 1.4f, WaterLevel - 0.25f, turn * 3); }
			else if (roll == 8 && river) put(Prop::Lilies, 5.2f, t, WaterLevel, turn * 7);
		}
	}
	return out;
}

namespace
{
/// The corner of a tile as whole numbers, equal for all three tiles that meet there.
std::pair<int, int> cornerKey(float x, float y, int corner)
{
	const float a = Pi / 3 * corner;
	return {(int)std::lround((x + HexRadius * std::cos(a)) * 2), (int)std::lround((y + HexRadius * std::sin(a)) * 2)};
}
}

std::vector<Piece> coast(const Sim& sim)
{
	std::vector<Piece> out;
	std::set<std::pair<int, int>> done;
	for (int i = 0; i < TileCount; i++)
	{
		if (!isLand(sim, i)) continue;
		float x, y;
		Sim::centre(i, x, y);
		for (int s = 0; s < 6; s++)
		{
			const bool water = !isLand(sim, Sim::neighbour(i, s)), before = !isLand(sim, Sim::neighbour(i, (s + 5) % 6));
			if (water) { out.push_back({"SM_HexWall", x, y, 30.f + 60 * s, i}); out.push_back({"SM_HexBeach", x, y, 30.f + 60 * s, i}); }
			if (water && before) out.push_back({"SM_HexBeachCorner", x, y, 60.f * s, i});
			if ((water || before) && done.insert(cornerKey(x, y, s)).second) out.push_back({"SM_HexWallCorner", x, y, 60.f * s, i});
		}
	}
	return out;
}

std::vector<Piece> pathsAndFences(const Sim& sim)
{
	std::vector<Piece> out;
	std::set<std::pair<int, int>> done;
	for (int i = 0; i < TileCount; i++)
	{
		if (!owned(sim, i)) continue;
		float x, y;
		Sim::centre(i, x, y);
		for (int s = 0; s < 6; s++)
		{
			const bool shared = owned(sim, Sim::neighbour(i, s));
			if (shared && s < 3) out.push_back({"SM_HexPath", x, y, 30.f + 60 * s, i});
			if (shared) for (int c : {s, (s + 1) % 6}) if (done.insert(cornerKey(x, y, c)).second) out.push_back({"SM_HexPathEnd", x, y, 60.f * c, i});
			// People walk over the edges and enter a field halfway any side, so every fence has an opening there.
			if (sim.tiles[i].field()) out.push_back({"SM_HexFence", x, y, 30.f + 60 * s, i});
		}
	}
	return out;
}
}
