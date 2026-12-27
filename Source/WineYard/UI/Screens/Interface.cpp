#include "Interface.h"
#include <algorithm>
#include <cmath>

namespace wy::ui
{
const char* key(Variety v) { static const char* n[] = {"merlot", "pinotnoir", "cabernet", "syrah", "chardonnay", "sauvignon", "mamie"}; return n[(int)v]; }
const char* key(Building b) { static const char* n[] = {"TankHall", "BarrelCellar", "WorkerHouse", "WaterTower", "TastingRoom", "Nursery", "Bees", "Sheep", "WeatherStation", "FrostGuard", "Solar"}; return n[(int)b]; }
const char* key(Upgrade u) { static const char* n[] = {"Tools", "Tractor", "Press", "Bottling", "House", "Tanks", "Barrels", "Foreman", "Irrigation"}; return n[(int)u]; }
const char* icon(Task t) { static const char* n[] = {"clear", "till", "plant", "water", "fertilize", "weed", "prune", "spray", "harvest", "uproot", "press", "bottle"}; return n[(int)t]; }
const char* icon(Weather w) { static const char* n[] = {"sunny", "cloudy", "rain", "storm", "frost", "heat", "snow"}; return n[(int)w]; }
const char* icon(Upgrade u) { static const char* n[] = {"hammer", "tractor", "press", "bottle", "house", "tank", "barrel", "auto", "water"}; return n[(int)u]; }
const char* icon(Building b) { static const char* n[] = {"tank", "barrel", "crew", "drip", "wine", "plant", "bee", "leaf", "rain", "frost", "solar"}; return n[(int)b]; }
const char* seasonName(int s) { static const char* n[] = {"Lente", "Zomer", "Herfst", "Winter"}; return n[s & 3]; }
const char* monthName(int d)
{
	static const char* n[] = {"maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december", "januari", "februari"};
	return n[(d % YearDays + YearDays) % YearDays * 12 / YearDays];
}
std::string dateText(int d) { const int m = YearDays / 12; return num((float)(d % m * 30 / m + 3)) + " " + monthName(d); }
Color varietyColor(Variety v)
{
	static const Color c[] = {hex(0x8E4A74), hex(0x5E5C9E), hex(0x47598F), hex(0x7B4A92), hex(0xD9B24A), hex(0xA9C35C), hex(0xB04567)};
	return c[(int)v];
}
Color qualityColor(float q) { return q >= 85 ? look::Straw : q >= 65 ? look::Good : q >= 45 ? look::Soft : look::Bad; }
Color weatherColor(Weather w)
{
	static const Color c[] = {hex(0xF0C95E), hex(0xB9C6C0), look::Water, hex(0xB59BE0), hex(0xA8D8EE), hex(0xEE8A55), hex(0xDDEAF0)};
	return c[(int)w];
}
std::string workerDoes(const Sim& s, const Worker& w)
{
	const Job* j = w.job >= 0 ? s.jobById(w.job) : nullptr;
	if (!j) return "Wacht op werk";
	const std::string n = info(j->task).name;
	return w.working ? n + ", " + num(std::fmin(j->progress, 1.f) * 100) + "%" : "Onderweg: " + n;
}

void Interface::frame(Painter& p, const Input& in, float w, float h, float seconds)
{
	const float dt = std::fmin(seconds, 0.1f);
	if (!started) { started = true; chosen = host.settings(); if (screen == Screen::Main) { hold(); saveList = host.saves(); } }
	ui.begin(p, in, w, h, dt);
	opened = std::fmin(1.f, opened + dt * 5.5f);
	topOpened = std::fmin(1.f, topOpened + dt * 4.f);
	saveFlash = std::fmax(0.f, saveFlash - dt);
	const bool menu = screen == Screen::Main || (before == Screen::Main && screen != Screen::None);
	const bool dialog = (!letters.empty() && !menu) || !questions.empty();   // letters wait for the game to begin

	if (!menu)
	{
		ui.live = screen == Screen::None && !dialog;
		hud();
	}
	ui.live = !dialog;
	const float t = 1 - (1 - opened) * (1 - opened) * (1 - opened);
	if (screen != Screen::None)
	{
		const bool back = ui.key(KeyEscape) || (in.back && screen != Screen::Main);
		ui.fade = screen == Screen::Main ? 1.f : t;
		if (!menu) ui.box({0, 0, w, h}, hex(0x2E2210, 0.42f));
		else if (screen != Screen::Main) ui.box({0, 0, w, h}, hex(0x2E2210, 0.30f));
		ui.shiftY = (1 - t) * 18;
		ui.solid({0, 0, w, h});
		switch (screen)
		{
		case Screen::Main: mainMenu(); break;
		case Screen::Pause: pauseMenu(); break;
		case Screen::Shop: shop(); break;
		case Screen::Cellar: cellar(); break;
		case Screen::Market: market(); break;
		case Screen::Crew: crew(); break;
		case Screen::Books: books(); break;
		case Screen::Map: map(); break;
		case Screen::Calendar: calendar(); break;
		case Screen::Settings: settingsMenu(); break;
		case Screen::Saves: savesMenu(); break;
		case Screen::NewGame: newGame(); break;
		default: break;
		}
		if (back) close();
	}
	ui.shiftY = 0; ui.fade = 1;
	if (dialog)
	{
		ui.live = true;
		const float a = 1 - (1 - topOpened) * (1 - topOpened) * (1 - topOpened);
		ui.fade = a;
		ui.box({0, 0, w, h}, hex(0x2E2210, 0.45f));
		ui.solid({0, 0, w, h});
		ui.shiftY = (1 - a) * 40;
		if (!questions.empty()) questionPage(); else letterPage();
	}
	ui.live = true;
	refusals();
	ui.end();
	for (const std::string& c : ui.cues) host.cue(c.c_str());
}

// Why something was not possible, on top of everything.
void Interface::refusals()
{
	float y = 118;
	for (size_t i = 0; i < toasts.size(); i++)
	{
		Toast& t = toasts[i];
		if (!t.refusal) continue;
		t.age += ui.dt;
		if (t.age > 3.4f) { toasts.erase(toasts.begin() + (long)i); i--; continue; }
		ui.fade = std::fmin(1.f, t.age * 8) * std::fmin(1.f, (3.4f - t.age) * 4);
		const float w = ui.width(t.note.text, sized(type::Bold, 17)) + 72;
		ui.box({(ui.W - w) * 0.5f, y, w, 48}, look::White, 24, look::Bad, 3);
		ui.icon("warning", (ui.W - w) * 0.5f + 28, y + 24, 21, look::Bad);
		ui.text((ui.W - w) * 0.5f + 48, y + 24, t.note.text, sized(type::Bold, 17));
		y += 56;
	}
	ui.fade = 1;
}

void Interface::hold()
{
	if (held) return;
	resume = host.speed();
	held = true;
	host.setSpeed(0);
}
void Interface::release()
{
	if (!held || busy()) return;
	held = false;
	host.setSpeed(resume);
}
void Interface::open(Screen s)
{
	if (s == screen) return;
	if (s == Screen::Settings || s == Screen::Saves || s == Screen::NewGame) before = screen;
	else before = Screen::None;
	if (s == Screen::Settings) chosen = host.settings();
	if (s == Screen::Saves || s == Screen::Main) saveList = host.saves();
	screen = s;
	opened = 0;
	seedMenu = false;
	mapTile = -1;
	ui.clearFocus();
	hold();
	ui.cues.push_back("ui_open");
}
void Interface::close()
{
	if (screen == Screen::Main) return;
	if (screen == Screen::Settings) host.apply(chosen);
	const Screen to = before;
	before = Screen::None;
	screen = to;
	opened = to == Screen::None ? 1.f : 0.f;
	ui.clearFocus();
	ui.cues.push_back("ui_back");
	release();
}

void Interface::notify(const Note& n)
{
	history.insert(history.begin(), n);
	if (history.size() > 60) history.pop_back();
	if (n.tone == Tone::Letter) { letter(n.title, n.text); return; }
	toasts.push_back({n, 0, false});
	if (toasts.size() > 5) toasts.erase(toasts.begin());
	ui.cues.push_back("ui_note");
}
void Interface::refuse(const std::string& why)
{
	for (Toast& t : toasts) if (t.refusal && t.note.text == why) { t.age = 0.3f; return; }
	toasts.push_back({{Tone::Bad, "Dat kan nu niet", why}, 0, true});
	ui.cues.push_back("ui_refuse");
}
bool Interface::attempt(const std::string& why, const char* cue)
{
	const bool ok = host.attempt(why);
	if (ok) ui.cues.push_back(cue);
	return ok;
}
void Interface::letter(const std::string& title, const std::string& text, const std::string& by)
{
	if (letters.empty()) topOpened = 0;
	letters.push_back({title, text, by});
	if (host.settings().pauseOnLetter || screen != Screen::None) hold();
	ui.cues.push_back("ui_letter");
}
void Interface::ask(const std::string& title, const std::string& text, const std::vector<Choice>& choices, std::function<void(int)> answer, const std::string& picture)
{
	if (questions.empty()) topOpened = 0;
	questions.push_back({title, text, picture, choices, std::move(answer)});
	ui.clearFocus();
	hold();
}
void Interface::confirm(const std::string& title, const std::string& text, const std::string& yes, std::function<void()> act)
{
	ask(title, text, {{"Annuleren", ""}, {yes, ""}}, [act](int n) { if (n == 1) act(); });
}
void Interface::loaded()
{
	toasts.clear(); letters.clear(); questions.clear(); history.clear(); prices.clear();
	pickedLot = -1; moneyKnown = false; lastDay = -1; offer = Offer();
	host.setTool({});
	newDay();
}
void Interface::newDay()
{
	Sim& s = sim();
	if (s.day == lastDay) return;
	lastDay = s.day;
	prices.resize((size_t)Variety::Count);
	for (size_t v = 0; v < prices.size(); v++)
	{
		prices[v].push_back(s.marketIndex[v] * s.demand[v]);
		if (prices[v].size() > 24) prices[v].erase(prices[v].begin());
	}
}
void Interface::beginGame()
{
	before = Screen::None;
	screen = Screen::None;
	opened = 1;
	held = false;
	resume = 1;
	host.setSpeed(busy() ? 0.f : 1.f);
	held = busy();
}
float Interface::saleTotal(int lot, int count)
{
	Sim& s = sim();
	if (offer.lot != lot || offer.count != count || offer.day != s.day || offer.money != s.money)
	{
		// The rules decide the price, bottle by bottle. Let a copy do the sale.
		Sim copy = s;
		copy.sellBottles(lot, count);
		offer = {lot, count, s.day, s.money, copy.money - s.money};
	}
	return offer.total;
}
}
