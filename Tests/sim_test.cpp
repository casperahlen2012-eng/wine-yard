// Build and run: Tests/run.sh
#include "../Source/WineYard/Core/WineSim.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
using namespace wy;
#define EXPECT(c) do { if (!(c)) { std::printf("FAILED %s:%d  %s\n", __FILE__, __LINE__, #c); std::exit(1); } } while (0)

static void days(Sim& s, int n) { for (int target = s.day + n; s.day < target;) s.advance(0.25f); }
static void until(Sim& s, int dayOfYear) { do days(s, 1); while (s.dayOfYear() != dayOfYear); }

static void honeycomb()
{
	for (int i = 0; i < TileCount; i++) if (Sim::valid(i))
	{
		float x, y;
		Sim::centre(i, x, y);
		EXPECT(Sim::tileAt(x, y) == i);
		for (int c = 0; c < 6; c++) { float a, b; Sim::corner(i, c, a, b); EXPECT(Sim::tileAt(x + (a - x) * 0.95f, y + (b - y) * 0.95f) == i); }
		for (int s = 0; s < 6; s++)
		{
			const int n = Sim::neighbour(i, s);
			if (n < 0) continue;
			EXPECT(Sim::neighbour(n, (s + 3) % 6) == i);
			// Side s lies between corners s and s + 1.
			float ax, ay, bx, by, nx, ny;
			Sim::corner(i, s, ax, ay); Sim::corner(i, s + 1, bx, by); Sim::centre(n, nx, ny);
			EXPECT(std::hypot((x + nx) / 2 - (ax + bx) / 2, (y + ny) / 2 - (ay + by) / 2) < 0.01f);
		}
	}
	EXPECT(Sim::vinesPerField() > 25 && Sim::vinesPerField() < 50);
}

static void start()
{
	for (uint32_t seed = 1; seed < 40; seed++)
	{
		Sim s(seed);
		int owned = 0, free = 0;
		for (int i = 0; i < TileCount; i++) { owned += s.tiles[i].owned; free += Sim::valid(i) && !s.tiles[i].owned && s.tiles[i].ground == Ground::Land && s.besideEstate(i); }
		EXPECT(owned == 4 && free >= 5 && s.count(Kind::House) == 1 && s.money == 200 && s.month() == 2 && s.level() == 1);
	}
}

static void fields()
{
	Sim s(7);
	const int wild = Sim::index(-1, 1), house = Sim::index(0, 0);
	EXPECT(!s.order(Task::Till, wild).empty() && !s.order(Task::Clear, house).empty());
	EXPECT(s.order(Task::Clear, wild).empty() && !s.order(Task::Clear, wild).empty());
	days(s, 12); EXPECT(s.tiles[wild].state == FieldState::Cleared);
	EXPECT(s.order(Task::Till, wild).empty()); days(s, 12);
	EXPECT(!s.order(Task::Plant, wild, Variety::Cabernet).empty());       // needs level 5
	const float before = s.money;
	EXPECT(s.order(Task::Plant, wild, Variety::Merlot, true).empty() && std::fabs(before - s.money - 80) < 0.1f);
	EXPECT(s.cancel(wild).empty() && std::fabs(before - s.money) < 0.1f);
	EXPECT(s.order(Task::Plant, wild, Variety::Merlot, true).empty()); days(s, 12);
	EXPECT(s.tiles[wild].planted());
	EXPECT(!s.order(Task::Prune, wild).empty());
	EXPECT(!s.canPlace(Kind::TractorBarn, Sim::index(1, 0)).empty());     // level 10
	EXPECT(!s.canPlace(Kind::Field, Sim::index(6, 0)).empty());           // not beside the estate
}

// The calendar: no harvest before the grapes are ripe, a good one in September, and wine that needs its time.
static void wineYear()
{
	Sim s(11);
	const int old = Sim::index(-1, 0);
	EXPECT(s.order(Task::Weed, old).empty());
	until(s, 190);
	EXPECT(s.canOrder(Task::Harvest, old).find("september") != std::string::npos);
	while (s.tiles[old].ripeness < 1.f) days(s, 1);
	EXPECT(s.month() == 8);
	EXPECT(s.order(Task::Harvest, old).empty());
	while (s.grapes.empty()) days(s, 1);
	EXPECT(s.grapes[0].kg > 15);
	EXPECT(s.startWine(s.grapes[0].id).empty());
	EXPECT(s.wines.size() == 1 && s.wines[0].stage == Stage::Fermenting);
	EXPECT(!s.bottle(s.wines[0].id).empty());
	days(s, 15); EXPECT(s.wines[0].stage == Stage::ToPress);
	EXPECT(s.pressWine(s.wines[0].id).empty()); days(s, 10); EXPECT(s.wines[0].stage == Stage::Resting);
	days(s, 62); EXPECT(s.wines[0].stage == Stage::Ready);
	const float young = s.wines[0].quality;
	EXPECT(s.toBarrel(s.wines[0].id).empty()); days(s, 300);
	EXPECT(s.wines.back().stage == Stage::Barrel && s.wines.back().quality > young + 4 && s.wines.back().quality < 95);
	EXPECT(s.bottle(s.wines.back().id).empty()); days(s, 10);
	EXPECT(s.bottles.size() == 2);
}

static void moving()
{
	Sim s(5);
	int spot = -1;
	for (int d = 0; d < 6 && spot < 0; d++) { int n = Sim::neighbour(Sim::index(0, -1), d); if (s.canPlace(Kind::Field, n).empty()) spot = n; }
	EXPECT(spot >= 0 && s.place(Kind::Field, spot).empty());
	EXPECT(!s.move(Sim::index(0, 0), spot).empty());
	int other = -1;
	for (int i = 0; i < TileCount && other < 0; i++) if (Sim::valid(i) && i != spot && s.canPlace(Kind::Bees, i).empty() == false && s.tiles[i].ground == Ground::Land && !s.tiles[i].owned && s.besideEstate(i) && s.near(i, Kind::House)) other = i;
	EXPECT(other >= 0 && s.move(spot, other).empty() && s.tiles[other].kind == Kind::Field && !s.tiles[spot].owned);
}

static void saving()
{
	Sim a(3);
	a.order(Task::Weed, Sim::index(-1, 0));
	days(a, 300);
	Sim b(99);
	EXPECT(b.load(a.save()) && a.save() == b.save());
	days(a, 200); days(b, 200);
	EXPECT(std::fabs(a.money - b.money) < 1.f);
	const std::string text = a.save();
	for (size_t cut = 0; cut < text.size(); cut += 1499) EXPECT(!b.load(text.substr(0, cut)));
}

// A sensible but not brilliant player. Shows how fast the estate grows.
static void career(uint32_t seed, int years)
{
	Sim s(seed);
	int tenth = 0, shown = 0;
	std::printf("spel %u:", seed);
	for (int target = s.day + years * YearDays; s.day < target;)
	{
		s.advance(DaySeconds);
		s.notes.clear();
		if (!tenth && s.level() >= 10) tenth = s.day;
		EXPECT(std::isfinite(s.money) && s.money > -1500);
		const std::vector<Contract> offers = s.contracts; for (const Contract& c : offers) s.deliverContract(c.id);
		const std::vector<GrapeLot> grapes = s.grapes; for (const GrapeLot& g : grapes) s.startWine(g.id);
		const std::vector<WineLot> wines = s.wines;
		for (const WineLot& w : wines)
		{
			if (w.stage == Stage::ToPress) s.pressWine(w.id);
			if (w.stage == Stage::Ready && (s.money < 300 || !s.toBarrel(w.id).empty())) s.bottle(w.id);
			if (w.stage == Stage::Barrel && w.days > info(w.variety).barrelMonths * 20) s.bottle(w.id);
		}
		const std::vector<BottleLot> bottles = s.bottles; for (const BottleLot& b : bottles) if (s.demand[(int)b.variety] > 0.75f) s.sellBottles(b.id, 12);
		int ready = 0;
		for (int i = 0; i < TileCount; i++)
		{
			const Tile& t = s.tiles[i];
			if (!t.field()) continue;
			ready += t.state != FieldState::Planted;
			if (s.jobs.size() >= 2 + s.crew.people.size() * 2 && t.ripeness < 1) continue;
			if (t.planted())
			{
				if (t.ripeness >= 1) s.order(Task::Harvest, i);
				else if (t.weeds > 0.4f) s.order(Task::Weed, i);
				else if (t.moisture < 0.28f) s.order(Task::Water, i);
				else if (t.disease > 0.2f) s.order(Task::Spray, i);
				else if (!t.pruned) s.order(Task::Prune, i);
			}
			else if (t.state == FieldState::Overgrown) s.order(Task::Clear, i);
			else if (t.state == FieldState::Cleared) s.order(Task::Till, i);
			else { Variety v = (Variety)(i % 6); if (!s.order(Task::Plant, i, v, s.money > 260).empty()) s.order(Task::Plant, i, Variety::Merlot, s.money > 160); }
		}
		for (int u = 0; u < (int)Upgrade::Count; u++) if (s.upgradeCost((Upgrade)u) > 0 && s.money > s.upgradeCost((Upgrade)u) * 1.5f + 100) s.upgrade((Upgrade)u);
		if (s.day % 5 == 0) for (int k = (int)Kind::Count - 1; k > (int)Kind::House; k--)
		{
			if ((k == (int)Kind::Field && ready > 1) || (k != (int)Kind::Field && s.count((Kind)k) >= 1 + s.count(Kind::Field) / 8) || s.money < s.placeCost((Kind)k) * 1.4f + 120) continue;
			for (int i = 0; i < TileCount; i++) if (s.canPlace((Kind)k, i).empty()) { s.place((Kind)k, i); break; }
		}
		if (s.money > 500) s.hire(0);
		if (s.dayOfYear() == 0 && s.day != shown) shown = s.day, std::printf("\n  1 januari jaar %d: level %2d  geld %6.0f  velden %2d  tiles %2d  mensen %d  beste wijn %2.0f", s.year(), s.level(), s.money, s.count(Kind::Field), (int)std::count_if(s.tiles.begin(), s.tiles.end(), [](const Tile& t) { return t.owned; }), (int)s.crew.people.size(), s.bestQuality);
	}
	std::printf("\n  level 10 na %.1f jaar\n", tenth ? (tenth - StartDay) / (float)YearDays : -1.f);
	EXPECT(tenth && s.earned > 3000);
}

int main(int count, char** arg)
{
	if (count > 1) { career((uint32_t)std::atoi(arg[1]), 6); return 0; }
	honeycomb(); start(); fields(); wineYear(); moving(); saving();
	std::printf("regels goed\n");
}
