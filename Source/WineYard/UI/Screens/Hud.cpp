// What is on screen while you play.
#include "Interface.h"
#include <algorithm>
#include <cmath>

namespace wy::ui
{
static constexpr Task HudTasks[] = {Task::Clear, Task::Till, Task::Plant, Task::Water, Task::Fertilize, Task::Weed, Task::Prune, Task::Spray, Task::Harvest, Task::Uproot};
static const char* HudTaskHints[] = {
	"Haal struiken en bramen weg van een overwoekerd veld.", "Ploeg een leeg veld, zodat je kunt planten.", "Plant zaden of stekken in een geploegd veld.",
	"Droge stokken groeien slecht en worden ziek.", "Rijke grond geeft meer en betere druiven.", "Onkruid steelt water en voeding.",
	"In de winter of het vroege voorjaar. Gesnoeide stokken geven betere druiven.", "Tegen meeldauw, dat na regen van veld naar veld gaat.",
	"Pluk als de druiven rijp zijn. Te vroeg is zuur, te laat is jam.", "Haal oude stokken weg om iets anders te planten."};

void Interface::hud()
{
	Sim& s = sim();
	const bool free = ui.live;
	hudWorld();
	hudMoney();
	hudTime();
	hudNav();
	hudGoal();
	hudTools();
	hudToasts(hudSelection());
	if (!free) return;

	// What a click would do here
	bool allowed = true;
	const std::string say = ui.overPanel() ? std::string() : host.pointerHint(allowed);
	if (!say.empty())
	{
		const Style st = sized(tinted(type::Bold, allowed ? look::Ink : look::Bad), 15);
		const float w = ui.width(say, st) + 24, x = std::fmin(ui.in.x + 20, ui.W - w - 10);
		ui.box({x, ui.in.y + 20, w, 32}, look::Glass.alpha(0.9f), 7, look::Line);
		ui.text(x + 12, ui.in.y + 36, say, st);
	}

	// Keys
	for (int i = 0; i < 10; i++)
		if (ui.key('0' + (i + 1) % 10))
		{
			Tool t = host.tool();
			const bool same = t.kind == Tool::Work && t.task == HudTasks[i];
			t.kind = same ? Tool::None : Tool::Work; t.task = HudTasks[i];
			host.setTool(t);
			seedMenu = !same && t.task == Task::Plant;
			ui.cues.push_back("ui_click");
		}
	static const std::pair<int, Screen> keys[] = {{'B', Screen::Shop}, {'K', Screen::Cellar}, {'M', Screen::Market}, {'P', Screen::Crew}, {'J', Screen::Books}, {'L', Screen::Map}, {'C', Screen::Calendar}};
	for (const auto& k : keys) if (ui.key(k.first)) { open(k.second); return; }
	if (ui.key(KeySpace)) { host.setSpeed(host.speed() > 0 ? 0.f : std::fmax(1.f, resume)); }
	if (ui.key('+')) host.setSpeed(std::fmin(8.f, std::fmax(1.f, host.speed() * 2)));
	if (ui.key('-')) host.setSpeed(host.speed() <= 1 ? 0.f : host.speed() / 2);
	if (host.speed() > 0) resume = host.speed();
	if (ui.key(KeyTab)) mapLayer = (Layer)(((int)mapLayer + 1) % 7);
	if (ui.key(KeyEscape))
	{
		if (host.tool().kind != Tool::None) { host.setTool({}); seedMenu = false; ui.cues.push_back("ui_back"); }
		else if (host.selection().any()) { host.select({}); ui.cues.push_back("ui_back"); }
		else open(Screen::Pause);
	}
	(void)s;
}

void Interface::hudMoney()
{
	Sim& s = sim();
	if (!moneyKnown) { moneyShown = s.money; moneyKnown = true; }
	const float gap = s.money - moneyShown;
	moneyShown = std::fabs(gap) < 1 ? s.money : moneyShown + gap * (1 - std::exp(-ui.dt * 7));
	const int level = host.level();
	const float x0 = level > 0 ? 236.f : 24.f;
	if (level > 0)
	{
		const Rect l{24, 22, 200, 74};
		ui.panel(l);
		ui.box({l.x + 10, l.y + 9, 56, 56}, look::Sun, 28, hex(0xE59A12), 3);
		ui.text(l.x + 38, l.y + 37, num((float)level), {Face::Title, 28, look::Ink}, 0.5f);
		ui.text(l.x + 80, l.y + 25, "Level", type::Bold);
		ui.bar({l.x + 80, l.y + 43, l.w - 98, 12}, host.levelProgress(), look::Sun);
		const Touch t = ui.touch(Kit::id("level"), l, true, false);
		if (t.hover)
		{
			std::string next;
			for (const Unlock& u : host.unlocks()) if (u.level == level + 1) next += (next.empty() ? "" : ", ") + u.name;
			ui.hint(next.empty() ? "Bekijk wat je nog kunt vrijspelen." : "Op level " + num((float)level + 1) + ": " + next + ".");
		}
		if (t.clicked) { bookTab = 1; open(Screen::Books); }
	}
	const Rect r{x0, 22, 316, 74};
	ui.panel(r);
	const Color c = s.money < 0 ? look::Bad : std::fabs(gap) > 1 ? (gap > 0 ? look::Good : look::Straw) : look::Ink;
	ui.box({r.x + 14, r.y + 15, 44, 44}, look::Sun, 22, hex(0xE59A12), 3);
	ui.text(r.x + 36, r.y + 37, "€", {Face::Title, 25, look::Ink}, 0.5f);
	ui.text(r.x + 70, r.y + 28, euro(moneyShown), {Face::Title, 28, c}, 0, 160);
	const float costs = s.dailyCosts();
	ui.text(r.x + 70, r.y + 54, costs > 0.5f ? euro(costs) + " kosten per dag" : "nog geen kosten", type::Small, 0, 160);
	// Reputation
	const float x = r.right() - 42;
	ui.arc(x, r.cy(), 24, 0, 1, 6, look::Sunk);
	if (s.reputation > 0.5f) ui.arc(x, r.cy(), 24, 0, s.reputation / 100, 6, look::Must);
	ui.text(x, r.cy(), num(s.reputation), {Face::Bold, 18, look::Ink}, 0.5f);
	const Touch t = ui.touch(Kit::id("rep"), {x - 28, r.y, 60, r.h}, true, false);
	if (t.hover) ui.hint("Reputatie. Goede wijn en geleverde bestellingen maken je bekender. Dan betalen klanten meer en vragen ze grotere bestellingen.");
	if (t.clicked) { bookTab = 2; open(Screen::Books); }
	if (ui.touch(Kit::id("cash"), {r.x, r.y, r.w - 80, r.h}, true, false).clicked) { bookTab = 0; open(Screen::Books); }
}

void Interface::hudTime()
{
	Sim& s = sim();
	const Rect r{ui.W - 24 - 624, 22, 624, 74};
	ui.panel(r);
	// The year as a ring: four seasons and the day of today.
	const float cx = r.x + 42, cy = r.cy();
	static const Color seasons[] = {hex(0x9CC96A), hex(0xE7C458), hex(0xCF7A41), hex(0x9DBFD2)};
	for (int i = 0; i < 4; i++) ui.arc(cx, cy, 25, (float)i * 0.25f + 0.012f, (float)(i + 1) * 0.25f - 0.012f, i == s.season() ? 6.f : 3.5f, seasons[i].alpha(i == s.season() ? 1.f : 0.45f));
	const float a = s.yearTime() / YearDays * 6.2831853f;
	ui.line({{cx + 6 * std::sin(a), cy - 6 * std::cos(a)}, {cx + 20 * std::sin(a), cy - 20 * std::cos(a)}}, 3, look::Ink);
	ui.text(r.x + 82, r.y + 28, dateText(s.dayOfYear()), {Face::Title, 22, look::Ink}, 0, 156);
	ui.text(r.x + 82, r.y + 54, std::string(seasonName(s.season())) + ", jaar " + num((float)s.year()), type::Small);
	const Touch year = ui.touch(Kit::id("year"), {r.x, r.y, 230, r.h}, true, false);
	if (year.clicked) { open(Screen::Calendar); return; }
	if (year.hover)
	{
		const int m = (int)(s.dayPart * 24 * 60);
		ui.hint("Het is " + num((float)(m / 60)) + ":" + (m % 60 < 10 ? "0" : "") + num((float)(m % 60)) + ". Klik voor de kalender. Daar zie je wat je in welke maand kunt doen.");
	}
	// Weather today and the days that can be foreseen
	float x = r.x + 256;
	const int days = s.has(Building::WeatherStation) ? 5 : 2;
	ui.box({x - 14, r.y + 14, 1, r.h - 28}, look::Line);
	ui.icon(icon(s.forecast[0]), x + 16, cy, 34, weatherColor(s.forecast[0]));
	ui.text(x + 40, cy, num(s.temperature) + "°", {Face::Bold, 20, look::Ink});
	if (ui.touch(Kit::id("w", 0), {x - 6, r.y, 90, r.h}, true, false).hover) ui.hint(std::string("Vandaag: ") + name(s.forecast[0]));
	x += 98;
	for (int i = 1; i < days; i++)
	{
		ui.icon(icon(s.forecast[(size_t)i]), x, cy, 20, weatherColor(s.forecast[(size_t)i]).alpha(0.9f));
		if (ui.touch(Kit::id("w", i), {x - 13, r.y, 26, r.h}, true, false).hover) ui.hint((i == 1 ? std::string("Morgen: ") : "Over " + num((float)i) + " dagen: ") + name(s.forecast[(size_t)i]));
		x += days == 5 ? 25.f : 30.f;
	}
	// Speed
	static const char* labels[] = {"", "", "2×", "4×", "8×"};
	static const float speeds[] = {0, 1, 2, 4, 8};
	static const char* hints[] = {"Pauze (spatie)", "Gewone snelheid", "Twee keer zo snel (+)", "Vier keer zo snel (+)", "Acht keer zo snel (+)"};
	const float now = held ? resume : host.speed();
	x = r.right() - 14 - 5 * 38;
	for (int i = 0; i < 5; i++)
	{
		const bool on = now == speeds[i];
		if (ui.iconButton(Kit::id("speed", i), {x, cy - 19, 36, 38}, i == 0 ? "pause" : i == 1 ? "play" : "", hints[i], on)) host.setSpeed(speeds[i]);
		if (i > 1) ui.text(x + 18, cy, labels[i], {Face::Bold, 16, on ? look::White : look::Soft}, 0.5f);
		x += 38;
	}
}

void Interface::hudNav()
{
	static const struct { Screen s; const char* icon; const char* name; const char* key; Color c; } items[] = {
		{Screen::Shop, "shop", "Winkel", "B", hex(0xE8663F)}, {Screen::Cellar, "barrel", "Wijnmakerij", "K", hex(0xA04468)}, {Screen::Market, "market", "Markt", "M", hex(0xD99A1C)},
		{Screen::Crew, "crew", "Personeel", "P", hex(0x3F8FC4)}, {Screen::Books, "books", "Boekhouding", "J", hex(0x7D62B5)}, {Screen::Map, "map", "Kaart", "L", hex(0x5BA553)}, {Screen::Calendar, "calendar", "Kalender", "C", hex(0xD5507A)}, {Screen::Pause, "menu", "Menu", "Esc", hex(0x8A7360)}};
	Sim& s = sim();
	const Rect r{24, 112, 64, 8 * 58 + 12};
	ui.panel(r);
	int waiting = 0, orders = 0;
	for (const GrapeLot& g : s.grapes) { bool busy = false; for (const Job& j : s.jobs) busy |= j.task == Task::Press && j.lot == g.id; waiting += !busy; }
	for (const WineLot& l : s.wines) waiting += !l.fermenting && !l.barrel;
	for (const Contract& c : s.contracts)
	{
		int have = 0;
		for (const BottleLot& b : s.bottles) if ((c.variety < 0 || (int)b.variety == c.variety) && b.quality >= (float)c.minQuality) have += b.count;
		orders += c.accepted && have >= c.count;
	}
	for (int i = 0; i < 8; i++)
	{
		const Rect b{r.x + 8, r.y + 8 + (float)i * 58, 48, 50};
		const uint32_t id = Kit::id("nav", i);
		const Touch t = ui.touch(id, b);
		const float h = ui.ease(id, t.hover ? 1.f : 0.f, 18);
		const float d = 44 + 5 * h;
		ui.box({b.cx() - d * 0.5f, b.cy() - d * 0.5f + 3, d, d}, mix(items[i].c, look::Ink, 0.35f), 15);
		ui.box({b.cx() - d * 0.5f, b.cy() - d * 0.5f, d, d}, mix(items[i].c, look::White, 0.12f * h), 15);
		ui.icon(items[i].icon, b.cx(), b.cy(), 26 + 3 * h, look::White);
		const int badge = items[i].s == Screen::Cellar ? waiting : items[i].s == Screen::Market ? orders : 0;
		if (badge > 0)
		{
			ui.box({b.right() - 17, b.y - 1, 22, 22}, look::Bad, 11, look::White, 2);
			ui.text(b.right() - 6, b.y + 10, num((float)badge), {Face::Bold, 13, look::White}, 0.5f);
		}
		if (h > 0.02f)
		{
			const std::string label = items[i].name;
			const float w = ui.width(label, type::Bold) + ui.width(items[i].key, type::Small) + 40;
			const float a = ui.fade;
			ui.fade = a * std::fmin(1.f, h);
			ui.box({r.right() + 8 + (h - 1) * 6, b.y + 6, w, 38}, look::Glass, 9, look::White, 3);
			ui.text(r.right() + 21 + (h - 1) * 6, b.cy(), label, type::Bold);
			ui.text(r.right() + 8 + w - 12 + (h - 1) * 6, b.cy(), items[i].key, type::Small, 1);
			ui.fade = a;
		}
		if (t.clicked) open(items[i].s);
	}
}

void Interface::hudGoal()
{
	Quest q;
	const std::vector<Quest> all = host.quests();
	if (!all.empty()) q = all[0];
	else if (const Goal* g = sim().goal()) { q.title = g->title; q.text = g->text; q.reward = g->reward; }
	else return;
	const std::string advice = host.advice(), say = !advice.empty() ? advice : q.steps.empty() ? q.text : std::string();
	const Style st = sized(type::Soft, 15);
	const float w = 372, th = say.empty() ? 0.f : ui.para(0, 0, w - 44, say, st, 1.4f, false) + 6;
	const float h = 60 + th + (float)q.steps.size() * 30 + (q.reward > 0 ? 40.f : 14.f);
	const Rect r{24, ui.H - 24 - h, w, h};
	ui.panel(r);
	ui.text(r.x + 22, r.y + 31, q.title, sized(type::Head, 23), 0, w - 44);
	if (!say.empty()) ui.para(r.x + 22, r.y + 52, w - 44, say, st, 1.4f);
	float y = r.y + 56 + th;
	for (const QuestStep& t : q.steps)
	{
		ui.box({r.x + 22, y + 4, 18, 18}, t.done ? look::Good : Color{0, 0, 0, 0}, 9, t.done ? look::Good : look::Faint, 1.5f);
		if (t.done) ui.icon("check", r.x + 31, y + 13, 14, look::White);
		else if (t.progress > 0.01f) ui.arc(r.x + 31, y + 13, 9, 0, std::fmin(1.f, t.progress), 2.5f, look::Shutter);
		ui.text(r.x + 50, y + 13, t.text, sized(tinted(type::Body, t.done ? look::Soft : look::Ink), 15), 0, w - 72);
		y += 30;
	}
	if (q.reward > 0)
	{
		ui.icon("money", r.x + 31, r.bottom() - 24, 18, look::Straw);
		ui.text(r.x + 48, r.bottom() - 24, euro(q.reward) + " beloning", {Face::Bold, 15, look::Straw});
	}
	if (ui.touch(Kit::id("goal"), r, true, false).clicked) letter(q.title, q.text, q.from.empty() ? "Mamie" : q.from);
}

void Interface::hudTools()
{
	Sim& s = sim();
	Tool tool = host.tool();
	const float bw = 66, w = 10 * bw + 20 + 2 * 58;
	const float left = std::fmax(420.f, (ui.W - w) * 0.5f);
	const Rect r{left, ui.H - 24 - 92, w, 92};
	ui.panel(r);
	// How many fields want each kind of work now
	int want[10] = {};
	for (int i = 0; i < (int)s.plots.size(); i++)
	{
		if (!s.plotOwned(i) || s.jobForPlot(i)) continue;
		const Plot& p = s.plots[i];
		want[1] += p.state == PlotState::Cleared; want[2] += p.state == PlotState::Tilled && s.season() != 3;
		if (!p.planted()) continue;
		want[3] += p.moisture < 0.3f && s.season() != 3; want[4] += p.fertility < 0.4f; want[5] += p.weeds > 0.35f;
		want[6] += !p.pruned && s.canOrder(Task::Prune, i).empty(); want[7] += p.disease > 0.2f; want[8] += p.ripeness >= 1 && !p.harvested;
	}
	for (int i = 0; i < 10; i++)
	{
		const Task task = HudTasks[i];
		const Rect b{r.x + 10 + (float)i * bw, r.y + 8, bw - 4, 76};
		const uint32_t id = Kit::id("tool", i);
		const bool on = tool.kind == Tool::Work && tool.task == task;
		const Touch t = ui.touch(id, b);
		const float h = ui.ease(id, t.hover ? 1.f : 0.f, 18), o = ui.ease(id ^ 0x77u, on ? 1.f : 0.f, 18);
		ui.box(b, mix(look::Ink.alpha(0.09f * h), look::Shutter, o), 8);
		const Color ink = mix(mix(look::Soft, look::Ink, std::fmax(h, want[i] > 0 ? 0.8f : 0.f)), look::White, o);
		ui.icon(icon(task), b.cx(), b.y + 32 - 2 * h, 30, ink);
		ui.text(b.cx(), b.y + 62, task == Task::Water ? "Water" : info(task).name, {Face::Bold, 12.5f, ink}, 0.5f, bw - 6);
		ui.text(b.x + 7, b.y + 11, num((float)((i + 1) % 10)), {Face::Bold, 11, ink.alpha(0.6f)});
		if (want[i] > 0 && i > 2 && !on) ui.box({b.right() - 14, b.y + 7, 7, 7}, i == 8 ? look::Straw : look::Water, 3.5f);
		if (t.hover)
		{
			std::string why = std::string(HudTaskHints[i]);
			if (info(task).materialCost > 0) why += " Kost " + euro(info(task).materialCost) + " per veld.";
			if (want[i] > 0) why += " " + plural(want[i], "veld wacht", "velden wachten") + " hierop.";
			ui.hint(why);
		}
		if (t.clicked)
		{
			tool.kind = on ? Tool::None : Tool::Work; tool.task = task;
			host.setTool(tool);
			seedMenu = !on && task == Task::Plant;
			ui.cues.push_back("ui_click");
		}
	}
	// Drip hoses and land
	const struct { Tool::Kind kind; const char* icon; const char* name; const char* hint; } extra[] = {
		{Tool::Drip, "drip", "Slangen", "Druppelslangen houden een veld altijd vochtig. €140 per veld. Hiervoor heb je de watertoren nodig."},
		{Tool::BuyLand, "land", "Grond", "Koop een tile van 100 bij 100 meter die aan je domein grenst."}};
	ui.box({r.x + 10 + 10 * bw, r.y + 18, 1, 56}, look::Line);
	for (int i = 0; i < 2; i++)
	{
		const Rect b{r.x + 16 + 10 * bw + (float)i * 58, r.y + 8, 54, 76};
		const uint32_t id = Kit::id("extra", i);
		const bool on = tool.kind == extra[i].kind;
		const Touch t = ui.touch(id, b);
		const float h = ui.ease(id, t.hover ? 1.f : 0.f, 18), o = ui.ease(id ^ 0x77u, on ? 1.f : 0.f, 18);
		ui.box(b, mix(look::Ink.alpha(0.09f * h), look::Shutter, o), 8);
		const Color ink = mix(mix(look::Soft, look::Ink, h), look::White, o);
		ui.icon(extra[i].icon, b.cx(), b.y + 32 - 2 * h, 28, ink);
		ui.text(b.cx(), b.y + 62, extra[i].name, {Face::Bold, 12.5f, ink}, 0.5f);
		if (t.hover) ui.hint(std::string(extra[i].hint) + (i == 1 ? " De volgende kost " + euro(s.tilePrice()) + "." : ""));
		if (t.clicked) { tool = {}; tool.kind = on ? Tool::None : extra[i].kind; host.setTool(tool); seedMenu = false; ui.cues.push_back("ui_click"); }
	}

	// What you are about to do
	tool = host.tool();
	if (tool.kind == Tool::None) { seedMenu = false; }
	else if (tool.kind == Tool::Work && tool.task == Task::Plant)
	{
		const float pw = seedMenu ? 7 * 104 + 24 : 470;
		const Rect f{std::fmin(r.cx() - pw * 0.5f, ui.W - pw - 24), r.y - 14 - (seedMenu ? 214.f : 60.f), pw, seedMenu ? 214.f : 60.f};
		ui.panel(f);
		if (seedMenu)
			for (int v = 0; v < (int)Variety::Count; v++)
			{
				const Rect b{f.x + 12 + (float)v * 104, f.y + 12, 100, 134};
				const uint32_t id = Kit::id("seed", v);
				const bool on = (int)tool.variety == v;
				const Touch t = ui.touch(id, b);
				const float h = ui.ease(id, on ? 1.f : t.hover ? 0.5f : 0.f, 18);
				ui.box(b, look::Ink.alpha(0.10f * h), 8, look::Shutter.alpha(on ? 1.f : 0.f), 2);
				ui.picture(std::string("grape_") + key((Variety)v), {b.x + 6, b.y + 4, 88, 88});
				ui.text(b.cx(), b.y + 101, info((Variety)v).name, {Face::Bold, 13, look::Ink}, 0.5f, 94);
				const bool cut = tool.cutting || v == (int)Variety::Mamie;
				const float cost = s.seedPrice((Variety)v, cut);
				ui.text(b.cx(), b.y + 120, euro(cost), {Face::Bold, 14, cost > s.money ? look::Bad : look::Straw}, 0.5f);
				if (t.hover) ui.hint(info((Variety)v).blurb);
				if (t.clicked) { tool.variety = (Variety)v; if (v == (int)Variety::Mamie) tool.cutting = true; host.setTool(tool); ui.cues.push_back("ui_click"); }
			}
		const float y = f.bottom() - 52;
		if (seedMenu)
		{
			const int now = tool.cutting ? 1 : 0;
			const int next = ui.choice(Kit::id("seedkind"), {f.x + 12, y, 230, 40}, {"Zaden", "Stekken"}, now);
			if (next != now) { tool.cutting = next == 1 || tool.variety == Variety::Mamie; host.setTool(tool); }
			ui.text(f.x + 262, y + 20, tool.cutting ? "Duurder, maar over een jaar al druiven." : "Goedkoop, maar het duurt langer tot de eerste oogst.", type::Small);
			if (ui.iconButton(Kit::id("seedclose"), {f.right() - 52, y, 40, 40}, "down", "Kleiner")) seedMenu = false;
		}
		else
		{
			ui.text(f.x + 20, f.cy(), std::string(info(tool.variety).name) + (tool.cutting ? ", stekken" : ", zaden"), type::Bold, 0, 250);
			ui.text(f.right() - 160, f.cy(), euro(s.seedPrice(tool.variety, tool.cutting)) + " per veld", tinted(type::Bold, look::Straw), 1);
			if (ui.button(Kit::id("seedopen"), {f.right() - 144, f.y + 10, 132, 40}, "Ander ras")) seedMenu = true;
		}
	}
	else
	{
		const std::string say = tool.kind == Tool::Build ? std::string(info(tool.building).name) + ": kies een plek op je land. R draait het gebouw." : tool.kind == Tool::BuyLand ? "Klik op een tile naast je domein. Prijs: " + euro(s.tilePrice()) : tool.kind == Tool::Drip ? "Klik op een beplant veld. €140 per veld." : "Klik op een veld, of sleep over meer velden.";
		const float pw = ui.width(say, sized(type::Bold, 16)) + 40;
		const Rect f{r.cx() - pw * 0.5f, r.y - 54, pw, 42};
		ui.box(f, look::Glass.alpha(0.9f), 21, look::Line);
		ui.text(f.cx(), f.cy(), say, sized(type::Bold, 16), 0.5f);
	}

	// Map layers, to the right of the tools
	static const struct { Layer l; const char* icon; const char* name; } layers[] = {{Layer::Ripeness, "harvest", "Rijpheid"}, {Layer::Water, "water", "Vocht"}, {Layer::Weeds, "weed", "Onkruid"}, {Layer::Disease, "bug", "Ziekte"}, {Layer::Soil, "soil", "Grondsoort"}, {Layer::Fertility, "leaf", "Voeding"}};
	const Rect m{ui.W - 24 - 6 * 42 - 12, ui.H - 24 - 54, 6 * 42 + 12, 54};
	if (m.x > r.right() + 12)
	{
		ui.panel(m);
		for (int i = 0; i < 6; i++)
		{
			const bool on = mapLayer == layers[i].l;
			if (ui.iconButton(Kit::id("layer", i), {m.x + 7 + (float)i * 42, m.y + 7, 40, 40}, layers[i].icon, std::string("Kleur de velden op ") + layers[i].name + " (Tab)", on)) mapLayer = on ? Layer::None : layers[i].l;
		}
		if (mapLayer != Layer::None)
		{
			const Rect k{m.x, m.y - 62, m.w, 52};
			ui.panel(k);
			if (mapLayer == Layer::Soil)
				for (int i = 0; i < 3; i++)
				{
					static const Color c[] = {hex(0xC27B4A), hex(0xE8DDB8), hex(0x8E97A3)};
					ui.box({k.x + 14 + (float)i * 84, k.cy() - 6, 12, 12}, c[i], 3);
					ui.text(k.x + 32 + (float)i * 84, k.cy(), name((Soil)i), sized(type::Bold, 13));
				}
			else
			{
				const bool bad = mapLayer == Layer::Weeds || mapLayer == Layer::Disease;
				ui.text(k.x + 14, k.y + 16, layers[(int)mapLayer - 1].name, sized(type::Bold, 14));
				ui.text(k.right() - 14, k.y + 16, bad ? "weinig tot veel" : mapLayer == Layer::Ripeness ? "onrijp tot rijp" : "laag tot hoog", type::Small, 1);
				ui.gradient({k.x + 14, k.y + 32, (k.w - 28) * 0.5f, 8}, bad ? look::Good : look::Bad, look::Straw, false);
				ui.gradient({k.x + 14 + (k.w - 28) * 0.5f, k.y + 32, (k.w - 28) * 0.5f, 8}, look::Straw, bad ? look::Bad : look::Good, false);
			}
		}
	}
}

// ---------------------------------------------------------------- selection

static std::string plotState(const Sim& s, int plot)
{
	const Plot& p = s.plots[(size_t)plot];
	if (p.state == PlotState::Overgrown) return "Vol struiken en bramen";
	if (p.state == PlotState::Cleared) return "Leeg, maar nog niet geploegd";
	if (p.state == PlotState::Tilled) return s.season() == 3 ? "De grond is te koud. Planten kan weer vanaf maart." : "Klaar om te planten. Kies een druif!";
	if (p.harvested) return "Geoogst. Volgend jaar komen er nieuwe druiven.";
	if (p.ripeness > 1.18f) return "Overrijp! Pluk ze snel.";
	if (p.ripeness >= 1) return "De druiven zijn rijp!";
	const int ripe = info(p.variety).ripeDay, d = s.dayOfYear();
	if (s.season() == 3) return "De stokken slapen. Snoei ze voor maart.";
	const float left = d < 14 ? (float)(ripe - d) : (1 - p.ripeness) * (float)(ripe - 14);
	return "Rijp rond " + dateText(d + (int)std::lround(left)) + ", nog " + plural(std::max(1, (int)std::lround(left)), "dag", "dagen");
}

float Interface::hudSelection()
{
	Sim& s = sim();
	const Selection sel = host.selection();
	const float w = 372, x = ui.W - 24 - w, top = 112;
	auto head = [&](Rect r, const std::string& title, const std::string& sub) {
		ui.text(r.x + 22, r.y + 32, title, type::Head, 0, w - 80);
		ui.text(r.x + 22, r.y + 58, sub, type::Soft, 0, w - 44);
		if (ui.iconButton(Kit::id("deselect"), {r.right() - 46, r.y + 12, 34, 34}, "close", "Sluiten")) host.select({});
	};
	if (sel.worker >= 0 && sel.worker < (int)s.workers.size())
	{
		const Worker& k = s.workers[(size_t)sel.worker];
		const Rect r{x, top, w, k.self ? 156.f : 214.f};
		ui.panel(r);
		head(r, k.name, workerDoes(s, k));
		ui.text(r.x + 22, r.y + 96, "Vaardigheid", type::Soft); ui.text(r.right() - 22, r.y + 96, num(k.skill * 100) + "%", type::Bold, 1);
		ui.bar({r.x + 22, r.y + 114, w - 44, 6}, k.skill / 2, look::Shutter);
		if (!k.self)
		{
			ui.text(r.x + 22, r.y + 146, "Beste in " + std::string(info(k.specialty).name), type::Soft);
			ui.text(r.right() - 22, r.y + 146, euro(k.wage) + " per dag", type::Bold, 1);
			if (ui.button(Kit::id("toCrew"), {r.x + 22, r.y + 164, w - 44, 36}, "Naar personeel")) { crewTab = 0; open(Screen::Crew); }
		}
		return r.bottom();
	}
	if (sel.building == 100 || sel.building == 101)
	{
		// Through the door of the house you walk into the winery.
		host.select({});
		if (ui.live) open(Screen::Cellar);
		return top - 12;
	}
	if (sel.building >= 0)
	{
		const std::string title = info((Building)sel.building).name, text = info((Building)sel.building).blurb;
		const float h = ui.para(0, 0, w - 44, text, type::Soft, 1.42f, false);
		const Rect r{x, top, w, h + 126};
		ui.panel(r);
		ui.text(r.x + 22, r.y + 32, title, type::Head, 0, w - 80);
		if (ui.iconButton(Kit::id("deselect"), {r.right() - 46, r.y + 12, 34, 34}, "close", "Sluiten")) host.select({});
		ui.para(r.x + 22, r.y + 54, w - 44, text, type::Soft);
		const Rect b{r.x + 22, r.bottom() - 58, w - 44, 40};
		if (sel.building == (int)Building::TankHall || sel.building == (int)Building::BarrelCellar) { if (ui.button(Kit::id("cellar"), b, "De wijnmakerij in", Look::Main)) open(Screen::Cellar); }
		else if (sel.building == (int)Building::WorkerHouse) { if (ui.button(Kit::id("crewb"), b, "Naar personeel", Look::Main)) open(Screen::Crew); }
		else ui.text(b.x, b.cy(), "Onderhoud: " + euro(info((Building)sel.building).upkeep) + " per dag", type::Soft);
		return r.bottom();
	}
	if (sel.plot >= 0 && sel.plot < (int)s.plots.size()) hudField(sel.plot);
	return top - 12;
}

void Interface::hudField(int plot)
{
	Sim& s = sim();
	const Plot p = s.plots[(size_t)plot];
	const bool mine = s.plotOwned(plot);
	if (mine && p.state == PlotState::Blocked) return;
	float x, y, sx, sy;
	Sim::plotCentre(plot, x, y);
	if (!host.project(x, y, 3.5f, sx, sy)) return;

	const int tx = plot % GridPlots / PlotsPerTile, ty = plot / GridPlots / PlotsPerTile;
	const Job* job = mine ? s.jobForPlot(plot) : nullptr;
	const bool seeds = mine && !job && p.state == PlotState::Tilled && s.season() != 3;
	const bool grapes = mine && p.planted() && !p.harvested && p.ripeness > 0.05f;
	// The most useful thing to do now
	int best = -1;
	std::vector<Task> can;
	if (mine && !job)
	{
		for (Task t : HudTasks) if (t != Task::Plant && s.canOrder(t, plot).empty()) can.push_back(t);
		auto has = [&](Task t) { return std::find(can.begin(), can.end(), t) != can.end(); };
		if (has(Task::Harvest) && p.ripeness >= 1) best = (int)Task::Harvest;
		else if (has(Task::Clear)) best = (int)Task::Clear;
		else if (has(Task::Till)) best = (int)Task::Till;
		else if (has(Task::Spray) && p.disease > 0.15f) best = (int)Task::Spray;
		else if (has(Task::Water) && p.moisture < 0.35f && s.season() != 3) best = (int)Task::Water;
		else if (has(Task::Weed) && p.weeds > 0.25f) best = (int)Task::Weed;
		else if (has(Task::Prune)) best = (int)Task::Prune;
		else if (has(Task::Fertilize) && p.fertility < 0.45f) best = (int)Task::Fertilize;
	}
	std::vector<Task> rest;
	for (Task t : can) if ((int)t != best) rest.push_back(t);

	const float w = seeds ? 452.f : 372.f, in = w - 40;
	const std::string title = !mine ? "Grond van de buren" : p.planted() ? info(p.variety).name : p.state == PlotState::Overgrown ? "Wild veld" : "Leeg veld";
	const std::string state = !mine ? (s.canBuyTile(tx, ty) ? "Koop deze tile voor meer wijngaard." : "Je kunt alleen grond kopen die aan je domein grenst.") : plotState(s, plot);
	const float sh = ui.para(0, 0, in - 34, state, type::Soft, 1.35f, false);
	float h = 52 + sh + 14;
	if (!mine) h += 62;
	else
	{
		if (p.planted()) h += 78;
		if (grapes) h += 58;
		if (job) h += 60;
		if (seeds) h += 262;
		if (best >= 0) h += 62;
		if (!rest.empty()) h += 80;
	}
	const float bx = std::fmin(std::fmax(sx - w * 0.5f, 104.f), ui.W - w - 24);
	const float by = std::fmin(std::fmax(sy - h - 40, 108.f), ui.H - 132 - h);
	const Rect r{bx, by, w, h};
	// The tail of the balloon points at the field.
	const float tail = std::fmin(std::fmax(sx, r.x + 34), r.right() - 34);
	if (sy > r.bottom() + 8)
	{
		const Point q[4] = {{tail - 17, r.bottom() + 1}, {tail + 17, r.bottom() + 1}, {tail, r.bottom() + 25}, {tail, r.bottom() + 25}};
		ui.quad(q, hex(0xC9A877));
	}
	ui.panel(r, 12, 1);
	if (sy > r.bottom() + 8)
	{
		const Point q[4] = {{tail - 15, r.bottom() - 4}, {tail + 15, r.bottom() - 4}, {tail, r.bottom() + 19}, {tail, r.bottom() + 19}};
		ui.quad(q, look::Glass);
	}
	const float l = r.x + 20;
	ui.text(l, r.y + 31, title, sized(type::Head, 24), 0, in - 40);
	if (ui.iconButton(Kit::id("deselect"), {r.right() - 48, r.y + 13, 36, 36}, "close", "")) { host.select({}); return; }
	ui.para(l, r.y + 48, in - 34, state, type::Soft, 1.35f);
	float at = r.y + 52 + sh + 8;
	if (!mine)
	{
		const bool ok = s.canBuyTile(tx, ty);
		if (ui.button(Kit::id("land"), {l, at, in, 46}, "Kopen voor " + euro(s.tilePrice()), Look::Main, ok && s.money >= s.tilePrice(), "land")) attempt(s.buyTile(tx, ty));
		return;
	}
	if (p.planted())
	{
		// Five small dials; full and green is always good.
		const struct { const char* icon; const char* name; float good; float shown; const char* why; } dials[] = {
			{"star", "Gezond", p.health, p.health, "Gezondheid. Onkruid, ziekte en droogte maken de stokken zwakker."},
			{"water", "Vocht", std::fmin(1.f, p.moisture * 2.2f), p.moisture, "Vocht. Onder de 20% lijden de stokken. Regen helpt mee."},
			{"weed", "Schoon", 1 - p.weeds, 1 - p.weeds, "Hoe schoon de grond is. Onkruid kost druiven en kwaliteit."},
			{"bug", "Ziektevrij", 1 - std::fmin(1.f, p.disease * 1.6f), 1 - p.disease, "Meeldauw komt na regen en springt over naar velden ernaast."},
			{"fertilize", "Voeding", std::fmin(1.f, p.fertility * 1.5f), p.fertility, "Rijke grond geeft meer druiven."}};
		const float each = in / 5;
		for (int i = 0; i < 5; i++)
		{
			const float cx = l + each * ((float)i + 0.5f), v = dials[i].good;
			const Color c = v < 0.42f ? look::Bad : v < 0.68f ? look::Sun : look::Leaf;
			ui.arc(cx, at + 25, 20, 0, 1, 6, look::Sunk);
			ui.arc(cx, at + 25, 20, 0, std::fmax(0.03f, dials[i].shown), 6, c);
			ui.icon(dials[i].icon, cx, at + 25, 20, look::Ink);
			ui.text(cx, at + 59, dials[i].name, sized(type::Small, 13), 0.5f, each);
			if (ui.touch(Kit::id("dial", i), {cx - each * 0.5f, at, each, 70}, true, false).hover) ui.hint(std::string(dials[i].why) + " Nu: " + num(dials[i].shown * 100) + "%.");
		}
		at += 78;
	}
	if (grapes)
	{
		const float q = s.expectedQuality(p);
		ui.box({l, at, in, 48}, look::Raised, 9);
		ui.picture(std::string("grape_") + key(p.variety), {l + 4, at - 2, 52, 52});
		ui.text(l + 62, at + 24, num(s.expectedKg(p)) + " kg", sized(type::Bold, 18));
		ui.text(l + in - 14, at + 24, num(q) + " punten", sized(tinted(type::Bold, qualityColor(q)), 18), 1);
		if (ui.touch(Kit::id("yield"), {l, at, in, 48}, true, false).hover) ui.hint("Dit krijg je als je nu plukt. Wacht tot de druiven rijp zijn voor de beste wijn. " + std::string(info(p.variety).name) + " houdt van " + name(info(p.variety).soil) + ", hier ligt " + name(p.soil) + ".");
		at += 58;
	}
	if (job)
	{
		const std::string who = job->worker >= 0 && job->worker < (int)s.workers.size() ? s.workers[(size_t)job->worker].name : job->worker < -1 ? "De machine" : "Wacht op iemand";
		ui.icon(icon(job->task), l + 16, at + 23, 28, look::Shutter);
		ui.text(l + 42, at + 12, std::string(info(job->task).name) + ": " + who, sized(type::Bold, 16), 0, in - 92);
		ui.bar({l + 42, at + 28, in - 96, 10}, job->progress, look::Leaf);
		if (ui.iconButton(Kit::id("cancel"), {l + in - 42, at + 2, 42, 42}, "close", "Afzeggen. Je krijgt je geld terug als het werk nog niet begonnen is.")) attempt(s.cancel(plot), "ui_back");
		return;
	}
	if (seeds)
	{
		const int now = balloonCuttings ? 1 : 0;
		balloonCuttings = ui.choice(Kit::id("balloonkind"), {l, at, in, 40}, {"Zaadjes", "Stekjes, sneller druiven"}, now) == 1;
		at += 50;
		const float each = (in - 3 * 8) / 4;
		for (int i = 0; i < (int)Variety::Count; i++)
		{
			const Variety v = (Variety)i;
			const Rect b{l + (float)(i % 4) * (each + 8), at + (float)(i / 4) * 104, each, 98};
			const bool cut = balloonCuttings || v == Variety::Mamie;
			const float cost = s.seedPrice(v, cut);
			const int need = host.levelFor(v);
			const bool locked = need > host.level();
			const uint32_t id = Kit::id("sow", i);
			const Touch t = ui.touch(id, b, !locked);
			const float o = ui.ease(id, t.hover && !locked ? 1.f : 0.f, 18);
			ui.box(b, mix(look::Raised, look::White, o), 9, mix(look::Line, look::Leaf, o), 2);
			ui.picture(std::string("grape_") + key(v), {b.cx() - 28 - 3 * o, b.y + 2 - 3 * o, 56 + 6 * o, 56 + 6 * o}, locked ? 0.3f : 1.f);
			ui.text(b.cx(), b.y + 67, info(v).name, sized(type::Bold, 13), 0.5f, each - 8);
			ui.text(b.cx(), b.y + 85, locked ? "level " + num((float)need) : euro(cost), sized(tinted(type::Bold, locked ? look::Faint : cost > s.money ? look::Bad : look::Straw), 15), 0.5f);
			if (t.hover) ui.hint(std::string(info(v).blurb) + " Houdt van " + name(info(v).soil) + (info(v).soil == p.soil ? ", en dat is het hier!" : ", hier ligt " + std::string(name(p.soil)) + "."));
			if (t.clicked) attempt(s.order(Task::Plant, plot, v, cut));
		}
		at += 212;
	}
	auto act = [&](Task t) {
		if (t == Task::Uproot) confirm("Wijnstokken rooien?", "Alle stokken op dit veld gaan weg. Dat kun je niet terugdraaien.", "Rooien", [this, plot] { attempt(sim().order(Task::Uproot, plot), "ui_click"); });
		else attempt(s.order(t, plot), "ui_click");
	};
	if (best >= 0)
	{
		const Task t = (Task)best;
		const float cost = info(t).materialCost;
		if (ui.button(Kit::id("best"), {l, at, in, 48}, std::string(info(t).name) + (cost > 0 ? ", " + euro(cost) : ""), Look::Main, true, icon(t))) { act(t); return; }
		at += 62;
	}
	const float each = std::fmin(84.f, in / std::fmax(1.f, (float)rest.size()));
	for (size_t i = 0; i < rest.size(); i++)
	{
		const Task t = rest[i];
		const Rect b{l + (float)i * each, at, each - 6, 66};
		const uint32_t id = Kit::id("do", (int)t);
		const Touch k = ui.touch(id, b);
		const float o = ui.ease(id, k.hover ? 1.f : 0.f, 18);
		ui.box(b, mix(look::Raised, look::Lifted, o), 9);
		ui.icon(icon(t), b.cx(), b.y + 24 - 2 * o, 26, look::Ink);
		ui.text(b.cx(), b.y + 52, info(t).name, sized(type::Bold, 12), 0.5f, b.w - 4);
		if (k.hover) for (int n = 0; n < 10; n++) if (HudTasks[n] == t) ui.hint(std::string(HudTaskHints[n]) + (info(t).materialCost > 0 ? " Kost " + euro(info(t).materialCost) + "." : ""));
		if (k.clicked) { act(t); return; }
	}
}

// ---------------------------------------------------------------- messages

void Interface::hudToasts(float top)
{
	float y = top + 12;
	const float w = 372, x = ui.W - 24 - w;
	const float floor = ui.H - 24 - 54 - 74;
	for (size_t i = 0; i < toasts.size(); i++)
	{
		Toast& t = toasts[i];
		if (t.refusal) continue;
		t.age += ui.dt;
		const float life = 9.f;
		const float a = std::fmin(1.f, t.age * 6) * std::fmin(1.f, (life - t.age) * 3);
		const float th = ui.para(0, 0, w - 74, t.note.text, sized(type::Soft, 15), 1.4f, false), h = th + 52;
		if (a <= 0 || y + h > floor) { if (t.age > life) { toasts.erase(toasts.begin() + (long)i); i--; } continue; }
		const Color c = t.note.tone == Tone::Good ? look::Good : t.note.tone == Tone::Bad ? look::Bad : look::Water;
		const Rect r{x + (1 - std::fmin(1.f, t.age * 6)) * 30, y, w, h};
		const float f = ui.fade;
		ui.fade = f * a;
		ui.panel(r, 9);
		ui.icon(t.note.tone == Tone::Good ? "check" : t.note.tone == Tone::Bad ? "warning" : "info", r.x + 27, r.y + 25, 22, c);
		ui.text(r.x + 52, r.y + 25, t.note.title, sized(type::Bold, 16), 0, w - 74);
		ui.para(r.x + 52, r.y + 40, w - 74, t.note.text, sized(type::Soft, 15), 1.4f);
		const Touch k = ui.touch(Kit::id("toast", (int)i), r, true, false);
		if (k.hover) { t.age = std::fmin(t.age, 1.f); if (t.note.located) ui.hint("Klik om te kijken"); }
		ui.fade = f;
		y += h + 10;
		if (k.clicked) { if (t.note.located) host.focus(t.note.x, t.note.y); t.age = life; }
	}
}

// ---------------------------------------------------------------- in the world

void Interface::hudWorld()
{
	if (!ui.live && !letters.empty()) return;
	Sim& s = sim();
	const bool marks = host.settings().markers;
	if (!marks && mapLayer == Layer::None) return;
	for (int i = 0; i < (int)s.plots.size(); i++)
	{
		const Plot& p = s.plots[(size_t)i];
		if (!s.plotOwned(i) || p.state == PlotState::Blocked) continue;
		float x, y, sx, sy;
		Sim::plotCentre(i, x, y);
		if (!host.project(x, y, 3.f, sx, sy) || sx < -100 || sy < -100 || sx > ui.W + 100 || sy > ui.H + 100) continue;
		if (mapLayer != Layer::None)
		{
			float v = -1;
			Color c;
			switch (mapLayer)
			{
			case Layer::Ripeness: if (p.planted() && !p.harvested) v = std::fmin(1.f, p.ripeness); break;
			case Layer::Water: v = p.planted() ? p.moisture : -1; break;
			case Layer::Weeds: v = p.planted() ? 1 - p.weeds : -1; break;
			case Layer::Disease: v = p.planted() ? 1 - std::fmin(1.f, p.disease * 2) : -1; break;
			case Layer::Fertility: v = p.fertility; break;
			default: break;
			}
			if (mapLayer == Layer::Soil) c = p.soil == Soil::Clay ? hex(0xC27B4A) : p.soil == Soil::Limestone ? hex(0xE8DDB8) : hex(0x8E97A3);
			else if (v < 0) continue;
			else c = v < 0.5f ? mix(look::Bad, look::Straw, v * 2) : mix(look::Straw, look::Good, v * 2 - 1);
			Point q[4];
			bool seen = true;
			const float e = 9.2f;
			const float cx[] = {-e, e, e, -e}, cy[] = {-e, -e, e, e};
			for (int k = 0; k < 4; k++) seen &= host.project(x + cx[k], y + cy[k], 0.4f, q[k].x, q[k].y);
			if (seen) ui.quad(q, c.alpha(0.5f));
			continue;
		}
		float ex, ey;
		if (!host.project(x, y + PlotSize, 3.f, ex, ey)) continue;
		const float size = std::hypot(ex - sx, ey - sy);       // width of a plot on screen
		if (size < 34) continue;
		const float d = std::fmin(34.f, std::fmax(20.f, size * 0.24f));
		if (const Job* j = s.jobForPlot(i))
		{
			ui.box({sx - d * 0.5f, sy - d * 0.5f, d, d}, look::Glass.alpha(0.86f), d * 0.5f);
			ui.icon(icon(j->task), sx, sy, d * 0.56f, j->worker >= 0 ? look::Ink : look::Soft);
			if (j->progress > 0) ui.arc(sx, sy, d * 0.5f, 0, std::fmin(1.f, j->progress), 3, look::Shutter);
			continue;
		}
		if (!p.planted()) continue;
		const char* mark = nullptr;
		Color c = look::Ink;
		if (!p.harvested && p.ripeness >= 1) { mark = "harvest"; c = p.ripeness > 1.18f ? look::Bad : look::Straw; }
		else if (p.disease > 0.25f) { mark = "bug"; c = look::Bad; }
		else if (p.moisture < 0.22f && s.season() != 3) { mark = "water"; c = look::Water; }
		else if (p.weeds > 0.45f) { mark = "weed"; c = look::Good; }
		if (!mark) continue;
		const float bob = c.r == look::Straw.r ? std::sin(ui.time * 3 + (float)i) * 2 : 0;
		ui.box({sx - d * 0.5f, sy - d * 0.5f + bob, d, d}, look::Glass.alpha(0.86f), d * 0.5f, c, 1.5f);
		ui.icon(mark, sx, sy + bob, d * 0.58f, c);
	}
}
}
