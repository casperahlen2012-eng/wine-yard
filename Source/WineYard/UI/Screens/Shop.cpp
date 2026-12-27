// The shop: plants, equipment and buildings.
#include "Interface.h"
#include <algorithm>
#include <cmath>

namespace wy::ui
{
/// A large panel in the middle with a title and a close button. Returns the space below the title.
Rect Interface::sheet(const char* title, const char* ic, float w, float h)
{
	w = std::fmin(w, ui.W - 80); h = std::fmin(h, ui.H - 80);
	const Rect r{std::round((ui.W - w) * 0.5f), std::round((ui.H - h) * 0.5f), w, h};
	ui.panel(r, 14, 0.985f);
	ui.icon(ic, r.x + 50, r.y + 49, 34, look::Shutter);
	ui.text(r.x + 80, r.y + 48, title, type::Title);
	if (ui.iconButton(Kit::id("close"), {r.right() - 64, r.y + 26, 44, 44}, "close", "Sluiten (Esc)")) close();
	// What you can spend is always in view.
	const std::string cash = euro(sim().money);
	const float cw = ui.width(cash, type::Number);
	ui.text(r.right() - 84, r.y + 48, cash, tinted(type::Number, sim().money < 0 ? look::Bad : look::Ink), 1);
	ui.icon("money", r.right() - 84 - cw - 20, r.y + 48, 22, look::Straw);
	return {r.x + 32, r.y + 92, w - 64, h - 92 - 32};
}

void Interface::shop()
{
	Rect r = sheet("Winkel", "shop", 1500, 900);
	if (screen != Screen::Shop) return;
	shopTab = ui.tabs(Kit::id("shoptab"), r.x - 18, r.y, {"Zaden en stekken", "Materieel", "Gebouwen"}, shopTab);
	ui.rule(r.x, r.y + 44, r.w);
	r = {r.x, r.y + 64, r.w, r.h - 64};
	if (shopTab == 0) shopPlants(r); else if (shopTab == 1) shopUpgrades(r); else shopBuildings(r);
}

void Interface::shopPlants(Rect r)
{
	Sim& s = sim();
	const float lw = 430;
	int soils[3] = {}, tilled = 0, stock[(int)Variety::Count] = {};
	for (int i = 0; i < (int)s.plots.size(); i++)
	{
		const Plot& p = s.plots[(size_t)i];
		if (!s.plotOwned(i) || p.state == PlotState::Blocked) continue;
		if (p.planted()) { stock[(int)p.variety]++; continue; }
		soils[(int)p.soil]++;
		tilled += p.state == PlotState::Tilled;
	}
	const float rh = std::fmin(96.f, (r.h - 36) / 7);
	for (int v = 0; v < (int)Variety::Count; v++)
	{
		const Rect b{r.x, r.y + (float)v * (rh + 6), lw, rh};
		const uint32_t id = Kit::id("variety", v);
		const Touch t = ui.touch(id, b);
		const float o = ui.ease(id, v == shopVariety ? 1.f : t.hover ? 0.45f : 0.f, 18);
		ui.box(b, mix(look::Ink.alpha(0.03f), look::Raised, o), 9, look::Shutter.alpha(v == shopVariety ? 0.9f : 0.f), 1.5f);
		ui.picture(std::string("grape_") + key((Variety)v), {b.x + 8, b.cy() - 42, 84, 84});
		ui.text(b.x + 106, b.cy() - 14, info((Variety)v).name, sized(type::Bold, 19), 0, lw - 200);
		ui.text(b.x + 106, b.cy() + 13, stock[v] ? plural(stock[v], "veld", "velden") + " op je domein" : info((Variety)v).red ? "Rode wijn" : "Witte wijn", sized(type::Soft, 15));
		const float c = s.seedPrice((Variety)v, v == (int)Variety::Mamie);
		ui.text(b.right() - 18, b.cy(), euro(c), sized(tinted(type::Bold, c > s.money ? look::Bad : look::Straw), 19), 1);
		if (t.clicked) { shopVariety = v; ui.cues.push_back("ui_click"); }
	}

	const Variety v = (Variety)shopVariety;
	const VarietyInfo& f = info(v);
	const Rect d{r.x + lw + 28, r.y, r.w - lw - 28, r.h};
	ui.box(d, look::Raised.alpha(0.6f), 11);
	const float ps = 420;
	ui.picture(std::string("grape_") + key(v), {d.x + 6, d.y + 24, ps, ps});
	ui.picture(std::string("bottle_") + key(v), {d.x + 226, d.y + 262, 230, 230});
	const float x = d.x + ps + 40, w = d.right() - x - 36;
	ui.text(x, d.y + 56, f.name, sized(type::Title, 40), 0, w);
	const float ph = ui.para(x, d.y + 90, w, f.blurb, sized(type::Soft, 18), 1.45f);
	float y = d.y + 112 + ph;
	auto fact = [&](const char* ic, const char* label, const std::string& value, Color c, const char* why) {
		ui.icon(ic, x + 11, y + 18, 21, look::Soft);
		ui.text(x + 34, y + 18, label, sized(type::Body, 17));
		ui.text(x + w, y + 18, value, sized(tinted(type::Bold, c), 17), 1);
		ui.rule(x, y + 37, w);
		if (ui.touch(Kit::id(label), {x, y, w, 37}, true, false).hover) ui.hint(why);
		y += 38;
	};
	const int need = soils[(int)f.soil];
	fact("money", "Fles van 75 punten", euro(s.bottlePrice(v, 75), 2), look::Straw, "Wat de markt vandaag betaalt voor een fles van goede kwaliteit.");
	fact("harvest", "Opbrengst per veld", "tot " + num(VinesPerPlot * f.yieldKg) + " kg", look::Ink, "Van een volgroeid, gezond veld.");
	fact("calendar", "Rijp", std::string("in ") + monthName(f.ripeDay), look::Ink, "Bij veel zon eerder, bij veel regen later.");
	fact("soil", "Beste grond", std::string(name(f.soil)) + (need ? ", " + plural(need, "vrij veld", "vrije velden") : ", geen vrij veld"), need ? look::Good : look::Ink, "Op de juiste grond wordt de wijn 9 punten beter.");
	fact("bug", "Weerstand tegen ziekte", f.resist > 0.65f ? "Sterk" : f.resist > 0.45f ? "Gemiddeld" : "Zwak", f.resist > 0.65f ? look::Good : f.resist > 0.45f ? look::Ink : look::Bad, "Zwakke rassen moet je vaker spuiten.");
	fact("barrel", "Wint op vat", "tot " + num(f.ageCap) + " punten", look::Ink, "Zoveel kwaliteit kan de wijn erbij krijgen als hij rijpt op eikenhout.");

	// Two ways to plant it
	const float oh = 150, oy = d.bottom() - oh - 24, ow = (d.w - 72) * 0.5f;
	for (int c = 0; c < 2; c++)
	{
		const bool cut = c == 1, possible = cut || v != Variety::Mamie;
		const Rect o{d.x + 24 + (float)c * (ow + 24), oy, ow, oh};
		const float cost = s.seedPrice(v, cut);
		ui.box(o, look::Glass, 10, look::Line);
		ui.picture(cut ? "cutting" : "seeds", {o.x + 6, o.y + 8, 134, 134}, possible ? 1.f : 0.35f);
		ui.text(o.x + 148, o.y + 30, cut ? "Stekken" : "Zaden", sized(type::Head, 24));
		ui.text(o.right() - 20, o.y + 30, possible ? euro(cost) : "", sized(tinted(type::Bold, cost > s.money ? look::Bad : look::Straw), 21), 1);
		ui.text(o.x + 148, o.y + 60, !possible ? "Van oma's ras zijn geen zaden." : cut ? "Al voor 30% volgroeid" : "Goedkoop, maar begint klein", sized(type::Soft, 15), 0, ow - 164);
		const bool locked = host.levelFor(v) > host.level();
		if (ui.button(Kit::id("plant", c), {o.x + 148, o.y + 86, ow - 168, 44}, locked ? "Vanaf level " + num((float)host.levelFor(v)) : "Planten", Look::Main, possible && !locked && cost <= s.money, locked ? "lock" : "plant"))
		{
			host.setTool({Tool::Work, Task::Plant, v, cut, Building::TankHall});
			close();
			if (!tilled) refuse("Ploeg eerst een veld. Daarna kun je planten.");
			return;
		}
	}
}

static void pips(Kit& ui, float x, float y, float w, int level, int most)
{
	const float each = (w - (float)(most - 1) * 5) / (float)most;
	for (int i = 0; i < most; i++) ui.box({x + (float)i * (each + 5), y, each, 5}, i < level ? look::Shutter : look::Ink.alpha(0.14f), 2.5f);
}

void Interface::shopUpgrades(Rect r)
{
	Sim& s = sim();
	const int cols = 4;
	const float gap = 18, w = (r.w - gap * (float)(cols - 1)) / (float)cols, h = (r.h - gap) * 0.5f;
	int at = 0;
	for (int n = 0; n < (int)Upgrade::Count; n++)
	{
		const Upgrade u = (Upgrade)n;
		if (u == Upgrade::Foreman) continue;       // she is hired on the crew screen
		const int i = at++;
		const UpgradeInfo& f = info(u);
		const int lv = s.level(u);
		const float cost = s.upgradeCost(u);
		const Rect c{r.x + (float)(i % cols) * (w + gap), r.y + (float)(i / cols) * (h + gap), w, h};
		const int need = host.levelFor(u);
		const std::string lock = need > host.level() ? "Vanaf level " + num((float)need) : u == Upgrade::Barrels && !s.has(Building::BarrelCellar) ? "Bouw eerst de vatenkelder" : u == Upgrade::Tanks && lv >= 1 && cost > 0 && !s.has(Building::TankHall) ? "Bouw eerst de gisthal" : "";
		ui.box(c, look::Raised.alpha(0.75f), 11, look::Line);
		// The picture shows what you get.
		const int shown = std::min(lv + (cost > 0 ? 1 : 0), f.maxLevel);
		const Rect pic{c.x + 1, c.y + 1, w - 2, h - 206};
		ui.box(pic, look::Sunk.alpha(0.6f), 10);
		const float side = std::fmin(pic.h, pic.w);
		if (!ui.picture(std::string(key(u)) + "_" + num((float)shown), {pic.cx() - side * 0.5f, pic.y, side, side}))
			ui.icon(icon(u), pic.cx(), pic.cy(), side * 0.42f, look::Shutter.alpha(0.8f));
		float y = pic.bottom() + 26;
		ui.text(c.x + 18, y, f.name, sized(type::Head, 23), 0, w - 36);
		if (ui.touch(Kit::id("upinfo", i), {c.x, c.y, w, h - 64}, true, false).hover) ui.hint(f.blurb);
		pips(ui, c.x + 18, y + 22, w - 36, lv, f.maxLevel);
		ui.text(c.x + 18, y + 47, std::string("Nu: ") + f.levels[lv], sized(type::Soft, 15), 0, w - 36);
		ui.text(c.x + 18, y + 72, cost > 0 ? std::string("Wordt: ") + f.levels[lv + 1] : "Beter bestaat niet.", sized(type::Bold, 15), 0, w - 36);
		const Rect b{c.x + 16, c.bottom() - 60, w - 32, 44};
		if (cost <= 0) ui.text(b.cx(), b.cy(), "Hoogste niveau", tinted(type::Bold, look::Good), 0.5f);
		else if (ui.button(Kit::id("up", i), b, !lock.empty() ? lock : "Kopen voor " + euro(cost), Look::Main, lock.empty() && s.money >= cost, !lock.empty() ? "lock" : nullptr)) attempt(s.upgrade(u));
	}
}

void Interface::shopBuildings(Rect r)
{
	Sim& s = sim();
	const int cols = 4, rows = ((int)Building::Count + cols - 1) / cols;
	const float gap = 18, h = 338, w = (r.w - gap * (float)(cols - 1)) / (float)cols;
	float y0;
	ui.scrollBegin(Kit::id("buildings"), r, (float)rows * (h + gap) - gap, y0);
	for (int i = 0; i < (int)Building::Count; i++)
	{
		const Building b = (Building)i;
		const BuildingInfo& f = info(b);
		const Rect c{r.x + (float)(i % cols) * (w + gap), y0 + (float)(i / cols) * (h + gap), w, h};
		if (c.bottom() < r.y || c.y > r.bottom()) continue;
		const bool have = s.has(b);
		ui.box(c, look::Raised.alpha(0.75f), 11, have ? look::Good.alpha(0.45f) : look::Line);
		const Rect pic{c.x + 1, c.y + 1, w - 2, 150};
		ui.box(pic, look::Sunk.alpha(0.6f), 10);
		if (!ui.picture(key(b), {pic.cx() - 75, pic.y, 150, 150})) ui.icon(icon(b), pic.cx(), pic.cy(), 62, look::Shutter.alpha(0.8f));
		ui.text(c.x + 18, c.y + 176, f.name, sized(type::Head, 22), 0, w - 36);
		ui.para(c.x + 18, c.y + 194, w - 36, f.blurb, sized(type::Soft, 15), 1.38f);
		const Rect k{c.x + 16, c.bottom() - 58, w - 32, 42};
		if (have) { ui.icon("check", k.cx() - 44, k.cy(), 20, look::Good); ui.text(k.cx() - 28, k.cy(), "Staat er", tinted(type::Bold, look::Good)); }
		else if (host.levelFor(b) > host.level()) ui.button(Kit::id("build", i), k, "Vanaf level " + num((float)host.levelFor(b)), Look::Main, false, "lock");
		else if (ui.button(Kit::id("build", i), k, "Bouwen voor " + euro(f.cost), Look::Main, s.money >= f.cost)) { Tool t; t.kind = Tool::Build; t.building = b; host.setTool(t); close(); ui.scrollEnd(); return; }
		if (f.upkeep > 0) { ui.box({pic.right() - 110, pic.y + 10, 100, 26}, look::Glass.alpha(0.85f), 13); ui.text(pic.right() - 60, pic.y + 23, euro(f.upkeep) + " per dag", sized(type::Bold, 13), 0.5f); }
	}
	ui.scrollEnd();
}
}
