// What the world of a Sim looks like: coast, bridges, paths, fences, trees and flowers.
// Plain C++17 without Unreal types, like the rest of Core. Units are metres and degrees; yaw turns from +X towards +Y.
// Nothing here has a state of its own: the same Sim always gives the same lists.
#pragma once
#include "WineSim.h"

namespace wy
{
constexpr float HexApothem = 10.3923f;             // middle to the middle of a side
constexpr float WaterLevel = -1.f;                 // the grass lies at 0

/// Land and rocks; false for water and outside the world.
bool isLand(const Sim& sim, int tile);

/// A good place for a bridge: a river tile with land on two opposite sides. side points from the river tile to `to`.
struct Bridge { int over, from, to, side; };
std::vector<Bridge> bridges(const Sim& sim);

/// Metres from any point to the coast. Make one and ask it often.
class ShoreMap
{
public:
	explicit ShoreMap(const Sim& sim);
	/// Negative on land, at most 40.
	float distance(float x, float y) const;
private:
	struct Side { float ax, ay, bx, by; };
	std::vector<std::vector<Side>> close;          // by tile, all sides of the coast within three tiles
	std::vector<uint8_t> land;
};

/// Everything the landscape places. name() gives the mesh, made by Art/Blender/terrain/scenery.py.
enum class Prop : uint8_t
{
	PineA, PineB, TreeA, TreeB, Birch, Cypress, BushA, BushB, FlowersRed, FlowersWhite, FlowersBlue, Sunflowers, Lavender,
	GrassClump, RockA, RockB, Stump, Logs, Mushrooms, Pier, Posts, Boat, Bridge, Reeds, Lilies, Count
};
const char* name(Prop p);
struct Scenery { Prop prop; float x, y, z, yaw, scale; };


/// Trees, rocks and flowers of one tile. Wild land is full; owned tiles only have something small in the corners,
/// because the building, or the vines, need the space.
std::vector<Scenery> scenery(const Sim& sim, int tile);
/// Piers, boats, reeds, bridges and other things in and beside the water.
std::vector<Scenery> waterside(const Sim& sim);

/// Pieces of the tiles themselves, made by Art/Blender/terrain/hexes.py. The point is the middle of a tile.
struct Piece { const char* mesh; float x, y, yaw; int tile; };
/// Stone edges and beaches of the whole coast. Only changes with a new world.
std::vector<Piece> coast(const Sim& sim);
/// Pebble paths between owned tiles and the fences of the fields. Ask again when a tile changes.
std::vector<Piece> pathsAndFences(const Sim& sim);
}
