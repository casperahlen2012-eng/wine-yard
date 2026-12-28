// Camera, picking, placement and estate outline. Build and run: Tests/run_view.sh
#include "../Source/WineYard/Core/HexGrid.h"
#include "../Source/WineYard/Core/Placement.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
using namespace wy;
#define EXPECT(c) do { if (!(c)) { std::printf("FAILED %s:%d  %s\n", __FILE__, __LINE__, #c); std::exit(1); } } while (0)
static bool close(float a, float b, float e) { return std::fabs(a - b) < e; }
static void run(ViewRig& r, float s, float dt = 1 / 60.f) { for (float t = 0; t < s; t += dt) r.update(dt); }

static void camera()
{
	ViewRig r;
	ViewLimits wide; wide.minX = wide.minY = -300; wide.maxX = wide.maxY = 300;
	r.setLimits(wide);
	for (float yaw : {0.f, 37.f, 90.f, 200.f})
	{
		r.jump(50, 0, 60, yaw);
		Vec3 hit;
		EXPECT(hitGround(r.rayAt(0, 0, 1.78f), hit));
		EXPECT(close(hit.x, 50, 2.0f) && close(hit.y, 0, 2.0f));
	}
	// Right on the screen is +y when looking along +x.
	r.jump(50, 0, 60, 0);
	Vec3 right, up;
	EXPECT(hitGround(r.rayAt(0.5f, 0, 1.78f), right) && right.y > 5);
	EXPECT(hitGround(r.rayAt(0, 0.5f, 1.78f), up) && up.x > 55);
	// Zooming keeps the ground under the cursor roughly in place during the whole movement.
	r.jump(50, 0, 120, 20);
	Vec3 a, b;
	EXPECT(hitGround(r.rayAt(0.6f, -0.3f, 1.78f), a));
	r.zoom(3, a.x, a.y);
	for (int i = 0; i < 90; i++) { r.update(1 / 60.f); EXPECT(hitGround(r.rayAt(0.6f, -0.3f, 1.78f), b)); EXPECT(std::hypot(a.x - b.x, a.y - b.y) < 4.f); }
	EXPECT(r.distance() < 80);
	// Limits hold, also while driving against them.
	for (int i = 0; i < 1200; i++) { r.drive(0, 1, 1 / 60.f, true); r.update(1 / 60.f); }
	EXPECT(r.focus().x <= 300.01f && r.focus().y <= 300.01f);
	r.zoom(100); run(r, 3); EXPECT(close(r.distance(), 14, 0.1f));
	r.zoom(-100); run(r, 3); EXPECT(close(r.distance(), 260, 3.f));
	// The result does not depend on the frame rate.
	ViewRig f = r, s = r;
	f.goTo(0, 0, 50); s.goTo(0, 0, 50);
	run(f, 0.5f, 1 / 120.f); run(s, 0.5f, 1 / 30.f);
	EXPECT(close(f.focus().x, s.focus().x, 4) && close(f.distance(), s.distance(), 4));
	r.jump(0, 0, 60, 10); r.turnStep(1); run(r, 3); EXPECT(close(r.yaw(), 60, 0.1f));
	r.turnStep(1); run(r, 3); EXPECT(close(r.yaw(), 120, 0.1f));
	r.turnStep(-1); run(r, 3); EXPECT(close(r.yaw(), 60, 0.1f));
	run(r, 2); EXPECT(r.settled());
	ViewRig room;
	room.setSwing(28); room.jump(0, 0, 25, 0);
	room.orbit(-90, 0); run(room, 2); EXPECT(close(room.yaw(), -28, 0.1f));
	room.turnStep(1); room.turnStep(1); room.turnStep(1); run(room, 2); EXPECT(close(room.yaw(), 28, 0.1f));
	// The camera stays above the ground, also tilted as low as it goes.
	r.jump(0, 0, 14, 0); r.orbit(0, -90); run(r, 2);
	EXPECT(r.camera().z > 3);
}

static void hexagons()
{
	using namespace wy::hex;
	for (int q = -9; q <= 9; q++) for (int r = -9; r <= 9; r++)
	{
		const Cell c{q, r};
		const Point m = centre(c);
		EXPECT(at(m.x, m.y) == c && close(edge(c, m.x, m.y), -Half, 0.001f));
		for (int side = 0; side < 6; side++)
		{
			const Cell n = neighbour(c, side);
			const Point o = centre(n);
			EXPECT(distance(c, n) == 1 && close(std::hypot(o.x - m.x, o.y - m.y), 2 * Half, 0.001f));
			// Halfway is the shared edge; just past it lies the neighbour. The angle runs clockwise.
			EXPECT(close(edge(c, (m.x + o.x) / 2, (m.y + o.y) / 2), 0, 0.001f));
			EXPECT(at(m.x + (o.x - m.x) * 0.52f, m.y + (o.y - m.y) * 0.52f) == n);
			EXPECT(close(std::atan2(o.y - m.y, o.x - m.x), std::remainder((30 + 60 * side) * 0.01745329f, 6.2831853f), 0.001f));
			EXPECT(neighbour(n, side + 3) == c);
		}
		// Every point belongs to the tile whose inside it is.
		for (float x = -11; x <= 11; x += 1.7f) for (float y = -10; y <= 10; y += 1.3f)
			if (edge(c, m.x + x, m.y + y) < -0.01f) EXPECT(at(m.x + x, m.y + y) == c);
	}
	// The sizes agreed with the landscape: x = 18 q, y = 20.785 (r + q / 2).
	EXPECT(close(centre({1, 0}).x, 18, 0.001f) && close(centre({1, 0}).y, 10.392f, 0.001f));
}

static Ray down(float x, float y) { return {{x, y, 200}, {0, 0, -1}}; }

static Board start()
{
	Board b;
	b.tiles = {{{0, 0}, 7}, {{1, 0}, 0}, {{0, 1}, 0}, {{-1, 1}, 0}};
	return b;
}

static void picking()
{
	Board b = start();
	EXPECT(pick(b, down(0, 0)).kind == PickKind::Tile && pick(b, down(0, 0)).index == 0);
	EXPECT(pick(b, down(18, 10)).index == 1);
	Pick p = pick(b, down(-18, -10));
	EXPECT(p.kind == PickKind::Empty && p.cell == (hex::Cell{-1, 0}));
	EXPECT(pick(b, {{0, 0, 50}, {0, 0, 1}}).kind == PickKind::None);
	// Looking along +x at the roof, over the house to the tile behind it: the house wins.
	const float n = std::sqrt(2.f);
	p = pick(b, {{-20, 0, 25}, {1 / n, 0, -1 / n}});
	EXPECT(p.kind == PickKind::Tile && p.index == 0);
	b.people = {{18, 14}};
	EXPECT(pick(b, down(18, 14)).kind == PickKind::Person);
	EXPECT(pick(b, down(18, 16)).kind == PickKind::Tile && pick(b, down(18, 16), 2.f).kind == PickKind::Person);
}

static void growing()
{
	Board b = start();
	std::vector<hex::Cell> open = openCells(b);
	for (hex::Cell c : open)
	{
		EXPECT(b.find(c) < 0);
		bool touches = false;
		for (int side = 0; side < 6; side++) touches |= b.find(hex::neighbour(c, side)) >= 0;
		EXPECT(touches);
	}
	EXPECT(open.size() == 10);
	b.tiles.resize(1);
	EXPECT(openCells(b).size() == 6);
	for (int q = -6; q <= 6; q++) for (int r = -6; r <= 6; r++)
	{
		const std::vector<hex::Cell> line = cellsBetween({1, -2}, {q, r});
		EXPECT(line.front() == (hex::Cell{1, -2}) && line.back() == (hex::Cell{q, r}));
		for (size_t i = 1; i < line.size(); i++) EXPECT(hex::distance(line[i - 1], line[i]) == 1);
	}
	const ViewLimits l = estateLimits(start(), 0);
	EXPECT(close(l.minX, -18, 0.1f) && close(l.maxX, 18, 0.1f) && l.farthest >= 110);
}

int main()
{
	camera(); hexagons(); picking(); growing();
	std::puts("view: all good");
}
