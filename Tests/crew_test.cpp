// Build and run: Tests/run_crew.sh
#include "Crew/CrewStage.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <set>
using namespace wy;
#define EXPECT(c) do { if (!(c)) { std::printf("FAILED %s:%d  %s\n", __FILE__, __LINE__, #c); std::exit(1); } } while (0)

static const float Step = 0.05f;

// Is this point inside a trellis row? Rows run along X, 8 to a plot.
static bool inVines(const Sim& s, float x, float y)
{
	const int i = Sim::plotAt(x, y);
	if (i < 0 || !s.plots[i].planted()) return false;
	float cx, cy;
	Sim::plotCentre(i, cx, cy);
	if (std::fabs(x - cx) > PlotInner || std::fabs(y - cy) > PlotInner) return false;
	const float gap = 2.f * PlotInner / RowsPerPlot, row = (y - cy + PlotInner) / gap - 0.5f;
	return std::fabs(row - std::round(row)) * gap < 0.25f;
}
static bool inBuilding(const Sim& s, float x, float y)
{
	if (std::fabs(x - 62) < 7 && std::fabs(y) < 13.5f) return true;
	if (std::fabs(x - 42) < 9 && std::fabs(y + 29) < 6) return true;
	for (int b = 0; b < (int)Building::Count; b++)
	{
		const BuildingInfo& i = info((Building)b);
		if (s.has((Building)b) && std::fabs(x - i.x) < i.halfX && std::fabs(y - i.y) < i.halfY) return true;
	}
	return false;
}

static Sim estate(uint32_t seed, bool buildings, int tractor)
{
	Sim s(seed);
	s.money = 1e6f;
	if (buildings) for (int b = 0; b < (int)Building::Count; b++) s.build((Building)b);
	for (int i = 0; i < tractor; i++) s.upgrade(Upgrade::Tractor);
	while ((int)s.workers.size() < s.workerLimit() && !s.candidates.empty()) s.hire(0);
	for (int i = 0; i < (int)s.plots.size(); i++)
		if (s.plotOwned(i) && s.plots[i].state != PlotState::Blocked && !s.plots[i].planted())
		{
			Plot& p = s.plots[i];
			p.state = i % 5 == 0 ? PlotState::Overgrown : i % 5 == 1 ? PlotState::Cleared : PlotState::Planted;
			p.maturity = 0.8f; p.weeds = 0.6f; p.moisture = 0.2f; p.disease = 0.3f; p.fertility = 0.3f; p.ripeness = i % 3 ? 0 : 1;
		}
	return s;
}

static void paths()
{
	for (int kind = 0; kind < 4; kind++)
	{
		Sim s = estate(11 + (uint32_t)kind, kind != 0, kind);
		int i = 0;
		const Task tasks[] = {Task::Harvest, Task::Weed, Task::Water, Task::Spray, Task::Fertilize, Task::Clear, Task::Till};
		for (int p = 0; p < (int)s.plots.size(); p++) for (int t = 0; t < 7; t++) if (s.order(tasks[(i + t) % 7], p).empty()) { i++; break; }
		const size_t orders = s.jobs.size();
		EXPECT(orders > 50);
		CrewStage stage;
		std::set<int> clips;
		int bad = 0, hits = 0, samples = 0;
		for (int n = 0; n < 24000 && !s.jobs.empty(); n++)
		{
			std::vector<Worker> before = s.workers;
			const Worker robot = s.robot;
			s.advance(Step);
			stage.update(s, Step, 1);
			std::set<int> used;
			for (size_t w = 0; w < s.workers.size(); w++)
			{
				const Worker& a = s.workers[w];
				samples++;
				bad += inVines(s, a.x, a.y);
				hits += inBuilding(s, a.x, a.y) && !inBuilding(s, before[w].x, before[w].y);
				// Nobody jumps: 7.5 m/s is the fastest thing on the estate.
				EXPECT(std::hypot(a.x - before[w].x, a.y - before[w].y) < 0.7f);
				if (a.vehicle >= 0) EXPECT(used.insert(a.vehicle).second && s.vehicles[a.vehicle].taken);
			}
			if (kind == 3) EXPECT(std::hypot(s.robot.x - robot.x, s.robot.y - robot.y) < 0.7f && !(inBuilding(s, s.robot.x, s.robot.y) && !inBuilding(s, robot.x, robot.y)));
			for (const Figure& f : stage.figures)
			{
				EXPECT(std::isfinite(f.x) && std::isfinite(f.y) && std::isfinite(f.heading) && f.rate > 0 && f.rate < 2);
				clips.insert((int)f.clip);
				if (f.kind != Kind::Worker) bad += inVines(s, f.x, f.y);
			}
			for (size_t v = 0; v < stage.machines.size(); v++)
				EXPECT(std::hypot(stage.machines[v].x - s.vehicles[v].x, stage.machines[v].y - s.vehicles[v].y) < 6.f);
		}
		std::printf("  tractor %d: %zu klussen klaar, %d van %d stappen door wijnstokken, %d door gebouwen, %zu animaties\n", kind, orders - s.jobs.size(), bad, samples, hits, clips.size());
		EXPECT(s.jobs.empty() && bad == 0 && hits == 0 && clips.size() >= 9);
	}
}

static void staff()
{
	Sim s(4);
	s.money = 5000;
	EXPECT(s.hire(0).empty() && s.hire(0).empty());
	EXPECT(s.workers[1].id != s.workers[2].id && s.workers[1].id > 0 && s.workers[0].id == 0);
	// A worker who may not clear leaves it to somebody else.
	for (int w = 0; w < 2; w++) EXPECT(s.allowTask(w, Task::Clear, false).empty());
	const int wild = Sim::plotAt(-50, 50);
	s.order(Task::Clear, wild);
	s.advance(1);
	EXPECT(s.jobs[0].worker == 2);
	EXPECT(s.fire(2).empty() && s.jobs[0].worker == -1);
	s.advance(20);
	EXPECT(s.jobs[0].worker == -1);
	EXPECT(s.allowTask(0, Task::Clear, true).empty());
	s.advance(1);
	EXPECT(s.jobs[0].worker == 0);
	// Training makes faster, and there is a rest between courses.
	const float slow = s.taskSeconds(Task::Prune, s.workers[1]);
	EXPECT(s.train(1, Task::Prune).empty() && s.taskSeconds(Task::Prune, s.workers[1]) < slow);
	EXPECT(!s.train(1, Task::Prune).empty());
	// A raise that is ignored makes unhappy.
	Worker& w = s.workers[1];
	w.skill = 1.3f; w.wage = 12; w.daysHere = 15;
	s.advance(DaySeconds);
	EXPECT(s.workers[1].asks > 12);
	for (int d = 0; d < 10; d++) s.advance(DaySeconds);
	const float sad = s.workers[1].mood;
	EXPECT(s.workers.size() == 2 && sad < 0.5f && s.raise(1).empty() && s.workers[1].asks == 0 && s.workers[1].mood > sad);
}

static void automation()
{
	Sim s = estate(21, true, 3);
	EXPECT(s.vehicles.size() == 3 && s.robot.vehicle == 2);
	while (s.workers.size() > 1) s.fire(1);
	for (int t = 0; t < (int)Task::Count; t++) s.allowTask(0, (Task)t, false);
	int n = 0;
	for (int i = 0; i < (int)s.plots.size() && n < 6; i++) n += s.order(Task::Spray, i).empty();
	EXPECT(n == 6);
	s.advance(150);
	EXPECT(s.jobs.empty());                        // the tractor did it all alone
	// Press and bottling line work without anybody.
	for (int i = 0; i < 3; i++) { s.upgrade(Upgrade::Press); s.upgrade(Upgrade::Bottling); s.upgrade(Upgrade::Irrigation); }
	s.grapes.push_back({9001, Variety::Syrah, 400, 70, 0});
	EXPECT(s.orderPress(9001).empty() && s.jobs.size() == 1 && s.jobs[0].worker == Machine);
	s.advance(8);
	EXPECT(s.jobs.empty() && s.wines.size() == 1);
	s.rules.bottle = true;
	for (int d = 0; d < 7; d++) s.advance(DaySeconds);
	EXPECT(s.wines.empty() && s.bottled > 300);
	// Sprinklers keep every field alive.
	for (Plot& p : s.plots) p.moisture = 0.1f;
	s.advance(DaySeconds);
	EXPECT(!s.sprinkled.empty());
	for (int i : s.sprinkled) EXPECT(s.plots[i].moisture > 0.8f);
	// Everything above survives saving, also in the middle of the work.
	for (int i = 0; i < (int)s.plots.size(); i++) s.order(Task::Weed, i);
	s.allowTask(0, Task::Weed, true);
	s.advance(33);
	Sim b(1);
	EXPECT(b.load(s.save()) && b.save() == s.save());
}

// A poor estate must always have a way back.
static void debts()
{
	Sim s(8);
	s.wines.push_back({7, Variety::Merlot, 1, 300, 60, 6, false, false, 0});
	s.money = -300;
	const int plot = Sim::plotAt(30, -50);
	EXPECT(s.order(Task::Weed, plot).empty());
	EXPECT(s.orderBottle(7).empty() && s.money == -300);
	s.advance(80);
	EXPECT(s.bottles.size() == 2);
}

static void pausing()
{
	Sim s = estate(5, true, 2);
	CrewStage stage;
	for (int i = 0; i < 200; i++) { s.advance(0.4f); stage.update(s, Step, 8); }
	const std::vector<Figure> before = stage.figures;
	stage.update(s, Step, 0);
	EXPECT(before.size() == stage.figures.size());
	for (size_t i = 0; i < before.size(); i++) EXPECT(before[i].x == stage.figures[i].x && before[i].heading == stage.figures[i].heading && stage.figures[i].rate == 0);
	int kinds[(int)Kind::Count] = {};
	bool guests = false;
	for (int i = 0; i < 4000; i++) { s.advance(Step); stage.update(s, Step, 1); for (const Figure& f : stage.figures) { kinds[(int)f.kind]++; guests |= f.clip == Clip::TasteWine; } }
	for (int k : kinds) EXPECT(k > 0);
	EXPECT(guests);
}

int main(int argc, char** argv)
{
	// Without a word everything runs; with one of these words only that part.
	const std::string part = argc > 1 ? argv[1] : "";
	auto run = [&](const char* name, void (*test)()) { if (part.empty() || part == name) test(); };
	run("staff", staff); run("debts", debts); run("automation", automation); run("pausing", pausing); run("paths", paths);
	std::printf("werkers: alles goed\n");
}
