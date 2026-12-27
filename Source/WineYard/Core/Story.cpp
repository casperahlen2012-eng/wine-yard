#include "Story.h"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace wy
{
static float clampUnit(float v) { return std::fmin(std::fmax(v, 0.f), 1.f); }
static std::string whole(float v) { char b[32]; std::snprintf(b, sizeof b, "%d", (int)std::lround(v)); return b; }
static std::string euros(float v) { return "€" + whole(v); }
static float roundTo5(float v) { return std::round(v / 5.f) * 5.f; }
template <class T> static int findId(const std::vector<T>& table, const std::string& id)
{
	for (size_t i = 0; i < table.size(); i++) if (id == table[i].id) return (int)i;
	return -1;
}
static int bottleStock(const Sim& sim) { int n = 0; for (const BottleLot& b : sim.bottles) n += b.count; return n; }
static void giveMoney(Sim& sim, float amount) { sim.money += amount; if (amount > 0) sim.earned += amount; }
static void addReputation(Sim& sim, float amount) { sim.reputation = std::fmin(100.f, std::fmax(0.f, sim.reputation + amount)); }
static bool isGrowing(const Sim& sim) { return sim.dayOfYear() >= 2 && sim.dayOfYear() < 36; }
static int harvestMonth(Variety v) { return (info(v).ripeDay * 12 / YearDays + 2) % 12 + 1; }
static bool isRipe(const Plot& p) { return p.planted() && !p.harvested && p.ripeness >= 1 && p.maturity > 0.12f; }

Story::Story(uint32_t seed)
{
	rng = seed ? seed * 2654435761u : 1u;
	if (!rng) rng = 1;
	for (int i = 0; i < 8; i++) random();
	friends = {100, 20, 50, 50, 50, 40, 50, 40, 30};
	served.assign(clients().size(), 0);
	done.assign(quests().size(), 0);
	opened.assign(quests().size(), 0);
	sent.assign(letters().size(), 0);
	earnedAchievements.assign(achievements().size(), 0);
	lastRun.assign(events().size(), -1);
}

float Story::random()
{
	rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5;
	return (float)(rng & 0xFFFFFF) / 16777216.f;
}

void Story::begin(Sim& sim)
{
	sim.scripted = true;
	// The Sim opens with a letter of its own for games without a Story.
	sim.notes.erase(std::remove_if(sim.notes.begin(), sim.notes.end(), [](const Note& n) { return n.tone == Tone::Letter; }), sim.notes.end());
	today = sim.day;
	nextEventDay = today + 6;
	yearStart = {sim.year(), sim.earned, sim.bestQuality, sim.bottlesSold, sim.contractsDone, sim.visitors};
	contractsSeen = sim.contractsDone;
	census = count(sim);
	watchContracts(sim);
	for (int i = 0; i < (int)quests().size(); i++) if (available(i)) openQuest(sim, i);
}

void Story::update(Sim& sim)
{
	sim.scripted = true;
	census = count(sim);
	watchContracts(sim);
	if (sim.day != today) newDay(sim);
	advanceQuests(sim);
	sendLetters(sim);
	checkAchievements(sim);
}

// ---------------------------------------------------------------- conditions

Story::Census Story::count(const Sim& sim) const
{
	Census c;
	bool kinds[(int)Variety::Count] = {};
	const bool growing = isGrowing(sim), winter = sim.dayOfYear() >= 39;
	for (int i = 0; i < (int)sim.plots.size(); i++)
	{
		const Plot& p = sim.plots[(size_t)i];
		if (p.state == PlotState::Tilled) c.opened++;
		if (!p.planted()) continue;
		c.planted++;
		kinds[(int)p.variety] = true;
		c.mamie += p.variety == Variety::Mamie;
		if (p.variety != Variety::Mamie || p.age < 5) { c.young++; c.opened++; }
		c.grown += p.maturity >= 1;
		c.weeded += p.weeds < 0.3f;
		c.weedy += p.weeds > 0.5f;
		c.healthy += p.health > 0.75f && p.weeds < 0.35f;
		c.dry += growing && p.moisture < 0.22f;
		c.sick += p.disease > 0.18f;
		c.ripe += isRipe(p);
		c.poor += p.fertility < 0.35f;
		c.pruned += winter && p.pruned;
		c.unpruned += winter && !p.pruned;
	}
	for (bool k : kinds) c.varieties += k;
	return c;
}

float Story::value(const Sim& sim, const Condition& c) const
{
	switch (c.metric)
	{
	case Metric::Always: return c.target;
	case Metric::Day: return (float)sim.day;
	case Metric::Year: return (float)sim.year();
	case Metric::Season: return (float)sim.season();
	case Metric::Month: return month(sim) == c.param ? 1.f : 0.f;
	case Metric::Money: return sim.money;
	case Metric::MoneyBelow: return sim.money < c.target ? c.target : 0.f;
	case Metric::Earned: return sim.earned;
	case Metric::Reputation: return sim.reputation;
	case Metric::NoLoan: return sim.loan < 1 ? 1.f : 0.f;
	case Metric::LoanShare: return sim.loan / std::fmax(sim.loanLimit(), 1.f);
	case Metric::BottlesSold: return (float)sim.bottlesSold;
	case Metric::BottlesInStock: return (float)bottleStock(sim);
	case Metric::Harvests: return (float)sim.harvests;
	case Metric::Pressed: return (float)sim.pressed;
	case Metric::Bottled: return (float)sim.bottled;
	case Metric::BestQuality: return sim.bestQuality;
	case Metric::MamieQuality:
	{
		float best = mamieQuality;
		for (const BottleLot& b : sim.bottles) if (b.variety == Variety::Mamie && b.id > mamieFrom) best = std::fmax(best, b.quality);
		return best;
	}
	case Metric::ContractsDone: return (float)sim.contractsDone;
	case Metric::LoyalClients: return (float)std::count_if(served.begin(), served.end(), [](int n) { return n >= LoyalAt; });
	case Metric::ClientsServed: return (float)std::count_if(served.begin(), served.end(), [](int n) { return n > 0; });
	case Metric::Visitors: return (float)sim.visitors;
	case Metric::Workers: return (float)sim.workers.size() - 1.f;
	case Metric::Tiles: return (float)sim.ownedTiles();
	case Metric::Buildings: return (float)std::count(sim.buildings.begin(), sim.buildings.end(), 1);
	case Metric::HasBuilding: return sim.has((Building)c.param) ? 1.f : 0.f;
	case Metric::Level: return (float)sim.level((Upgrade)c.param);
	case Metric::WeededPlots: return (float)census.weeded;
	case Metric::OpenedPlots: return (float)census.opened;
	case Metric::Planted: return (float)census.planted;
	case Metric::NewVines: return (float)census.young;
	case Metric::HealthyPlots: return (float)census.healthy;
	case Metric::WinterPruned: return (float)census.pruned;
	case Metric::UnprunedInWinter: return (float)census.unpruned;
	case Metric::Varieties: return (float)census.varieties;
	case Metric::MamiePlots: return (float)census.mamie;
	case Metric::FullyGrown: return (float)census.grown;
	case Metric::DryPlots: return (float)census.dry;
	case Metric::SickPlots: return (float)census.sick;
	case Metric::WeedyPlots: return (float)census.weedy;
	case Metric::RipePlots: return (float)census.ripe;
	case Metric::PoorPlots: return (float)census.poor;
	case Metric::GrapesWaiting: return (float)sim.grapes.size();
	case Metric::OldGrapes: return (float)std::count_if(sim.grapes.begin(), sim.grapes.end(), [](const GrapeLot& g) { return g.age > 2; });
	case Metric::WineReady: return (float)std::count_if(sim.wines.begin(), sim.wines.end(), [](const WineLot& w) { return !w.fermenting && !w.barrel; });
	case Metric::BarrelLitres: return sim.barrelUsed();
	case Metric::TankShare: return sim.tankUsed() / std::fmax(sim.tankCapacity(), 1.f);
	case Metric::FrostTomorrow: return sim.forecast.size() > 1 && sim.forecast[1] == Weather::Frost ? 1.f : 0.f;
	case Metric::HeatTomorrow: return sim.forecast.size() > 1 && sim.forecast[1] == Weather::Heat ? 1.f : 0.f;
	case Metric::StormsSeen: return (float)storms;
	case Metric::FrostsSeen: return (float)frosts;
	case Metric::CompetitionDay: return competitionOpen(sim) ? 1.f : 0.f;
	case Metric::Entered: return (float)(entered + (entryLot >= 0));
	case Metric::Medals: return (float)sim.medals;
	case Metric::Gold: return (float)gold;
	case Metric::Wins: return (float)wins;
	case Metric::Friendship: return (float)friends[(size_t)c.param];
	case Metric::EventsAnswered: return (float)answered;
	case Metric::DiaryPages:
	{
		int n = 0;
		for (size_t i = 0; i < sent.size(); i++) n += sent[i] && letters()[i].kind == MailKind::Diary;
		return (float)n;
	}
	case Metric::QuestsDone: return (float)std::count(done.begin(), done.end(), 1);
	case Metric::Count: break;
	}
	return 0;
}

// ---------------------------------------------------------------- mail

std::string Story::fill(std::string text) const
{
	auto put = [&](const char* key, const std::string& with) {
		for (size_t at = 0; (at = text.find(key, at)) != std::string::npos; at += with.size()) text.replace(at, std::strlen(key), with); };
	put("{domein}", domain);
	put("{jaar}", whole((float)(today / YearDays + 1)));
	put("{werker}", current.worker.empty() ? "Je medewerker" : current.worker);
	return text;
}

void Story::post(Sim& sim, MailKind kind, Person from, const std::string& title, const std::string& text)
{
	Mail m;
	m.id = nextMail++; m.kind = kind; m.from = from; m.day = sim.day; m.title = fill(title); m.text = fill(text);
	mail.push_back(m);
	freshMail.push_back(m);
	if (mail.size() > 200) mail.erase(mail.begin());
}
void Story::readMail(int id) { for (Mail& m : mail) if (m.id == id) m.read = true; }
int Story::unread() const { return (int)std::count_if(mail.begin(), mail.end(), [](const Mail& m) { return !m.read; }); }

void Story::sendLetters(Sim& sim)
{
	// One at a time, so that a busy moment does not bury the player in paper.
	for (size_t i = 0; i < letters().size(); i++)
	{
		const LetterInfo& l = letters()[i];
		if (sent[i] || !met(sim, l.when)) continue;
		sent[i] = 1;
		post(sim, l.kind, l.from, l.title, l.text);
		return;
	}
}

// ---------------------------------------------------------------- quests

bool Story::available(int q) const
{
	if (done[(size_t)q] || opened[(size_t)q]) return false;
	const char* after = quests()[(size_t)q].after;
	if (!after) return true;
	const int before = findId(quests(), after);
	return before >= 0 && done[(size_t)before];
}
void Story::openQuest(Sim& sim, int q)
{
	opened[(size_t)q] = 1;
	const QuestInfo& i = quests()[(size_t)q];
	if (i.goals[0].when.metric == Metric::MamieQuality)
	{
		mamieFrom = 0;
		for (const BottleLot& b : sim.bottles) mamieFrom = std::max(mamieFrom, b.id);
	}
	post(sim, MailKind::Letter, i.from, i.title, i.text);
}
std::vector<int> Story::activeQuests() const
{
	std::vector<int> list;
	for (int i = 0; i < (int)quests().size(); i++) if (opened[(size_t)i] && !done[(size_t)i]) list.push_back(i);
	return list;
}
int Story::chapter() const
{
	const std::vector<int> open = activeQuests();
	return open.empty() ? (int)chapters().size() - 1 : quests()[(size_t)open[0]].chapter;
}

void Story::advanceQuests(Sim& sim)
{
	for (int i : activeQuests())
	{
		const QuestInfo& q = quests()[(size_t)i];
		bool all = true;
		for (const Objective& o : q.goals) if (o.text && !met(sim, o.when)) all = false;
		if (!all) continue;
		done[(size_t)i] = 1;
		giveMoney(sim, q.money);
		addReputation(sim, q.reputation);
		sim.notes.push_back({Tone::Good, std::string("Doel gehaald: ") + q.title, fill(q.done) + " (+" + euros(q.money) + ")"});
		if (q.event) due.push_back({q.event, sim.day + 1});
		break;                                     // one per step keeps the messages apart
	}
	for (int i = 0; i < (int)quests().size(); i++) if (available(i)) { openQuest(sim, i); break; }
}

QuestCard Story::questCard(const Sim& sim, int quest) const
{
	const QuestInfo& q = quests()[(size_t)quest];
	QuestCard card;
	card.title = fill(q.title); card.text = fill(q.text); card.reward = q.money; card.xp = q.xp;
	card.from = info(q.from).name; card.chapter = chapters()[(size_t)q.chapter].title;
	for (const Objective& o : q.goals)
	{
		if (!o.text) continue;
		const float have = value(sim, o.when);
		Step s;
		s.done = questDone(quest) || have >= o.when.target;
		s.progress = s.done ? 1.f : clampUnit(have / o.when.target);
		s.text = o.text;
		if (o.when.target > 1) s.text += " (" + whole(std::floor(s.done ? o.when.target : std::fmax(have, 0.f))) + " van " + whole(o.when.target) + ")";
		card.progress += s.progress;
		card.steps.push_back(s);
	}
	card.progress /= (float)card.steps.size();
	return card;
}
std::vector<AchievementCard> Story::achievementCards(const Sim& sim) const
{
	std::vector<AchievementCard> cards;
	for (size_t i = 0; i < achievements().size(); i++)
	{
		const AchievementInfo& a = achievements()[i];
		const bool reached = achieved((int)i);
		if (a.hidden && !reached) cards.push_back({"???", "Een verborgen prestatie.", 0, false});
		else cards.push_back({a.title, a.text, reached ? 1.f : clampUnit(value(sim, a.when) / a.when.target), reached});
	}
	return cards;
}

void Story::skipTutorial(Sim& sim)
{
	for (size_t i = 0; i < quests().size(); i++)
		if (quests()[i].chapter == 0 && !done[i])
		{
			done[i] = opened[i] = 1;
			if (quests()[i].event) due.push_back({quests()[i].event, sim.day + 1});
		}
	for (size_t i = 0; i < letters().size(); i++) if (std::strncmp(letters()[i].id, "tip_", 4) == 0 && std::strcmp(letters()[i].id, "tip_wedstrijd") != 0) sent[i] = 1;
}

Hint Story::hint(const Sim& sim) const
{
	const std::vector<int> open = activeQuests();
	if (open.empty()) return {"Alle doelen zijn gehaald. Het domein is van jou.", Focus::None, -1};
	const Objective* goal = nullptr;
	for (const Objective& o : quests()[(size_t)open[0]].goals) if (o.text && !met(sim, o.when)) { goal = &o; break; }
	if (!goal) return {};

	// The plot that fits best: the one with the highest score, or -1.
	auto best = [&](auto score) {
		int found = -1;
		float top = 0;
		for (int i = 0; i < (int)sim.plots.size(); i++)
		{
			if (!sim.plotOwned(i)) continue;
			const float s = score(sim.plots[(size_t)i], i);
			if (s > top) { top = s; found = i; }
		}
		return found; };
	auto nearness = [&](int plot) { float x, y; Sim::plotCentre(plot, x, y); return 1000.f - std::hypot(x - 30.f, y); };
	auto busy = [&](int plot, const char* text) { return Hint{sim.jobForPlot(plot) ? "Er wordt aan gewerkt. Je kunt de tijd sneller zetten." : text, Focus::Plot, plot}; };
	auto ground = [&]() {
		int p = best([&](const Plot& q, int i) { return q.state == PlotState::Cleared ? nearness(i) : 0.f; });
		if (p >= 0) return busy(p, "Dit veld is geruimd. Klik erop en kies Ploegen.");
		p = best([&](const Plot& q, int i) { return q.state == PlotState::Overgrown ? nearness(i) + (sim.jobForPlot(i) ? 1000.f : 0.f) : 0.f; });
		return p >= 0 ? busy(p, "Klik op dit verwilderde veld en kies Ruimen.") : Hint{"Koop een tile om nieuwe grond te krijgen.", Focus::Land, -1}; };
	auto harvest = [&]() -> Hint {
		const int p = best([](const Plot& q, int) { return q.planted() && !q.harvested ? q.ripeness * (q.maturity > 0.12f ? 1.f : 0.1f) + 0.001f : 0.f; });
		if (p < 0 || sim.dayOfYear() < 14) return {std::string("Het is ") + monthName(month(sim)) + ". De druiven zijn pas in september of oktober rijp. Houd de velden tot die tijd vochtig en vrij van onkruid.", Focus::Plot, p};
		const Plot& q = sim.plots[(size_t)p];
		return isRipe(q) ? busy(p, "Deze druiven zijn rijp. Klik op het veld en kies Oogsten.") : Hint{"De druiven zijn voor " + whole(std::fmin(q.ripeness, 1.f) * 100.f) + "% rijp. Wacht tot ze in " + monthName(harvestMonth(q.variety)) + " op hun best zijn.", Focus::Plot, p}; };

	switch (goal->when.metric)
	{
	case Metric::WeededPlots:
	{
		const int p = best([&](const Plot& q, int i) { return q.planted() ? nearness(i) + (sim.jobForPlot(i) ? 1000.f : 0.f) : 0.f; });
		return busy(p, "Klik op dit veld met oude stokken en kies Wieden.");
	}
	case Metric::BottlesSold:
		if (bottleStock(sim)) return {"Open de markt en verkoop een paar flessen.", Focus::Market, -1};
		break;
	case Metric::OpenedPlots: return ground();
	case Metric::NewVines:
	{
		const int p = best([&](const Plot& q, int i) { return q.state == PlotState::Tilled ? nearness(i) : 0.f; });
		if (p < 0) return ground();
		if (sim.season() == 3) return {"De grond is te koud om te planten. Vanaf maart kan het weer.", Focus::None, -1};
		if (sim.money < sim.seedPrice(Variety::Merlot, false) && !sim.jobForPlot(p)) return {"Je hebt te weinig geld voor zaad. Verkoop flessen op de markt.", Focus::Market, -1};
		return busy(p, "Klik op het geploegde veld en kies Planten. Zaad is goedkoop, een stek geeft eerder druiven.");
	}
	case Metric::HealthyPlots:
	{
		int p = best([](const Plot& q, int) { return q.planted() && q.weeds >= 0.35f ? q.weeds : 0.f; });
		if (p >= 0) return busy(p, "Hier staat te veel onkruid. Klik op het veld en kies Wieden.");
		p = best([](const Plot& q, int) { return q.planted() && q.moisture < 0.3f ? 1.f - q.moisture : 0.f; });
		if (p >= 0 && sim.season() != 3) return busy(p, "Deze grond is droog. Klik op het veld en kies Water geven.");
		p = best([](const Plot& q, int) { return q.planted() && q.disease > 0.1f ? q.disease : 0.f; });
		if (p >= 0) return busy(p, "Deze stokken zijn ziek. Klik op het veld en kies Spuiten.");
		if (census.planted < 3) return ground();
		return {"Je stokken knappen op. Houd ze een paar dagen schoon en vochtig.", Focus::None, -1};
	}
	case Metric::Harvests: return harvest();
	case Metric::Pressed:
		if (!sim.grapes.empty()) return {"Klik op het huis om naar binnen te gaan, en laat je druiven persen.", Focus::Cellar, -1};
		return harvest();
	case Metric::Bottled:
		if (sim.money < 1 && !sim.wines.empty()) return {"Je hebt geld nodig voor flessen en kurken. Verkoop iets op de markt of leen een klein bedrag bij de bank.", Focus::Market, -1};
		for (const WineLot& w : sim.wines) if (!w.fermenting) return {"De wijn is klaar met gisten. Klik op het huis en kies Bottelen.", Focus::Cellar, -1};
		if (!sim.wines.empty()) return {"De wijn gist nog ongeveer " + whole(std::fmax(1.f, 5.f - sim.wines[0].days)) + " dagen.", Focus::Cellar, -1};
		if (!sim.grapes.empty()) return {"Klik op het huis om naar binnen te gaan, en laat je druiven persen.", Focus::Cellar, -1};
		return harvest();
	case Metric::ContractsDone:
		for (const Contract& c : sim.contracts) if (c.accepted) return {"Je hebt een bestelling aangenomen van " + c.client + ". Lever binnen " + whole((float)c.daysLeft) + " dagen.", Focus::Orders, -1};
		return {"Bekijk de bestellingen en neem er een aan die bij je wijn past.", Focus::Orders, -1};
	case Metric::WinterPruned:
		if (sim.dayOfYear() < 39) return {"Snoeien kan vanaf december, als de stokken slapen.", Focus::None, -1};
		return busy(best([&](const Plot& q, int i) { return q.planted() && !q.pruned ? nearness(i) : 0.f; }), "Klik op een kaal veld en kies Snoeien.");
	case Metric::Entered:
		if (!competitionOpen(sim)) return {"De inschrijving voor de wedstrijd opent in december. Bewaar drie flessen van je beste wijn.", Focus::Cellar, -1};
		break;
	default: break;
	}
	std::string text = goal->text;
	if (goal->when.target > 1) text += " (" + whole(std::floor(std::fmin(value(sim, goal->when), goal->when.target))) + " van " + whole(goal->when.target) + ")";
	return {text + ".", goal->focus, -1};
}

void Story::checkAchievements(const Sim& sim)
{
	for (size_t i = 0; i < achievements().size(); i++)
		if (!earnedAchievements[i] && met(sim, achievements()[i].when)) { earnedAchievements[i] = 1; freshAchievements.push_back((int)i); }
}

// ---------------------------------------------------------------- days

void Story::newDay(Sim& sim)
{
	const int before = today;
	today = sim.day;
	storms += sim.forecast[0] == Weather::Storm;
	frosts += sim.forecast[0] == Weather::Frost;
	for (const BottleLot& b : sim.bottles) if (b.variety == Variety::Mamie && b.id > mamieFrom) mamieQuality = std::fmax(mamieQuality, b.quality);

	if (sim.dayOfYear() == CompetitionDay) runCompetition(sim);
	if (today / YearDays != before / YearDays) closeYear(sim);

	// Regulars order again by themselves.
	if (today % 6 == 0)
	{
		std::vector<int> ready;
		for (int i = 0; i < (int)clients().size(); i++)
			if (loyal(i) && std::none_of(sim.contracts.begin(), sim.contracts.end(), [&](const Contract& c) { return c.client == clients()[(size_t)i].name; })) ready.push_back(i);
		if (!ready.empty() && sim.contracts.size() < 7) specialOrder(sim, clients()[(size_t)ready[(size_t)pick((int)ready.size())]].name, 1.15f, 18);
	}

	if (current.open())
	{
		if (--current.daysLeft <= 0) resolve(sim, choiceCount() - 1);
		return;
	}
	for (size_t i = 0; i < due.size(); i++)
		if (due[i].day <= today)
		{
			const int e = findId(events(), due[i].event);
			due.erase(due.begin() + (long)i);
			if (e >= 0) { startEvent(sim, e); return; }
			break;
		}
	if (today >= nextEventDay) pickEvent(sim);
}

void Story::closeYear(Sim& sim)
{
	YearReport r;
	r.year = sim.year() - 1;
	r.earned = sim.earned - yearStart.earned;
	r.bestQuality = sim.bestQuality;
	r.bottlesSold = sim.bottlesSold - yearStart.bottlesSold;
	r.contracts = sim.contractsDone - yearStart.contracts;
	r.visitors = sim.visitors - yearStart.visitors;
	std::string text = "Jaar " + whole((float)r.year) + " in cijfers. U verdiende " + euros(r.earned) + " en verkocht " + whole((float)r.bottlesSold) + " flessen. Geleverde bestellingen: " + whole((float)r.contracts) + ".";
	if (r.visitors) text += " U ontving " + whole((float)r.visitors) + " gasten.";
	if (r.bestQuality > 0) text += " Uw beste wijn tot nu toe kreeg " + whole(r.bestQuality) + " punten.";
	if (!years.empty()) text += r.earned > years.back().earned ? " Dat is een beter jaar dan het vorige. Uw grootmoeder zou er 'niet slecht' van hebben gemaakt." : " Het vorige jaar bracht meer op. De stokken weten dat niet, dus begint u gerust opnieuw.";
	else text += " Voor een eerste jaar heb ik mappen gezien die een stuk dunner waren.";
	years.push_back(r);
	yearStart = {sim.year(), sim.earned, sim.bestQuality, sim.bottlesSold, sim.contractsDone, sim.visitors};
	post(sim, MailKind::Result, Person::Delmas, "Het jaaroverzicht", text);
}

// ---------------------------------------------------------------- clients

void Story::watchContracts(Sim& sim)
{
	std::vector<Seen> gone;
	for (const Seen& s : seen)
		if (std::none_of(sim.contracts.begin(), sim.contracts.end(), [&](const Contract& c) { return c.id == s.id; })) gone.push_back(s);
	// What was delivered had, in case of doubt, the most days left.
	std::stable_sort(gone.begin(), gone.end(), [](const Seen& a, const Seen& b) { return a.daysLeft > b.daysLeft; });
	int delivered = sim.contractsDone - contractsSeen;
	contractsSeen = sim.contractsDone;
	for (const Seen& s : gone)
	{
		const bool good = delivered-- > 0;
		int who = -1;
		for (int i = 0; i < (int)clients().size(); i++) if (s.client == clients()[(size_t)i].name) who = i;
		if (who < 0 || (!good && !s.accepted)) continue;
		const ClientInfo& c = clients()[(size_t)who];
		const Person from = s.client == "Bistro Chez Colette" ? Person::Colette : Person::Village;
		int& n = served[(size_t)who];
		if (good)
		{
			n++;
			if (from == Person::Colette) befriend(from, 4);
			if (n == 1) post(sim, MailKind::Post, from, std::string(c.name) + " bedankt je", std::string(c.thanks) + "\n\n" + c.contact);
			if (n == LoyalAt)
			{
				post(sim, MailKind::Post, from, std::string(c.name) + " is nu een vaste klant", std::string(c.loyal) + "\n\n" + c.contact);
				addReputation(sim, 2);
				specialOrder(sim, c.name, 1.25f, 24);
			}
		}
		else
		{
			n = std::min(n, LoyalAt - 1);
			if (from == Person::Colette) befriend(from, -8);
			post(sim, MailKind::Post, from, std::string(c.name) + " is teleurgesteld", std::string(c.angry) + "\n\n" + c.contact);
		}
	}
	seen.clear();
	for (const Contract& c : sim.contracts) seen.push_back({c.id, c.client, c.daysLeft, c.accepted});
}

void Story::specialOrder(Sim& sim, const std::string& client, float factor, int days)
{
	Contract c;
	c.id = nextId++;
	c.client = client;
	// A quality that this estate has shown it can reach.
	c.minQuality = (int)std::fmin(92.f, std::fmax(45.f, std::fmin(sim.bestQuality - 5.f, 48.f + sim.reputation * 0.35f)));
	c.count = std::max(6, (int)((1.5f + sim.reputation / 14.f + (float)sim.ownedTiles() * 0.12f) * random(0.9f, 1.5f)) * 6);
	c.daysLeft = days;
	c.pricePer = std::round(11.f * 0.32f * std::exp(0.0225f * ((float)c.minQuality - 10.f)) * 1.5f * factor * (1.f + sim.reputation / 220.f) * 10.f) / 10.f;
	sim.contracts.push_back(c);
	seen.push_back({c.id, c.client, c.daysLeft, false});
	sim.notes.push_back({Tone::Info, "Bestelling van " + client, whole((float)c.count) + " flessen van minstens " + whole((float)c.minQuality) + " punten. Kijk bij de bestellingen."});
}

// ---------------------------------------------------------------- competition

bool Story::competitionOpen(const Sim& sim) const { return sim.dayOfYear() >= AnnounceDay && sim.dayOfYear() < CompetitionDay; }

std::string Story::enterCompetition(const Sim& sim, int lot)
{
	if (!competitionOpen(sim)) return "De inschrijving is nu niet open.";
	for (const BottleLot& b : sim.bottles) if (b.id == lot)
	{
		if (b.old) return "De jury neemt alleen wijn aan die je zelf hebt gemaakt.";
		if (b.count < 3) return "De jury heeft drie flessen nodig.";
		entryLot = lot;
		return "";
	}
	return "Deze flessen zijn er niet meer.";
}

void Story::runCompetition(Sim& sim)
{
	BottleLot* wine = nullptr;
	for (BottleLot& b : sim.bottles) if (b.id == entryLot && b.count >= 3) wine = &b;
	if (!wine) for (BottleLot& b : sim.bottles) if (!b.old && b.count >= 3 && (!wine || b.quality > wine->quality)) wine = &b;
	entryLot = -1;

	CompetitionResult r;
	r.year = sim.year();
	for (const RivalInfo& v : rivals())
		r.ranking.push_back({v.estate, v.wine, std::fmin(98.f, v.score + v.growth * (float)std::min(r.year - 1, 12) + random(-v.spread, v.spread)), false});
	float score = 0;
	if (wine)
	{
		score = std::fmin(100.f, wine->quality + random(-4, 4));
		r.ranking.push_back({domain, std::string(info(wine->variety).name) + " jaar " + whole((float)wine->vintage), score, true});
	}
	std::stable_sort(r.ranking.begin(), r.ranking.end(), [](const Standing& a, const Standing& b) { return a.score > b.score; });

	if (wine)
	{
		entered++;
		for (size_t i = 0; i < r.ranking.size(); i++) if (r.ranking[i].own) r.place = (int)i + 1;
		r.medal = score >= 91 ? 3 : score >= 83 ? 2 : score >= 75 ? 1 : 0;
		static const float prizes[] = {0, 400, 1000, 2500}, fame[] = {0, 5, 9, 15};
		static const char* medals[] = {"geen medaille", "brons", "zilver", "goud"};
		r.prize = prizes[r.medal] + (r.place == 1 ? 1500.f : 0.f);
		addReputation(sim, fame[r.medal] + (r.place == 1 ? 4.f : 0.f));
		giveMoney(sim, r.prize);
		if (r.medal) sim.medals++;
		gold += r.medal == 3;
		wins += r.place == 1;
		befriend(Person::Bernard, r.place == 1 ? 6 : 1);
		r.jury = score >= 91 ? "'Lang, diep en trefzeker. De jury was enige tijd stil.'"
			: score >= 83 ? "'Mooi in balans, met een eigen karakter. Hier werkt iemand die oplet.'"
			: score >= 75 ? "'Eerlijke wijn met een goede kern. Volgend jaar iets meer geduld.'"
			: score >= 60 ? "'Drinkbaar. Dat bedoelen wij vriendelijk.'" : "'De jury heeft het glas leeggemaakt. In de plantenbak.'";
		wine->count -= 3;
		if (wine->count <= 0) sim.bottles.erase(sim.bottles.begin() + (wine - sim.bottles.data()));
		std::string text = "Plaats " + whole((float)r.place) + " van " + whole((float)r.ranking.size()) + " met " + whole(score) + " punten: " + medals[r.medal] + ".";
		if (r.prize > 0) text += " Je wint " + euros(r.prize) + ".";
		text += "\n\nDe jury schrijft: " + r.jury;
		if (r.place == 1) text += "\n\nBernard Lacroix komt je hand schudden. Hij houdt hem net iets langer vast dan nodig.";
		else text += "\n\nWinnaar is " + r.ranking[0].estate + " met " + whole(r.ranking[0].score) + " punten.";
		post(sim, MailKind::Result, Person::Josiane, "Uitslag van het Concours des Vins", text);
	}
	else post(sim, MailKind::Result, Person::Josiane, "Uitslag van het Concours des Vins",
		"Je had dit jaar geen drie flessen van eigen wijn om in te sturen. Winnaar is " + r.ranking[0].estate + " met " + whole(r.ranking[0].score) + " punten. Volgend jaar houden we een plaats voor je vrij.");
	lastCompetition = r;
}

// ---------------------------------------------------------------- events

const char* Story::monthName(int m)
{
	static const char* names[] = {"januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december"};
	return names[(m + 11) % 12];
}

void Story::befriend(Person p, int amount) { int& f = friends[(size_t)p]; f = std::min(100, std::max(0, f + amount)); }

void Story::pickEvent(Sim& sim)
{
	std::vector<int> fit;
	float total = 0;
	for (int i = 0; i < (int)events().size(); i++)
	{
		const EventInfo& e = events()[(size_t)i];
		if (!(e.seasons >> sim.season() & 1)) continue;
		if (lastRun[(size_t)i] >= 0 && today - lastRun[(size_t)i] < e.cooldown) continue;
		if (!met(sim, e.needs[0]) || !met(sim, e.needs[1])) continue;
		fit.push_back(i);
		total += e.weight;
	}
	if (fit.empty()) return;
	float at = random() * total;
	int chosen = fit.back();
	for (int i : fit) { at -= events()[(size_t)i].weight; if (at <= 0) { chosen = i; break; } }
	startEvent(sim, chosen);
}

void Story::startEvent(Sim& sim, int e)
{
	current = {};
	current.event = e;
	current.daysLeft = 3;
	current.scale = std::fmin(12.f, 1.f + sim.earned / 12000.f);
	if (sim.workers.size() > 1) current.worker = sim.workers[(size_t)(1 + pick((int)sim.workers.size() - 1))].name;
	lastRun[(size_t)e] = today;
}

std::string Story::eventText() const { return event() ? fill(event()->text) : ""; }
int Story::choiceCount() const { int n = 0; if (event()) for (const Choice& c : event()->choices) n += c.label != nullptr; return n; }
float Story::choiceCost(int c) const { return c >= 0 && c < choiceCount() ? roundTo5(event()->choices[c].cost * current.scale) : 0.f; }
std::string Story::choiceLabel(int c) const
{
	if (c < 0 || c >= choiceCount()) return "";
	std::string text = fill(event()->choices[c].label);
	const float cost = choiceCost(c);
	const int bottles = event()->choices[c].bottles;
	if (cost > 0) text += " (" + euros(cost) + ")";
	if (bottles) text += " (" + whole((float)bottles) + (bottles == 1 ? " fles)" : " flessen)");
	return text;
}
std::string Story::canChoose(const Sim& sim, int c) const
{
	if (!current.open()) return "Er is nu niets te beslissen.";
	if (c < 0 || c >= choiceCount()) return "Deze keuze bestaat niet.";
	if (choiceCost(c) > 0 && sim.money < choiceCost(c)) return "Je hebt " + euros(choiceCost(c)) + " nodig.";
	if (bottleStock(sim) < event()->choices[c].bottles) return "Je hebt niet genoeg flessen.";
	return "";
}
std::string Story::choose(Sim& sim, int c)
{
	const std::string why = canChoose(sim, c);
	if (!why.empty()) return why;
	answered++;
	resolve(sim, c);
	return "";
}

// The simplest wine goes first, so that nobody loses a prize wine to a village party.
static void takeBottles(Sim& sim, int n)
{
	while (n > 0 && !sim.bottles.empty())
	{
		auto cheap = std::min_element(sim.bottles.begin(), sim.bottles.end(), [&](const BottleLot& a, const BottleLot& b) { return sim.bottlePrice(a.variety, a.quality) < sim.bottlePrice(b.variety, b.quality); });
		const int take = std::min(n, cheap->count);
		cheap->count -= take; n -= take;
		if (cheap->count <= 0) sim.bottles.erase(cheap);
	}
}

void Story::resolve(Sim& sim, int c)
{
	const EventInfo& e = *event();
	const Choice& choice = e.choices[c];
	sim.money -= choiceCost(c);
	takeBottles(sim, choice.bottles);
	const Outcome& out = random() < choice.chance ? choice.good : choice.bad;
	std::string results;
	for (const Effect& f : out.effects)
	{
		const std::string line = apply(sim, f);
		if (!line.empty()) results += (results.empty() ? "" : ", ") + line;
	}
	if (out.next) due.push_back({out.next, today + out.nextDays});
	if (!results.empty()) { results[0] = (char)std::toupper((unsigned char)results[0]); results = "\n\n" + results + "."; }
	post(sim, MailKind::Result, e.from, e.title, out.text + results);
	current = {};
	nextEventDay = today + 4 + pick(4);
}

std::string Story::apply(Sim& sim, const Effect& e)
{
	// The fields that an effect touches: param of them at random, or all of them.
	std::vector<size_t> fields;
	auto choose = [&](PlotState state) {
		for (size_t i = 0; i < sim.plots.size(); i++) if (sim.plotOwned((int)i) && sim.plots[i].state == state && (state == PlotState::Planted || !sim.jobForPlot((int)i))) fields.push_back(i);
		const size_t want = state == PlotState::Planted ? (size_t)e.param : (size_t)e.amount;
		if (want) while (fields.size() > want) fields.erase(fields.begin() + pick((int)fields.size())); };
	auto change = [&](float Plot::* what, const char* more, const char* less) -> std::string {
		choose(PlotState::Planted);
		if (fields.empty()) return "";
		for (size_t i : fields) sim.plots[i].*what = clampUnit(sim.plots[i].*what + e.amount);
		sim.plotRevision++;
		return std::string(e.amount > 0 ? more : less) + " op " + (fields.size() == 1 ? "één veld" : whole((float)fields.size()) + " velden"); };

	switch (e.what)
	{
	case Do::Nothing: return "";
	case Do::Money:
	{
		const float m = roundTo5(e.amount * current.scale);
		giveMoney(sim, m);
		return m >= 0 ? "je krijgt " + euros(m) : "je betaalt " + euros(-m);
	}
	case Do::Reputation: addReputation(sim, e.amount); return std::string("reputatie ") + (e.amount > 0 ? "+" : "") + whole(e.amount);
	case Do::Friendship:
		befriend((Person)e.param, (int)e.amount);
		return std::string(info((Person)e.param).name) + (e.amount > 0 ? " waardeert dit" : " is teleurgesteld");
	case Do::Weeds: return change(&Plot::weeds, "meer onkruid", "minder onkruid");
	case Do::Disease: return change(&Plot::disease, "meer ziekte", "minder ziekte");
	case Do::Moisture: return change(&Plot::moisture, "vochtiger grond", "drogere grond");
	case Do::Fertility: return change(&Plot::fertility, "rijkere grond", "armere grond");
	case Do::Health: return change(&Plot::health, "gezondere stokken", "zwakkere stokken");
	case Do::Crop:
		choose(PlotState::Planted);
		if (fields.empty()) return "";
		for (size_t i : fields) sim.plots[i].crop = std::fmin(1.15f, sim.plots[i].crop * e.amount);
		return std::string(e.amount > 1 ? "meer druiven" : "minder druiven") + " op " + (fields.size() == 1 ? "één veld" : whole((float)fields.size()) + " velden");
	case Do::Demand:
		for (int v = 0; v < (int)sim.demand.size(); v++) if (e.param < 0 || e.param == v) sim.demand[(size_t)v] = std::fmin(1.6f, std::fmax(0.25f, sim.demand[(size_t)v] + e.amount));
		return std::string(e.amount > 0 ? "meer" : "minder") + " vraag naar " + (e.param < 0 ? "je wijn" : info((Variety)e.param).name);
	case Do::Bottles:
	{
		const int n = std::min(bottleStock(sim), (int)-e.amount);
		takeBottles(sim, n);
		return n > 0 ? "je verliest " + whole((float)n) + (n == 1 ? " fles" : " flessen") : "";
	}
	case Do::Skill:
		if (sim.workers.size() < 2) return "";
		for (Worker& w : sim.workers) if (!w.self) w.skill = std::fmin(2.f, std::fmax(0.5f, w.skill + e.amount));
		return e.amount > 0 ? "je mensen werken beter" : "je mensen werken minder goed";
	case Do::ClearPlots:
		choose(PlotState::Overgrown);
		if (fields.empty()) return "";
		for (size_t i : fields) { sim.plots[i].state = PlotState::Cleared; sim.plots[i].weeds = 0.25f; }
		sim.plotRevision++;
		return fields.size() == 1 ? "één veld is geruimd" : whole((float)fields.size()) + " velden zijn geruimd";
	case Do::SpecialOrder:
	{
		// The most demanding tables of the region, except when they already wait for an order.
		static const char* best[] = {"Sommelier A. Renard", "Château-hotel Montclair", "Le Petit Bouchon", "Restaurant La Treille"};
		const std::string client = best[pick(4)];
		specialOrder(sim, client, e.amount, 26);
		return "nieuwe bestelling van " + client;
	}
	}
	return "";
}

// ---------------------------------------------------------------- saving
// One fact per line: a word, then fields split by tabs. Tables are saved by id, so
// new quests, letters and events can be added without breaking old games.

static std::string escapeField(const std::string& s)
{
	std::string out;
	for (char c : s) { if (c == '\\') out += "\\\\"; else if (c == '\n') out += "\\n"; else if (c == '\t') out += "\\t"; else out += c; }
	return out;
}
static std::string unescapeField(const std::string& s)
{
	std::string out;
	for (size_t i = 0; i < s.size(); i++)
	{
		if (s[i] != '\\' || i + 1 >= s.size()) { out += s[i]; continue; }
		const char c = s[++i];
		out += c == 'n' ? '\n' : c == 't' ? '\t' : c;
	}
	return out;
}
static std::string exact(double v) { char b[40]; std::snprintf(b, sizeof b, "%.9g", v); return b; }

std::string Story::save() const
{
	std::string out = "STORY1\n";
	auto line = [&](const char* word, std::initializer_list<std::string> fields) { out += word; for (const std::string& f : fields) out += "\t" + escapeField(f); out += "\n"; };
	auto n = [](double v) { return exact(v); };
	line("state", {n(rng), n(nextMail), n(nextId), n(today), n(nextEventDay), n(answered), n(entered), n(gold), n(wins), n(storms), n(frosts), n(entryLot), n(contractsSeen), n(mamieQuality), n(mamieFrom)});
	line("domain", {domain});
	auto year = [&](const char* word, const YearReport& r) { line(word, {n(r.year), n(r.earned), n(r.bestQuality), n(r.bottlesSold), n(r.contracts), n(r.visitors)}); };
	year("yearstart", yearStart);
	for (const YearReport& r : years) year("year", r);
	for (size_t i = 0; i < friends.size(); i++) line("friend", {n((double)i), n(friends[i])});
	for (size_t i = 0; i < served.size(); i++) if (served[i]) line("client", {clients()[i].name, n(served[i])});
	for (size_t i = 0; i < done.size(); i++) if (opened[i]) line("quest", {quests()[i].id, n(done[i])});
	for (size_t i = 0; i < sent.size(); i++) if (sent[i]) line("sent", {letters()[i].id});
	for (size_t i = 0; i < earnedAchievements.size(); i++) if (earnedAchievements[i]) line("achievement", {achievements()[i].id});
	for (size_t i = 0; i < lastRun.size(); i++) if (lastRun[i] >= 0) line("ran", {events()[i].id, n(lastRun[i])});
	for (const Due& d : due) line("due", {d.event, n(d.day)});
	for (const Seen& s : seen) line("seen", {n(s.id), s.client, n(s.daysLeft), n(s.accepted)});
	for (const Mail& m : mail) line("mail", {n(m.id), n((int)m.kind), n((int)m.from), n(m.day), n(m.read), m.title, m.text});
	if (current.open()) line("event", {event()->id, n(current.daysLeft), n(current.scale), current.worker});
	if (lastCompetition.year)
	{
		const CompetitionResult& r = lastCompetition;
		line("competition", {n(r.year), n(r.place), n(r.medal), n(r.prize), r.jury});
		for (const Standing& s : r.ranking) line("standing", {s.estate, s.wine, n(s.score), n(s.own)});
	}
	line("end", {});
	return out;
}

bool Story::load(const std::string& text)
{
	if (text.compare(0, 7, "STORY1\n") != 0) return false;
	Story s(1);
	bool ended = false;
	for (size_t at = 7; at < text.size() && !ended;)
	{
		size_t end = text.find('\n', at);
		if (end == std::string::npos) end = text.size();
		std::vector<std::string> f;
		for (size_t from = at; from <= end;)
		{
			size_t tab = text.find('\t', from);
			if (tab == std::string::npos || tab > end) tab = end;
			f.push_back(unescapeField(text.substr(from, tab - from)));
			from = tab + 1;
		}
		at = end + 1;
		auto str = [&](size_t i) { return i < f.size() ? f[i] : std::string(); };
		auto val = [&](size_t i) { const double v = i < f.size() ? std::strtod(f[i].c_str(), nullptr) : 0.0; return std::isfinite(v) && std::fabs(v) < 4.3e9 ? v : 0.0; };
		auto num32 = [&](size_t i) { const double v = val(i); return std::fabs(v) < 2.1e9 ? (int)v : 0; };
		auto report = [&]() { YearReport r; r.year = num32(1); r.earned = (float)val(2); r.bestQuality = (float)val(3); r.bottlesSold = num32(4); r.contracts = num32(5); r.visitors = num32(6); return r; };
		const std::string& word = f[0];
		if (word == "state")
		{
			s.rng = val(1) >= 1 ? (uint32_t)val(1) : 1u;
			int* fields[] = {&s.nextMail, &s.nextId, &s.today, &s.nextEventDay, &s.answered, &s.entered, &s.gold, &s.wins, &s.storms, &s.frosts, &s.entryLot, &s.contractsSeen};
			for (size_t i = 0; i < 12; i++) *fields[i] = num32(i + 2);
			s.mamieQuality = (float)val(14); s.mamieFrom = num32(15);
		}
		else if (word == "domain") s.domain = str(1);
		else if (word == "yearstart") s.yearStart = report();
		else if (word == "year") s.years.push_back(report());
		else if (word == "friend") { const int i = num32(1); if (i >= 0 && i < (int)s.friends.size()) s.friends[(size_t)i] = std::min(100, std::max(0, num32(2))); }
		else if (word == "client") { for (size_t i = 0; i < clients().size(); i++) if (str(1) == clients()[i].name) s.served[i] = num32(2); }
		else if (word == "quest") { const int i = findId(quests(), str(1)); if (i >= 0) { s.opened[(size_t)i] = 1; s.done[(size_t)i] = num32(2) != 0; } }
		else if (word == "sent") { const int i = findId(letters(), str(1)); if (i >= 0) s.sent[(size_t)i] = 1; }
		else if (word == "achievement") { const int i = findId(achievements(), str(1)); if (i >= 0) s.earnedAchievements[(size_t)i] = 1; }
		else if (word == "ran") { const int i = findId(events(), str(1)); if (i >= 0) s.lastRun[(size_t)i] = num32(2); }
		else if (word == "due") s.due.push_back({str(1), num32(2)});
		else if (word == "seen") s.seen.push_back({num32(1), str(2), num32(3), num32(4) != 0});
		else if (word == "mail")
		{
			Mail m;
			m.id = num32(1); m.day = num32(4); m.read = num32(5) != 0; m.title = str(6); m.text = str(7);
			m.kind = (MailKind)std::min((int)MailKind::Result, std::max(0, num32(2)));
			m.from = (Person)std::min((int)Person::Count - 1, std::max(0, num32(3)));
			s.mail.push_back(m);
		}
		else if (word == "event")
		{
			s.current.event = findId(events(), str(1));
			s.current.daysLeft = num32(2); s.current.scale = (float)val(3); s.current.worker = str(4);
		}
		else if (word == "competition") { CompetitionResult& r = s.lastCompetition; r.year = num32(1); r.place = num32(2); r.medal = std::min(3, std::max(0, num32(3))); r.prize = (float)val(4); r.jury = str(5); }
		else if (word == "standing") s.lastCompetition.ranking.push_back({str(1), str(2), (float)val(3), num32(4) != 0});
		else if (word == "end") ended = true;
	}
	if (!ended) return false;                      // the file was cut off
	*this = s;
	return true;
}
}
