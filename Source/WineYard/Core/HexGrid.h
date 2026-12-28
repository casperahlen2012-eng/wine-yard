// The hexagon world: where a tile lies and which tile lies under a point. Plain C++, tested in Tests/view_test.cpp.
// Cells use axial coordinates (q, r). Corners point to +x and -x; units are metres.
#pragma once
#include <cmath>
#include <cstdlib>

namespace wy::hex
{
constexpr float Radius = 12.f;                     // centre to corner
constexpr float Half = Radius * 0.8660254f;        // centre to the middle of a side

struct Cell
{
	int q = 0, r = 0;
	bool operator==(const Cell& o) const { return q == o.q && r == o.r; }
	bool operator!=(const Cell& o) const { return !(*this == o); }
};
struct Point { float x = 0, y = 0; };

inline Point centre(Cell c) { return {1.5f * Radius * (float)c.q, 2.f * Half * ((float)c.r + (float)c.q * 0.5f)}; }

inline Cell at(float x, float y)
{
	// Round in cube coordinates and correct the one that is furthest off.
	const float q = x / (1.5f * Radius), r = y / (2.f * Half) - q * 0.5f, s = -q - r;
	float a = std::round(q), b = std::round(r), c = std::round(s);
	const float da = std::fabs(a - q), db = std::fabs(b - r), dc = std::fabs(c - s);
	if (da > db && da > dc) a = -b - c;
	else if (db > dc) b = -a - c;
	return {(int)a, (int)b};
}

/// The six neighbours, clockwise from above, beginning with the side between the corners at 0 and 60 degrees.
inline Cell neighbour(Cell c, int side)
{
	static const int step[6][2] = {{1, 0}, {0, 1}, {-1, 1}, {-1, 0}, {0, -1}, {1, -1}};
	const int* s = step[((side % 6) + 6) % 6];
	return {c.q + s[0], c.r + s[1]};
}
inline int distance(Cell a, Cell b)
{
	const int q = a.q - b.q, r = a.r - b.r;
	return (std::abs(q) + std::abs(r) + std::abs(q + r)) / 2;
}

/// Distance in metres from the edge of a tile; negative inside.
inline float edge(Cell c, float x, float y)
{
	const Point m = centre(c);
	const float dx = std::fabs(x - m.x), dy = std::fabs(y - m.y);
	return std::fmax(dy, dx * 0.8660254f + dy * 0.5f) - Half;
}
}
