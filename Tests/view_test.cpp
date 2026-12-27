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
	r.jump(0, 0, 60, 10); r.turnStep(1); run(r, 3); EXPECT(close(r.yaw(), 45, 0.1f));
	r.turnStep(1); run(r, 3); EXPECT(close(r.yaw(), 90, 0.1f));
	r.turnStep(-1); run(r, 3); EXPECT(close(r.yaw(), 45, 0.1f));
	run(r, 2); EXPECT(r.settled());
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

static void picking()
{
	Sim s(1);
	EXPECT(pick(s, down(62, 0)).kind == PickKind::House);
	EXPECT(pick(s, down(42, -29)).kind == PickKind::Barn);
	Pick p = pick(s, down(-50, 50));
	EXPECT(p.kind == PickKind::Plot && p.index == Sim::plotAt(-50, 50));
	p = pick(s, down(150, 50));
	EXPECT(p.kind == PickKind::TileForSale && p.index == 3 * GridTiles + 4);
	EXPECT(pick(s, down(150, 150)).kind == PickKind::Outside);
	EXPECT(pick(s, down(s.workers[0].x, s.workers[0].y)).kind == PickKind::Worker);
	EXPECT(pick(s, down(13, 30)).kind == PickKind::Plot);
	s.money = 1e6f; s.build(Building::TastingRoom);
	p = pick(s, down(13, 30));
	EXPECT(p.kind == PickKind::Building && p.index == (int)Building::TastingRoom);
	EXPECT(pick(s, {{0, 0, 50}, {0, 0, 1}}).kind == PickKind::None);
}

static void placing()
{
	Site snapped = snapSite(Building::WaterTower, 19.6f, 0.2f, -1);
	EXPECT(snapped.turn == 3 && Sim::plotsUnder(Sim::footprintAt(Building::WaterTower, snapped)).size() == 1);
	Sim s(1);
	s.money = 1e6f;
	for (int i = 0; i < (int)s.plots.size(); i++) if (s.plots[i].state == PlotState::Overgrown) s.plots[i].state = PlotState::Cleared;
	// Snapped buildings of every kind fit somewhere on flat open land, in every direction.
	for (int b = 0; b < (int)Building::Count; b++) for (int turn = 0; turn < 4; turn++)
	{
		snapped = snapSite((Building)b, -30, 10, turn);
		EXPECT(s.canBuildAt((Building)b, snapped.x, snapped.y, snapped.turn).empty());
	}
	EXPECT(s.buildAt(Building::TankHall, -30, 10, 1).empty());
	EXPECT(pick(s, down(-30, 18)).kind == PickKind::Building);      // 9 m half length now lies along y
	EXPECT(pick(s, down(-22, 10)).kind == PickKind::Plot);
}

static void brushing()
{
	EXPECT(plotsBetween(-95, -95, -55, -55).size() == 9);
	EXPECT(plotsBetween(-55, -55, -95, -95)[0] == Sim::plotAt(-55, -55));
	Sim s(1);
	Brush b = applyOrder(s, Task::Clear, plotsBetween(-95, 5, -45, 25));
	EXPECT(b.doable.size() == 6 && s.jobs.size() == 6);
	EXPECT(applyOrder(s, Task::Clear, plotsBetween(-95, 5, -45, 25)).doable.empty());
	for (float x = -90; x < 0; x += 20) s.plots[Sim::plotAt(x, 90)].state = PlotState::Tilled;
	b = previewOrder(s, Task::Plant, plotsBetween(-90, 90, -10, 90), Variety::Merlot);
	EXPECT(b.doable.size() == 5 && b.cost == 200);
	s.money = 90;
	b = applyOrder(s, Task::Plant, plotsBetween(-90, 90, -10, 90), Variety::Merlot);
	EXPECT(b.doable.size() == 2 && b.refused.size() == 3 && close(s.money, 10, 0.01f));
	EXPECT(b.doable[0] == Sim::plotAt(-90, 90));
	EXPECT(!previewDrip(s, plotsBetween(30, -50, 30, -90)).why.empty());
	s.buildings[(int)Building::WaterTower] = 1; s.money = 300;
	b = applyDrip(s, plotsBetween(30, -50, 30, -90));
	EXPECT(b.doable.size() == 2 && close(s.money, 20, 0.01f) && s.plots[Sim::plotAt(30, -50)].drip);
}

static float area(const Loop& l)
{
	float a = 0;
	const size_t n = l.xy.size();
	for (size_t i = 0; i < n; i += 2) a += l.xy[i] * l.xy[(i + 3) % n] - l.xy[(i + 2) % n] * l.xy[i + 1];
	return a / 2;
}

static void tiles()
{
	Sim s(1);
	EXPECT(tilesForSale(s).size() == 8);
	auto loops = estateOutline(s);
	EXPECT(loops.size() == 1 && loops[0].xy.size() == 8 && close(area(loops[0]), 40000, 1));
	s.money = 1e6f;
	EXPECT(s.buyTile(4, 2).empty());
	loops = estateOutline(s);
	EXPECT(loops.size() == 1 && loops[0].xy.size() == 12 && close(area(loops[0]), 50000, 1));
	EXPECT(close(estateLimits(s, 0).maxX, 200, 0.1f) && close(estateLimits(s, 0).minX, -100, 0.1f));
	// A ring with a hole, and a tile that touches only at a corner. The areas still add up.
	for (int seed = 1; seed < 400; seed++)
	{
		std::srand(seed);
		int n = 0;
		for (auto& t : s.tiles) n += t = std::rand() % 2;
		float sum = 0;
		for (const Loop& l : estateOutline(s)) sum += area(l);
		EXPECT(close(sum, n * 10000.f, 1));
	}
}

int main()
{
	camera(); hexagons(); picking(); placing(); brushing(); tiles();
	std::puts("view: all good");
}
