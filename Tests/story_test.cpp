// Checks the story tables, plays whole games with the Story on, and tests saving.
// Build and run: Tests/run.sh
#include "../Source/WineYard/Core/Story.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <set>
using namespace wy;
#define EXPECT(c) do { if (!(c)) { std::printf("FAILED %s:%d  %s\n", __FILE__, __LINE__, #c); std::exit(1); } } while (0)

static void step(Sim& s, Story& t, float days) { for (float d = 0; d < days; d += 0.05f) { s.advance(0.05f * DaySeconds); t.update(s); } }

static bool eventExists(const char* id) { for (auto& e : events()) if (!std::strcmp(e.id, id)) return true; return false; }

static void tables()
{
	std::set<std::string> ids;
	for (size_t i = 0; i < quests().size(); i++)
	{
		const QuestInfo& q = quests()[i];
		EXPECT(q.xp > 0);
		EXPECT(ids.insert(q.id).second && q.title && q.text && q.done && q.goals[0].text);
		EXPECT(q.chapter >= 0 && q.chapter < (int)chapters().size());
		bool before = !q.after;
		for (size_t j = 0; j < i; j++) before |= q.after && !std::strcmp(quests()[j].id, q.after);
		EXPECT(before);                            // every quest follows on an earlier one, so all can be reached
		EXPECT(!q.event || eventExists(q.event));
	}
	ids.clear();
	std::set<std::string> used;
	for (auto& e : events())
	{
		EXPECT(ids.insert(e.id).second && e.title && e.text);
		int n = 0;
		while (n < 3 && e.choices[n].label) n++;
		EXPECT(n >= 1);
		for (int c = n; c < 3; c++) EXPECT(!e.choices[c].label);
		EXPECT(e.choices[n - 1].cost == 0 && e.choices[n - 1].bottles == 0);  // nobody can get stuck
		for (int c = 0; c < n; c++)
		{
			const Choice& k = e.choices[c];
			EXPECT(k.chance > 0 && k.chance <= 1 && k.good.text && (k.chance == 1) == !k.bad.text);
			for (const Outcome* o : {&k.good, &k.bad}) if (o->next) { EXPECT(eventExists(o->next) && o->nextDays > 0); used.insert(o->next); }
		}
		EXPECT(e.seasons == 0 || e.weight > 0);
	}
	for (auto& q : quests()) if (q.event) used.insert(q.event);
	for (auto& e : events()) EXPECT((e.seasons == 0) == (used.count(e.id) > 0));
	ids.clear();
	for (auto& l : letters()) { EXPECT(ids.insert(l.id).second); if (l.when.metric == Metric::QuestsDone) EXPECT(l.when.target <= (float)quests().size()); }
	EXPECT(letters().back().when.target == (float)quests().size());
	ids.clear();
	for (auto& a : achievements()) EXPECT(ids.insert(a.id).second);
	// Every client that the rules can invent has a face.
	Sim s(4);
	std::set<std::string> names;
	for (auto& c : clients()) names.insert(c.name);
	for (int i = 0; i < 400; i++) { s.advance(DaySeconds); for (auto& c : s.contracts) EXPECT(names.count(c.client)); }
}

// Follows the hints like a new player would, and nothing else.
static void tutorial(uint32_t seed)
{
	Sim s(seed);
	Story t(seed);
	t.begin(s);
	EXPECT(t.activeQuests().size() == 1 && t.mail.size() == 1 && s.scripted);
	Hint h = t.hint(s);
	EXPECT(h.focus == Focus::Plot && s.plots[h.plot].planted());
	const int home = 8;
	int day = 0;
	for (; day < YearDays * 3 * 4 && t.chapter() == 0; day++)
	{
		h = t.hint(s);
		EXPECT(!h.text.empty());
		if (h.focus == Focus::Plot && h.plot >= 0) for (Task k : {Task::Harvest, Task::Clear, Task::Till, Task::Plant, Task::Weed, Task::Water, Task::Spray})
		{
			if (k == Task::Water && s.plots[h.plot].moisture > 0.4f) continue;
			if (k == Task::Harvest && s.plots[h.plot].ripeness < 1) continue;
			if (s.order(k, h.plot, Variety::Merlot, s.money > 250).empty()) break;
		}
		if (h.focus == Focus::Market && !s.bottles.empty()) s.sellBottles(s.bottles[0].id, 6);
		if (h.focus == Focus::Cellar) { if (!s.grapes.empty()) s.orderPress(s.grapes[0].id); for (auto& w : s.wines) if (!w.fermenting) { s.orderBottle(w.id); break; } }
		if (t.current.open()) t.choose(s, t.choiceCount() - 1);
		step(s, t, 0.25f);
	}
	int finished = 0;
	for (int i = 0; i < home; i++) finished += t.questDone(i);
	std::printf("  tutorial %u klaar op dag %d, geld %.0f\n", seed, s.day, s.money);
	EXPECT(finished == home && s.day < YearDays);
}

static void calendar()
{
	// The almanac has to match the rules: what it promises for a month must be possible then.
	Sim s(1);
	auto monthOf = [&](int day) { s.day = day; return Story::month(s); };
	EXPECT(monthOf(0) == 3 && monthOf(YearDays - 1) == 2 && monthOf(YearDays) == 3);
	for (Variety v : {Variety::PinotNoir, Variety::Sauvignon, Variety::Chardonnay, Variety::Merlot}) EXPECT(monthOf(info(v).ripeDay) == 9);
	for (Variety v : {Variety::Syrah, Variety::Cabernet}) EXPECT(monthOf(info(v).ripeDay) == 10);
	EXPECT(monthOf(Story::AnnounceDay) == 12 && monthOf(Story::CompetitionDay) == 1);
	const int vine = Sim::plotAt(30, -50);
	for (int day = 0; day < YearDays; day++)
	{
		const int m = monthOf(day);
		if (m == 12 || m <= 2) EXPECT(s.canOrder(Task::Prune, vine).empty() || s.plots[(size_t)vine].pruned);
		if (m >= 5 && m <= 11) EXPECT(!s.canOrder(Task::Prune, vine).empty());
	}
	int pages = 0;
	for (auto& l : letters()) pages += l.when.metric == Metric::Month;
	EXPECT(pages == 12);
}

static void untouched()
{
	// Somebody who walks away: events close by themselves and nothing breaks.
	Sim s(11);
	Story t(11);
	t.begin(s);
	step(s, t, YearDays * 2);
	EXPECT(t.years.size() == 2 && t.lastCompetition.year == 2 && t.lastCompetition.place == 0);
	EXPECT(std::isfinite(s.money));
	Story skip(3);
	Sim u(3);
	skip.begin(u); skip.skipTutorial(u);
	step(u, skip, 2);
	EXPECT(skip.chapter() == 1 && u.money < 400);
}

// The sensible player of sim_test.cpp, who also answers events and enters the competition.
static void career(uint32_t seed, int years, bool print)
{
	Sim s(seed);
	Story t(seed);
	t.begin(s);
	std::set<std::string> met;
	int crew = 0, before = 0;
	for (int n = 0; n < YearDays * years * 4; n++)
	{
		step(s, t, 0.25f);
		s.notes.clear();
		for (int i : t.activeQuests()) { const QuestCard q = t.questCard(s, i); EXPECT(!q.steps.empty() && q.progress >= 0 && q.progress <= 1); }
		if (n % 40 == 0) for (auto& a : t.achievementCards(s)) EXPECT(a.progress >= 0 && a.progress <= 1);
		EXPECT(std::isfinite(s.money) && s.money > -1500 && s.reputation >= 0 && s.reputation <= 100);
		if (const EventInfo* e = t.event())
		{
			met.insert(e->id);
			EXPECT(t.eventText().find('{') == std::string::npos);
			for (int c = 0; c < t.choiceCount(); c++) if (t.choose(s, (c + n) % t.choiceCount()).empty()) break;
			EXPECT(!t.current.open());
		}
		if (t.competitionOpen(s) && t.entry() < 0)
		{
			auto best = std::max_element(s.bottles.begin(), s.bottles.end(), [](auto& a, auto& b) { return a.quality < b.quality; });
			if (best != s.bottles.end()) t.enterCompetition(s, best->id);
		}
		std::vector<int> ids;
		for (auto& c : s.contracts) ids.push_back(c.id);
		for (int id : ids) s.deliverContract(id);
		ids.clear(); for (auto& g : s.grapes) ids.push_back(g.id); for (int id : ids) s.orderPress(id);
		ids.clear(); for (auto& w : s.wines) if (!w.fermenting && (!w.barrel || w.days > 40)) ids.push_back(w.id);
		for (int id : ids) if (!s.moveToBarrel(id).empty()) s.orderBottle(id);
		ids.clear(); for (auto& b : s.bottles) if (s.demand[(int)b.variety] > 0.8f && b.count > 30) ids.push_back(b.id);
		for (int id : ids) s.sellBottles(id, 24);
		if (s.bottlesSold < 6 && !s.bottles.empty()) s.sellBottles(s.bottles[0].id, 6);
		if (s.money < 20) { ids.clear(); for (auto& g : s.grapes) ids.push_back(g.id); for (int id : ids) s.sellGrapes(id); s.borrow(200); }
		else if (s.money > 1500 && s.loan > 0) s.repay(s.loan);
		int planted = 0, tilled = 0, open = 0, mamie = 0;
		for (auto& p : s.plots) { planted += p.planted(); tilled += p.state == PlotState::Tilled; open += p.state == PlotState::Cleared; mamie += p.planted() && p.variety == Variety::Mamie; }
		for (int i = 0; i < (int)s.plots.size() && s.jobs.size() < 3 + s.workers.size() * 2; i++)
		{
			const Plot& p = s.plots[i];
			if (!s.plotOwned(i) || !p.planted()) continue;
			if (p.ripeness > 1.f) s.order(Task::Harvest, i);
			else if (p.weeds > 0.3f) s.order(Task::Weed, i);
			else if (p.moisture < 0.28f && s.season() != 3) s.order(Task::Water, i);
			else if (p.disease > 0.15f && s.money > 20) s.order(Task::Spray, i);
			else if (!p.pruned && s.season() == 3) s.order(Task::Prune, i);
			else if (p.fertility < 0.5f && s.money > 500) s.order(Task::Fertilize, i);
		}
		for (int i = 0; i < (int)s.plots.size() && s.jobs.size() < 2 + s.workers.size(); i++)
		{
			const Plot& p = s.plots[i];
			if (!s.plotOwned(i) || planted > 6 + 9 * (int)s.workers.size()) continue;
			if (p.state == PlotState::Tilled) { if (mamie < 8 && p.soil == Soil::Clay && s.money > 300) s.order(Task::Plant, i, Variety::Mamie, true); else if (!s.order(Task::Plant, i, (Variety)(i % 6), s.money > 900).empty()) s.order(Task::Plant, i, Variety::Merlot, false); }
			else if (p.state == PlotState::Cleared && tilled < 2) s.order(Task::Till, i);
			else if (p.state == PlotState::Overgrown && open < 2) s.order(Task::Clear, i);
		}
		if (s.money > 900 + 700 * crew && s.hire(0).empty()) crew++;
		for (Upgrade u : {Upgrade::Tools, Upgrade::House, Upgrade::Press, Upgrade::Tanks, Upgrade::Tractor, Upgrade::Bottling, Upgrade::Foreman, Upgrade::Barrels}) if (s.upgradeCost(u) > 0 && s.money > s.upgradeCost(u) * 1.7f + 200) s.upgrade(u);
		for (int b = 0; b < (int)Building::Count; b++) if (s.money > info((Building)b).cost * 1.8f + 400) s.build((Building)b);
		if (s.money > s.tilePrice() * 3) for (int i = 0; i < GridTiles * GridTiles; i++) if (s.canBuyTile(i % GridTiles, i / GridTiles)) { s.buyTile(i % GridTiles, i / GridTiles); break; }
		if (print && n % (YearDays * 4) == YearDays * 4 - 1)
		{
			int quest = 0, awards = 0;
			for (int i = 0; i < (int)quests().size(); i++) quest += t.questDone(i);
			for (int i = 0; i < (int)achievements().size(); i++) awards += t.achieved(i);
			std::printf("  jaar %2d  geld %8.0f  rep %3.0f  beste %3.0f  doelen %2d  prestaties %2d  brieven %3d  events %2d  plaats %d  Bernard %d\n", s.year(), s.money, s.reputation, s.bestQuality, quest, awards, (int)t.mail.size() - before, (int)met.size(), t.lastCompetition.place, t.friendship(Person::Bernard));
			before = (int)t.mail.size();
		}
	}
	if (print) { std::printf("  nog open:"); for (int i : t.activeQuests()) std::printf(" %s", quests()[i].id); std::printf("\n"); }
	EXPECT(t.questDone(7) && t.chapter() > 0 && met.size() > 12);
}

static void saving()
{
	Sim s(21);
	Story t(21);
	t.begin(s);
	t.domain = "Tab\tregel\nstreep\\ é";
	s.money = 5000;
	for (int i = 0; i < 200 && !t.current.open(); i++) step(s, t, 1);
	step(s, t, 0.3f);
	Story u(5);
	EXPECT(u.load(t.save()) && u.save() == t.save() && u.domain == t.domain);
	Sim v(9);
	EXPECT(v.load(s.save()));
	step(s, t, 60); step(v, u, 60);
	EXPECT(u.mail.size() == t.mail.size() && std::fabs(s.money - v.money) < 1 + std::fabs(s.money) * 0.01f);
	const std::string text = t.save();
	for (size_t cut = 0; cut + 5 < text.size(); cut += 211) EXPECT(!u.load(text.substr(0, cut)));
	Sim plain(2);
	EXPECT(!plain.scripted);
	plain.scripted = true;
	EXPECT(plain.load(s.save()) && plain.scripted);
}

int main()
{
	tables(); calendar(); untouched(); saving();
	for (uint32_t seed = 1; seed <= 5; seed++) tutorial(seed);
	for (uint32_t seed = 1; seed <= 3; seed++) { std::printf("spel %u\n", seed); career(seed, 8, true); }
	for (uint32_t seed = 4; seed <= 9; seed++) career(seed, 5, false);
	std::printf("verhaal goed\n");
}
