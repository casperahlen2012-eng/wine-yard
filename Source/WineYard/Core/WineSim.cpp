#include "WineSim.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>

namespace wy
{
static float clamp01(float v) { return std::fmin(std::fmax(v, 0.f), 1.f); }
static float ramp(float v, float a, float b) { return clamp01((v - a) / (b - a)); }
static std::string euro(float v) { char b[32]; std::snprintf(b, sizeof b, "€%d", (int)std::lround(v)); return b; }
static std::string num(float v) { char b[32]; std::snprintf(b, sizeof b, "%d", (int)std::lround(v)); return b; }

// Where work in the winery happens: at the door of the old barn.
static constexpr float BarnDoorX = 31.f, BarnDoorY = -27.f;
struct Rect { float x, y, hx, hy; };
static const Rect House = {62, 0, 7, 13.5f}, Barn = {42, -29, 9, 6};

static const Goal Goals[] = {
	{"Lieve kleinkind", "Het huis is nu van jou. De tuin is verwilderd, maar achter het huis staan nog drie veldjes met mijn oude stokken. Wied er eerst één, dan zie je wat er nog leeft.", 60},
	{"De flessen achter de trap", "Achter de keldertrap liggen nog een paar flessen van opa. Verkoop er minstens zes op de markt, dan heb je weer wat geld.", 40},
	{"Nieuwe grond", "Ruim een overwoekerd veld en ploeg het. Zwaar werk met mijn oude spullen, dat weet ik nog.", 50},
	{"Je eerste rij", "Koop zaden of stekken en plant je eigen wijngaard. Stekken zijn duurder, maar geven eerder druiven.", 80},
	{"Goed verzorgen", "Een wijnstok wil water, een schone bodem en aandacht. Zorg dat drie veldjes gezond en beplant zijn.", 80},
	{"De eerste oogst", "Als de druiven donker en zoet zijn, pluk je ze. Te vroeg is zuur, te laat is jam.", 120},
	{"Mijn oude pers", "In de schuur staat de mandpers van opa. Pers je druiven en laat het sap gisten.", 100},
	{"Je eigen fles", "Bottel je eerste wijn. Zet er gerust mijn naam op het etiket.", 150},
	{"Een klant in het dorp", "Restaurants vragen vaak om wijn. Neem een bestelling aan en lever op tijd.", 200},
	{"Hulp in de wijngaard", "Alleen red je het niet. Neem iemand in dienst.", 200},
	{"Dak boven je hoofd", "Het lekt al jaren. Knap het wijnhuis op.", 400},
	{"Het land van de buren", "De buurman wil verkopen. Breid het domein uit met een extra tile.", 500},
	{"Een wijn om trots op te zijn", "Maak een wijn van minstens 85 punten.", 800},
	{"Goud", "Win een medaille op de wijnwedstrijd in de winter.", 1500},
	{"Grand domaine", "Maak van ons huis weer het mooiste domein van de streek.", 5000},
};
int Sim::goalCount() { return (int)(sizeof Goals / sizeof Goals[0]); }
const Goal* Sim::goal() const { return goalIndex < goalCount() ? &Goals[goalIndex] : nullptr; }

float Sim::random()
{
	rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5;
	return (float)(rng & 0xFFFFFF) / 16777216.f;
}

void Sim::say(Tone t, const std::string& title, const std::string& text) { notes.push_back({t, title, text}); }
void Sim::sayAt(Tone t, const std::string& title, const std::string& text, int plot)
{
	Note n{t, title, text};
	plotCentre(plot, n.x, n.y);
	n.located = true;
	notes.push_back(n);
}

Sim::Sim(uint32_t seed)
{
	rng = seed ? seed * 2654435761u : 1u;
	if (!rng) rng = 1;
	for (int i = 0; i < 8; i++) random();
	plots.resize(GridPlots * GridPlots);
	tiles.assign(GridTiles * GridTiles, 0);
	for (int tx = 2; tx < 4; tx++) for (int ty = 2; ty < 4; ty++) tiles[ty * GridTiles + tx] = 1;
	buildings.assign((int)Building::Count, 0);
	for (int b = 0; b < (int)Building::Count; b++) sites.push_back({info((Building)b).x, info((Building)b).y, 0});
	upgrades.assign((int)Upgrade::Count, 0);
	marketIndex.assign((int)Variety::Count, 1.f);
	demand.assign((int)Variety::Count, 1.f);
	for (int i = 0; i < (int)plots.size(); i++)
	{
		Plot& p = plots[i];
		float x, y;
		plotCentre(i, x, y);
		float s = std::sin(x * 0.011f + 1.3f) + std::cos(y * 0.013f + x * 0.004f);
		p.soil = s < -0.55f ? Soil::Gravel : s < 0.65f ? Soil::Clay : Soil::Limestone;
		p.weeds = 1;
		p.fertility = random(0.45f, 0.8f);
		p.moisture = random(0.4f, 0.7f);
		if (x > 0 && x < 100 && std::fabs(y) < 40) p.state = PlotState::Blocked;
	}
	// Grandmother's neglected old vines, left of the drive so they are in view at the start.
	for (float y : {-50.f, -70.f, -90.f})
	{
		Plot& p = plots[plotAt(30, y)];
		p.state = PlotState::Planted; p.variety = Variety::Mamie; p.soil = Soil::Clay;
		p.maturity = 0.45f; p.age = 46; p.weeds = 0.85f; p.health = 0.55f; p.disease = 0.12f;
	}
	Worker me;
	me.name = "Jij"; me.self = true; me.x = 34; me.y = 4;
	workers.push_back(me);
	addBottles(Variety::Mamie, -11, 18, 71, true);
	for (int i = 0; i < 5; i++) forecast.push_back(weatherFor(i));
	forecast[0] = Weather::Sunny;
	rollCandidates();
	rollContracts();
	say(Tone::Letter, Goals[0].title, Goals[0].text);
}

// ---------------------------------------------------------------- land

int Sim::plotAt(float x, float y)
{
	int px = (int)std::floor((x + WorldHalf) / PlotSize), py = (int)std::floor((y + WorldHalf) / PlotSize);
	return px < 0 || py < 0 || px >= GridPlots || py >= GridPlots ? -1 : py * GridPlots + px;
}
void Sim::plotCentre(int plot, float& x, float& y)
{
	x = (plot % GridPlots + 0.5f) * PlotSize - WorldHalf;
	y = (plot / GridPlots + 0.5f) * PlotSize - WorldHalf;
}
bool Sim::owned(int tx, int ty) const { return tx >= 0 && ty >= 0 && tx < GridTiles && ty < GridTiles && tiles[ty * GridTiles + tx]; }
bool Sim::plotOwned(int plot) const { return plot >= 0 && owned(plot % GridPlots / PlotsPerTile, plot / GridPlots / PlotsPerTile); }
bool Sim::canBuyTile(int tx, int ty) const
{
	if (tx < 0 || ty < 0 || tx >= GridTiles || ty >= GridTiles || owned(tx, ty)) return false;
	return owned(tx - 1, ty) || owned(tx + 1, ty) || owned(tx, ty - 1) || owned(tx, ty + 1);
}
int Sim::ownedTiles() const { return (int)std::count(tiles.begin(), tiles.end(), 1); }
float Sim::tilePrice() const { return std::round(1400.f * std::pow(1.17f, (float)(ownedTiles() - 4)) / 50.f) * 50.f; }

std::string Sim::buyTile(int tx, int ty)
{
	if (owned(tx, ty)) return "Deze tile is al van jou.";
	if (!canBuyTile(tx, ty)) return "Je kunt alleen grond kopen die aan je domein grenst.";
	float cost = tilePrice();
	if (money < cost) return "Je hebt " + euro(cost) + " nodig.";
	money -= cost;
	tiles[ty * GridTiles + tx] = 1;
	plotRevision++;
	say(Tone::Good, "Grond gekocht", "Je domein telt nu " + num((float)ownedTiles()) + " tiles.");
	return "";
}

// ---------------------------------------------------------------- seasons

float Sim::leafAmount() const
{
	float t = yearTime();
	return std::fmin(ramp(t, 1.5f, 11.f), 1.f - ramp(t, 33.f, 37.5f));
}
float Sim::autumnAmount() const { return ramp(yearTime(), 27.f, 34.f); }

Weather Sim::weatherFor(int d)
{
	int s = d % YearDays / SeasonDays, in = d % YearDays;
	float r = random();
	if (s == 0) return in >= 2 && in <= 8 && r < 0.11f ? Weather::Frost : r < 0.45f ? Weather::Sunny : r < 0.72f ? Weather::Cloudy : Weather::Rain;
	if (s == 1) return r < 0.12f ? Weather::Heat : r < 0.17f ? Weather::Storm : r < 0.68f ? Weather::Sunny : r < 0.84f ? Weather::Cloudy : Weather::Rain;
	if (s == 2) return r < 0.03f ? Weather::Storm : r < 0.45f ? Weather::Sunny : r < 0.72f ? Weather::Cloudy : Weather::Rain;
	return r < 0.3f ? Weather::Snow : r < 0.55f ? Weather::Sunny : r < 0.85f ? Weather::Cloudy : Weather::Rain;
}

void Sim::rollWeather()
{
	forecast.erase(forecast.begin());
	forecast.push_back(weatherFor(day + 4));
	static const float base[] = {14, 25, 15, 4};
	temperature = base[season()] + random(-3, 3);
	switch (forecast[0])
	{
	case Weather::Heat: temperature = random(35, 39); break;
	case Weather::Frost: temperature = random(-4, -1); break;
	case Weather::Snow: temperature = random(-5, 0); break;
	case Weather::Rain: case Weather::Storm: temperature -= 4; break;
	default: break;
	}
}

float Sim::expectedQuality(const Plot& p) const
{
	const VarietyInfo& v = info(p.variety);
	float q = 44;
	q += p.soil == v.soil ? 11.f : 2.f;
	q += 14.f * p.health;
	q += p.pruned ? 7.f : 0.f;
	q += std::fmin(p.age * 0.9f, 10.f);
	q += 6.f * p.fertility;
	q -= 12.f * p.weeds + 20.f * p.disease;
	float r = p.ripeness;
	q += r < 1 ? -45.f * (1.f - r) : r < 1.18f ? 8.f : 8.f - 60.f * (r - 1.18f);
	return std::fmin(std::fmax(q, 5.f), 100.f);
}
float Sim::expectedKg(const Plot& p) const
{
	float k = VinesPerPlot * info(p.variety).yieldKg * p.maturity * p.crop * (0.45f + 0.55f * p.health) * (0.75f + 0.35f * p.fertility) * (1.f - 0.35f * p.weeds);
	return k * (has(Building::Bees) ? 1.08f : 1.f);
}

void Sim::growPlot(int i, Weather w)
{
	Plot& p = plots[i];
	const int d = dayOfYear(), s = season();
	const bool wet = w == Weather::Rain || w == Weather::Storm || w == Weather::Snow;
	const float dry = s == 1 ? 0.085f : s == 3 ? 0.01f : 0.045f;
	p.moisture = clamp01(p.moisture + (wet ? 0.32f : w == Weather::Heat ? -0.17f : -dry * (p.soil == Soil::Gravel ? 1.3f : 1.f)));
	if (p.drip) p.moisture = std::fmax(p.moisture, 0.62f);
	if (s != 3) p.weeds = clamp01(p.weeds + (p.state == PlotState::Planted ? 0.022f : 0.05f) * (s == 0 ? 1.4f : 1.f));
	if (p.state == PlotState::Tilled && p.weeds > 0.75f) { p.state = PlotState::Cleared; plotRevision++; }
	if (!p.planted()) return;

	const VarietyInfo& v = info(p.variety);
	p.age += 1.f / YearDays;
	if (s != 3) p.maturity = std::fmin(1.f, p.maturity + (p.health > 0.5f ? 1.f : 0.4f) * (has(Building::Nursery) ? 0.020f : 0.015f));
	p.fertility = clamp01(p.fertility - (s == 3 ? 0.f : 0.006f));

	const bool grows = d >= 2 && d < 36;
	if (grows)
	{
		float damp = wet ? 0.028f : p.moisture > 0.85f ? 0.012f : -0.004f;
		float spread = 0;
		const int x = i % GridPlots, y = i / GridPlots;
		for (int n : {x > 0 ? i - 1 : -1, x + 1 < GridPlots ? i + 1 : -1, y > 0 ? i - GridPlots : -1, y + 1 < GridPlots ? i + GridPlots : -1})
			if (n >= 0 && plots[n].planted()) spread += 0.012f * plots[n].disease;
		p.disease = clamp01(p.disease + (damp > 0 ? damp * (1.2f - v.resist) : damp) + spread * (1.f - v.resist));
	}
	else if (s == 3) p.disease *= 0.9f;

	float stress = p.moisture < 0.2f && grows ? (p.variety == Variety::Syrah ? 0.03f : 0.06f) : 0.f;
	float target = 1.f - 0.5f * p.disease - 0.35f * p.weeds;
	p.health = clamp01(p.health + (target - p.health) * 0.09f - stress);

	const float guard = has(Building::FrostGuard) ? 0.25f : 1.f;
	if (w == Weather::Frost && d >= 2) p.crop *= 1.f - guard * random(0.12f, 0.35f) * (p.variety == Variety::PinotNoir ? 1.3f : 1.f);
	if (w == Weather::Storm && d >= 10 && !p.harvested) p.crop *= 1.f - guard * random(0.1f, 0.3f);

	if (d >= 14 && d < 38 && !p.harvested)
	{
		float heat = w == Weather::Heat ? 1.35f : w == Weather::Sunny ? 1.12f : wet ? 0.72f : 0.95f;
		p.ripeness += heat / (float)(v.ripeDay - 14);
		if (p.ripeness >= 1 && p.ripeness - heat / (float)(v.ripeDay - 14) < 1)
			sayAt(Tone::Good, "Rijpe druiven", std::string(v.name) + " is klaar om te plukken.", i);
	}
	if (d == 38)
	{
		if (!p.harvested && p.maturity > 0.3f && p.ripeness > 0.5f) sayAt(Tone::Bad, "Oogst verloren", std::string("De ") + v.name + " is aan de stok verrot.", i);
		p.harvested = true;
		p.ripeness = 0;
		p.pruned = false;
	}
	if (d == 0) { p.harvested = false; p.ripeness = 0; p.crop = 1; }
}

void Sim::newDay()
{
	cash30[dayOfYear()] = money;
	day++;
	rollWeather();
	const Weather w = forecast[0];
	for (int i = 0; i < (int)plots.size(); i++)
		if (plotOwned(i) && plots[i].state != PlotState::Blocked) growPlot(i, w);
	plotRevision++;

	if (w == Weather::Frost) say(Tone::Bad, "Nachtvorst", has(Building::FrostGuard) ? "De vorstkaarsen hebben het ergste voorkomen." : "Een deel van de jonge knoppen is bevroren.");
	if (w == Weather::Storm) say(Tone::Bad, "Hagelstorm", has(Building::FrostGuard) ? "De netten vingen de meeste hagel op." : "De hagel heeft schade gedaan aan je wijnstokken.");
	if (w == Weather::Heat) say(Tone::Info, "Hittegolf", "De grond droogt snel uit. Geef op tijd water.");

	if (has(Building::Sheep))
		for (int n = 0, tries = 0; n < 4 && tries < 200; tries++)
		{
			int i = pick((int)plots.size());
			if (plotOwned(i) && plots[i].planted() && plots[i].weeds > 0.15f) { plots[i].weeds *= 0.35f; plots[i].fertility = clamp01(plots[i].fertility + 0.03f); n++; }
		}

	// Wages, upkeep and the bank.
	float costs = dailyCosts();
	money -= costs;
	if (money < -500)
	{
		// The bank steps in so that a bad year never ends the game.
		for (size_t i = workers.size(); i-- > 1;) fire((int)i);
		loan += 700; money += 700;
		say(Tone::Bad, "De bank helpt één keer extra", "Je stond te ver in het rood. Het personeel is vertrokken en je lening is €700 hoger.");
	}

	// The cellar.
	for (GrapeLot& g : grapes) { g.age += 1; if (g.age > 2) g.quality = std::fmax(5.f, g.quality - 5.f); }
	for (WineLot& l : wines)
	{
		l.days += 1;
		if (l.fermenting && l.days >= 5)
		{
			l.fermenting = false; l.days = 0;
			say(Tone::Good, "Klaar met gisten", std::string(info(l.variety).name) + ", " + num(l.litres) + " liter. Bottel de wijn of laat hem rijpen op vat.");
		}
		else if (l.barrel)
		{
			float cap = info(l.variety).ageCap, step = (cap - l.gained) * 0.055f;
			l.gained += step; l.quality = std::fmin(100.f, l.quality + step);
		}
	}
	for (BottleLot& b : bottles)
	{
		float cap = info(b.variety).ageCap * 0.35f, step = (cap - b.gained) * 0.02f;
		if (!b.old) { b.gained += step; b.quality = std::fmin(100.f, b.quality + step); }
	}

	// The market drifts and recovers from what you sold.
	for (int v = 0; v < (int)Variety::Count; v++)
	{
		marketIndex[v] = std::fmin(1.45f, std::fmax(0.65f, marketIndex[v] + (1.f - marketIndex[v]) * 0.05f + random(-0.05f, 0.05f)));
		demand[v] += (1.f - demand[v]) * 0.13f;
	}

	// Visitors buy the best bottles.
	int guests = 0;
	if (has(Building::TastingRoom)) guests = (int)(random(2, 7) * (0.5f + reputation / 40.f) * (season() == 3 ? 0.4f : 1.f) * (1.f + 0.35f * level(Upgrade::House)));
	if (guests > 0)
	{
		visitors += guests;
		float income = 0;
		int sold = 0;
		for (int g = 0; g < guests; g++)
		{
			auto best = std::max_element(bottles.begin(), bottles.end(), [](const BottleLot& a, const BottleLot& b) { return a.quality < b.quality; });
			income += 4;
			if (best == bottles.end()) continue;
			income += bottlePrice(best->variety, best->quality) / std::fmax(demand[(int)best->variety], 0.3f) * 1.2f;
			sold++; bottlesSold++;
			if (--best->count <= 0) bottles.erase(best);
		}
		earn(income);
		say(Tone::Good, "Proeflokaal", num((float)guests) + " gasten, " + num((float)sold) + " flessen verkocht, " + euro(income) + " verdiend.");
	}
	else if (level(Upgrade::House) >= 2 && random() < 0.3f)
	{
		float tip = random(20, 60) * level(Upgrade::House);
		earn(tip);
		say(Tone::Good, "Gasten op het domein", "Een gezelschap bleef slapen in het wijnhuis: " + euro(tip) + ".");
	}

	for (size_t i = contracts.size(); i-- > 0;)
	{
		Contract& c = contracts[i];
		if (--c.daysLeft > 0) continue;
		if (c.accepted)
		{
			reputation = std::fmax(0.f, reputation - 4);
			say(Tone::Bad, "Bestelling gemist", c.client + " heeft niets ontvangen. Je reputatie daalt.");
		}
		contracts.erase(contracts.begin() + (long)i);
	}
	if (day % 3 == 0) rollContracts();
	if (day % 8 == 0) rollCandidates();
	if (dayOfYear() == 42) competition();
	if (dayOfYear() == 0) say(Tone::Info, "Een nieuw jaar", "Jaar " + num((float)year()) + " begint. De knoppen gaan zo weer open.");
	if (dayOfYear() == 38) say(Tone::Info, "De winter begint", "Tijd om te snoeien. Gesnoeide stokken geven volgend jaar betere druiven.");
	runRules();
}

// ---------------------------------------------------------------- orders

std::string Sim::canOrder(Task t, int plot, Variety v, bool cutting) const
{
	if (!plotOwned(plot)) return "Dit stuk grond is niet van jou.";
	const Plot& p = plots[plot];
	if (p.state == PlotState::Blocked) return "Dit is het erf.";
	if (jobForPlot(plot)) return "Hier wordt al gewerkt.";
	if (money < info(t).materialCost) return "Je hebt niet genoeg geld voor het materiaal.";
	switch (t)
	{
	case Task::Clear: return p.state == PlotState::Overgrown ? "" : "Hier valt niets te ruimen.";
	case Task::Till: return p.state == PlotState::Cleared ? "" : p.state == PlotState::Overgrown ? "Ruim eerst het struikgewas." : "Dit veld is al geploegd of beplant.";
	case Task::Plant:
		if (p.state != PlotState::Tilled) return p.planted() ? "Hier staan al wijnstokken." : "Ploeg eerst de grond.";
		if (season() == 3) return "De grond is te koud. Wacht tot de lente.";
		if (v == Variety::Mamie && !cutting) return "Van oma's ras kun je alleen stekken nemen.";
		return money < seedPrice(v, cutting) ? "Je hebt " + euro(seedPrice(v, cutting)) + " nodig." : "";
	case Task::Weed: return p.weeds < 0.08f ? "Er staat geen onkruid." : p.state == PlotState::Overgrown ? "Dit veld moet je eerst ruimen." : "";
	default: break;
	}
	if (!p.planted()) return "Hier staan geen wijnstokken.";
	switch (t)
	{
	case Task::Water: return p.moisture > 0.85f ? "De grond is nat genoeg." : "";
	case Task::Fertilize: return p.fertility > 0.92f ? "De grond is rijk genoeg." : "";
	case Task::Prune: return p.pruned ? "Dit veld is al gesnoeid." : season() == 3 || dayOfYear() < 4 ? "" : "Snoeien doe je in de winter of het vroege voorjaar.";
	case Task::Spray: return p.disease < 0.04f ? "De stokken zijn gezond." : "";
	case Task::Harvest: return p.harvested || p.ripeness < 0.55f ? "Er zijn nog geen rijpe druiven." : "";
	default: return "";
	}
}

void Sim::addJob(Task t, int plot, int lot, float paid, Variety v, bool cutting)
{
	Job j;
	j.id = nextId++; j.task = t; j.plot = plot; j.lot = lot; j.paid = paid; j.variety = v; j.cutting = cutting;
	jobs.push_back(j);
}
std::string Sim::order(Task t, int plot, Variety v, bool cutting)
{
	std::string why = canOrder(t, plot, v, cutting);
	if (!why.empty()) return why;
	float cost = info(t).materialCost + (t == Task::Plant ? seedPrice(v, cutting) : 0.f);
	money -= cost;
	addJob(t, plot, -1, cost, v, cutting);
	return "";
}
std::string Sim::cancel(int plot)
{
	for (size_t i = 0; i < jobs.size(); i++)
		if (jobs[i].plot == plot)
		{
			for (Worker& w : workers) if (w.job == jobs[i].id) { w.job = -1; w.working = w.moving = false; w.path.clear(); }
			if (jobs[i].progress <= 0) money += jobs[i].paid;
			jobs.erase(jobs.begin() + (long)i);
			return "";
		}
	return "Hier staat geen werk gepland.";
}
const Job* Sim::jobForPlot(int plot) const { for (const Job& j : jobs) if (j.plot == plot) return &j; return nullptr; }
const Job* Sim::jobById(int id) const { for (const Job& j : jobs) if (j.id == id) return &j; return nullptr; }

std::string Sim::orderPress(int lot)
{
	for (const Job& j : jobs) if (j.task == Task::Press && j.lot == lot) return "Deze druiven worden al geperst.";
	for (const GrapeLot& g : grapes) if (g.id == lot)
	{
		if (tankUsed() >= tankCapacity() - 1) return "Alle tanks zitten vol.";
		if (level(Upgrade::Press) >= 3) pressLot(lot); else addJob(Task::Press, -1, lot, 0);
		return "";
	}
	return "Deze druiven zijn er niet meer.";
}
std::string Sim::orderBottle(int lot)
{
	for (const Job& j : jobs) if (j.task == Task::Bottle && j.lot == lot) return "Deze wijn wordt al gebotteld.";
	for (const WineLot& l : wines) if (l.id == lot)
	{
		if (l.fermenting) return "De wijn is nog aan het gisten.";
		float cost = std::floor(l.litres / 0.75f) * 0.45f;
		if (money < 1) return "Je hebt geld nodig voor flessen en kurken.";
		money -= std::fmin(cost, money);           // the glass merchant gives credit to a poor estate
		if (level(Upgrade::Bottling) >= 3) bottleLot(lot); else addJob(Task::Bottle, -1, lot, cost);
		return "";
	}
	return "Deze wijn is er niet meer.";
}
std::string Sim::moveToBarrel(int lot)
{
	for (const Job& j : jobs) if (j.task == Task::Bottle && j.lot == lot) return "Deze wijn wordt al gebotteld.";
	for (size_t i = 0; i < wines.size(); i++) if (wines[i].id == lot)
	{
		if (wines[i].fermenting) return "De wijn is nog aan het gisten.";
		if (wines[i].barrel) return "Deze wijn ligt al op vat.";
		float room = barrelCapacity() - barrelUsed();
		if (room < 20) return "Je hebt geen vat vrij.";
		if (wines[i].litres > room + 0.5f)
		{
			WineLot part = wines[i];
			part.id = nextId++; part.litres = room; part.barrel = true; part.days = 0;
			wines[i].litres -= room;
			wines.push_back(part);
			return "";
		}
		wines[i].barrel = true; wines[i].days = 0;
		return "";
	}
	return "Deze wijn is er niet meer.";
}
void Sim::pressLot(int lot)
{
	for (size_t i = 0; i < grapes.size(); i++) if (grapes[i].id == lot)
	{
		GrapeLot& g = grapes[i];
		static const float juice[] = {0.60f, 0.66f, 0.72f, 0.77f};
		const float rate = juice[level(Upgrade::Press)], room = tankCapacity() - tankUsed();
		if (room < 1) { say(Tone::Bad, "Tanks vol", "Bottel eerst wijn of koop extra tanks."); return; }
		const float litres = std::fmin(g.kg * rate, room);
		WineLot l;
		l.id = nextId++; l.variety = g.variety; l.vintage = year(); l.litres = litres;
		l.quality = std::fmin(100.f, g.quality + 1.5f * level(Upgrade::Press));
		wines.push_back(l);
		pressed++;
		g.kg -= litres / rate;
		if (g.kg < 1) grapes.erase(grapes.begin() + (long)i);
		return;
	}
}
void Sim::bottleLot(int lot)
{
	for (size_t i = 0; i < wines.size(); i++) if (wines[i].id == lot)
	{
		const WineLot l = wines[i];
		wines.erase(wines.begin() + (long)i);
		const int count = (int)(l.litres / 0.75f);
		addBottles(l.variety, l.vintage, count, l.quality, false);
		bottled += count;
		bestQuality = std::fmax(bestQuality, l.quality);
		say(Tone::Good, "Gebotteld", num((float)count) + " flessen " + info(l.variety).name + " van " + num(l.quality) + " punten.");
		return;
	}
}
void Sim::addBottles(Variety v, int vintage, int count, float quality, bool old)
{
	if (count <= 0) return;
	BottleLot b;
	b.id = nextId++; b.variety = v; b.vintage = vintage; b.count = count; b.quality = quality; b.old = old;
	bottles.push_back(b);
}

// ---------------------------------------------------------------- shop

float Sim::seedPrice(Variety v, bool cutting) const
{
	float c = v == Variety::Mamie ? 90.f : cutting ? info(v).cuttingCost : info(v).seedCost;
	return has(Building::Nursery) ? c * 0.5f : c;
}
float Sim::upgradeCost(Upgrade u) const { return level(u) >= info(u).maxLevel ? 0.f : info(u).cost[level(u)]; }
Footprint Sim::houseFootprint() { return {House.x, House.y, House.hx, House.hy}; }
Footprint Sim::barnFootprint() { return {Barn.x, Barn.y, Barn.hx, Barn.hy}; }
Footprint Sim::footprintAt(Building b, const Site& s)
{
	const BuildingInfo& i = info(b);
	return s.turn & 1 ? Footprint{s.x, s.y, i.halfY, i.halfX} : Footprint{s.x, s.y, i.halfX, i.halfY};
}
std::vector<int> Sim::plotsUnder(const Footprint& f)
{
	std::vector<int> out;
	for (int i = 0; i < GridPlots * GridPlots; i++)
	{
		float x, y;
		plotCentre(i, x, y);
		if (std::fabs(x - f.x) < PlotSize * 0.5f + f.halfX - 0.01f && std::fabs(y - f.y) < PlotSize * 0.5f + f.halfY - 0.01f) out.push_back(i);
	}
	return out;
}

std::string Sim::canBuildAt(Building b, float x, float y, int turn) const
{
	if (has(b)) return "Dit gebouw staat er al.";
	const Footprint f = footprintAt(b, {x, y, turn});
	for (float cx : {f.x - f.halfX, f.x + f.halfX}) for (float cy : {f.y - f.halfY, f.y + f.halfY})
		if (!plotOwned(plotAt(cx, cy))) return "Dit stuk grond is niet van jou.";
	auto tooClose = [&](const Footprint& o, float gap) { return std::fabs(f.x - o.x) < f.halfX + o.halfX + gap && std::fabs(f.y - o.y) < f.halfY + o.halfY + gap; };
	if (tooClose(houseFootprint(), 2.f)) return "Te dicht bij het wijnhuis.";
	if (tooClose(barnFootprint(), 2.f)) return "Te dicht bij de oude schuur.";
	for (int o = 0; o < (int)Building::Count; o++)
		if (has((Building)o) && tooClose(footprint((Building)o), 1.5f)) return std::string("Te dicht bij: ") + info((Building)o).name + ".";
	for (int p : plotsUnder(f))
	{
		if (plots[p].planted()) return "Hier staan wijnstokken.";
		if (plots[p].state == PlotState::Overgrown) return "Ruim eerst het struikgewas.";
		if (jobForPlot(p)) return "Hier wordt nog gewerkt.";
	}
	float low = 1e9f, high = -1e9f;
	for (int i = 0; i < 25; i++)
	{
		const float h = terrainHeight(f.x + f.halfX * ((float)(i % 5) * 0.5f - 1.f), f.y + f.halfY * ((float)(i / 5) * 0.5f - 1.f));
		low = std::fmin(low, h); high = std::fmax(high, h);
	}
	if (high - low > 1.2f) return "De grond is hier te steil.";
	if (std::fabs(BarnDoorX - f.x) < f.halfX + 2.f && std::fabs(BarnDoorY - f.y) < f.halfY + 2.f) return "Zo kan niemand meer bij de schuurdeur.";
	return money < info(b).cost ? "Je hebt " + euro(info(b).cost) + " nodig." : "";
}
std::string Sim::buildAt(Building b, float x, float y, int turn)
{
	turn = ((turn % 4) + 4) % 4;
	std::string why = canBuildAt(b, x, y, turn);
	if (!why.empty()) return why;
	money -= info(b).cost;
	buildings[(int)b] = 1;
	sites[(int)b] = {x, y, turn};
	// The land under it is no longer a field.
	const Footprint f = footprint(b);
	for (int p : plotsUnder(f)) plots[p].state = PlotState::Blocked;
	// Nobody gets walled in: people who stand here step aside, and everyone finds a new way.
	for (Worker& w : workers)
	{
		if (std::fabs(w.x - f.x) < f.halfX + 0.6f && std::fabs(w.y - f.y) < f.halfY + 0.6f)
			w.x = f.x + (w.x < f.x ? -1.f : 1.f) * (f.halfX + 0.8f);
		if (w.path.size() >= 2) route(w, w.path[w.path.size() - 2], w.path.back());
	}
	plotRevision++;
	notes.push_back({Tone::Good, info(b).name, "Het staat er. " + std::string(info(b).blurb), x, y, true});
	return "";
}
std::string Sim::build(Building b)
{
	const std::string why = canBuildAt(b, info(b).x, info(b).y);
	if (why.empty() || has(b) || money < info(b).cost) return why.empty() ? buildAt(b, info(b).x, info(b).y) : why;
	// The usual place is taken by something the player put there.
	Site best; float bestD = 1e9f;
	for (float x = -WorldHalf + 2; x < WorldHalf; x += 4) for (float y = -WorldHalf + 2; y < WorldHalf; y += 4)
	{
		const float d = std::hypot(x - info(b).x, y - info(b).y);
		if (d < bestD && canBuildAt(b, x, y).empty()) { bestD = d; best = {x, y, 0}; }
	}
	return bestD < 1e9f ? buildAt(b, best.x, best.y) : why;
}
std::string Sim::upgrade(Upgrade u)
{
	const float cost = upgradeCost(u);
	if (cost <= 0) return "Dit is al het beste niveau.";
	if (u == Upgrade::Barrels && !has(Building::BarrelCellar)) return "Bouw eerst de vatenkelder.";
	if (u == Upgrade::Tanks && level(u) >= 1 && !has(Building::TankHall)) return "Bouw eerst de gisthal.";
	if (money < cost) return "Je hebt " + euro(cost) + " nodig.";
	money -= cost;
	upgrades[(int)u]++;
	if (u == Upgrade::House) reputation = std::fmin(100.f, reputation + 6);
	if (u == Upgrade::Foreman) rules = {true, true, true, true, false, true, true};
	plotRevision++;
	say(Tone::Good, info(u).name, info(u).levels[level(u)]);
	return "";
}
std::string Sim::buyDrip(int plot)
{
	if (!has(Building::WaterTower)) return "Je hebt eerst een watertoren nodig.";
	if (!plotOwned(plot) || !plots[plot].planted()) return "Leg druppelslangen in een beplant veld.";
	if (plots[plot].drip) return "Hier liggen al druppelslangen.";
	if (money < 140) return "Je hebt €140 nodig.";
	money -= 140;
	plots[plot].drip = true;
	plotRevision++;
	return "";
}
int Sim::workerLimit() const { return has(Building::WorkerHouse) ? 9 : 3; }
std::string Sim::hire(int c)
{
	if (c < 0 || c >= (int)candidates.size()) return "Deze persoon heeft ander werk gevonden.";
	if ((int)workers.size() >= workerLimit()) return has(Building::WorkerHouse) ? "Het personeelshuis is vol." : "Bouw een personeelshuis voor meer mensen.";
	if (money < candidates[c].wage * 2) return "Je kunt de eerste dagen loon niet betalen.";
	Worker w = candidates[c];
	w.x = -96; w.y = 0;                            // they arrive over the drive
	candidates.erase(candidates.begin() + c);
	workers.push_back(w);
	say(Tone::Good, "In dienst", w.name + " begint vandaag, voor " + euro(w.wage) + " per dag.");
	return "";
}
std::string Sim::fire(int i)
{
	if (i <= 0 || i >= (int)workers.size()) return "Je kunt jezelf niet ontslaan.";
	for (Job& j : jobs) if (j.worker == i) j.worker = -1; else if (j.worker > i) j.worker--;
	workers.erase(workers.begin() + i);
	return "";
}
float Sim::loanLimit() const { return 600.f + 450.f * ownedTiles() + 60.f * reputation; }
std::string Sim::borrow(float a)
{
	if (loan + a > loanLimit()) return "De bank leent je op dit moment maximaal " + euro(loanLimit()) + ".";
	loan += a; money += a;
	return "";
}
std::string Sim::repay(float a)
{
	a = std::fmin(a, loan);
	if (a <= 0) return "Je hebt geen lening.";
	if (money < a) return "Je hebt niet genoeg geld.";
	loan -= a; money -= a;
	return "";
}
float Sim::dailyCosts() const
{
	float fixed = 0, wages = 0;
	for (int b = 0; b < (int)Building::Count; b++) if (buildings[b]) fixed += info((Building)b).upkeep;
	fixed += 3.f * level(Upgrade::Foreman) * 5.f + 1.5f * level(Upgrade::Tractor);
	for (const Worker& w : workers) wages += w.wage;
	return fixed * (has(Building::Solar) ? 0.5f : 1.f) + wages + loan * 0.004f;
}
float Sim::tankCapacity() const
{
	static const float extra[] = {450, 1100, 3600, 9600, 23600};
	return extra[level(Upgrade::Tanks)] + (has(Building::TankHall) ? 3000.f : 0.f);
}
float Sim::tankUsed() const { float s = 0; for (const WineLot& l : wines) if (!l.barrel) s += l.litres; return s; }
float Sim::barrelCapacity() const
{
	static const float count[] = {0, 6, 20, 50, 110};
	return 225.f * (2 + (has(Building::BarrelCellar) ? 12 : 0) + count[level(Upgrade::Barrels)]);
}
float Sim::barrelUsed() const { float s = 0; for (const WineLot& l : wines) if (l.barrel) s += l.litres; return s; }

// ---------------------------------------------------------------- selling

float Sim::bottlePrice(Variety v, float q) const
{
	float worth = 0.32f * std::exp(0.0225f * (q - 10.f));  // 60 points is about 1, 95 points about 2.2
	if (q > 85) worth *= 1.f + (q - 85.f) * 0.05f;
	return info(v).price * worth * marketIndex[(int)v] * demand[(int)v] * (1.f + reputation / 220.f);
}
float Sim::grapePrice(const GrapeLot& g) const { return g.kg * 1.15f * (0.4f + g.quality / 80.f) * marketIndex[(int)g.variety]; }

std::string Sim::sellBottles(int lot, int count)
{
	for (size_t i = 0; i < bottles.size(); i++) if (bottles[i].id == lot)
	{
		BottleLot& b = bottles[i];
		count = std::min(count, b.count);
		float total = 0;
		for (int n = 0; n < count; n++)
		{
			total += bottlePrice(b.variety, b.quality);
			demand[(int)b.variety] = std::fmax(0.25f, demand[(int)b.variety] - 0.0022f);
		}
		earn(total);
		bottlesSold += count;
		reputation = std::fmin(100.f, std::fmax(0.f, reputation + count * (b.quality - 55.f) * 0.0006f));
		b.count -= count;
		if (b.count <= 0) bottles.erase(bottles.begin() + (long)i);
		return "";
	}
	return "Deze flessen zijn al verkocht.";
}
std::string Sim::sellGrapes(int lot)
{
	for (const Job& j : jobs) if (j.task == Task::Press && j.lot == lot) return "Deze druiven worden al geperst.";
	for (size_t i = 0; i < grapes.size(); i++) if (grapes[i].id == lot)
	{
		earn(grapePrice(grapes[i]));
		grapes.erase(grapes.begin() + (long)i);
		return "";
	}
	return "Deze druiven zijn er niet meer.";
}

void Sim::rollContracts()
{
	static const char* clients[] = {"Café du Pont", "Restaurant La Treille", "Hôtel des Vignes", "Bistro Chez Colette", "Slagerij Morel", "Wijnhandel De Kurk, Utrecht", "Château-hotel Montclair", "Brasserie Lyonnaise", "Wijnbar Vino, Antwerpen", "Traiteur Dubois", "Le Petit Bouchon", "Sommelier A. Renard"};
	int open = 0;
	for (const Contract& c : contracts) open += !c.accepted;
	if (open >= 4) return;
	Contract c;
	c.id = nextId++;
	c.client = clients[pick(12)];
	const float size = 1.f + reputation / 14.f + (float)ownedTiles() * 0.12f;
	c.count = std::max(6, (int)(random(6, 15) * size / 6.f) * 6);
	c.minQuality = (int)std::fmin(92.f, random(42, 60) + reputation * 0.35f);
	c.daysLeft = 10 + pick(20);
	// Ask for something the player grows, or for any wine.
	std::vector<int> grown;
	for (const Plot& p : plots) if (p.planted()) grown.push_back((int)p.variety);
	float base = 10;
	if (!grown.empty() && random() < 0.55f) { c.variety = grown[pick((int)grown.size())]; base = info((Variety)c.variety).price; }
	c.pricePer = std::round(base * 0.32f * std::exp(0.0225f * ((float)c.minQuality - 10.f)) * random(1.3f, 1.75f) * (1.f + reputation / 220.f) * 10.f) / 10.f;
	contracts.push_back(c);
}
std::string Sim::acceptContract(int id)
{
	for (Contract& c : contracts) if (c.id == id) { c.accepted = true; return ""; }
	return "Deze bestelling is verlopen.";
}
std::string Sim::deliverContract(int id)
{
	for (size_t i = 0; i < contracts.size(); i++) if (contracts[i].id == id)
	{
		const Contract c = contracts[i];
		std::vector<BottleLot*> fit;
		int have = 0;
		for (BottleLot& b : bottles)
			if ((c.variety < 0 || (int)b.variety == c.variety) && b.quality >= (float)c.minQuality) { fit.push_back(&b); have += b.count; }
		if (have < c.count) return "Je hebt " + num((float)have) + " van de " + num((float)c.count) + " passende flessen.";
		std::sort(fit.begin(), fit.end(), [](const BottleLot* a, const BottleLot* b) { return a->quality < b->quality; });
		int need = c.count;
		for (BottleLot* b : fit) { int n = std::min(need, b->count); b->count -= n; need -= n; }
		bottles.erase(std::remove_if(bottles.begin(), bottles.end(), [](const BottleLot& b) { return b.count <= 0; }), bottles.end());
		earn(c.pricePer * c.count);
		bottlesSold += c.count; contractsDone++;
		reputation = std::fmin(100.f, reputation + 3);
		say(Tone::Good, "Bestelling geleverd", c.client + " betaalt " + euro(c.pricePer * c.count) + ".");
		contracts.erase(contracts.begin() + (long)i);
		return "";
	}
	return "Deze bestelling is verlopen.";
}

void Sim::competition()
{
	const BottleLot* best = nullptr;
	for (const BottleLot& b : bottles) if (!b.old && (!best || b.quality > best->quality)) best = &b;
	if (!best) { say(Tone::Info, "Wijnwedstrijd", "Je had dit jaar nog geen eigen wijn om in te sturen."); return; }
	const float score = best->quality + random(-4, 4);
	const char* medal = score >= 91 ? "goud" : score >= 83 ? "zilver" : score >= 75 ? "brons" : nullptr;
	const std::string wine = info(best->variety).name;
	if (!medal) { say(Tone::Info, "Wijnwedstrijd", "Je " + wine + " kreeg " + num(score) + " punten. Net geen medaille."); return; }
	const float prize = score >= 91 ? 2500.f : score >= 83 ? 1000.f : 400.f;
	medals++;
	earn(prize);
	reputation = std::fmin(100.f, reputation + (score >= 91 ? 15.f : score >= 83 ? 9.f : 5.f));
	say(Tone::Good, std::string("Medaille: ") + medal, "Je " + wine + " kreeg " + num(score) + " punten en wint " + euro(prize) + ".");
}

void Sim::rollCandidates()
{
	static const char* first[] = {"Amélie", "Luc", "Margaux", "Étienne", "Camille", "Baptiste", "Inès", "Rémi", "Solène", "Yanis", "Claire", "Mathieu", "Noémie", "Hugo", "Fatima", "Olivier"};
	static const char* last[] = {"Garnier", "Perrin", "Lefèvre", "Roux", "Blanc", "Marchand", "Benali", "Chevalier", "Fabre", "Girard"};
	candidates.clear();
	for (int i = 0; i < 4; i++)
	{
		Worker w;
		w.name = std::string(first[pick(16)]) + " " + last[pick(10)];
		w.skill = std::round(random(0.65f, 1.15f + reputation / 120.f) * 20.f) / 20.f;
		w.wage = std::round(3.f + 8.f * w.skill * w.skill);
		w.look = pick(6);
		w.specialty = (Task)pick((int)Task::Uproot);
		candidates.push_back(w);
	}
}

// ---------------------------------------------------------------- automatic work

void Sim::runRules()
{
	runWinery();
	if (!level(Upgrade::Foreman)) return;
	int queued = (int)jobs.size();
	const int limit = 4 + 5 * (int)workers.size();
	auto give = [&](Task t, int i) { if (queued < limit && order(t, i).empty()) queued++; };
	// The harvest comes first, because it cannot wait.
	for (int i = 0; rules.harvest && i < (int)plots.size(); i++) if (plots[i].planted() && plots[i].ripeness >= 1.02f && !plots[i].harvested && plots[i].maturity > 0.12f) give(Task::Harvest, i);
	for (int i = 0; i < (int)plots.size(); i++)
	{
		const Plot& p = plots[i];
		if (!plotOwned(i) || !p.planted()) continue;
		if (rules.water && p.moisture < 0.32f && season() != 3) give(Task::Water, i);
		if (rules.spray && p.disease > 0.18f) give(Task::Spray, i);
		if (rules.weed && p.weeds > 0.3f) give(Task::Weed, i);
		if (rules.prune && !p.pruned) give(Task::Prune, i);
		if (rules.fertilize && p.fertility < 0.45f) give(Task::Fertilize, i);
	}
}
void Sim::runWinery()
{
	const bool foreman = level(Upgrade::Foreman) && rules.winery;
	std::vector<int> ids;
	if (foreman || level(Upgrade::Press) >= 3) { for (const GrapeLot& g : grapes) ids.push_back(g.id); for (int id : ids) orderPress(id); }
	ids.clear();
	if (foreman)
	{
		for (const WineLot& l : wines) if (!l.fermenting && !l.barrel) ids.push_back(l.id);
		for (int id : ids) if (!moveToBarrel(id).empty()) orderBottle(id);
		ids.clear();
		for (const WineLot& l : wines) if (l.barrel && l.days >= 22) ids.push_back(l.id);
		for (int id : ids) orderBottle(id);
	}
}

// ---------------------------------------------------------------- workers

bool Sim::usesTractor(Task t) const { return level(Upgrade::Tractor) > 0 && (t == Task::Clear || t == Task::Till || t == Task::Fertilize || t == Task::Spray); }
float Sim::taskSeconds(Task t, const Worker& w) const
{
	static const float tools[] = {0.62f, 1.f, 1.45f, 2.1f, 3.f}, tractor[] = {1, 2.2f, 4.5f, 8}, press[] = {0.6f, 1, 2.2f, 5};
	float speed = w.skill * (!w.self && w.specialty == t ? 1.3f : 1.f);
	if (usesTractor(t)) speed *= tractor[level(Upgrade::Tractor)];
	else if (t == Task::Press) speed *= press[level(Upgrade::Press)];
	else if (t == Task::Bottle) speed *= press[level(Upgrade::Bottling)];
	else speed *= tools[level(Upgrade::Tools)];
	if (t == Task::Water && has(Building::WaterTower)) speed *= 2;
	return info(t).seconds / speed;
}

bool Sim::walkable(float x, float y) const
{
	auto hit = [&](const Rect& r) { return std::fabs(x - r.x) < r.hx + 0.6f && std::fabs(y - r.y) < r.hy + 0.6f; };
	if (hit(House) || hit(Barn)) return false;
	for (int b = 0; b < (int)Building::Count; b++)
	{
		const Footprint f = footprint((Building)b);
		if (buildings[b] && hit({f.x, f.y, f.halfX, f.halfY})) return false;
	}
	return true;
}

// Walk over the lanes between the plots: a grid of crossings every 20 metres.
void Sim::route(Worker& w, float tx, float ty)
{
	constexpr int N = GridPlots + 1;
	auto pos = [](int n) { return (float)n * PlotSize - WorldHalf; };
	auto node = [&](float v) { return std::min(N - 1, std::max(0, (int)std::lround((v + WorldHalf) / PlotSize))); };
	w.path.clear();
	const float dx = tx - w.x, dy = ty - w.y;
	bool direct = dx * dx + dy * dy < 15 * 15;
	for (int i = 1; direct && i < 15; i++) direct = walkable(w.x + dx * i / 15.f, w.y + dy * i / 15.f);
	if (!direct)
	{
		const int start = node(w.y) * N + node(w.x), goal = node(ty) * N + node(tx);
		std::vector<int> from(N * N, -1), open{start};
		from[start] = start;
		const int steps[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
		const int flip = w.look % 2 ? 1 : 0;       // half of the people prefer the other way round
		for (size_t head = 0; head < open.size() && from[goal] < 0; head++)
		{
			const int c = open[head], cx = c % N, cy = c / N;
			for (int s = 0; s < 4; s++)
			{
				const int* st = steps[(s + flip * 2) % 4];
				const int nx = cx + st[0], ny = cy + st[1];
				if (nx < 0 || ny < 0 || nx >= N || ny >= N || from[ny * N + nx] >= 0) continue;
				bool ok = true;
				for (int k = 1; ok && k <= 8; k++) ok = walkable(pos(cx) + st[0] * k * 2.5f, pos(cy) + st[1] * k * 2.5f);
				if (!ok) continue;
				from[ny * N + nx] = c;
				open.push_back(ny * N + nx);
			}
		}
		if (from[goal] >= 0)
		{
			std::vector<int> back;
			for (int c = goal; c != start; c = from[c]) back.push_back(c);
			back.push_back(start);
			for (size_t i = back.size(); i-- > 0;) { w.path.push_back(pos(back[i] % N)); w.path.push_back(pos(back[i] / N)); }
		}
	}
	w.path.push_back(tx); w.path.push_back(ty);
	w.moving = true;
}

void Sim::assignJobs()
{
	for (int i = 0; i < (int)workers.size(); i++)
	{
		Worker& w = workers[i];
		if (w.job >= 0) continue;
		Job* best = nullptr;
		float bestScore = 1e9f;
		for (Job& j : jobs)
		{
			if (j.worker >= 0) continue;
			float x = BarnDoorX, y = BarnDoorY;
			if (j.plot >= 0) plotCentre(j.plot, x, y);
			float score = std::hypot(x - w.x, y - w.y) + (float)(j.id % 1000) * 0.05f - (w.specialty == j.task && !w.self ? 60.f : 0.f) - (j.task == Task::Harvest ? 80.f : 0.f);
			if (score < bestScore) { bestScore = score; best = &j; }
		}
		if (best)
		{
			best->worker = i;
			w.job = best->id;
			float x = BarnDoorX, y = BarnDoorY;
			if (best->plot >= 0) { plotCentre(best->plot, x, y); x -= PlotInner; y -= PlotInner; }
			route(w, x, y);
		}
	}
}

void Sim::moveWorker(Worker& w, float seconds)
{
	const bool ride = w.job >= 0 && jobById(w.job) && usesTractor(jobById(w.job)->task);
	float left = seconds * (ride ? 9.f : 5.5f);
	while (left > 0 && !w.path.empty())
	{
		const float dx = w.path[0] - w.x, dy = w.path[1] - w.y, d = std::hypot(dx, dy);
		if (d > 0.01f) w.heading = std::atan2(dy, dx);
		if (d <= left) { w.x = w.path[0]; w.y = w.path[1]; left -= d; w.path.erase(w.path.begin(), w.path.begin() + 2); }
		else { w.x += dx / d * left; w.y += dy / d * left; left = 0; }
	}
	w.moving = !w.path.empty();
}

void Sim::finish(Job job, Worker& w)
{
	if (job.task == Task::Press) { pressLot(job.lot); return; }
	if (job.task == Task::Bottle) { bottleLot(job.lot); return; }
	Plot& p = plots[job.plot];
	const VarietyInfo& v = info(p.variety);
	switch (job.task)
	{
	case Task::Clear: p.state = PlotState::Cleared; p.weeds = 0.25f; if (random() < 0.12f) { float find = random(15, 60); earn(find); sayAt(Tone::Good, "Gevonden", "Tussen de braamstruiken lag oud gereedschap. Je verkoopt het voor " + euro(find) + ".", job.plot); } break;
	case Task::Till: p.state = PlotState::Tilled; p.weeds = 0; break;
	case Task::Plant:
		p.state = PlotState::Planted; p.variety = job.variety; p.age = 0; p.health = 0.95f; p.disease = 0; p.crop = 1; p.drip = false;
		p.maturity = job.cutting ? 0.30f : 0.05f; p.ripeness = 0; p.pruned = true; p.weeds = 0;
		p.harvested = dayOfYear() > 16;            // planted too late for grapes this year
		break;
	case Task::Water: p.moisture = 1; break;
	case Task::Fertilize: p.fertility = clamp01(p.fertility + 0.4f); break;
	case Task::Weed: p.weeds = 0; break;
	case Task::Prune: p.pruned = true; p.health = clamp01(p.health + 0.05f); break;
	case Task::Spray: p.disease *= 0.12f; break;
	case Task::Uproot: p.state = PlotState::Cleared; p.maturity = p.age = p.ripeness = 0; p.drip = false; break;
	case Task::Harvest:
	{
		const float kg = expectedKg(p), q = expectedQuality(p);
		p.harvested = true; p.ripeness = 0;
		harvests++;
		GrapeLot* same = nullptr;
		for (GrapeLot& g : grapes)
		{
			bool busy = false;
			for (const Job& j : jobs) busy |= j.task == Task::Press && j.lot == g.id;
			if (g.variety == p.variety && g.age < 1 && !busy) same = &g;
		}
		if (same) { same->quality = (same->quality * same->kg + q * kg) / (same->kg + kg); same->kg += kg; }
		else grapes.push_back({nextId++, p.variety, kg, q, 0});
		sayAt(Tone::Good, "Geoogst", num(kg) + " kg " + v.name + ", " + num(q) + " punten.", job.plot);
		if (level(Upgrade::Foreman)) runWinery();
		break;
	}
	default: break;
	}
	if (!w.self) w.skill = std::fmin(2.f, w.skill + 0.0015f);
	plotRevision++;
}

void Sim::checkGoals()
{
	auto state = [&](PlotState s) { return std::any_of(plots.begin(), plots.end(), [&](const Plot& p) { return p.state == s; }); };
	bool done = false;
	switch (goalIndex)
	{
	case 0: for (const Plot& p : plots) done |= p.planted() && p.weeds < 0.3f; break;
	case 1: done = bottlesSold >= 6; break;
	case 2: done = state(PlotState::Tilled); break;
	case 3: for (const Plot& p : plots) done |= p.planted() && p.variety != Variety::Mamie; for (const Plot& p : plots) done |= p.planted() && p.age < 5 && p.variety == Variety::Mamie; break;
	case 4: { int n = 0; for (const Plot& p : plots) n += p.planted() && p.health > 0.75f && p.weeds < 0.35f; done = n >= 3; break; }
	case 5: done = harvests > 0; break;
	case 6: done = pressed > 0; break;
	case 7: done = bottled > 0; break;
	case 8: done = contractsDone > 0; break;
	case 9: done = workers.size() > 1; break;
	case 10: done = level(Upgrade::House) >= 1; break;
	case 11: done = ownedTiles() > 4; break;
	case 12: done = bestQuality >= 85; break;
	case 13: done = medals > 0; break;
	case 14: done = level(Upgrade::House) >= 3; break;
	default: return;
	}
	if (!done) return;
	earn(Goals[goalIndex].reward);
	say(Tone::Good, "Doel gehaald: " + std::string(Goals[goalIndex].title), "Je krijgt " + euro(Goals[goalIndex].reward) + " uit oma's spaarpot.");
	goalIndex++;
	if (const Goal* g = goal()) say(Tone::Letter, g->title, g->text);
	else say(Tone::Letter, "Ik ben trots op je", "Dit is het domein waar ik altijd van droomde. Geniet ervan, en maak er vooral veel wijn.");
}

void Sim::advance(float seconds)
{
	while (seconds > 0)
	{
		const float dt = std::fmin(seconds, 0.25f);
		seconds -= dt;
		assignJobs();
		for (int i = 0; i < (int)workers.size(); i++)
		{
			Worker& w = workers[i];
			w.working = false;
			if (w.moving) { moveWorker(w, dt); continue; }
			if (w.job < 0) { if (std::hypot(w.x - 27.f, w.y - (float)(i * 2 - 4)) > 25.f) route(w, 27, (float)(i * 2 - 4)); continue; }
			Job* job = nullptr;
			for (Job& j : jobs) if (j.id == w.job) job = &j;
			if (!job) { w.job = -1; continue; }
			w.working = true;
			job->progress += dt / taskSeconds(job->task, w);
			if (job->plot >= 0)
			{
				// Walk up and down the rows while the work goes on.
				float cx, cy;
				plotCentre(job->plot, cx, cy);
				const float p = std::fmin(job->progress, 0.999f) * (usesTractor(job->task) ? 4.f : 8.f);
				const int row = (int)p;
				float along = p - (float)row;
				const bool back = row % 2 == 1;
				const float width = 2.f * PlotInner / (usesTractor(job->task) ? 4.f : 8.f);
				w.x = cx + (back ? 1.f - 2.f * along : 2.f * along - 1.f) * PlotInner;
				w.y = cy - PlotInner + ((float)row + 0.5f) * width;
				w.heading = back ? 3.14159f : 0.f;
			}
			if (job->progress < 1) continue;
			const Job done = *job;
			jobs.erase(jobs.begin() + (job - jobs.data()));
			w.job = -1; w.working = false;
			finish(done, w);
		}
		dayPart += dt / DaySeconds;
		if (dayPart >= 1) { dayPart -= 1; newDay(); }
		checkGoals();
	}
}

// ---------------------------------------------------------------- saving

struct Writer
{
	std::string out;
	static constexpr bool reading = false;
	bool ok = true;
	bool more() const { return true; }
	void number(double v) { char b[40]; std::snprintf(b, sizeof b, "%.9g ", v); out += b; }
	template <class T> void operator()(T& v) { number((double)v); }
	void operator()(std::string& s) { number((double)s.size()); out += s; out += ' '; }
	template <class T> void enumeration(T& v) { number((double)(int)v); }
	size_t size(size_t n) { number((double)n); return n; }
};
struct Reader
{
	const char* p; const char* end;
	static constexpr bool reading = true;
	bool ok = true;
	bool more() const { return ok && p < end; }
	double number()
	{
		if (!ok || p >= end) { ok = false; return 0; }
		char* next = nullptr;
		double v = std::strtod(p, &next);
		if (next == p) { ok = false; return 0; }
		p = next < end ? next + 1 : end;
		return v;
	}
	template <class T> void operator()(T& v) { v = (T)number(); }
	void operator()(bool& v) { v = number() != 0; }
	void operator()(std::string& s) { size_t n = size(0); if (!ok || n > (size_t)(end - p)) { ok = false; return; } s.assign(p, n); p += n; if (p < end) p++; }
	template <class T> void enumeration(T& v) { v = (T)(int)number(); }
	size_t size(size_t) { double n = number(); if (n < 0 || n > 100000) { ok = false; return 0; } return (size_t)n; }
};
template <class A, class T, class F> static void list(A& a, std::vector<T>& v, F each)
{
	size_t n = a.size(v.size());
	if (A::reading) { v.clear(); v.resize(n); }
	for (T& e : v) { if (!a.ok) return; each(e); }
}

template <class A> void Sim::io(A& a)
{
	a(money); a(loan); a(reputation); a(day); a(dayPart); a(rng); a(nextId); a(temperature);
	a(goalIndex); a(medals); a(earned); a(bestQuality); a(bottlesSold); a(harvests); a(pressed); a(bottled); a(visitors); a(contractsDone);
	a(rules.water); a(rules.weed); a(rules.prune); a(rules.spray); a(rules.fertilize); a(rules.harvest); a(rules.winery);
	for (float& c : cash30) a(c);
	list(a, tiles, [&](uint8_t& t) { a(t); });
	list(a, buildings, [&](int& t) { a(t); });
	list(a, upgrades, [&](int& t) { a(t); });
	list(a, marketIndex, [&](float& t) { a(t); });
	list(a, demand, [&](float& t) { a(t); });
	list(a, forecast, [&](Weather& t) { a.enumeration(t); });
	list(a, plots, [&](Plot& p) {
		a.enumeration(p.state); a.enumeration(p.variety); a.enumeration(p.soil);
		a(p.maturity); a(p.age); a(p.moisture); a(p.fertility); a(p.weeds); a(p.disease); a(p.health); a(p.ripeness); a(p.crop);
		a(p.pruned); a(p.harvested); a(p.drip); });
	auto person = [&](Worker& w) {
		a(w.name); a(w.skill); a(w.wage); a(w.look); a.enumeration(w.specialty); a(w.self); a(w.x); a(w.y); a(w.heading); a(w.job); a(w.moving);
		list(a, w.path, [&](float& f) { a(f); }); };
	list(a, workers, person);
	list(a, candidates, person);
	list(a, jobs, [&](Job& j) { a(j.id); a.enumeration(j.task); a(j.plot); a(j.lot); a.enumeration(j.variety); a(j.cutting); a(j.progress); a(j.worker); a(j.paid); });
	list(a, grapes, [&](GrapeLot& g) { a(g.id); a.enumeration(g.variety); a(g.kg); a(g.quality); a(g.age); });
	list(a, wines, [&](WineLot& l) { a(l.id); a.enumeration(l.variety); a(l.vintage); a(l.litres); a(l.quality); a(l.days); a(l.fermenting); a(l.barrel); a(l.gained); });
	list(a, bottles, [&](BottleLot& b) { a(b.id); a.enumeration(b.variety); a(b.vintage); a(b.count); a(b.quality); a(b.gained); a(b.old); });
	list(a, contracts, [&](Contract& c) { a(c.id); a(c.client); a(c.variety); a(c.count); a(c.minQuality); a(c.daysLeft); a(c.pricePer); a(c.accepted); });
	if (a.more()) list(a, sites, [&](Site& p) { a(p.x); a(p.y); a(p.turn); });   // older saves end before this
}
std::string Sim::save() const
{
	Writer w;
	w.out = "WINEYARD1 ";
	const_cast<Sim*>(this)->io(w);
	return w.out;
}
bool Sim::load(const std::string& text)
{
	if (text.compare(0, 10, "WINEYARD1 ") != 0) return false;
	Reader r{text.data() + 10, text.data() + text.size()};
	Sim s(1);
	s.io(r);
	const bool sound = r.ok && s.plots.size() == plots.size() && s.tiles.size() == tiles.size() && s.buildings.size() == buildings.size()
		&& s.upgrades.size() == upgrades.size() && s.marketIndex.size() == marketIndex.size() && s.demand.size() == demand.size()
		&& s.sites.size() == sites.size() && s.forecast.size() == 5 && !s.workers.empty();
	if (!sound) return false;
	s.notes.clear();
	s.plotRevision = plotRevision + 1;
	*this = s;
	return true;
}
}
