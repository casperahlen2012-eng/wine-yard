// Build and run: Tests/run_crew.sh. Workers and tractors in the world of hexagons.
#include "Crew/CrewStage.h"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <set>
using namespace wy;
#define EXPECT(c) do { if (!(c)) { std::printf("FAILED %s:%d  %s\n", __FILE__, __LINE__, #c); std::exit(1); } } while (0)

static uint32_t seed = 5;
static float rnd() { seed ^= seed << 13; seed ^= seed >> 17; seed ^= seed << 5; return (float)(seed & 0xFFFFFF) / 16777216.f; }

struct Writer
{
	std::string out; static constexpr bool reading = false; bool ok = true;
	void number(double v) { char b[40]; std::snprintf(b, sizeof b, "%.9g ", v); out += b; }
	template <class T> void operator()(T& v) { number((double)v); }
	void operator()(std::string& s) { number((double)s.size()); out += s; out += ' '; }
	template <class T> void enumeration(T& v) { number((double)(int)v); }
	size_t size(size_t n) { number((double)n); return n; }
};
struct Reader
{
	const char* p; const char* end; static constexpr bool reading = true; bool ok = true;
	double number() { if (!ok || p >= end) { ok = false; return 0; } char* next; const double v = std::strtod(p, &next); if (next == p) { ok = false; return 0; } p = next < end ? next + 1 : end; return v; }
	template <class T> void operator()(T& v) { v = (T)number(); }
	void operator()(bool& v) { v = number() != 0; }
	void operator()(std::string& s) { const size_t n = size(0); if (!ok || n > (size_t)(end - p)) { ok = false; return; } s.assign(p, n); p += n; if (p < end) p++; }
	template <class T> void enumeration(T& v) { v = (T)(int)number(); }
	size_t size(size_t) { const double n = number(); if (n < 0 || n > 100000) { ok = false; return 0; } return (size_t)n; }
};

static std::vector<Crew::Land> estate(int radius)
{
	std::vector<Crew::Land> l;
	for (int q = -radius; q <= radius; q++) for (int r = -radius; r <= radius; r++)
		if (std::abs(q + r) <= radius) l.push_back({q, r, !(q == 0 && r == 0) && !(q == 1 && r == 0)});
	return l;
}
static Crew make(int radius, int workers, int tractors, bool robot)
{
	Crew c;
	c.setLand(estate(radius));
	c.home = {0, 0, 0, true};
	if (tractors) c.garage = {1, 0, 2, true};
	const Spot s = c.home.front(8);
	c.people[0].x = s.x; c.people[0].y = s.y;
	c.rollCandidates(workers, 30, rnd);
	while (!c.candidates.empty()) EXPECT(c.hire(0));
	c.setVehicles(tractors, robot);
	return c;
}

// On a ridge of a field? Ridges run along X, 2.6 m apart, inside a circle of 9.2 m.
static bool onRidge(float x, float y)
{
	int q, r;
	hex::at(x, y, q, r);
	if ((q == 0 && r == 0) || (q == 1 && r == 0)) return false;
	const Spot c = hex::centre(q, r);
	const float dx = x - c.x, dy = y - c.y;
	if (std::hypot(dx, dy) > 9.2f) return false;
	const float ridge = dy / 2.6f - 0.5f;
	return std::fabs(ridge - std::round(ridge)) * 2.6f < 0.45f;
}
static bool inBuilding(float x, float y)
{
	return std::hypot(x, y) < 5.f || std::hypot(x - hex::centre(1, 0).x, y - hex::centre(1, 0).y) < 5.f;
}

static void hexagons()
{
	for (int q = -4; q <= 4; q++) for (int r = -4; r <= 4; r++)
	{
		const Spot c = hex::centre(q, r);
		for (int i = 0; i < 6; i++)
		{
			const Spot g = hex::gate(q, r, i);
			int a, b;
			hex::at(c.x + (g.x - c.x) * 0.98f, c.y + (g.y - c.y) * 0.98f, a, b);
			EXPECT(a == q && b == r && std::fabs(hex::depth(g.x, g.y)) < 0.01f);
		}
	}
	EXPECT(std::fabs(hex::depth(0, 0) - hex::Apothem) < 0.01f);
	// A place of work in the field is always inside the tile and never on a ridge.
	for (int a = 0; a < (int)Act::Press; a++) for (int t = 0; t < 5; t++) for (int s = -1; s <= 1; s += 2)
	{
		FieldPose last = fieldPose((Act)a, false, true, t, s, 0, 1.3f);
		for (float time = 0; time < 200; time += 0.05f)
		{
			const FieldPose p = fieldPose((Act)a, false, true, t, s, time, 1.3f);
			EXPECT(std::hypot(p.x - last.x, p.y - last.y) < 0.1f && hex::depth(p.x, p.y) > 0.5f && !onRidge(p.x + 36, p.y + hex::centre(2, 0).y));
			last = p;
		}
	}
}

static void working()
{
	for (int kind = 0; kind < 4; kind++)
	{
		Crew c = make(3, 5, kind, kind == 3);
		const std::vector<Crew::Land> land = estate(3);
		size_t orders = 0;
		for (const Crew::Land& l : land)
		{
			Work w;
			w.act = l.field ? (Act)(orders % 10) : Act::Press;
			w.q = l.q; w.r = l.r; w.vines = true; w.seconds = 12;
			w.tractor = kind && (w.act == Act::Clear || w.act == Act::Till || w.act == Act::Spray || w.act == Act::Fertilize);
			c.add(w);
			orders++;
		}
		int ridge = 0, walls = 0, off = 0, walked = 0;
		float robotWay = 0, time = 0;
		for (; time < 900 && !c.jobs.empty(); time += 0.05f)
		{
			const std::vector<Hired> before = c.people;
			const Hired robot = c.robot;
			c.advance(0.05f);
			std::set<int> used;
			for (size_t i = 0; i < c.people.size(); i++)
			{
				const Hired& w = c.people[i];
				const float d = std::hypot(w.x - before[i].x, w.y - before[i].y);
				EXPECT(std::isfinite(w.x) && std::isfinite(w.y) && d < 0.5f);          // nobody jumps
				walked += d > 0;
				ridge += onRidge(w.x, w.y);
				walls += inBuilding(w.x, w.y);
				int q, r;
				hex::at(w.x, w.y, q, r);
				off += hex::depth(w.x, w.y) > 0.2f && std::max({std::abs(q), std::abs(r), std::abs(q + r)}) > 3;
				if (w.vehicle >= 0) EXPECT(used.insert(w.vehicle).second && c.vehicles[w.vehicle].taken);
			}
			robotWay += std::hypot(c.robot.x - robot.x, c.robot.y - robot.y);
			EXPECT(std::hypot(c.robot.x - robot.x, c.robot.y - robot.y) < 0.5f);
		}
		std::printf("  %d tractors: %zu van %zu klussen in %.0f s, %d stappen, %d op de bedden, %d in gebouwen, %d buiten het land\n", kind, c.finished.size(), orders, time, walked, ridge, walls, off);
		EXPECT(c.jobs.empty() && c.finished.size() == orders && ridge == 0 && walls == 0 && off == 0);
		EXPECT((kind == 3) == (robotWay > 0));
		for (int i = 0; i < 3000; i++) c.advance(0.05f);                              // home again
		for (const Hired& w : c.people) EXPECT(!w.moving && !w.riding && std::hypot(w.x, w.y) < 12);
		for (const Vehicle& v : c.vehicles) EXPECT(v.driverless || !v.taken);
	}
}

static void staff()
{
	Crew c = make(2, 3, 1, false);
	EXPECT(c.people.size() == 4 && c.people[1].id > 0 && c.people[1].id != c.people[2].id && !c.fire(0));
	for (int i = 0; i < 4; i++) c.allow(i, Act::Clear, i == 2);
	Work w;
	w.act = Act::Clear; w.q = -1; w.r = 1;
	const int id = c.add(w);
	c.advance(0.1f);
	EXPECT(c.find(id)->worker == 2);
	EXPECT(c.fire(1) && c.find(id)->worker == 1 && c.people[1].job == id);   // the others move up
	EXPECT(c.fire(1) && c.find(id)->worker == -1);
	EXPECT(c.cancel(id) && !c.cancel(id));

	Hired& h = c.people[1];
	const float slow = c.speedOf(h, Act::Prune);
	h.practice[(int)Act::Prune] = 0;
	EXPECT(c.canTrain(1, Act::Prune));
	c.train(1, Act::Prune, 12);
	EXPECT(!c.canTrain(1, Act::Prune) && c.speedOf(h, Act::Prune) > slow * 0.9f);

	// A raise that is ignored makes unhappy, and in the end somebody leaves.
	h.skill = 1.3f; h.wage = 70; h.daysHere = 59;
	c.newDay(0, false);
	EXPECT(c.events.size() == 1 && c.events[0].type == CrewEvent::AsksRaise && h.asks > 70);
	for (int d = 0; d < 40; d++) c.newDay(0, false);
	const float sad = c.people[1].mood;
	c.raise(1);
	EXPECT(c.people[1].mood > sad && c.people[1].asks == 0);
	c.people[1].wage = 20;
	c.events.clear();
	for (int d = 0; d < 180; d++) c.newDay(0, true);
	EXPECT(c.people.size() == 1 && c.events.back().type == CrewEvent::Left);
}

static void machines()
{
	Crew c = make(1, 0, 0, false);
	Work w;
	w.act = Act::Bottle; w.machine = true; w.seconds = 7;
	c.add(w); c.add(w);
	for (int i = 0; i < 160; i++) c.advance(0.05f);
	EXPECT(c.finished.size() == 1 && c.people[0].job < 0);                  // one at a time, without anybody
	for (int i = 0; i < 140; i++) c.advance(0.05f);
	EXPECT(c.finished.size() == 2);
}

static void saving()
{
	Crew a = make(3, 4, 3, true);
	for (const Crew::Land& l : estate(3)) if (l.field) { Work w; w.act = (Act)((l.q + 3) % 8); w.q = l.q; w.r = l.r; w.tractor = w.act == Act::Till; a.add(w); }
	for (int i = 0; i < 700; i++) a.advance(0.05f);
	Writer out;
	a.io(out);
	Reader in{out.out.data(), out.out.data() + out.out.size()};
	Crew b;
	b.io(in);
	b.setLand(estate(3));
	EXPECT(in.ok);
	Writer again;
	b.io(again);
	EXPECT(again.out == out.out);
	a.finished.clear();
	for (int i = 0; i < 4000; i++) { a.advance(0.05f); b.advance(0.05f); }
	EXPECT(a.jobs.empty() && b.jobs.empty() && a.finished.size() == b.finished.size());
	int accepted = 0;
	for (size_t cut = 0; cut + 40 < out.out.size(); cut += 97) { Reader r{out.out.data(), out.out.data() + cut}; Crew d; d.io(r); accepted += r.ok; }
	EXPECT(accepted == 0);
}

static void stage()
{
	Crew c = make(3, 5, 3, true);
	CrewScene scene;
	scene.tasting = {-2, 1, 1, true};
	scene.pen = {2, -2, 0, true};
	scene.reputation = 60;
	std::vector<Crew::Land> land = estate(3);
	for (Crew::Land& l : land)
	{
		if ((l.q == -2 && l.r == 1) || (l.q == 2 && l.r == -2)) l.field = false;
		if (l.field) scene.fields.push_back({l.q, l.r, rnd()});
	}
	c.setLand(land);
	CrewStage st;
	std::set<int> clips;
	int kinds[(int)Creature::Count] = {}, jets[4] = {}, crates = 0, ridge = 0;
	bool gone = false;
	for (int n = 0; n < 12000; n++)
	{
		scene.sprinkled.clear();
		if (n % 800 < 160) scene.sprinkled.push_back(hex::centre(1, 1));
		if (c.jobs.size() < 8)
		{
			const Crew::Land l = land[(size_t)(rnd() * (float)land.size()) % land.size()];
			Work w;
			w.act = l.field ? (Act)((int)(rnd() * 10) % 10) : Act::Press;
			w.q = l.field ? l.q : 0; w.r = l.field ? l.r : 0; w.vines = true; w.seconds = 14;
			w.tractor = w.act == Act::Till || (w.act == Act::Spray && n % 2);
			if (!c.workOn(w.q, w.r)) c.add(w);
		}
		const std::vector<Figure> before = st.figures;
		c.advance(0.05f);
		c.finished.clear();
		st.update(c, scene, 0.05f, 1);
		std::set<int> keys;
		for (const Figure& f : st.figures)
		{
			EXPECT(std::isfinite(f.x) && std::isfinite(f.y) && std::isfinite(f.heading) && f.rate > 0 && f.rate < 2 && f.scale > 0 && f.scale < 1.1f);
			EXPECT(keys.insert(f.key).second);
			for (const Figure& b : before) if (b.key == f.key) EXPECT(std::hypot(b.x - f.x, b.y - f.y) < 0.6f);
			kinds[(int)f.kind]++;
			clips.insert((int)f.clip);
			if (f.kind != Creature::Worker) ridge += onRidge(f.x, f.y) && std::hypot(f.x + 36, f.y - hex::centre(-2, 1).y) > 12 && std::hypot(f.x - 36, f.y - hex::centre(2, -2).y) > 12;
		}
		gone |= st.figures.size() < before.size();
		for (const Jet& j : st.jets) jets[j.type]++;
		crates += (int)st.crates.size();
		for (size_t v = 0; v < st.machines.size(); v++) EXPECT(std::hypot(st.machines[v].x - c.vehicles[v].x, st.machines[v].y - c.vehicles[v].y) < 5.f);
	}
	std::printf("  beeld: %zu animaties, %d keer over een bed, %d kisten\n", clips.size(), ridge, crates);
	for (int k : kinds) EXPECT(k > 0);
	for (int j : jets) EXPECT(j > 0);
	EXPECT(clips.size() >= 18 && crates > 0 && gone && ridge == 0);
	// A paused game stands still.
	const std::vector<Figure> before = st.figures;
	st.update(c, scene, 0.05f, 0);
	EXPECT(before.size() == st.figures.size());
	for (size_t i = 0; i < before.size(); i++) EXPECT(before[i].x == st.figures[i].x && before[i].heading == st.figures[i].heading && before[i].scale == st.figures[i].scale && st.figures[i].rate == 0);
}

// The stage reads what it needs from a real game.
static void reading()
{
	Sim sim(3);
	for (Tile& t : sim.tiles) { t.owned = false; t.kind = Kind::None; }
	auto put = [&](int q, int r, Kind k, int turn = 0) { Tile& t = sim.tiles[Sim::index(q, r)]; t.owned = true; t.kind = k; t.turn = turn; return &t; };
	put(0, 0, Kind::House);
	put(1, 0, Kind::WaterTower);
	put(-1, 0, Kind::TastingRoom, 2);
	put(-1, 1, Kind::Sheep, 4);
	Tile* wet = put(2, 0, Kind::Field);
	wet->state = put(-3, 0, Kind::Field)->state = FieldState::Planted;
	wet->weeds = 0.4f;
	put(0, 1, Kind::Field)->state = FieldState::Tilled;
	sim.forecast.assign(1, Weather::Sunny);
	int spells = 0;
	for (int i = 0; i < 6; i++)
	{
		sim.day = 150 + i * WeatherDays;
		const CrewScene s = sceneOf(sim);
		EXPECT(s.fields.size() == 2 && s.tasting.exists && s.tasting.q == -1 && s.tasting.turn == 2 && s.pen.exists && s.pen.turn == 4 && !s.winter);
		EXPECT(s.sprinkled.size() <= 1);
		if (!s.sprinkled.empty()) { spells++; EXPECT(std::fabs(s.sprinkled[0].x - 36) < 0.01f); }
	}
	EXPECT(spells == 2);
	sim.forecast[0] = Weather::Rain;
	for (int i = 0; i < 3; i++) { sim.day += WeatherDays; EXPECT(sceneOf(sim).sprinkled.empty()); }
	sim.day = 5;
	EXPECT(sceneOf(sim).winter);
	// The honeycomb of the rules and that of the walkers are the same.
	for (int i = 0; i < TileCount; i++)
	{
		float x, y;
		Sim::centre(i, x, y);
		const Spot c = hex::centre(Sim::qOf(i), Sim::rOf(i));
		EXPECT(std::hypot(c.x - x, c.y - y) < 0.01f);
	}
}

int main()
{
	hexagons(); reading(); stage(); staff(); machines(); saving(); working();
	std::printf("werkers: alles goed\n");
}
