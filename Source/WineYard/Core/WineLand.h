// The hexagonal world: where the tiles lie, what is land, river or sea, and where the scenery stands.
// Plain C++17 without Unreal types, like the rest of Core. Units are metres and degrees.
//
// Tiles have corners towards +X and -X. A tile is found by (q, r). Side 0..5 faces 30, 90, 150, 210, 270 and
// 330 degrees, turning from +X towards +Y. Corner i lies at 60 * i degrees, between side i - 1 and side i.
#pragma once
#include <cstdint>
#include <functional>
#include <vector>

namespace wy
{
constexpr float HexRadius = 12.f;                  // middle to corner, and also the length of a side
constexpr float HexApothem = 10.3923f;             // middle to the middle of a side
constexpr float WaterLevel = -1.f;                 // the grass lies at 0
constexpr int LandRadius = 7;                      // tiles from the middle of the world to its rim

struct Hex
{
	int q = 0, r = 0;
	bool operator==(const Hex& o) const { return q == o.q && r == o.r; }
	bool operator!=(const Hex& o) const { return !(*this == o); }
};

void hexCentre(Hex h, float& x, float& y);
Hex hexAt(float x, float y);
Hex hexNeighbour(Hex h, int side);
int hexDistance(Hex a, Hex b);

/// All tiles of the world lie in one list. -1 is outside the world.
constexpr int HexSpan = 2 * LandRadius + 1, HexCount = HexSpan * HexSpan;
int hexIndex(Hex h);
Hex hexFromIndex(int i);

enum class Terrain : uint8_t { Sea, River, Land };
Terrain terrainAt(Hex h);
inline bool isLand(Hex h) { return terrainAt(h) == Terrain::Land; }

/// A bridge lies over one river tile. from and to are the land tiles on both sides, side points from the
/// river tile to `to`. It counts as a border between those two when land is bought.
struct Bridge { Hex over, from, to; int side; };
const std::vector<Bridge>& bridges();
/// Next to each other over land or over a bridge.
bool hexLinked(Hex a, Hex b);

/// Metres to the nearest land. Negative on land.
float shoreDistance(float x, float y);

/// Everything the landscape places. name() gives the mesh, made by Art/Blender/terrain/scenery.py.
enum class Prop : uint8_t
{
	PineA, PineB, TreeA, TreeB, Birch, Cypress, BushA, BushB, FlowersRed, FlowersWhite, FlowersBlue, Sunflowers, Lavender,
	GrassClump, RockA, RockB, Stump, Logs, Mushrooms, Pier, Posts, Boat, Bridge, Reeds, Lilies, Count
};
const char* name(Prop p);
struct Scenery { Prop prop; float x, y, z, yaw, scale; };

/// How a tile is dressed.
enum class Dress : uint8_t
{
	Wild,                                          // land that is not owned yet: wood and meadow
	Meadow,                                        // owned and empty: some trees and flowers, free in the middle
	Garden,                                        // around a building: only small things along the border
	Field                                          // a ploughed bed: flowers in the corners
};
std::vector<Scenery> scenery(Hex h, Dress dress);
/// Piers, boats, reeds, bridges and other things in and beside the water.
std::vector<Scenery> waterside();

/// Pieces of the tiles themselves, made by Art/Blender/terrain/hexes.py. The point is the middle of a tile.
struct Piece { const char* mesh; float x, y, yaw; int tile; };
/// Stone edges and beaches of the whole coast. Never changes.
std::vector<Piece> coast();
/// Pebble paths between owned tiles and the fences of the fields. Ask again when a tile changes.
std::vector<Piece> pathsAndFences(const std::function<Dress(Hex)>& dress);
}
