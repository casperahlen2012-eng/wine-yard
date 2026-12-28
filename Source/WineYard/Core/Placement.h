// What the cursor points at on the hexagon world, and where a new tile can go.
// Knows only positions, not the rules, so it is plain C++ and tested in Tests/view_test.cpp.
#pragma once
#include <vector>
#include "HexGrid.h"
#include "ViewRig.h"

namespace wy
{
/// The world as the mouse sees it.
struct Board
{
	struct Tile { hex::Cell cell; float height = 0; };   // height of what stands on it, in metres
	std::vector<Tile> tiles;                       // the same order as in the rules
	std::vector<hex::Point> people;
	int find(hex::Cell c) const;                   // index, or -1
};

enum class PickKind { None, Empty, Tile, Person };
struct Pick
{
	PickKind kind = PickKind::None;
	int index = -1;                                // in Board::tiles or Board::people
	hex::Cell cell;                                // also for Empty
	bool same(const Pick& o) const { return kind == o.kind && index == o.index && (kind != PickKind::Empty || cell == o.cell); }
};
/// `slack` in metres makes people easier to click from far away.
Pick pick(const Board& board, const Ray& ray, float slack = 0.4f);

/// Free cells that touch the estate: the places for a new tile.
std::vector<hex::Cell> openCells(const Board& board);
/// The cells from a to b, both included. Keeps a quick swipe over the fields without gaps.
std::vector<hex::Cell> cellsBetween(hex::Cell a, hex::Cell b);
/// Room for the camera: the estate plus a margin.
ViewLimits estateLimits(const Board& board, float margin = 14.f);
}
