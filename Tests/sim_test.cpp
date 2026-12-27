// Build and run: Tests/run.sh
#include "../Source/WineYard/Core/WineSim.h"
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <algorithm>
using namespace wy;
#define EXPECT(c) do { if (!(c)) { std::printf("FAILED %s:%d  %s\n", __FILE__, __LINE__, #c); std::exit(1); } } while (0)

static void days(Sim& s, float n) { s.advance(n * DaySeconds); }

static void basics()
{
	Sim s(7);
	EXPECT(s.money == 200 && s.ownedTiles() == 4 && s.workers.size() == 1);
	int wild = Sim::plotAt(-50, 50);
	EXPECT(!s.order(Task::Till, wild).empty());
	EXPECT(s.order(Task::Clear, wild).empty());
	EXPECT(!s.order(Task::Clear, wild).empty());
	days(s, 2);
	EXPECT(s.plots[wild].state == PlotState::Cleared);
	EXPECT(s.order(Task::Till, wild).empty()); days(s, 2);
	float before = s.money;
	EXPECT(s.order(Task::Plant, wild, Variety::Merlot, false).empty());
	EXPECT(std::fabs(before - s.money - 40) < 0.01f);
	EXPECT(s.cancel(wild).empty() && std::fabs(before - s.money) < 0.01f);
	EXPECT(s.order(Task::Plant, wild, Variety::Merlot, true).empty()); days(s, 2);
	EXPECT(s.plots[wild].planted());
	EXPECT(!s.buyTile(0, 0).empty());
	EXPECT(!s.order(Task::Clear, 0).empty());
	EXPECT(!s.order(Task::Clear, Sim::plotAt(50, 10)).empty());
}

static void saving()
{
	Sim a(3);
	a.order(Task::Weed, Sim::plotAt(30, -50));
	a.money = 90000; a.hire(0); a.build(Building::TankHall);
	days(a, 9.3f);
	Sim b(99);
	EXPECT(b.load(a.save()));
	EXPECT(a.save() == b.save());
	days(a, 60); days(b, 60);
	EXPECT(a.day == b.day && std::fabs(a.money - b.money) < 1.f + std::fabs(a.money) * 0.01f);
	std::string text = a.save();
	for (size_t cut = 0; cut < text.size(); cut += 997) EXPECT(!b.load(text.substr(0, cut)));
}

static void walking()
{
	Sim s(5);
	s.money = 1e6f;
	for (int b = 0; b < (int)Building::Count; b++) s.build((Building)b);
	for (int i = 0; i < (int)s.plots.size(); i++) s.order(Task::Clear, i);
	size_t jobs = s.jobs.size();
	EXPECT(jobs == 77);
	days(s, 47);
	EXPECT(s.jobs.size() < jobs - 40);
}

// A sensible but not brilliant player. Shows whether the economy can be won from 200 euros.
static void career(uint32_t seed, bool print)
{
	Sim s(seed);
	int crew = 0;
	for (int step = 0; step < YearDays * 6 * 4; step++)
	{
		days(s, 0.25f);
		s.notes.clear();
		EXPECT(std::isfinite(s.money) && s.money > -1500);
		std::vector<int> ids;
		for (auto& c : s.contracts) ids.push_back(c.id);
		for (int id : ids) s.deliverContract(id);
		ids.clear(); for (auto& g : s.grapes) ids.push_back(g.id); for (int id : ids) s.orderPress(id);
		ids.clear(); for (auto& w : s.wines) if (!w.fermenting) ids.push_back(w.id); for (int id : ids) s.orderBottle(id);
		ids.clear(); for (auto& b : s.bottles) if (s.demand[(int)b.variety] > 0.8f) ids.push_back(b.id); for (int id : ids) s.sellBottles(id, 24);
		int planted = 0, tilled = 0, open = 0;
		for (auto& p : s.plots) { planted += p.planted(); tilled += p.state == PlotState::Tilled; open += p.state == PlotState::Cleared; }
		for (int i = 0; i < (int)s.plots.size() && s.jobs.size() < 3 + s.workers.size() * 2; i++)
		{
			const Plot& p = s.plots[i];
			if (!s.plotOwned(i)) continue;
			if (p.planted())
			{
				if (p.ripeness > 1.f) s.order(Task::Harvest, i);
				else if (p.weeds > 0.35f) s.order(Task::Weed, i);
				else if (p.moisture < 0.28f && s.season() != 3) s.order(Task::Water, i);
				else if (p.disease > 0.2f && s.money > 20) s.order(Task::Spray, i);
				else if (!p.pruned && s.season() == 3) s.order(Task::Prune, i);
			}
		}
		for (int i = 0; i < (int)s.plots.size() && s.jobs.size() < 2 + s.workers.size(); i++)
		{
			const Plot& p = s.plots[i];
			if (!s.plotOwned(i) || planted > 6 + 9 * (int)s.workers.size()) continue;
			if (p.state == PlotState::Tilled) { Variety v = (Variety)(i % 6); if (!s.order(Task::Plant, i, v, s.money > 900).empty()) s.order(Task::Plant, i, Variety::Merlot, false); }
			else if (p.state == PlotState::Cleared && tilled < 2) s.order(Task::Till, i);
			else if (p.state == PlotState::Overgrown && open < 2) s.order(Task::Clear, i);
		}
		if (s.money > 900 + 700 * crew && s.hire(0).empty()) crew++;
		for (Upgrade u : {Upgrade::Tools, Upgrade::Press, Upgrade::Tanks, Upgrade::Tractor, Upgrade::Bottling, Upgrade::House, Upgrade::Foreman}) if (s.upgradeCost(u) > 0 && s.money > s.upgradeCost(u) * 1.7f + 200) s.upgrade(u);
		for (int b = 0; b < (int)Building::Count; b++) if (s.money > info((Building)b).cost * 1.8f + 400) s.build((Building)b);
		if (print && step % (YearDays * 2) == YearDays * 2 - 1)
			std::printf("  jaar %d dag %2d  geld %8.0f  verdiend %8.0f  velden %3d  mensen %d  rep %3.0f  beste %3.0f  doel %d  gebouwen %d\n", s.year(), s.dayOfYear(), s.money, s.earned, planted, (int)s.workers.size(), s.reputation, s.bestQuality, s.goalIndex, (int)std::count(s.buildings.begin(), s.buildings.end(), 1));
	}
	EXPECT(s.earned > 3000);
}

int main()
{
	basics(); saving(); walking();
	for (uint32_t seed = 1; seed <= 6; seed++) { std::printf("spel %u\n", seed); career(seed, seed <= 3); }
	std::printf("alles goed\n");
}
