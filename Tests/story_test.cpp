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

static void step(Sim& s, Story& t, int days) { for (int target = s.day + days; s.day < target;) { s.advance(0.5f); t.update(s); } }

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
	for (int i = 0; i < 400; i++) { s.advance(DaySeconds * 9); for (auto& c : s.contracts) EXPECT(names.count(c.client)); }
}

// Follows the hints like a new player would, and nothing else.
static void tutorial(uint32_t seed)
{
	Sim s(seed);
	Story t(seed);
	t.begin(s);
	EXPECT(t.activeQuests().size() == 1 && t.mail.size() == 1);
	EXPECT(t.hint(s).focus == Focus::Field && t.hint(s).tile == Sim::index(-1, 0));
	int home = 0;
	for (auto& q : quests()) home += q.chapter == 0;
	auto finished = [&] { int n = 0; for (int i = 0; i < home; i++) n += t.questDone(i); return n; };
	while (finished() < home && s.day < StartDay + YearDays * 2)
	{
		const Hint h = t.hint(s);
		EXPECT(!h.text.empty());
		if (h.focus == Focus::Field && h.tile >= 0)
		{
			const Task k = s.nextTask(h.tile);
			if (k != Task::Count) s.order(k, h.tile, Variety::Merlot, s.money > 100);
		}
		if (h.focus == Focus::Market && !s.bottles.empty()) s.sellBottles(s.bottles[0].id, 6);
		if (h.focus == Focus::Winery)
		{
			if (!s.grapes.empty()) s.startWine(s.grapes[0].id);
			const std::vector<WineLot> wines = s.wines;
			for (auto& w : wines) { s.pressWine(w.id); s.bottle(w.id); }
		}
		if (t.current.open()) t.choose(s, t.choiceCount() - 1);
		step(s, t, 1);
	}
	std::printf("  tutorial %u klaar op %d %s jaar %d, level %d, geld %.0f\n", seed, s.dayOfMonth(), monthName(s.month()), s.year(), s.level(), s.money);
	EXPECT(finished() == home && s.day < StartDay + YearDays);
}

static void calendar()
{
	// The letters have to match the rules: what they promise for a month must be possible then.
	for (Variety v : {Variety::PinotNoir, Variety::Sauvignon, Variety::Chardonnay, Variety::Merlot, Variety::Cabernet}) EXPECT(info(v).ripeDay / MonthDays == 8 || info(v).ripeDay / MonthDays == 9);
	int pages = 0;
	for (auto& l : letters()) pages += l.when.metric == Metric::Month;
	EXPECT(pages == 12);
	Sim s(1);
	Story t(1);
	t.begin(s);
	EXPECT(!t.competitionOpen(s));                 // January of the first year is long gone
	s.day = Story::AnnounceDay; EXPECT(t.competitionOpen(s) && Story::competitionYear(s) == 2);
	s.day = YearDays + Story::CompetitionDay - 1; EXPECT(t.competitionOpen(s) && Story::competitionYear(s) == 2);
	s.day++; EXPECT(!t.competitionOpen(s));
}

static void untouched()
{
	// Somebody who walks away: events close by themselves and nothing breaks.
	Sim s(11);
	Story t(11);
	t.begin(s);
	step(s, t, YearDays * 2);
	EXPECT(t.years.size() == 2 && t.lastCompetition.year == 3 && t.lastCompetition.place == 0);
	EXPECT(std::isfinite(s.money));
	Story skip(3);
	Sim u(3);
	skip.begin(u); skip.skipTutorial(u);
	step(u, skip, 2);
	EXPECT(skip.chapter() == 1 && u.money < 400 && u.level() == 1);
}

// The sensible player of sim_test.cpp, who also answers events and enters the competition.
static void career(uint32_t seed, int years)
{
	Sim s(seed);
	Story t(seed);
	t.begin(s);
	std::set<std::string> met;
	int shown = 0, tenth = 0, before = 0;
	std::printf("spel %u", seed);
	for (int target = s.day + years * YearDays; s.day < target;)
	{
		step(s, t, 1);
		s.notes.clear();
		if (!tenth && s.level() >= 10) tenth = s.day;
		EXPECT(std::isfinite(s.money) && s.money > -1500 && s.reputation >= 0 && s.reputation <= 100);
		for (int i : t.activeQuests()) { const QuestCard q = t.questCard(s, i); EXPECT(!q.steps.empty() && q.progress >= 0 && q.progress <= 1); }
		EXPECT(!t.hint(s).text.empty());
		if (s.day % 60 == 0) for (auto& a : t.achievementCards(s)) EXPECT(a.progress >= 0 && a.progress <= 1);
		if (const EventInfo* e = t.event())
		{
			met.insert(e->id);
			EXPECT(t.eventText().find('{') == std::string::npos);
			for (int c = 0; c < t.choiceCount(); c++) if (t.choose(s, (c + s.day) % t.choiceCount()).empty()) break;
			EXPECT(!t.current.open());
		}
		if (t.competitionOpen(s) && t.entry() < 0)
		{
			auto best = std::max_element(s.bottles.begin(), s.bottles.end(), [](auto& a, auto& b) { return a.quality < b.quality; });
			if (best != s.bottles.end()) t.enterCompetition(s, best->id);
		}
		const std::vector<Contract> offers = s.contracts; for (const Contract& c : offers) s.deliverContract(c.id);
		const std::vector<GrapeLot> grapes = s.grapes; for (const GrapeLot& g : grapes) s.startWine(g.id);
		const std::vector<WineLot> wines = s.wines;
		for (const WineLot& w : wines)
		{
			if (w.stage == Stage::ToPress) s.pressWine(w.id);
			if (w.stage == Stage::Ready && (s.money < 300 || !s.toBarrel(w.id).empty())) s.bottle(w.id);
			if (w.stage == Stage::Barrel && w.days > info(w.variety).barrelMonths * 28) s.bottle(w.id);
		}
		const std::vector<BottleLot> bottles = s.bottles; for (const BottleLot& b : bottles) if (s.demand[(int)b.variety] > 0.75f && b.count > 6) s.sellBottles(b.id, std::min(12, b.count - 3)); // keep some for the jury
		if (s.bottlesSold < 6) s.sellBottles(s.bottles[0].id, 6);
		if (s.loan > 0 && s.money > s.loan * 2) s.repay(s.loan);
		int ready = 0, mamie = 0;
		for (int i = 0; i < TileCount; i++) mamie += s.tiles[i].planted() && s.tiles[i].variety == Variety::Mamie;
		for (int i = 0; i < TileCount; i++)
		{
			const Tile& f = s.tiles[i];
			if (!f.field()) continue;
			ready += f.state != FieldState::Planted;
			if (s.jobs.size() >= 2 + s.crew.people.size() * 2 && f.ripeness < 1) continue;
			const Task k = s.nextTask(i);
			if (k == Task::Count) continue;
			if (k != Task::Plant) { s.order(k, i); continue; }
			if (mamie < 6 && s.unlocked(Variety::Mamie) && s.order(k, i, Variety::Mamie, true).empty()) { mamie++; continue; }
			if (!s.order(k, i, (Variety)(i % 6), s.money > 260).empty()) s.order(k, i, Variety::Merlot, s.money > 160);
		}
		for (int u = 0; u < (int)Upgrade::Count; u++) if (s.upgradeCost((Upgrade)u) > 0 && s.money > s.upgradeCost((Upgrade)u) * 1.5f + 100) s.upgrade((Upgrade)u);
		if (s.day % 5 == 0) for (int k = (int)Kind::Count - 1; k > (int)Kind::House; k--)
		{
			if ((k == (int)Kind::Field && ready > 1) || (k != (int)Kind::Field && s.count((Kind)k) >= 1 + s.count(Kind::Field) / 8) || s.money < s.placeCost((Kind)k) * 1.4f + 120) continue;
			for (int i = 0; i < TileCount; i++) if (s.canPlace((Kind)k, i).empty()) { s.place((Kind)k, i); break; }
		}
		if (s.money > 500) s.hire(0);
		if (s.dayOfYear() != 20 || s.day == shown) continue;
		shown = s.day;
		int quest = 0, awards = 0;
		for (int i = 0; i < (int)quests().size(); i++) quest += t.questDone(i);
		for (int i = 0; i < (int)achievements().size(); i++) awards += t.achieved(i);
		std::printf("\n  jaar %d: level %2d  geld %6.0f  verdiend %7.0f  velden %2d  beste wijn %2.0f  rep %3.0f  doelen %2d  prestaties %2d  post %2d  events %2d  plaats %d  Bernard %d",
			s.year(), s.level(), s.money, s.earned, s.count(Kind::Field), s.bestQuality, s.reputation, quest, awards, (int)t.mail.size() - before, (int)met.size(), t.lastCompetition.place, t.friendship(Person::Bernard));
		before = (int)t.mail.size();
	}
	std::printf("\n  level 10 na %.1f jaar, nog open:", tenth ? (float)(tenth - StartDay) / YearDays : -1.f);
	for (int i : t.activeQuests()) std::printf(" %s", quests()[(size_t)i].id);
	std::printf("\n");
	EXPECT(t.chapter() > 0 && met.size() > 12 && tenth && tenth < StartDay + YearDays * 3);
}

static void saving()
{
	Sim s(21);
	Story t(21);
	t.begin(s);
	t.domain = "Tab\tregel\nstreep\\ é";
	s.money = 5000;
	for (int i = 0; i < 900 && !t.current.open(); i++) step(s, t, 1);
	
	Story u(5);
	EXPECT(u.load(t.save()) && u.save() == t.save() && u.domain == t.domain);
	Sim v(9);
	EXPECT(s.load(s.save()) && v.load(s.save())); // both loaded, because the rules round their random seed when saving
	step(s, t, 300); step(v, u, 300);
	EXPECT(u.mail.size() == t.mail.size() && std::fabs(s.money - v.money) < 1 + std::fabs(s.money) * 0.01f);
	const std::string text = t.save();
	for (size_t cut = 0; cut + 5 < text.size(); cut += 211) EXPECT(!u.load(text.substr(0, cut)));
}

int main(int count, char** arg)
{
	if (count > 1) { career((uint32_t)std::atoi(arg[1]), 8); return 0; }
	tables(); calendar(); untouched(); saving();
	for (uint32_t seed = 1; seed <= 5; seed++) tutorial(seed);
	std::printf("verhaal goed\n");
}
