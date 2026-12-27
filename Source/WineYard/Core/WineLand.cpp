#include "WineLand.h"
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <set>
#include <utility>

namespace wy
{
namespace
{
constexpr float Pi = 3.14159265f;
constexpr int DQ[] = {1, 0, -1, -1, 0, 1}, DR[] = {0, 1, 1, 0, -1, -1};

/// Small fixed random stream, so that scenery never moves between two visits.
struct Dice
{
	uint32_t s;
	explicit Dice(uint32_t seed) : s(seed * 2654435761u + 77u) { if (!s) s = 1; for (int i = 0; i < 4; i++) next(); }
	uint32_t next() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
	float in(float a, float b) { return a + (b - a) * (float)(next() % 10000u) / 9999.f; }
	int pick(int n) { return (int)(next() % (uint32_t)n); }
};

// The river, from the northern sea to the southern sea, east of the home island.
constexpr Hex River[] = {{6, -7}, {5, -6}, {4, -5}, {4, -4}, {3, -3}, {3, -2}, {2, -1}, {2, 0}, {2, 1}, {1, 2}, {1, 3}, {0, 4}, {0, 5}, {-1, 6}, {-1, 7}};
// A side arm to the west.
constexpr Hex Arm[] = {{0, -3}, {1, -3}, {2, -3}, {-1, -2}, {-2, -2}, {-3, -2}, {-4, -1}, {-5, -1}, {-6, 0}, {-7, 0}};
// Bays that eat into the coast.
constexpr Hex Bays[] = {{6, 0}, {5, 1}, {6, -1}, {-6, 6}, {-5, 5}, {-6, 5}, {-2, -4}, {-3, -3}, {3, 3}, {4, 2}, {0, -6}, {-4, 0}, {0, 6}, {5, -1}, {-4, -2}};

template <size_t N> bool contains(const Hex (&list)[N], Hex h)
{
	return std::find(std::begin(list), std::end(list), h) != std::end(list);
}
}

void hexCentre(Hex h, float& x, float& y)
{
	x = 1.5f * HexRadius * h.q;
	y = 2.f * HexApothem * (h.r + h.q * 0.5f);
}

Hex hexAt(float x, float y)
{
	const float q = x / (1.5f * HexRadius), r = y / (2.f * HexApothem) - q * 0.5f, s = -q - r;
	float a = std::round(q), b = std::round(r);
	const float c = std::round(s), da = std::fabs(a - q), db = std::fabs(b - r), dc = std::fabs(c - s);
	if (da > db && da > dc) a = -b - c;
	else if (db > dc) b = -a - c;
	return {(int)a, (int)b};
}

Hex hexNeighbour(Hex h, int side) { return {h.q + DQ[side], h.r + DR[side]}; }
int hexDistance(Hex a, Hex b)
{
	const int q = a.q - b.q, r = a.r - b.r;
	return (std::abs(q) + std::abs(r) + std::abs(q + r)) / 2;
}
int hexIndex(Hex h)
{
	return hexDistance(h, {0, 0}) > LandRadius ? -1 : (h.r + LandRadius) * HexSpan + h.q + LandRadius;
}
Hex hexFromIndex(int i) { return {i % HexSpan - LandRadius, i / HexSpan - LandRadius}; }

Terrain terrainAt(Hex h)
{
	const int d = hexDistance(h, {0, 0});
	if (d > LandRadius) return Terrain::Sea;
	if (contains(River, h) || contains(Arm, h)) return d == LandRadius ? Terrain::Sea : Terrain::River;
	return d == LandRadius || contains(Bays, h) ? Terrain::Sea : Terrain::Land;
}

const std::vector<Bridge>& bridges()
{
	static const std::vector<Bridge> list = [] {
		std::vector<Bridge> out;
		const struct { Hex over; int side; } where[] = {{{2, 0}, 0}, {{1, 3}, 0}, {{4, -4}, 0}, {{-1, -2}, 4}};
		for (const auto& w : where) out.push_back({w.over, hexNeighbour(w.over, (w.side + 3) % 6), hexNeighbour(w.over, w.side), w.side});
		return out;
	}();
	return list;
}

bool hexLinked(Hex a, Hex b)
{
	if (hexDistance(a, b) == 1) return true;
	for (const Bridge& g : bridges()) if ((g.from == a && g.to == b) || (g.from == b && g.to == a)) return true;
	return false;
}

float shoreDistance(float x, float y)
{
	const Hex here = hexAt(x, y);
	float best = 40.f;
	const bool inside = isLand(here);
	for (int dq = -2; dq <= 2; dq++) for (int dr = -2; dr <= 2; dr++)
	{
		const Hex h{here.q + dq, here.r + dr};
		if (hexDistance(h, here) > 2 || !isLand(h)) continue;
		float cx, cy;
		hexCentre(h, cx, cy);
		for (int s = 0; s < 6; s++)
		{
			if (isLand(hexNeighbour(h, s))) continue;
			const float a = Pi / 3 * s, b = a + Pi / 3;
			const float ax = cx + HexRadius * std::cos(a), ay = cy + HexRadius * std::sin(a);
			const float ex = cx + HexRadius * std::cos(b) - ax, ey = cy + HexRadius * std::sin(b) - ay;
			const float t = std::fmin(std::fmax(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0.f), 1.f);
			best = std::fmin(best, std::hypot(x - ax - ex * t, y - ay - ey * t));
		}
	}
	return inside ? -best : best;
}

const char* name(Prop p)
{
	static const char* n[] = {"SM_PineA", "SM_PineB", "SM_RoundTreeA", "SM_RoundTreeB", "SM_Birch", "SM_CypressSmall", "SM_BushA", "SM_BushB",
		"SM_FlowersRed", "SM_FlowersWhite", "SM_FlowersBlue", "SM_Sunflowers", "SM_LavenderBed", "SM_GrassClump", "SM_CuteRockA", "SM_CuteRockB",
		"SM_Stump", "SM_LogPile", "SM_Mushrooms", "SM_Pier", "SM_MooringPosts", "SM_RowBoat", "SM_WoodBridge", "SM_ReedClump", "SM_WaterLilies"};
	static_assert(sizeof(n) / sizeof(n[0]) == (size_t)Prop::Count, "one mesh per prop");
	return n[(int)p];
}

std::vector<Scenery> scenery(Hex h, Dress dress)
{
	std::vector<Scenery> out;
	if (!isLand(h)) return out;
	float cx, cy;
	hexCentre(h, cx, cy);
	Dice d((uint32_t)(hexIndex(h) * 4 + (int)dress + 1));
	// A spot is free when nothing bigger stands on it and it keeps clear of the path along the sides.
	const auto put = [&](Prop p, float x, float y, float room, float scale) {
		const Hex at = hexAt(cx + x, cy + y);
		if (at != h) return false;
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
	const auto flowers = [&] { return (Prop)((int)Prop::FlowersRed + d.pick(3)); };

	if (dress == Dress::Wild)
	{
		const int mood = d.pick(5);
		if (mood < 2)                                          // pine wood
		{
			scatter(Prop::PineA, 5 + d.pick(3), 0, 10, 1.5f, 1); scatter(Prop::PineB, 4 + d.pick(3), 0, 10, 1.3f, 1);
			scatter(Prop::Mushrooms, 2, 2, 9, 0.4f, 1); scatter(Prop::Stump, 1, 3, 9, 0.8f, 1);
		}
		else if (mood == 2)                                    // leafy wood
		{
			scatter(Prop::TreeA, 4 + d.pick(2), 0, 10, 1.7f, 1); scatter(Prop::TreeB, 3, 0, 10, 1.4f, 1); scatter(Prop::Birch, 3, 0, 10, 1.1f, 1);
			scatter(Prop::BushA, 3, 2, 10, 0.8f, 1); scatter(Prop::Logs, 1, 2, 8, 1.2f, 1);
		}
		else if (mood == 3)                                    // flower meadow
		{
			scatter(Prop::Birch, 2, 5, 9, 1.1f, 1); scatter(Prop::TreeB, 1, 5, 9, 1.4f, 1);
			for (int i = 0; i < 7; i++) scatter(flowers(), 1, 0, 9, 0.6f, 1);
			scatter(Prop::BushB, 2, 3, 9, 0.8f, 1);
		}
		else                                                   // rocky corner
		{
			scatter(Prop::RockA, 2, 0, 7, 1.6f, 1.1f); scatter(Prop::RockB, 4, 0, 9, 0.8f, 1); scatter(Prop::PineB, 3, 3, 9, 1.3f, 1);
			scatter(Prop::BushA, 2, 2, 9, 0.8f, 1); scatter(flowers(), 2, 2, 9, 0.6f, 1);
		}
		scatter(Prop::GrassClump, 9, 0, 10, 0.3f, 1);
	}
	else if (dress == Dress::Meadow)
	{
		scatter(d.pick(2) ? Prop::TreeA : Prop::PineA, 1, 6, 8.5f, 1.5f, 1); scatter(d.pick(2) ? Prop::Birch : Prop::PineB, 1, 6, 8.5f, 1.2f, 1);
		scatter(flowers(), 3, 5, 9, 0.6f, 1); scatter(Prop::BushA, 1, 6, 9, 0.8f, 1); scatter(Prop::GrassClump, 9, 3, 10, 0.3f, 1);
	}
	else if (dress == Dress::Garden)
	{
		scatter(Prop::Cypress, 2, 7.6f, 9.6f, 0.7f, 1); scatter(d.pick(2) ? Prop::BushB : Prop::BushA, 2, 7.4f, 9.6f, 0.7f, 0.9f);
		scatter(flowers(), 3, 7.2f, 9.6f, 0.5f, 0.9f); scatter(d.pick(2) ? Prop::Lavender : Prop::Sunflowers, 2, 7.2f, 9.6f, 0.6f, 1);
		scatter(Prop::GrassClump, 6, 7, 10, 0.3f, 1);
	}
	return out;                                                // a field has no room for anything but its vines
}

std::vector<Scenery> waterside()
{
	std::vector<Scenery> out;
	for (const Bridge& b : bridges())
	{
		float x, y;
		hexCentre(b.over, x, y);
		out.push_back({Prop::Bridge, x, y, 0, 30.f + 60.f * b.side, 1});
	}
	for (int i = 0; i < HexCount; i++)
	{
		const Hex h = hexFromIndex(i);
		if (hexIndex(h) < 0 || !isLand(h)) continue;
		float cx, cy;
		hexCentre(h, cx, cy);
		Dice d((uint32_t)i + 5000u);
		for (int s = 0; s < 6; s++)
		{
			const Hex n = hexNeighbour(h, s);
			const int roll = d.pick(12);
			const float t = d.in(-3.5f, 3.5f), far = d.in(0, 1), scale = d.in(0.9f, 1.1f), turn = d.in(-25, 25);
			bool bridge = false;
			for (const Bridge& b : bridges()) bridge |= b.over == n;
			if (isLand(n) || bridge) continue;
			const float yaw = 30.f + 60.f * s, a = yaw * Pi / 180.f, nx = std::cos(a), ny = std::sin(a);
			const auto put = [&](Prop p, float outwards, float along, float z, float yw) {
				out.push_back({p, cx + nx * (HexApothem + outwards) - ny * along, cy + ny * (HexApothem + outwards) + nx * along, z, yw, scale});
			};
			const bool river = terrainAt(n) == Terrain::River;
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

std::vector<Piece> coast()
{
	std::vector<Piece> out;
	std::set<std::pair<int, int>> done;
	for (int i = 0; i < HexCount; i++)
	{
		const Hex h = hexFromIndex(i);
		if (hexIndex(h) < 0 || !isLand(h)) continue;
		float x, y;
		hexCentre(h, x, y);
		for (int s = 0; s < 6; s++)
		{
			const bool water = !isLand(hexNeighbour(h, s)), before = !isLand(hexNeighbour(h, (s + 5) % 6));
			if (water) { out.push_back({"SM_HexWall", x, y, 30.f + 60 * s, i}); out.push_back({"SM_HexBeach", x, y, 30.f + 60 * s, i}); }
			if (water && before) out.push_back({"SM_HexBeachCorner", x, y, 60.f * s, i});
			if ((water || before) && done.insert(cornerKey(x, y, s)).second) out.push_back({"SM_HexWallCorner", x, y, 60.f * s, i});
		}
	}
	return out;
}

std::vector<Piece> pathsAndFences(const std::function<Dress(Hex)>& dress)
{
	std::vector<Piece> out;
	std::set<std::pair<int, int>> done;
	const auto mine = [&](Hex h) { return hexIndex(h) >= 0 && isLand(h) && dress(h) != Dress::Wild; };
	for (int i = 0; i < HexCount; i++)
	{
		const Hex h = hexFromIndex(i);
		if (hexIndex(h) < 0 || !mine(h)) continue;
		float x, y;
		hexCentre(h, x, y);
		for (int s = 0; s < 6; s++)
		{
			const bool shared = mine(hexNeighbour(h, s));
			if (shared && s < 3) out.push_back({"SM_HexPath", x, y, 30.f + 60 * s, i});
			if (shared) for (int c : {s, (s + 1) % 6}) if (done.insert(cornerKey(x, y, c)).second) out.push_back({"SM_HexPathEnd", x, y, 60.f * c, i});
			// People enter a field halfway a side, through the opening.
			if (dress(h) == Dress::Field) out.push_back({shared ? "SM_HexFenceOpen" : "SM_HexFence", x, y, 30.f + 60 * s, i});
		}
	}
	return out;
}
}
