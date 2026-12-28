#include "Placement.h"
#include <algorithm>

namespace wy
{
int Board::find(hex::Cell c) const
{
	for (size_t i = 0; i < tiles.size(); i++) if (tiles[i].cell == c) return (int)i;
	return -1;
}

/// Distance along the ray to an upright cylinder on the ground, or -1.
static float hitColumn(const Ray& r, float x, float y, float radius, float height)
{
	const float ox = r.from.x - x, oy = r.from.y - y;
	const float a = r.dir.x * r.dir.x + r.dir.y * r.dir.y, b = ox * r.dir.x + oy * r.dir.y, c = ox * ox + oy * oy - radius * radius;
	float enter = 0, leave = 1e9f;
	if (a < 1e-9f) { if (c > 0) return -1; }
	else
	{
		const float root = b * b - a * c;
		if (root < 0) return -1;
		enter = (-b - std::sqrt(root)) / a; leave = (-b + std::sqrt(root)) / a;
	}
	if (std::fabs(r.dir.z) < 1e-6f) { if (r.from.z < 0 || r.from.z > height) return -1; }
	else
	{
		const float t0 = -r.from.z / r.dir.z, t1 = (height - r.from.z) / r.dir.z;
		enter = std::fmax(enter, std::fmin(t0, t1)); leave = std::fmin(leave, std::fmax(t0, t1));
	}
	return enter <= leave && leave >= 0 ? std::fmax(enter, 0.f) : -1;
}

Pick pick(const Board& board, const Ray& ray, float slack)
{
	Pick best;
	float bestT = 1e9f;
	Vec3 ground;
	if (hitGround(ray, ground))
	{
		best.cell = hex::at(ground.x, ground.y);
		best.index = board.find(best.cell);
		best.kind = best.index >= 0 ? PickKind::Tile : PickKind::Empty;
		bestT = -ray.from.z / ray.dir.z;
	}
	for (size_t i = 0; i < board.tiles.size(); i++)
	{
		// A roof belongs to its own tile, also where it covers the one behind.
		const Board::Tile& tile = board.tiles[i];
		if (tile.height < 2.5f) continue;
		const hex::Point m = hex::centre(tile.cell);
		const float t = hitColumn(ray, m.x, m.y, 4.5f, tile.height);
		if (t >= 0 && t < bestT) { bestT = t; best = {PickKind::Tile, (int)i, tile.cell}; }
	}
	for (size_t i = 0; i < board.people.size(); i++)
	{
		const hex::Point p = board.people[i];
		const float t = hitColumn(ray, p.x, p.y, 0.35f + slack, 1.8f + slack);
		if (t >= 0 && t < bestT) { bestT = t; best = {PickKind::Person, (int)i, hex::at(p.x, p.y)}; }
	}
	return best;
}

std::vector<hex::Cell> openCells(const Board& board)
{
	std::vector<hex::Cell> out;
	for (const Board::Tile& tile : board.tiles) for (int side = 0; side < 6; side++)
	{
		const hex::Cell c = hex::neighbour(tile.cell, side);
		if (board.find(c) < 0 && std::find(out.begin(), out.end(), c) == out.end()) out.push_back(c);
	}
	return out;
}

std::vector<hex::Cell> cellsBetween(hex::Cell a, hex::Cell b)
{
	std::vector<hex::Cell> out{a};
	const hex::Point p = hex::centre(a), q = hex::centre(b);
	const int steps = hex::distance(a, b);
	for (int i = 1; i <= steps; i++)
	{
		// The tiny shift decides ties the same way every time.
		const float t = (float)i / (float)steps;
		const hex::Cell c = i == steps ? b : hex::at(p.x + (q.x - p.x) * t + 0.011f, p.y + (q.y - p.y) * t + 0.017f);
		if (c != out.back()) out.push_back(c);
	}
	return out;
}

ViewLimits estateLimits(const Board& board, float margin)
{
	ViewLimits l;
	if (board.tiles.empty()) return l;
	l.minX = l.minY = 1e9f; l.maxX = l.maxY = -1e9f;
	for (const Board::Tile& tile : board.tiles)
	{
		const hex::Point m = hex::centre(tile.cell);
		l.minX = std::fmin(l.minX, m.x); l.maxX = std::fmax(l.maxX, m.x);
		l.minY = std::fmin(l.minY, m.y); l.maxY = std::fmax(l.maxY, m.y);
	}
	const float size = std::fmax(l.maxX - l.minX, l.maxY - l.minY) + 2.f * hex::Radius;
	l.minX -= margin; l.minY -= margin; l.maxX += margin; l.maxY += margin;
	l.farthest = std::fmin(std::fmax(size * 2.4f, 110.f), 420.f);
	return l;
}
}
