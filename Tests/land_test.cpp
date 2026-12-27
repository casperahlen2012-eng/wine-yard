// Checks the look of the world: coast, bridges, scenery, paths and fences.
#include "../Source/WineYard/Core/WineLand.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
using namespace wy;
#define EXPECT(c) do { if (!(c)) { std::printf("FAILED %s:%d  %s\n", __FILE__, __LINE__, #c); std::exit(1); } } while (0)

static void check(uint32_t seed)
{
	Sim sim(seed);
	const ShoreMap shore(sim);
	for (float x = -240; x < 240; x += 3.7f) for (float y = -240; y < 240; y += 3.1f)
	{
		EXPECT((shore.distance(x, y) < 0) == isLand(sim, Sim::tileAt(x, y)));
		EXPECT(std::fabs(shore.distance(x, y) - shore.distance(x + 0.1f, y)) < 0.11f || std::fabs(shore.distance(x, y)) > 25);
	}
	int land = 0, wet = 0, things = 0;
	for (int i = 0; i < TileCount; i++)
	{
		const auto list = scenery(sim, i);
		if (!isLand(sim, i)) { EXPECT(list.empty()); continue; }
		land++;
		for (int s = 0; s < 6; s++) wet += !isLand(sim, Sim::neighbour(i, s));
		float cx, cy;
		Sim::centre(i, cx, cy);
		for (const Scenery& c : list)
		{
			EXPECT(Sim::tileAt(c.x, c.y) == i);
			if (sim.tiles[i].owned) EXPECT(std::hypot(c.x - cx, c.y - cy) > 9.7f);      // room for the building
		}
		things += (int)list.size();
	}
	std::map<std::string, int> n;
	for (const Piece& p : coast(sim)) n[p.mesh]++;
	EXPECT(n["SM_HexWall"] == wet && n["SM_HexBeach"] == wet);
	// The four start tiles share five sides.
	int shared = 0, alone = 0, open = 0;
	for (int i = 0; i < TileCount; i++) if (Sim::valid(i) && sim.tiles[i].owned) for (int s = 0; s < 6; s++)
	{
		const int o = Sim::neighbour(i, s);
		const bool both = o >= 0 && sim.tiles[o].owned;
		shared += both;
		if (sim.tiles[i].field()) (both ? open : alone)++;
	}
	for (const Piece& p : pathsAndFences(sim)) n[p.mesh]++;
	EXPECT(n["SM_HexPath"] * 2 == shared && n["SM_HexFence"] == alone && n["SM_HexFenceOpen"] == open && n["SM_HexPathEnd"] > n["SM_HexPath"]);

	const auto over = bridges(sim);
	EXPECT(!over.empty());
	for (const Bridge& b : over)
	{
		EXPECT(!isLand(sim, b.over) && isLand(sim, b.from) && isLand(sim, b.to));
		EXPECT(Sim::neighbour(b.over, b.side) == b.to && Sim::neighbour(b.over, (b.side + 3) % 6) == b.from);
	}
	for (const Scenery& s : waterside(sim)) if (s.prop != Prop::Bridge && s.prop != Prop::Pier) EXPECT(!isLand(sim, Sim::tileAt(s.x, s.y)));
	std::printf("world %u: %d land tiles, %d things, %d bridges, %d sides on the water\n", seed, land, things, (int)over.size(), wet);
}

int main()
{
	for (uint32_t seed = 1; seed <= 8; seed++) check(seed);
	std::printf("land ok\n");
}
