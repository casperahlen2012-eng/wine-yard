// Checks the hexagonal world.
#include "../Source/WineYard/Core/WineLand.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <set>
#include <string>
using namespace wy;
#define EXPECT(c) do { if (!(c)) { std::printf("FAILED %s:%d  %s\n", __FILE__, __LINE__, #c); std::exit(1); } } while (0)

int main(int argc, char**)
{
	for (float x = -170; x < 170; x += 1.7f) for (float y = -170; y < 170; y += 1.9f)
	{
		// The tile under a point is the one with the nearest middle.
		const Hex h = hexAt(x, y);
		float cx, cy;
		hexCentre(h, cx, cy);
		const float d = std::hypot(x - cx, y - cy);
		EXPECT(d <= HexRadius + 0.001f);
		for (int s = 0; s < 6; s++) { hexCentre(hexNeighbour(h, s), cx, cy); EXPECT(std::hypot(x - cx, y - cy) >= d - 0.001f); }
		EXPECT((shoreDistance(x, y) < 0.0001f) == isLand(h));
	}
	for (int s = 0; s < 6; s++)
	{
		float x, y;
		hexCentre(hexNeighbour({0, 0}, s), x, y);
		EXPECT(std::fabs(std::remainder(std::atan2(y, x) * 57.29578f - (30 + 60 * s), 360.f)) < 0.01f);
		EXPECT(std::fabs(std::hypot(x, y) - 2 * HexApothem) < 0.001f);
		EXPECT(hexNeighbour(hexNeighbour({3, -1}, s), (s + 3) % 6) == (Hex{3, -1}));
	}
	int land = 0;
	for (int i = 0; i < HexCount; i++)
	{
		const Hex h = hexFromIndex(i);
		if (hexIndex(h) < 0) continue;
		EXPECT(hexIndex(h) == i);
		land += isLand(h);
	}
	// The start tiles are land, and all land can be reached over land and bridges.
	EXPECT(isLand({0, 0}));
	for (int s = 0; s < 6; s++) EXPECT(isLand(hexNeighbour({0, 0}, s)));
	std::set<int> seen{hexIndex({0, 0})};
	std::vector<Hex> open{{0, 0}};
	while (!open.empty())
	{
		const Hex h = open.back(); open.pop_back();
		for (int i = 0; i < HexCount; i++)
		{
			const Hex n = hexFromIndex(i);
			if (hexIndex(n) == i && isLand(n) && hexLinked(h, n) && seen.insert(i).second) open.push_back(n);
		}
	}
	if (argc > 1) for (int r = -7; r <= 7; r++) { for (int k = 0; k < r + 7; k++) std::printf(" "); for (int q = -7; q <= 7; q++) std::printf("%c ", hexIndex({q, r}) < 0 ? ' ' : terrainAt({q, r}) == Terrain::Land ? (seen.count(hexIndex({q, r})) ? '#' : '?') : terrainAt({q, r}) == Terrain::River ? '~' : '.'); std::printf("\n"); }
	EXPECT((int)seen.size() == land);
	for (const Bridge& b : bridges()) EXPECT(terrainAt(b.over) == Terrain::River && isLand(b.from) && isLand(b.to));

	int things = 0;
	for (int i = 0; i < HexCount; i++) for (int k = 0; k < 4; k++)
	{
		const Hex h = hexFromIndex(i);
		if (hexIndex(h) < 0) continue;
		float cx, cy;
		hexCentre(h, cx, cy);
		const auto list = scenery(h, (Dress)k);
		if (!isLand(h) || k == 3) EXPECT(list.empty());
		for (const Scenery& s : list)
		{
			EXPECT(hexAt(s.x, s.y) == h);
			if (k == (int)Dress::Garden) EXPECT(std::hypot(s.x - cx, s.y - cy) > 6.9f);      // the building stands here
		}
		if (k == 0) things += (int)list.size();
	}
	int piers = 0;
	for (const Scenery& s : waterside()) { piers += s.prop == Prop::Pier; if (s.prop != Prop::Bridge && s.prop != Prop::Pier) EXPECT(!isLand(hexAt(s.x, s.y))); }
	EXPECT(piers > 2);
	// The coast is closed: every side with water has its wall. Four start tiles in a cluster share five sides.
	int walls = 0, wet = 0, paths = 0, ends = 0, fences = 0, gates = 0;
	for (const Piece& p : coast()) walls += std::string(p.mesh) == "SM_HexWall";
	for (int i = 0; i < HexCount; i++) if (hexIndex(hexFromIndex(i)) >= 0 && isLand(hexFromIndex(i))) for (int s = 0; s < 6; s++) wet += !isLand(hexNeighbour(hexFromIndex(i), s));
	EXPECT(walls == wet);
	const auto start = [](Hex h) { return h == Hex{0, 0} ? Dress::Garden : h == Hex{0, 1} || h == Hex{-1, 1} ? Dress::Field : h == Hex{-1, 0} ? Dress::Meadow : Dress::Wild; };
	for (const Piece& p : pathsAndFences(start)) { const std::string m = p.mesh; paths += m == "SM_HexPath"; ends += m == "SM_HexPathEnd"; fences += m == "SM_HexFence"; gates += m == "SM_HexFenceOpen"; }
	EXPECT(paths == 5 && ends == 8 && fences == 7 && gates == 5);
	std::printf("land ok, %d land tiles, %d things in the wild, %d piers\n", land, things, piers);
}
