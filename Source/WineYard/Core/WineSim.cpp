#include "WineSim.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <utility>

namespace wy
{
static constexpr float Root3 = 1.7320508f;
static float clamp01(float v) { return std::fmin(std::fmax(v, 0.f), 1.f); }
static float ramp(float v, float a, float b) { return clamp01((v - a) / (b - a)); }
static std::string euro(float v) { char b[32]; std::snprintf(b, sizeof b, "€%d", (int)std::lround(v)); return b; }
static std::string num(float v) { char b[32]; std::snprintf(b, sizeof b, "%d", (int)std::lround(v)); return b; }
// The door of the house, in metres from the centre of its tile.
static constexpr float DoorX = -5.f, DoorY = 0.f;

float Sim::random()
{
	rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5;
	return (float)(rng & 0xFFFFFF) / 16777216.f;
}
void Sim::say(Tone t, const std::string& title, const std::string& text) { notes.push_back({t, title, text}); }
void Sim::sayAt(Tone t, const std::string& title, const std::string& text, int tile)
{
	Note n{t, title, text};
	centre(tile, n.x, n.y);
	n.located = true;
	notes.push_back(n);
}

Sim::Sim(uint32_t seed)
{
	rng = seed ? seed * 2654435761u : 1u;
	if (!rng) rng = 1;
	for (int i = 0; i < 8; i++) random();
	tiles.resize(TileCount);
	upgrades.assign((int)Upgrade::Count, 0);
	marketIndex.assign((int)Variety::Count, 1.f);
	demand.assign((int)Variety::Count, 1.f);
	makeWorld();
	Worker me;
	me.name = "Jij"; me.self = true; me.x = DoorX - 4; me.y = DoorY;
	workers.push_back(me);
	addBottles(Variety::Mamie, -11, 12, 71, true);
	for (int i = 0; i < 6; i++) forecast.push_back(weatherFor(day + i * WeatherDays));
	forecast[0] = Weather::Sunny;
	rollContract();
}

// ---------------------------------------------------------------- the honeycomb

bool Sim::valid(int i)
{
	if (i < 0 || i >= TileCount) return false;
	const int q = qOf(i), r = rOf(i);
	return std::abs(q) <= WorldRadius && std::abs(r) <= WorldRadius && std::abs(q + r) <= WorldRadius;
}
void Sim::centre(int i, float& x, float& y)
{
	x = HexRadius * 1.5f * (float)qOf(i);
	y = HexRadius * Root3 * ((float)rOf(i) + (float)qOf(i) * 0.5f);
}
void Sim::corner(int i, int n, float& x, float& y)
{
	centre(i, x, y);
	const float a = (float)(n % 6) * 1.0471976f;
	x += HexRadius * std::cos(a); y += HexRadius * std::sin(a);
}
int Sim::neighbour(int i, int side)
{
	static const int step[6][2] = {{1, 0}, {0, 1}, {-1, 1}, {-1, 0}, {0, -1}, {1, -1}};
	const int q = qOf(i) + step[side][0], r = rOf(i) + step[side][1];
	if (std::abs(q) > WorldRadius || std::abs(r) > WorldRadius || std::abs(q + r) > WorldRadius) return -1;
	return index(q, r);
}
int Sim::tileAt(float x, float y)
{
	const float q = x / (HexRadius * 1.5f), r = y / (HexRadius * Root3) - q * 0.5f, s = -q - r;
	float a = std::round(q), b = std::round(r), c = std::round(s);
	const float da = std::fabs(a - q), db = std::fabs(b - r), dc = std::fabs(c - s);
	if (da > db && da > dc) a = -b - c; else if (db > dc) b = -a - c;
	if (std::fabs(a) > WorldRadius || std::fabs(b) > WorldRadius || std::fabs(a + b) > WorldRadius) return -1;
	return index((int)a, (int)b);
}
float Sim::rowHalfLength(int row) { return FieldRadius - std::fabs(rowY(row)) / Root3; }
int Sim::vinesInRow(int row) { return (int)(rowHalfLength(row) * 2.f / VineGap); }
int Sim::vinesPerField() { int n = 0; for (int r = 0; r < RowsPerField; r++) n += vinesInRow(r); return n; }

void Sim::makeWorld()
{
	const float wave = random(0, 6.28f), bend = random(0, 6.28f);
	const int side = random() < 0.5f ? 1 : -1;
	for (int i = 0; i < TileCount; i++)
	{
		if (!valid(i)) continue;
		Tile& t = tiles[i];
		float x, y;
		centre(i, x, y);
		const float s = std::sin(x * 0.045f + wave) + std::cos(y * 0.05f + x * 0.015f);
		t.soil = s < -0.55f ? Soil::Gravel : s < 0.6f ? Soil::Clay : Soil::Limestone;
		t.fertility = random(0.5f, 0.8f);
		t.weeds = 1;
		// A river winds past the estate, a lake lies beyond it, and a few rocks break up the land.
		const float river = (float)side * (55.f + 16.f * std::sin(x * 0.035f + bend) + 0.12f * x);
		const float d = std::hypot(x, y);
		if (std::fabs(y - river) < 10.f || d > 150.f + 25.f * std::sin(std::atan2(y, x) * 3.f + bend)) t.ground = Ground::Water;
		else if (d > 45.f && random() < 0.06f) t.ground = Ground::Rock;
	}
	// The start: the house, grandmother's old vines, and two overgrown fields.
	auto own = [&](int q, int r, Kind k) -> Tile& { Tile& t = tiles[index(q, r)]; t.ground = Ground::Land; t.owned = true; t.kind = k; return t; };
	own(0, 0, Kind::House);
	Tile& old = own(-1, 0, Kind::Field);
	old.state = FieldState::Planted; old.variety = Variety::Mamie; old.soil = Soil::Clay;
	old.maturity = 0.8f; old.age = 46; old.weeds = 0.8f; old.health = 0.6f; old.disease = 0.1f;
	own(-1, 1, Kind::Field).soil = Soil::Clay;
	own(0, -1, Kind::Field);
}
bool Sim::besideEstate(int i) const
{
	for (int s = 0; s < 6; s++) { const int n = neighbour(i, s); if (n >= 0 && tiles[n].owned) return true; }
	return false;
}
int Sim::count(Kind k) const { int n = 0; for (const Tile& t : tiles) n += t.owned && t.kind == k; return n; }
int Sim::near(int i, Kind k) const
{
	int c = 0;
	for (int s = 0; s < 6; s++) { const int n = neighbour(i, s); c += n >= 0 && tiles[n].owned && tiles[n].kind == k; }
	return c;
}
float Sim::placeCost(Kind k) const
{
	const int n = std::max(0, count(k) - (k == Kind::Field ? 3 : 0));
	return std::round(info(k).cost * std::pow(k == Kind::Field ? 1.13f : 1.4f, (float)n) / 10.f) * 10.f;
}
std::string Sim::canPlace(Kind k, int i) const
{
	if (k == Kind::None || k == Kind::House || k >= Kind::Count) return "Dit kun je niet plaatsen.";
	if (!unlocked(k)) return "Dit komt vrij op level " + num((float)info(k).level) + ".";
	if (info(k).limit && count(k) >= info(k).limit) return "Hiervan heb je er al een.";
	if (!valid(i)) return "Hier houdt de wereld op.";
	if (tiles[i].owned) return "Hier staat al iets.";
	if (tiles[i].ground == Ground::Water) return "Hier is water.";
	if (tiles[i].ground == Ground::Rock) return "Deze rots krijg je niet weg.";
	if (!besideEstate(i)) return "Leg een nieuwe tile naast een tile die al van jou is.";
	return money < placeCost(k) ? "Je hebt " + euro(placeCost(k)) + " nodig." : "";
}
std::string Sim::place(Kind k, int i, int turn)
{
	const std::string why = canPlace(k, i);
	if (!why.empty()) return why;
	money -= placeCost(k);
	tiles[i].owned = true;
	tiles[i].kind = k;
	tiles[i].turn = (turn % 6 + 6) % 6;
	revision++;
	addXp(10.f + info(k).cost * 0.03f);
	if (k != Kind::Field) sayAt(Tone::Good, info(k).name, info(k).blurb, i);
	return "";
}
std::string Sim::move(int from, int to, int turn)
{
	if (!valid(from) || !valid(to) || !tiles[from].owned) return "Kies eerst een tile die van jou is.";
	if (tiles[from].kind == Kind::House) return "Het huis van oma blijft staan.";
	if (tiles[from].planted()) return "Wijnstokken kun je niet verhuizen.";
	if (jobForTile(from)) return "Hier wordt nog gewerkt.";
	if (tiles[to].owned || tiles[to].ground != Ground::Land) return "Daar is geen plaats.";
	tiles[from].owned = false;
	bool joined = besideEstate(to);
	// The rest of the estate has to stay in one piece.
	std::vector<uint8_t> seen(TileCount, 0);
	std::vector<int> open{index(0, 0)};
	seen[open[0]] = 1;
	for (size_t h = 0; h < open.size(); h++)
		for (int s = 0; s < 6; s++) { const int n = neighbour(open[h], s); if (n >= 0 && !seen[n] && (tiles[n].owned || n == to)) { seen[n] = 1; open.push_back(n); } }
	for (int i = 0; i < TileCount; i++) if (tiles[i].owned && !seen[i]) joined = false;
	if (!joined) { tiles[from].owned = true; return "Dan valt je domein uit elkaar."; }
	std::swap(tiles[to].kind, tiles[from].kind);
	tiles[to].owned = true;
	tiles[to].turn = (turn % 6 + 6) % 6;
	tiles[to].state = tiles[from].state;
	tiles[from].state = FieldState::Overgrown;
	revision++;
	return "";
}

// ---------------------------------------------------------------- levels

float Sim::xpForLevel(int l) { return std::round(38.f * std::pow((float)l, 1.2f) / 5.f) * 5.f; }
void Sim::addXp(float amount)
{
	xp += amount;
	while (playerLevel < MaxLevel && xp >= xpForLevel(playerLevel))
	{
		xp -= xpForLevel(playerLevel);
		playerLevel++;
		std::string list;
		for (const std::string& u : unlocksAt(playerLevel)) list += (list.empty() ? "" : ", ") + u;
		say(Tone::Good, "Level " + num((float)playerLevel), list.empty() ? "Je domein groeit." : "Nieuw: " + list + ".");
	}
}
void Sim::reward(float euros, float x, float rep)
{
	earn(euros);
	reputation = std::fmin(100.f, std::fmax(0.f, reputation + rep));
	addXp(x);
}
std::vector<std::string> Sim::unlocksAt(int l) const
{
	std::vector<std::string> out;
	for (int k = (int)Kind::Field; k < (int)Kind::Count; k++) if (info((Kind)k).level == l) out.push_back(info((Kind)k).name);
	for (int v = 0; v < (int)Variety::Count; v++) if (info((Variety)v).level == l) out.push_back(info((Variety)v).name);
	for (int u = 0; u < (int)Upgrade::Count; u++)
		for (int n = 0; n < info((Upgrade)u).maxLevel; n++) if (info((Upgrade)u).unlock[n] == l) out.push_back(info((Upgrade)u).levels[n + 1]);
	return out;
}

// ---------------------------------------------------------------- the wine year

float Sim::leafAmount() const { const float t = yearTime(); return std::fmin(ramp(t, 88.f, 165.f), 1.f - ramp(t, 300.f, 328.f)); }
float Sim::autumnAmount() const { return ramp(yearTime(), 262.f, 305.f); }
bool Sim::inSeason(Task t) const
{
	const int d = dayOfYear();
	switch (t)
	{
	case Task::Plant: return (d >= 60 && d < 150) || (d >= 300 && d < 330);
	case Task::Prune: return d >= 330 || d < 75;
	default: return true;
	}
}
Weather Sim::weatherFor(int dayNumber)
{
	const int m = dayNumber % YearDays / MonthDays;
	const float r = random();
	if (m == 11 || m < 2) return r < 0.32f ? Weather::Snow : r < 0.58f ? Weather::Sunny : r < 0.86f ? Weather::Cloudy : Weather::Rain;
	if (m == 3) return r < 0.20f ? Weather::Frost : r < 0.55f ? Weather::Sunny : r < 0.78f ? Weather::Cloudy : Weather::Rain;
	if (m >= 5 && m <= 7) return r < 0.13f ? Weather::Heat : r < 0.19f ? Weather::Storm : r < 0.70f ? Weather::Sunny : r < 0.84f ? Weather::Cloudy : Weather::Rain;
	if (m == 8) return r < 0.58f ? Weather::Sunny : r < 0.82f ? Weather::Cloudy : Weather::Rain;
	return r < 0.42f ? Weather::Sunny : r < 0.70f ? Weather::Cloudy : Weather::Rain;
}
void Sim::changeWeather()
{
	forecast.erase(forecast.begin());
	forecast.push_back(weatherFor(day + 5 * WeatherDays));
	static const float base[] = {4, 6, 11, 14, 18, 23, 26, 26, 21, 15, 9, 5};
	temperature = base[month()] + random(-3, 3);
	const Weather w = forecast[0];
	if (w == Weather::Heat) temperature = random(35, 39);
	if (w == Weather::Frost) temperature = random(-4, -1);
	if (w == Weather::Snow) temperature = random(-5, 0);
	if (w == Weather::Rain || w == Weather::Storm) temperature -= 3;
	if (w == Weather::Heat) say(Tone::Info, "Hittegolf", "De grond droogt snel uit. Geef op tijd water.");
	if (w == Weather::Frost || w == Weather::Storm)
	{
		const bool frost = w == Weather::Frost;
		for (int i = 0; i < TileCount; i++)
		{
			Tile& t = tiles[i];
			if (!t.planted() || t.harvested || (frost ? dayOfYear() < 90 : dayOfYear() < 170)) continue;
			float harm = random(0.12f, 0.34f) * (frost && t.variety == Variety::PinotNoir ? 1.3f : 1.f);
			if (near(i, Kind::Orchard)) harm *= 0.5f;
			if (frost && near(i, Kind::WindMachine)) harm *= 0.1f;
			t.crop *= 1.f - harm;
		}
		say(Tone::Bad, frost ? "Nachtvorst" : "Hagelstorm", frost ? "Een deel van de jonge knoppen is bevroren." : "De hagel heeft druiven van de stokken geslagen.");
	}
}

float Sim::expectedQuality(const Tile& t) const
{
	float q = 40;
	q += t.soil == info(t.variety).soil ? 11.f : 2.f;
	q += 14.f * t.health + 6.f * t.fertility;
	q += t.pruned ? 7.f : 0.f;
	q += std::fmin(t.age * 0.9f, 9.f);
	q -= 12.f * t.weeds + 20.f * t.disease;
	const float r = t.ripeness;
	q += r < 1 ? -90.f * (1.f - r) : r < 1.15f ? 8.f : 8.f - 90.f * (r - 1.15f);
	return std::fmin(std::fmax(q, 5.f), 100.f);
}
float Sim::expectedKg(int i) const
{
	const Tile& t = tiles[i];
	const float k = (float)vinesPerField() * info(t.variety).yieldKg * t.maturity * t.crop * (0.45f + 0.55f * t.health) * (0.75f + 0.35f * t.fertility) * (1.f - 0.35f * t.weeds);
	return k * (1.f + 0.12f * (float)std::min(near(i, Kind::Bees), 2));
}

void Sim::growField(int i, Weather w)
{
	Tile& t = tiles[i];
	const int d = dayOfYear();
	const bool wet = w == Weather::Rain || w == Weather::Storm || w == Weather::Snow, cold = d >= 330 || d < 60;
	const float dry = d >= 150 && d < 255 ? 0.016f : cold ? 0.001f : 0.007f;
	t.moisture = clamp01(t.moisture + (wet ? 0.07f : w == Weather::Heat ? -0.035f : -dry * (t.soil == Soil::Gravel ? 1.3f : 1.f)));
	if (near(i, Kind::WaterTower)) t.moisture = std::fmax(t.moisture, 0.6f);
	if (!cold) t.weeds = clamp01(t.weeds + (d < 180 ? 0.0060f : 0.0035f));
	if (near(i, Kind::Sheep) && t.state == FieldState::Planted) t.weeds = std::fmin(t.weeds, 0.12f);
	if (t.state == FieldState::Tilled && t.weeds > 0.8f) t.state = FieldState::Cleared;
	if (!t.planted()) return;

	const VarietyInfo& v = info(t.variety);
	t.age += 1.f / YearDays;
	const bool grows = d >= 90 && d < 300;
	if (grows)
	{
		t.maturity = std::fmin(1.f, t.maturity + (t.health > 0.5f ? 1.f : 0.4f) * (has(Kind::Nursery) ? 0.0036f : 0.0027f));
		t.fertility = clamp01(t.fertility - 0.0010f);
		const float damp = wet ? 0.009f : t.moisture > 0.85f ? 0.002f : -0.0012f;
		float spread = 0;
		for (int s = 0; s < 6; s++) { const int n = neighbour(i, s); if (n >= 0 && tiles[n].planted()) spread += 0.002f * tiles[n].disease; }
		t.disease = clamp01(t.disease + (damp > 0 ? damp * (1.2f - v.resist) : damp) + spread * (1.f - v.resist));
	}
	else t.disease *= 0.985f;
	const float stress = t.moisture < 0.2f && grows ? (t.variety == Variety::Syrah ? 0.004f : 0.009f) : 0.f;
	const float target = 1.f - 0.5f * t.disease - 0.35f * t.weeds;
	t.health = clamp01(t.health + (target - t.health) * 0.018f - stress);

	// Rain on the flowers in June means fewer grapes.
	if (d >= 150 && d < 170 && wet) t.crop *= 0.994f;
	if (d >= 180 && d < 305 && !t.harvested)
	{
		const float step = (w == Weather::Heat ? 1.12f : w == Weather::Sunny ? 1.04f : wet ? 0.93f : 0.98f) / (float)(v.ripeDay - 180), before = t.ripeness;
		t.ripeness += step;
		if (before < 1 && t.ripeness >= 1 && t.maturity > 0.12f) sayAt(Tone::Good, "Rijpe druiven", std::string(v.name) + " is precies rijp. Pluk binnen twee weken voor de beste wijn.", i);
	}
	if (d == 305)
	{
		if (!t.harvested && t.maturity > 0.3f) sayAt(Tone::Bad, "Oogst verloren", std::string("De ") + v.name + " is aan de stok verrot.", i);
		t.harvested = true; t.ripeness = 0; t.pruned = false;
	}
	if (d == 80) { t.harvested = false; t.ripeness = 0; t.crop = 1; }
}

void Sim::newDay()
{
	day++;
	if (day % WeatherDays == 0) changeWeather();
	for (int i = 0; i < TileCount; i++) if (tiles[i].field()) growField(i, forecast[0]);
	if (day % 2 == 0) revision++;

	for (GrapeLot& g : grapes) { g.age += 1; if (g.age > 3) g.quality = std::fmax(5.f, g.quality - 4.f); }
	for (WineLot& l : wines)
	{
		l.days += 1;
		const float length = stageDays(l);
		const std::string wine = std::string(info(l.variety).name) + ", " + num(l.litres) + " liter. ";
		if (l.stage == Stage::Barrel)
		{
			// The barrel closes part of the gap to 100, until the wine is at its best. Then it slowly dries out.
			const float peak = (float)info(l.variety).barrelMonths * MonthDays;
			if (l.days <= peak) l.quality += (100.f - l.quality) * 0.42f / peak;
			else if (l.days > peak * 1.5f) l.quality = std::fmax(20.f, l.quality - 0.05f);
			if ((int)l.days == (int)peak) say(Tone::Good, "Het vat is op zijn best", wine + "Bottel hem nu voor de beste smaak.");
			continue;
		}
		if (length <= 0 || l.days < length)
		{
			if (l.stage == Stage::ToPress && l.days > 10) l.quality = std::fmax(5.f, l.quality - 0.6f);
			continue;
		}
		l.days = 0;
		if (l.stage == Stage::Fermenting && info(l.variety).red) { l.stage = Stage::ToPress; say(Tone::Good, "Klaar met gisten", wine + "Pers de schillen eruit."); }
		else if (l.stage == Stage::Fermenting) l.stage = Stage::Resting;
		else { l.stage = Stage::Ready; say(Tone::Good, "De jonge wijn is klaar", wine + "Bottel hem, of laat hem rijpen op vat."); }
	}
	for (BottleLot& b : bottles) if (!b.old) { b.days += 1; if (b.days < 720) b.quality += (100.f - b.quality) * 0.00012f * (float)info(b.variety).barrelMonths / 12.f; }

	for (int v = 0; v < (int)Variety::Count; v++)
	{
		if (day % 5 == 0) marketIndex[v] = std::fmin(1.45f, std::fmax(0.65f, marketIndex[v] + (1.f - marketIndex[v]) * 0.05f + random(-0.05f, 0.05f)));
		demand[v] += (1.f - demand[v]) * 0.022f;
	}

	if (day % 7 == 0 && !bottles.empty())
	{
		// The stall sells simple bottles, the tasting room and the château sell the best ones.
		int stall = has(Kind::Market) ? 2 + pick(4) : 0;
		int guests = has(Kind::TastingRoom) ? (int)(random(3, 8) * (0.6f + reputation / 45.f) * (season() == 3 ? 0.4f : 1.f)) : 0;
		if (has(Kind::Castle)) guests += 5 + pick(6);
		visitors += guests;
		float income = 0;
		int sold = 0;
		for (int n = 0; n < stall + guests && !bottles.empty(); n++)
		{
			const bool best = n >= stall;
			auto b = std::max_element(bottles.begin(), bottles.end(), [best](const BottleLot& a, const BottleLot& c) { return best ? a.quality < c.quality : a.quality > c.quality; });
			income += bottlePrice(b->variety, b->quality) / std::fmax(demand[(int)b->variety], 0.3f) * (best ? 1.25f : 1.1f);
			sold++; bottlesSold++;
			if (--b->count <= 0) bottles.erase(b);
		}
		if (sold) { earn(income); addXp((float)sold * 0.4f); say(Tone::Good, guests ? "Gasten op het domein" : "Marktkraam", num((float)sold) + " flessen verkocht voor " + euro(income) + "."); }
	}

	for (size_t i = contracts.size(); i-- > 0;)
	{
		Contract& c = contracts[i];
		if (--c.daysLeft > 0) continue;
		if (c.accepted) { reputation = std::fmax(0.f, reputation - 4); say(Tone::Bad, "Bestelling gemist", c.client + " heeft niets ontvangen. Je reputatie daalt."); }
		contracts.erase(contracts.begin() + (long)i);
	}
	if (day % 18 == 0) rollContract();
	if (day % MonthDays == 0) newMonth();
	if (day % 3 == 0) runRules();
}

void Sim::newMonth()
{
	money -= monthlyCosts();
	if (has(Kind::Chapel)) reputation = std::fmin(100.f, reputation + 1);
	if (money < -400)
	{
		// The bank steps in, so that a bad year never ends the game.
		for (size_t i = workers.size(); i-- > 1;) fire((int)i);
		loan += 600; money += 600;
		say(Tone::Bad, "De bank helpt je", "Je stond te ver in het rood. Het personeel is vertrokken en je lening is €600 hoger.");
	}
	if (month() % 2 == 0) rollCandidates();
	std::string title = monthName(month());
	title[0] = (char)(title[0] - 32);
	say(Tone::Info, title, monthAdvice(month()));
}

// ---------------------------------------------------------------- work in the fields

std::string Sim::canOrder(Task t, int i, Variety v, bool cutting) const
{
	if (!valid(i) || !tiles[i].owned) return "Dit stuk grond is niet van jou.";
	const Tile& p = tiles[i];
	if (p.kind != Kind::Field) return "Dit is geen wijngaard.";
	if (jobForTile(i)) return "Hier wordt al gewerkt.";
	if (info(t).materialCost > 0 && money < info(t).materialCost) return "Je hebt niet genoeg geld voor het materiaal.";
	switch (t)
	{
	case Task::Clear: return p.state == FieldState::Overgrown ? "" : "Hier valt niets te ruimen.";
	case Task::Till: return p.state == FieldState::Cleared ? "" : p.state == FieldState::Overgrown ? "Ruim eerst het struikgewas." : "Dit veld is al geploegd of beplant.";
	case Task::Plant:
		if (p.state != FieldState::Tilled) return p.planted() ? "Hier staan al wijnstokken." : "Ploeg eerst de grond.";
		if (!unlocked(v)) return std::string(info(v).name) + " komt vrij op level " + num((float)info(v).level) + ".";
		if (v == Variety::Mamie && !cutting) return "Van oma's ras kun je alleen stekken nemen.";
		if (!inSeason(Task::Plant)) return "Planten doe je van maart tot en met mei, of in november met stekken.";
		if (!cutting && month() == 10) return "Zaaien kan alleen in de lente. In november plant je stekken.";
		return seedPrice(v, cutting) > 0 && money < seedPrice(v, cutting) ? "Je hebt " + euro(seedPrice(v, cutting)) + " nodig." : "";
	case Task::Weed: return p.state == FieldState::Overgrown ? "Dit veld moet je eerst ruimen." : p.weeds < 0.08f ? "Er staat geen onkruid." : "";
	default: break;
	}
	if (!p.planted()) return "Hier staan geen wijnstokken.";
	switch (t)
	{
	case Task::Water: return p.moisture > 0.85f ? "De grond is nat genoeg." : "";
	case Task::Fertilize: return p.fertility > 0.92f ? "De grond is rijk genoeg." : "";
	case Task::Prune: return p.pruned ? "Dit veld is al gesnoeid." : inSeason(Task::Prune) ? "" : "Snoeien doe je van december tot half maart, als de stokken slapen.";
	case Task::Spray: return p.disease < 0.04f ? "De stokken zijn gezond." : "";
	case Task::Harvest:
		if (p.harvested || p.maturity < 0.12f) return "Hier hangen dit jaar geen druiven.";
		return p.ripeness >= 0.85f ? "" : std::string(info(p.variety).name) + " is pas rijp rond " + num((float)(info(p.variety).ripeDay % MonthDays + 1)) + " " + monthName(info(p.variety).ripeDay / MonthDays) + ".";
	default: return "";
	}
}
Task Sim::nextTask(int i) const
{
	if (!valid(i) || !tiles[i].field() || jobForTile(i)) return Task::Count;
	const Tile& t = tiles[i];
	if (t.state == FieldState::Overgrown) return Task::Clear;
	if (t.state == FieldState::Cleared) return Task::Till;
	if (t.state == FieldState::Tilled) return Task::Plant;
	if (t.ripeness >= 1 && canOrder(Task::Harvest, i).empty()) return Task::Harvest;
	if (t.weeds > 0.25f) return Task::Weed;
	if (t.disease > 0.12f) return Task::Spray;
	if (t.moisture < 0.35f) return Task::Water;
	if (canOrder(Task::Prune, i).empty()) return Task::Prune;
	if (t.fertility < 0.45f) return Task::Fertilize;
	return Task::Count;
}
void Sim::addJob(Task t, int tile, int lot, float paid, Variety v, bool cutting)
{
	Job j;
	j.id = nextId++; j.task = t; j.tile = tile; j.lot = lot; j.paid = paid; j.variety = v; j.cutting = cutting;
	jobs.push_back(j);
}
std::string Sim::order(Task t, int tile, Variety v, bool cutting)
{
	const std::string why = canOrder(t, tile, v, cutting);
	if (!why.empty()) return why;
	const float cost = info(t).materialCost + (t == Task::Plant ? seedPrice(v, cutting) : 0.f);
	money -= cost;
	addJob(t, tile, -1, cost, v, cutting);
	return "";
}
std::string Sim::cancel(int tile)
{
	for (size_t i = 0; i < jobs.size(); i++)
		if (jobs[i].tile == tile)
		{
			for (Worker& w : workers) if (w.job == jobs[i].id) { w.job = -1; w.working = w.moving = false; w.path.clear(); }
			if (jobs[i].progress <= 0) money += jobs[i].paid;
			jobs.erase(jobs.begin() + (long)i);
			return "";
		}
	return "Hier staat geen werk gepland.";
}
const Job* Sim::jobForTile(int tile) const { for (const Job& j : jobs) if (j.tile == tile) return &j; return nullptr; }
const Job* Sim::jobById(int id) const { for (const Job& j : jobs) if (j.id == id) return &j; return nullptr; }
bool Sim::lotBusy(int lot) const { for (const Job& j : jobs) if (j.lot == lot) return true; return false; }

// ---------------------------------------------------------------- inside the winery

float Sim::stageDays(const WineLot& w) const
{
	switch (w.stage)
	{
	case Stage::Fermenting: return info(w.variety).red ? 14.f : 21.f;
	case Stage::Resting: return 60.f;
	default: return 0.f;
	}
}
std::string Sim::startWine(int lot)
{
	if (lotBusy(lot)) return "Hier wordt al aan gewerkt.";
	for (size_t i = 0; i < grapes.size(); i++) if (grapes[i].id == lot)
	{
		const float room = tankCapacity() - tankUsed();
		if (room < 5) return "Alle tanks zitten vol. Bottel wijn, vul een vat of koop een tank.";
		if (!info(grapes[i].variety).red) { addJob(Task::Press, -1, lot, 0); return ""; }
		// Crushed red grapes go into the vat with their skins.
		GrapeLot& g = grapes[i];
		const float litres = std::fmin(g.kg * 0.8f, room);
		WineLot l;
		l.id = nextId++; l.variety = g.variety; l.vintage = year(); l.litres = litres; l.quality = g.quality;
		wines.push_back(l);
		g.kg -= litres / 0.8f;
		if (g.kg < 1) grapes.erase(grapes.begin() + (long)i);
		addXp(8);
		return "";
	}
	return "Deze druiven zijn er niet meer.";
}
std::string Sim::pressWine(int lot)
{
	if (lotBusy(lot)) return "Hier wordt al aan gewerkt.";
	for (const WineLot& l : wines) if (l.id == lot)
	{
		if (l.stage != Stage::ToPress) return "Deze wijn hoeft niet geperst te worden.";
		addJob(Task::Press, -1, lot, 0);
		return "";
	}
	return "Deze wijn is er niet meer.";
}
void Sim::pressNow(int grapeLot, int wineLot)
{
	static const float juice[] = {0.60f, 0.65f, 0.70f, 0.75f};
	const float rate = juice[level(Upgrade::Press)], better = 1.2f * (float)level(Upgrade::Press);
	for (WineLot& l : wines) if (l.id == wineLot)
	{
		l.stage = Stage::Resting; l.days = 0;
		l.litres *= rate / 0.8f;
		l.quality = std::fmin(100.f, l.quality + better);
		pressed++; addXp(15);
		return;
	}
	for (size_t i = 0; i < grapes.size(); i++) if (grapes[i].id == grapeLot)
	{
		GrapeLot& g = grapes[i];
		const float litres = std::fmin(g.kg * rate, tankCapacity() - tankUsed());
		if (litres < 1) { say(Tone::Bad, "Tanks vol", "Het sap kan nergens heen. Maak eerst een tank leeg."); return; }
		WineLot l;
		l.id = nextId++; l.variety = g.variety; l.vintage = year(); l.litres = litres; l.quality = std::fmin(100.f, g.quality + better);
		wines.push_back(l);
		g.kg -= litres / rate;
		if (g.kg < 1) grapes.erase(grapes.begin() + (long)i);
		pressed++; addXp(15);
		return;
	}
}
std::string Sim::toBarrel(int lot)
{
	if (lotBusy(lot)) return "Hier wordt al aan gewerkt.";
	for (size_t i = 0; i < wines.size(); i++) if (wines[i].id == lot)
	{
		if (wines[i].stage == Stage::Barrel) return "Deze wijn ligt al op vat.";
		if (wines[i].stage != Stage::Ready) return "De wijn moet eerst klaar zijn met gisten en rusten.";
		const float room = barrelCapacity() - barrelUsed();
		if (room < 5) return "Je hebt geen vat vrij.";
		if (wines[i].litres > room + 0.5f)
		{
			WineLot part = wines[i];
			part.id = nextId++; part.litres = room; part.stage = Stage::Barrel; part.days = 0;
			wines[i].litres -= room;
			wines.push_back(part);
		}
		else { wines[i].stage = Stage::Barrel; wines[i].days = 0; }
		addXp(6);
		return "";
	}
	return "Deze wijn is er niet meer.";
}
std::string Sim::bottle(int lot)
{
	if (lotBusy(lot)) return "Hier wordt al aan gewerkt.";
	for (const WineLot& l : wines) if (l.id == lot)
	{
		if (l.stage != Stage::Ready && l.stage != Stage::Barrel) return "Deze wijn is nog niet klaar.";
		const float cost = std::fmin(std::floor(l.litres / 0.75f) * 0.4f, std::fmax(money, 0.f));   // the glass merchant gives credit
		money -= cost;
		addJob(Task::Bottle, -1, lot, cost);
		return "";
	}
	return "Deze wijn is er niet meer.";
}
void Sim::bottleNow(int lot)
{
	for (size_t i = 0; i < wines.size(); i++) if (wines[i].id == lot)
	{
		const WineLot l = wines[i];
		wines.erase(wines.begin() + (long)i);
		const int n = (int)(l.litres / 0.75f);
		addBottles(l.variety, l.vintage, n, l.quality, false);
		bottled += n;
		bestQuality = std::fmax(bestQuality, l.quality);
		addXp(15.f + (float)n * 0.15f);
		say(Tone::Good, "Gebotteld", num((float)n) + " flessen " + info(l.variety).name + " van " + num(l.quality) + " punten.");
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
	const float c = cutting ? info(v).cuttingCost : info(v).seedCost;
	return has(Kind::Nursery) ? c * 0.5f : c;
}
float Sim::upgradeCost(Upgrade u) const { return level(u) >= info(u).maxLevel ? 0.f : info(u).cost[level(u)]; }
std::string Sim::upgrade(Upgrade u)
{
	const float cost = upgradeCost(u);
	if (cost <= 0) return "Dit is al het beste niveau.";
	if (level() < info(u).unlock[level(u)]) return "Dit komt vrij op level " + num((float)info(u).unlock[level(u)]) + ".";
	if (u == Upgrade::Tractor && !has(Kind::TractorBarn)) return "Plaats eerst een tractorschuur.";
	if (money < cost) return "Je hebt " + euro(cost) + " nodig.";
	money -= cost;
	upgrades[(int)u]++;
	if (u == Upgrade::House) reputation = std::fmin(100.f, reputation + 6);
	if (u == Upgrade::Foreman) rules = {true, true, true, true, false, true, true};
	revision++;
	addXp(20.f + cost * 0.02f);
	say(Tone::Good, info(u).name, info(u).levels[level(u)]);
	return "";
}
int Sim::workerLimit() const { return 1 + 2 * count(Kind::WorkerHouse); }
std::string Sim::hire(int c)
{
	if (c < 0 || c >= (int)candidates.size()) return "Deze persoon heeft ander werk gevonden.";
	if ((int)workers.size() >= workerLimit()) return "Plaats een personeelshuis voor meer mensen.";
	if (money < candidates[c].wage) return "Je kunt de eerste maand loon niet betalen.";
	Worker w = candidates[c];
	corner(index(0, 0), 3, w.x, w.y);
	candidates.erase(candidates.begin() + c);
	workers.push_back(w);
	addXp(20);
	say(Tone::Good, "In dienst", w.name + " begint vandaag, voor " + euro(w.wage) + " per maand.");
	return "";
}
std::string Sim::fire(int i)
{
	if (i <= 0 || i >= (int)workers.size()) return "Je kunt jezelf niet ontslaan.";
	for (Job& j : jobs) if (j.worker == i) j.worker = -1; else if (j.worker > i) j.worker--;
	workers.erase(workers.begin() + i);
	return "";
}
float Sim::loanLimit() const { return 200.f + 150.f * (float)level() + 25.f * reputation; }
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
float Sim::monthlyCosts() const
{
	float fixed = 0, wages = 0;
	for (const Tile& t : tiles) if (t.owned) fixed += info(t.kind).upkeep;
	fixed += 60.f * (float)level(Upgrade::Foreman) + 8.f * (float)level(Upgrade::Tractor);
	for (const Worker& w : workers) wages += w.wage;
	return fixed * (has(Kind::Solar) ? 0.5f : 1.f) + wages + loan * 0.01f;
}
float Sim::tankCapacity() const
{
	static const float litres[] = {150, 350, 900, 1900};
	return litres[level(Upgrade::Tanks)] + 1500.f * (float)count(Kind::TankHall);
}
float Sim::tankUsed() const { float s = 0; for (const WineLot& l : wines) if (l.stage != Stage::Barrel) s += l.litres; return s; }
float Sim::barrelCapacity() const
{
	static const float n[] = {2, 4, 8, 16};
	return 55.f * (n[level(Upgrade::Barrels)] + 8.f * (float)count(Kind::BarrelCellar));    // small casks
}
float Sim::barrelUsed() const { float s = 0; for (const WineLot& l : wines) if (l.stage == Stage::Barrel) s += l.litres; return s; }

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
			demand[(int)b.variety] = std::fmax(0.25f, demand[(int)b.variety] - 0.0018f);
		}
		earn(total);
		bottlesSold += count;
		addXp((float)count * 0.5f);
		reputation = std::fmin(100.f, std::fmax(0.f, reputation + count * (b.quality - 55.f) * 0.0006f));
		b.count -= count;
		if (b.count <= 0) bottles.erase(bottles.begin() + (long)i);
		return "";
	}
	return "Deze flessen zijn al verkocht.";
}
std::string Sim::sellGrapes(int lot)
{
	if (lotBusy(lot)) return "Deze druiven worden al geperst.";
	for (size_t i = 0; i < grapes.size(); i++) if (grapes[i].id == lot)
	{
		earn(grapePrice(grapes[i]));
		grapes.erase(grapes.begin() + (long)i);
		return "";
	}
	return "Deze druiven zijn er niet meer.";
}

void Sim::rollContract()
{
	static const char* clients[] = {"Café du Pont", "Restaurant La Treille", "Hôtel des Vignes", "Bistro Chez Colette", "Slagerij Morel", "Wijnhandel De Kurk, Utrecht", "Château-hotel Montclair", "Brasserie Lyonnaise", "Wijnbar Vino, Antwerpen", "Traiteur Dubois", "Le Petit Bouchon", "Sommelier A. Renard"};
	int open = 0;
	for (const Contract& c : contracts) open += !c.accepted;
	if (open >= 4) return;
	Contract c;
	c.id = nextId++;
	c.client = clients[pick(12)];
	c.count = std::max(6, (int)(random(6, 13) * (1.f + (float)level() * 0.16f) / 6.f) * 6);
	c.minQuality = (int)std::fmin(90.f, random(40, 56) + (float)level() * 0.9f + reputation * 0.15f);
	c.daysLeft = 90 + pick(180);
	std::vector<int> grown;
	for (const Tile& t : tiles) if (t.planted()) grown.push_back((int)t.variety);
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
		addXp(30.f + (float)c.count * 0.5f);
		say(Tone::Good, "Bestelling geleverd", c.client + " betaalt " + euro(c.pricePer * c.count) + ".");
		contracts.erase(contracts.begin() + (long)i);
		return "";
	}
	return "Deze bestelling is verlopen.";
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
		w.wage = std::round(25.f + 45.f * w.skill * w.skill);
		w.look = pick(6);
		w.specialty = (Task)pick((int)Task::Uproot);
		candidates.push_back(w);
	}
}

// ---------------------------------------------------------------- automatic work

void Sim::runRules()
{
	if (!level(Upgrade::Foreman)) return;
	if (rules.winery) runWinery();
	int queued = (int)jobs.size();
	const int limit = 3 + 3 * (int)workers.size();
	auto give = [&](Task t, int i) { if (queued < limit && order(t, i).empty()) queued++; };
	for (int i = 0; rules.harvest && i < TileCount; i++) if (tiles[i].planted() && tiles[i].ripeness >= 1.01f) give(Task::Harvest, i);
	for (int i = 0; i < TileCount; i++)
	{
		const Tile& t = tiles[i];
		if (!t.planted()) continue;
		if (rules.water && t.moisture < 0.32f) give(Task::Water, i);
		if (rules.spray && t.disease > 0.18f) give(Task::Spray, i);
		if (rules.weed && t.weeds > 0.3f) give(Task::Weed, i);
		if (rules.prune && !t.pruned) give(Task::Prune, i);
		if (rules.fertilize && t.fertility < 0.45f) give(Task::Fertilize, i);
	}
}
void Sim::runWinery()
{
	std::vector<std::pair<int, Stage>> ids;
	for (const GrapeLot& g : std::vector<GrapeLot>(grapes)) startWine(g.id);
	for (const WineLot& l : wines)
		if (l.stage != Stage::Barrel || l.days >= (float)info(l.variety).barrelMonths * MonthDays) ids.push_back({l.id, l.stage});
	for (const auto& l : ids)
	{
		if (l.second == Stage::ToPress) pressWine(l.first);
		if (l.second == Stage::Barrel || (l.second == Stage::Ready && !toBarrel(l.first).empty())) bottle(l.first);
	}
}

// ---------------------------------------------------------------- workers

bool Sim::usesTractor(Task t) const { return level(Upgrade::Tractor) > 0 && (t == Task::Clear || t == Task::Till || t == Task::Fertilize || t == Task::Spray); }
float Sim::taskSeconds(Task t, const Worker& w) const
{
	static const float tools[] = {0.62f, 1.f, 1.45f, 2.1f, 3.f}, tractor[] = {1, 2.2f, 4, 7}, machine[] = {0.6f, 1, 2.2f, 5};
	float speed = w.skill * (!w.self && w.specialty == t ? 1.3f : 1.f);
	if (usesTractor(t)) speed *= tractor[level(Upgrade::Tractor)];
	else if (t == Task::Press) speed *= machine[level(Upgrade::Press)];
	else if (t == Task::Bottle) speed *= machine[level(Upgrade::Bottling)];
	else speed *= tools[level(Upgrade::Tools)];
	return info(t).seconds / speed;
}

// People walk over the paths between the tiles: from corner to corner along the edges.
void Sim::route(Worker& w, float tx, float ty)
{
	w.path.clear();
	w.moving = true;
	const int from = tileAt(w.x, w.y), to = tileAt(tx, ty);
	if (from >= 0 && to >= 0 && from != to)
	{
		struct Node { float x, y; int back = -1; int links[6]; int count = 0; };
		std::vector<Node> nodes;
		auto find = [&](float x, float y) {
			for (size_t n = 0; n < nodes.size(); n++) if (std::fabs(nodes[n].x - x) + std::fabs(nodes[n].y - y) < 0.5f) return (int)n;
			Node n; n.x = x; n.y = y; nodes.push_back(n);
			return (int)nodes.size() - 1; };
		auto link = [&](int a, int b) { Node& n = nodes[a]; for (int k = 0; k < n.count; k++) if (n.links[k] == b) return; if (n.count < 6) n.links[n.count++] = b; };
		for (int i = 0; i < TileCount; i++)
		{
			if (!tiles[i].owned && i != from && i != to) continue;
			int c[6];
			for (int k = 0; k < 6; k++) { float x, y; corner(i, k, x, y); c[k] = find(x, y); }
			for (int k = 0; k < 6; k++) { link(c[k], c[(k + 1) % 6]); link(c[(k + 1) % 6], c[k]); }
		}
		auto closest = [&](int tile, float x, float y) {
			int best = 0; float d = 1e9f;
			for (int k = 0; k < 6; k++) { float a, b; corner(tile, k, a, b); const float e = std::hypot(a - x, b - y); if (e < d) { d = e; best = find(a, b); } }
			return best; };
		// Search backwards from the goal, so that the links lead the way.
		const int start = closest(from, w.x, w.y), goal = closest(to, tx, ty);
		std::vector<int> open{goal};
		nodes[goal].back = goal;
		for (size_t h = 0; h < open.size() && nodes[start].back < 0; h++)
			for (int k = 0; k < nodes[open[h]].count; k++) { const int n = nodes[open[h]].links[(k + w.look) % nodes[open[h]].count]; if (nodes[n].back < 0) { nodes[n].back = open[h]; open.push_back(n); } }
		if (nodes[start].back >= 0)
			for (int n = start;; n = nodes[n].back) { w.path.push_back(nodes[n].x); w.path.push_back(nodes[n].y); if (n == goal) break; }
	}
	w.path.push_back(tx); w.path.push_back(ty);
}

void Sim::assignJobs()
{
	for (int i = 0; i < (int)workers.size(); i++)
	{
		Worker& w = workers[i];
		if (w.job >= 0) continue;
		Job* best = nullptr;
		float bestScore = 1e9f, x = 0, y = 0;
		for (Job& j : jobs)
		{
			if (j.worker >= 0) continue;
			x = DoorX; y = DoorY;
			if (j.tile >= 0) centre(j.tile, x, y);
			const float score = std::hypot(x - w.x, y - w.y) + (float)(j.id - jobs.front().id) * 2.f - (w.specialty == j.task && !w.self ? 25.f : 0.f) - (j.task == Task::Harvest ? 60.f : 0.f);
			if (score < bestScore) { bestScore = score; best = &j; }
		}
		if (!best) continue;
		best->worker = i;
		w.job = best->id;
		x = DoorX; y = DoorY;
		if (best->tile >= 0) { centre(best->tile, x, y); x -= rowHalfLength(0); y += rowY(0); }
		route(w, x, y);
	}
}
void Sim::moveWorker(Worker& w, float seconds)
{
	const bool ride = w.job >= 0 && jobById(w.job) && usesTractor(jobById(w.job)->task);
	float left = seconds * (ride ? 7.f : 4.2f);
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
	if (job.task == Task::Press) { pressNow(job.lot, job.lot); return; }
	if (job.task == Task::Bottle) { bottleNow(job.lot); return; }
	Tile& p = tiles[job.tile];
	static const float gain[] = {8, 6, 12, 2, 2, 3, 6, 3, 25, 2, 0, 0};
	addXp(gain[(int)job.task]);
	switch (job.task)
	{
	case Task::Clear:
		p.state = FieldState::Cleared; p.weeds = 0.25f;
		if (random() < 0.2f) { const float find = random(10, 35); earn(find); sayAt(Tone::Good, "Gevonden", "Tussen de braamstruiken lag oud gereedschap. Je verkoopt het voor " + euro(find) + ".", job.tile); }
		break;
	case Task::Till: p.state = FieldState::Tilled; p.weeds = 0; break;
	case Task::Plant:
		p.state = FieldState::Planted; p.variety = job.variety; p.age = 0; p.health = 0.95f; p.disease = 0; p.crop = 1;
		p.maturity = job.cutting ? 0.25f : 0.02f; p.ripeness = 0; p.pruned = true; p.weeds = 0;
		p.harvested = !job.cutting || month() == 10;       // seedlings bear their first grapes next year
		break;
	case Task::Water: p.moisture = 1; break;
	case Task::Fertilize: p.fertility = clamp01(p.fertility + 0.4f); break;
	case Task::Weed: p.weeds = 0; break;
	case Task::Prune: p.pruned = true; p.health = clamp01(p.health + 0.05f); break;
	case Task::Spray: p.disease *= 0.12f; break;
	case Task::Uproot: p.state = FieldState::Cleared; p.maturity = p.age = p.ripeness = 0; break;
	case Task::Harvest:
	{
		const float kg = expectedKg(job.tile), q = expectedQuality(p);
		p.harvested = true; p.ripeness = 0;
		harvests++;
		addXp(q * 0.25f);
		GrapeLot* same = nullptr;
		for (GrapeLot& g : grapes) if (g.variety == p.variety && g.age < 2 && !lotBusy(g.id)) same = &g;
		if (same) { same->quality = (same->quality * same->kg + q * kg) / (same->kg + kg); same->kg += kg; }
		else { GrapeLot g; g.id = nextId++; g.variety = p.variety; g.kg = kg; g.quality = q; grapes.push_back(g); }
		sayAt(Tone::Good, "Geoogst", num(kg) + " kg " + info(p.variety).name + ", " + num(q) + " punten. Begin binnen drie dagen met wijn maken.", job.tile);
		break;
	}
	default: break;
	}
	if (!w.self) w.skill = std::fmin(2.f, w.skill + 0.002f);
	revision++;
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
			if (w.job < 0)
			{
				const float hx = DoorX - 2.f, hy = (float)(i % 5) * 1.3f - 2.6f;       // wait in front of the house
				if (std::hypot(w.x - hx, w.y - hy) > 6.f) route(w, hx, hy);
				continue;
			}
			Job* job = nullptr;
			for (Job& j : jobs) if (j.id == w.job) job = &j;
			if (!job) { w.job = -1; continue; }
			w.working = true;
			job->progress += dt / taskSeconds(job->task, w);
			if (job->tile >= 0)
			{
				// Walk up and down beside the rows while the work goes on.
				float cx, cy;
				centre(job->tile, cx, cy);
				const float p = std::fmin(job->progress, 0.999f) * RowsPerField;
				const int row = (int)p;
				const bool back = row % 2 == 1;
				w.x = cx + (back ? 1.f - 2.f * (p - (float)row) : 2.f * (p - (float)row) - 1.f) * rowHalfLength(row);
				w.y = cy + rowY(row) - RowGap * 0.45f;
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
	}
}

// ---------------------------------------------------------------- saving

struct Writer
{
	std::string out;
	static constexpr bool reading = false;
	bool ok = true;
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
	a(money); a(loan); a(reputation); a(xp); a(playerLevel); a(day); a(dayPart); a(rng); a(nextId); a(temperature);
	a(earned); a(bestQuality); a(bottlesSold); a(harvests); a(pressed); a(bottled); a(visitors); a(contractsDone);
	a(rules.water); a(rules.weed); a(rules.prune); a(rules.spray); a(rules.fertilize); a(rules.harvest); a(rules.winery);
	list(a, upgrades, [&](int& t) { a(t); });
	list(a, marketIndex, [&](float& t) { a(t); });
	list(a, demand, [&](float& t) { a(t); });
	list(a, forecast, [&](Weather& t) { a.enumeration(t); });
	list(a, tiles, [&](Tile& t) {
		a.enumeration(t.ground); a.enumeration(t.soil); a(t.owned); a.enumeration(t.kind); a(t.turn); a.enumeration(t.state); a.enumeration(t.variety);
		a(t.maturity); a(t.age); a(t.moisture); a(t.fertility); a(t.weeds); a(t.disease); a(t.health); a(t.ripeness); a(t.crop); a(t.pruned); a(t.harvested); });
	auto person = [&](Worker& w) {
		a(w.name); a(w.skill); a(w.wage); a(w.look); a.enumeration(w.specialty); a(w.self); a(w.x); a(w.y); a(w.heading); a(w.job); a(w.moving);
		list(a, w.path, [&](float& f) { a(f); }); };
	list(a, workers, person);
	list(a, candidates, person);
	list(a, jobs, [&](Job& j) { a(j.id); a.enumeration(j.task); a(j.tile); a(j.lot); a.enumeration(j.variety); a(j.cutting); a(j.progress); a(j.worker); a(j.paid); });
	list(a, grapes, [&](GrapeLot& g) { a(g.id); a.enumeration(g.variety); a(g.kg); a(g.quality); a(g.age); });
	list(a, wines, [&](WineLot& l) { a(l.id); a.enumeration(l.variety); a(l.vintage); a(l.litres); a(l.quality); a(l.days); a.enumeration(l.stage); });
	list(a, bottles, [&](BottleLot& b) { a(b.id); a.enumeration(b.variety); a(b.vintage); a(b.count); a(b.quality); a(b.days); a(b.old); });
	list(a, contracts, [&](Contract& c) { a(c.id); a(c.client); a(c.variety); a(c.count); a(c.minQuality); a(c.daysLeft); a(c.pricePer); a(c.accepted); });
}
std::string Sim::save() const
{
	Writer w;
	w.out = "WINEYARD2 ";
	const_cast<Sim*>(this)->io(w);
	return w.out;
}
bool Sim::load(const std::string& text)
{
	if (text.compare(0, 10, "WINEYARD2 ") != 0) return false;
	Reader r{text.data() + 10, text.data() + text.size()};
	Sim s(1);
	s.io(r);
	const bool sound = r.ok && s.tiles.size() == tiles.size() && s.upgrades.size() == upgrades.size() && s.marketIndex.size() == marketIndex.size()
		&& s.demand.size() == demand.size() && s.forecast.size() == 6 && !s.workers.empty();
	if (!sound) return false;
	s.notes.clear();
	s.revision = revision + 1;
	*this = s;
	return true;
}
}
