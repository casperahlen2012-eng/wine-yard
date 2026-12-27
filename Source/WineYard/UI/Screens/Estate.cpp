// Crew, ledger and map.
#include "Interface.h"
#include <algorithm>
#include <cmath>

namespace wy::ui
{
static void portrait(Kit& ui, const Worker& w, Rect r)
{
	static const Color shirts[] = {hex(0x6E8FA3), hex(0xA3704E), hex(0x7C9A66), hex(0xA9893F), hex(0x8D6480), hex(0x5E7F78)};
	const Color c = w.self ? look::Shutter : shirts[w.look % 6];
	ui.box(r, c.alpha(0.35f), 10);
	if (ui.picture("worker_" + (w.self ? std::string("self") : num((float)w.look)), r)) return;
	std::string initials;
	for (size_t i = 0; i < w.name.size(); i++)
		if (i == 0 || w.name[i - 1] == ' ')
		{
			initials += w.name[i];
			for (size_t k = i + 1; k < w.name.size() && ((uint8_t)w.name[k] & 0xC0) == 0x80; k++) initials += w.name[k];
		}
	if (w.self) ui.icon("person", r.cx(), r.cy(), r.h * 0.55f, look::Ink);
	else ui.text(r.cx(), r.cy(), initials, {Face::Title, r.h * 0.40f, look::Ink}, 0.5f);
}

void Interface::crew()
{
	Rect r = sheet("Personeel", "crew", 1300, 860);
	if (screen != Screen::Crew) return;
	crewTab = ui.tabs(Kit::id("crewtab"), r.x - 18, r.y, {"Ploeg", "Aannemen", "Automatisch werk"}, crewTab);
	ui.rule(r.x, r.y + 44, r.w);
	r = {r.x, r.y + 64, r.w, r.h - 64};
	if (crewTab == 0) crewTeam(r); else if (crewTab == 1) crewHire(r); else crewAuto(r);
}

void Interface::crewTeam(Rect r)
{
	Sim& s = sim();
	const float lw = 800;
	float wages = 0;
	for (const Worker& w : s.workers) wages += w.wage;
	ui.text(r.x, r.y + 14, num((float)s.workers.size()) + " van " + num((float)s.workerLimit()) + " plekken bezet", type::Bold);
	ui.text(r.x + lw, r.y + 14, euro(wages) + " loon per dag", type::Soft, 1);
	const Rect list{r.x, r.y + 38, lw, r.h - 38};
	float y;
	ui.scrollBegin(Kit::id("team"), list, (float)s.workers.size() * 96 - 10, y);
	for (int i = 0; i < (int)s.workers.size(); i++)
	{
		const Worker& w = s.workers[(size_t)i];
		const Rect c{r.x, y, lw, 86};
		y += 96;
		ui.box(c, look::Raised.alpha(0.7f), 10);
		portrait(ui, w, {c.x + 10, c.y + 10, 66, 66});
		ui.text(c.x + 92, c.y + 29, w.name, sized(type::Bold, 19));
		ui.text(c.x + 92, c.y + 57, workerDoes(s, w), sized(type::Soft, 16));
		const float x = c.x + 370;
		ui.text(x, c.y + 29, "Vaardigheid " + num(w.skill * 100) + "%", sized(type::Body, 15));
		ui.bar({x, c.y + 47, 150, 6}, w.skill / 2, look::Shutter);
		if (w.self) continue;
		ui.text(x, c.y + 66, "Beste in " + std::string(info(w.specialty).name), type::Small);
		ui.text(c.right() - 170, c.cy(), euro(w.wage) + " per dag", sized(type::Bold, 16), 1);
		if (ui.iconButton(Kit::id("find", i), {c.right() - 98, c.cy() - 20, 40, 40}, "target", "Laat zien waar deze persoon is")) { Selection sel; sel.worker = i; host.select(sel); host.focus(w.x, w.y); close(); return; }
		if (ui.iconButton(Kit::id("fire", i), {c.right() - 52, c.cy() - 20, 40, 40}, "fire", "Ontslaan"))
			confirm(w.name + " ontslaan?", "Het werk dat nu loopt, blijft liggen voor iemand anders.", "Ontslaan", [this, i] { attempt(sim().fire(i), "ui_back"); });
	}
	ui.scrollEnd();
	// Work that is waiting
	const Rect d{r.x + lw + 32, r.y, r.w - lw - 32, r.h};
	ui.box(d, look::Raised.alpha(0.45f), 11);
	ui.text(d.x + 22, d.y + 30, "Werk in de planning", type::Head);
	int count[(int)Task::Count] = {};
	for (const Job& j : s.jobs) count[(int)j.task]++;
	float ty = d.y + 66;
	for (int t = 0; t < (int)Task::Count; t++) if (count[t])
	{
		ui.icon(icon((Task)t), d.x + 34, ty + 14, 22, look::Shutter);
		ui.text(d.x + 58, ty + 14, info((Task)t).name, type::Body);
		ui.text(d.right() - 24, ty + 14, num((float)count[t]), type::Bold, 1);
		ty += 38;
	}
	if (s.jobs.empty()) ui.para(d.x + 22, d.y + 58, d.w - 44, "Er staat niets klaar. Kies onderaan het scherm een klus en klik op je velden.", type::Soft);
	const float days = [&] { float sec = 0; for (const Job& j : s.jobs) sec += s.taskSeconds(j.task, s.workers[0]) * (1 - j.progress); return sec / DaySeconds / (float)s.workers.size(); }();
	if (!s.jobs.empty()) ui.text(d.x + 22, d.bottom() - 28, "Ongeveer " + num(std::fmax(0.1f, days), 1) + " dagen werk, zonder lopen", type::Small);
}

void Interface::crewHire(Rect r)
{
	Sim& s = sim();
	ui.text(r.x, r.y + 14, "Deze mensen zoeken werk. Elke acht dagen komen er nieuwe.", type::Soft);
	const bool full = (int)s.workers.size() >= s.workerLimit();
	if (full) ui.text(r.right(), r.y + 14, s.has(Building::WorkerHouse) ? "Het personeelshuis is vol" : "Bouw een personeelshuis voor meer mensen", tinted(type::Bold, look::Straw), 1);
	const float gap = 18, w = (r.w - 3 * gap) / 4, h = 470;
	if (s.candidates.empty()) ui.text(r.cx(), r.y + 200, "Er is nu niemand. Kijk over een paar dagen nog eens.", type::Bold, 0.5f);
	for (size_t i = 0; i < s.candidates.size(); i++)
	{
		const Worker& k = s.candidates[i];
		const Rect c{r.x + (float)i * (w + gap), r.y + 44, w, h};
		ui.box(c, look::Raised.alpha(0.75f), 11, look::Line);
		portrait(ui, k, {c.x + 16, c.y + 16, w - 32, 190});
		ui.text(c.x + 20, c.y + 238, k.name, sized(type::Head, 23), 0, w - 40);
		ui.text(c.x + 20, c.y + 276, "Vaardigheid", type::Soft);
		ui.text(c.right() - 20, c.y + 276, num(k.skill * 100) + "%", type::Bold, 1);
		ui.bar({c.x + 20, c.y + 294, w - 40, 6}, k.skill / 2, look::Shutter);
		ui.icon(icon(k.specialty), c.x + 31, c.y + 330, 22, look::Shutter);
		ui.text(c.x + 52, c.y + 330, "Beste in " + std::string(info(k.specialty).name), sized(type::Body, 16));
		ui.text(c.x + 20, c.y + 372, euro(k.wage), sized(tinted(type::Number, look::Straw), 26));
		ui.text(c.x + 28 + ui.width(euro(k.wage), sized(type::Number, 26)), c.y + 374, "per dag", type::Soft);
		if (ui.button(Kit::id("hire", (int)i), {c.x + 16, c.bottom() - 62, w - 32, 46}, "Aannemen", Look::Main, !full && s.money >= k.wage * 2, "hire")) { attempt(s.hire((int)i)); return; }
	}
}

void Interface::crewAuto(Rect r)
{
	Sim& s = sim();
	const bool have = s.level(Upgrade::Foreman) > 0;
	const float lw = 420;
	ui.box({r.x, r.y, lw, r.h}, look::Raised.alpha(0.6f), 11);
	const Rect pic{r.x + 20, r.y + 20, lw - 40, 300};
	ui.box(pic, look::Sunk.alpha(0.6f), 10);
	if (!ui.picture("Foreman_1", {pic.cx() - 150, pic.y, 300, 300})) ui.icon("auto", pic.cx(), pic.cy(), 110, look::Shutter.alpha(0.8f));
	ui.text(r.x + 24, r.y + 356, "Madame Fournier", sized(type::Head, 28));
	ui.para(r.x + 24, r.y + 382, lw - 48, have ? "Zij loopt elke ochtend langs de velden en zet het werk klaar. Jij kiest hiernaast wat ze zelf mag regelen." : "Een bedrijfsleider die het werk vanzelf inplant. Dan hoef jij niet meer elk veld in de gaten te houden.", sized(type::Soft, 17), 1.45f);
	const float cost = s.upgradeCost(Upgrade::Foreman);
	if (!have && ui.button(Kit::id("foreman"), {r.x + 24, r.y + r.h - 74, lw - 48, 50}, "In dienst voor " + euro(cost), Look::Main, s.money >= cost)) attempt(s.upgrade(Upgrade::Foreman));
	const Rect d{r.x + lw + 28, r.y, r.w - lw - 28, r.h};
	AutoRules& a = s.rules;
	const struct { const char* icon; const char* name; const char* why; bool* on; } rows[] = {
		{"harvest", "Oogsten", "Zodra de druiven rijp zijn. Dit werk gaat altijd voor.", &a.harvest},
		{"water", "Water geven", "Als het vocht onder de 32% komt.", &a.water},
		{"weed", "Wieden", "Als het onkruid boven de 30% komt.", &a.weed},
		{"spray", "Spuiten", "Bij beginnende ziekte. Kost €7 per veld.", &a.spray},
		{"prune", "Snoeien", "In de winter, elk veld één keer.", &a.prune},
		{"fertilize", "Bemesten", "Bij arme grond. Kost €9 per veld.", &a.fertilize},
		{"wine", "Wijn maken", "Persen, op vat leggen en na 22 dagen bottelen.", &a.winery}};
	const float h = std::fmin(82.f, (d.h - 6 * 10) / 7);
	const float f = ui.fade;
	if (!have) ui.fade = f * 0.4f;
	for (int i = 0; i < 7; i++)
	{
		const Rect c{d.x, d.y + (float)i * (h + 10), d.w, h};
		ui.box(c, look::Raised.alpha(0.6f), 10);
		ui.icon(rows[i].icon, c.x + 38, c.cy(), 30, look::Shutter);
		ui.text(c.x + 74, c.cy() - 13, rows[i].name, sized(type::Bold, 19));
		ui.text(c.x + 74, c.cy() + 14, rows[i].why, sized(type::Soft, 16));
		const bool live = ui.live;
		ui.live = live && have;
		const bool on = ui.toggle(Kit::id("rule", i), c.right() - 22, c.cy(), *rows[i].on && have);
		if (have) *rows[i].on = on;
		ui.live = live;
	}
	ui.fade = f;
}

// ---------------------------------------------------------------- ledger

void Interface::books()
{
	Rect r = sheet("Boekhouding", "books", 1300, 860);
	if (screen != Screen::Books) return;
	std::vector<std::string> names = {"Geld", "Levels", "Domein", "Nieuws", "Prestaties", "Brieven"};
	for (const Page& p : pages) names.push_back(p.title);
	bookTab = std::min(ui.tabs(Kit::id("booktab"), r.x - 18, r.y, names, bookTab), (int)names.size() - 1);
	ui.rule(r.x, r.y + 44, r.w);
	r = {r.x, r.y + 64, r.w, r.h - 64};
	if (bookTab == 0) booksMoney(r); else if (bookTab == 1) booksLevels(r); else if (bookTab == 2) booksEstate(r); else if (bookTab == 3) booksNews(r);
	else if (bookTab == 4) booksAchievements(r); else if (bookTab == 5) booksMail(r); else pages[(size_t)bookTab - 6].draw(ui, r);
}

void Interface::booksMoney(Rect r)
{
	Sim& s = sim();
	const Rect g{r.x, r.y, 800, 400};
	ui.box(g, look::Raised.alpha(0.55f), 11);
	ui.text(g.x + 24, g.y + 30, "Je rekening dit jaar", type::Head);
	std::vector<float> days(s.cash30, s.cash30 + s.dayOfYear());
	days.push_back(s.money);
	float lo = std::fmin(0.f, *std::min_element(days.begin(), days.end())), hi = std::fmax(100.f, *std::max_element(days.begin(), days.end()));
	float step = std::pow(10.f, std::floor(std::log10((hi - lo) / 3)));
	while ((hi - lo) / step > 4.5f) step *= (hi - lo) / step > 9 ? 2.5f : 2.f;
	lo = std::floor(lo / step) * step; hi = std::ceil(hi / step) * step;
	const Rect c{g.x + 92, g.y + 70, g.w - 122, g.h - 116};
	auto at = [&](float day, float v) { return Point{c.x + c.w * day / (YearDays - 1), c.bottom() - c.h * (v - lo) / (hi - lo)}; };
	for (float v = lo; v <= hi + step * 0.5f; v += step)
	{
		const float y = at(0, v).y;
		ui.box({c.x, y, c.w, 1}, std::fabs(v) < 1 ? look::LineStrong : look::Line);
		ui.text(c.x - 14, y, euro(v), type::Small, 1);
	}
	for (int q = 0; q < 4; q++) ui.text(c.x + c.w * ((float)q + 0.5f) / 4, c.bottom() + 24, seasonName(q), type::Small, 0.5f);
	std::vector<Point> line;
	for (size_t i = 0; i < days.size(); i++) line.push_back(at((float)i, days[i]));
	for (size_t i = 0; i + 1 < line.size(); i++)
	{
		const Point q[4] = {line[i], line[i + 1], {line[i + 1].x, at(0, 0).y}, {line[i].x, at(0, 0).y}};
		ui.quad(q, look::Shutter.alpha(0.13f));
	}
	if (line.size() > 1) ui.line(line, 3, look::Shutter);
	ui.box({line.back().x - 6, line.back().y - 6, 12, 12}, look::Ink, 6);
	if (c.has(ui.in.x, ui.in.y))
	{
		const int day = std::min((int)std::lround((ui.in.x - c.x) / c.w * (YearDays - 1)), (int)days.size() - 1);
		const Point p = at((float)day, days[(size_t)day]);
		ui.box({p.x, c.y, 1, c.h}, look::LineStrong);
		ui.box({p.x - 5, p.y - 5, 10, 10}, look::Straw, 5);
		ui.hint(dateText(day) + ": " + euro(days[(size_t)day]));
	}

	// Costs of a day
	const Rect k{g.right() + 28, r.y, r.right() - g.right() - 28, 400};
	ui.box(k, look::Raised.alpha(0.55f), 11);
	ui.text(k.x + 24, k.y + 30, "Kosten per dag", type::Head);
	float wages = 0;
	for (const Worker& w : s.workers) wages += w.wage;
	const float interest = s.loan * 0.004f, total = s.dailyCosts();
	float y = k.y + 72;
	auto row = [&](const char* ic, const char* n, float v) {
		ui.icon(ic, k.x + 36, y + 14, 21, look::Soft);
		ui.text(k.x + 60, y + 14, n, type::Body);
		ui.text(k.right() - 24, y + 14, euro(v, v > 0 && v < 10 ? 2 : 0), type::Bold, 1);
		y += 44;
	};
	row("crew", "Loon", wages); row("building", "Onderhoud", std::fmax(0.f, total - wages - interest)); row("loan", "Rente", interest);
	ui.rule(k.x + 24, y + 2, k.w - 48); y += 12;
	row("money", "Samen", total);
	const float left = total > 0.5f && s.money > 0 ? s.money / total : -1;
	if (left >= 0) ui.para(k.x + 24, y + 22, k.w - 48, "Zonder verkoop kun je dit nog " + plural((int)left, "dag", "dagen") + " betalen.", type::Soft);
	else if (s.money < 0) ui.para(k.x + 24, y + 22, k.w - 48, "Je staat rood. Bij €500 rood grijpt de bank in.", tinted(type::Soft, look::Bad));

	// The bank
	const Rect b{r.x, r.y + 428, r.w, r.h - 428};
	ui.box(b, look::Raised.alpha(0.55f), 11);
	ui.icon("loan", b.x + 44, b.y + 46, 36, look::Shutter);
	ui.text(b.x + 76, b.y + 34, "Crédit Rural", type::Head);
	ui.text(b.x + 76, b.y + 62, "Rente: 0,4% per dag. Hoe groter je domein en je reputatie, hoe meer je kunt lenen.", type::Soft);
	ui.text(b.x + 26, b.y + 112, "Je lening", type::Small);
	ui.text(b.x + 26, b.y + 142, euro(s.loan), sized(type::Number, 30));
	ui.bar({b.x + 26, b.y + 172, 360, 7}, s.loan / s.loanLimit(), s.loan > s.loanLimit() * 0.8f ? look::Bad : look::Straw);
	ui.text(b.x + 386, b.y + 142, "van maximaal " + euro(s.loanLimit()), type::Soft, 1);
	float x = b.x + 440;
	const float amounts[] = {100, 500, 2000};
	ui.text(x, b.y + 112, "Lenen", type::Small);
	for (int i = 0; i < 3; i++) if (ui.button(Kit::id("borrow", i), {x + (float)i * 124, b.y + 130, 114, 46}, euro(amounts[i]), Look::Plain, s.loan + amounts[i] <= s.loanLimit())) attempt(s.borrow(amounts[i]));
	x += 3 * 124 + 24;
	ui.text(x, b.y + 112, "Aflossen", type::Small);
	if (ui.button(Kit::id("repay", 0), {x, b.y + 130, 114, 46}, euro(std::fmin(500.f, std::fmax(s.loan, 100.f))), Look::Plain, s.loan > 0 && s.money >= std::fmin(500.f, s.loan))) attempt(s.repay(500));
	if (ui.button(Kit::id("repay", 1), {x + 124, b.y + 130, 150, 46}, "Alles", Look::Plain, s.loan > 0 && s.money >= s.loan)) attempt(s.repay(s.loan));
}

void Interface::booksEstate(Rect r)
{
	Sim& s = sim();
	int planted = 0;
	for (const Plot& p : s.plots) planted += p.planted();
	const struct { const char* icon; std::string value; const char* name; } cells[] = {
		{"land", num((float)s.ownedTiles()), "tiles grond"}, {"plant", num((float)planted), "beplante velden"}, {"harvest", num((float)s.harvests), "velden geoogst"}, {"bottle", num((float)s.bottled), "flessen gebotteld"},
		{"market", num((float)s.bottlesSold), "flessen verkocht"}, {"hands", num((float)s.contractsDone), "bestellingen geleverd"}, {"person", num((float)s.visitors), "gasten in het proeflokaal"}, {"trophy", num((float)s.medals), "medailles gewonnen"}};
	const float gap = 16, w = (r.w - 3 * gap) / 4, h = 128;
	for (int i = 0; i < 8; i++)
	{
		const Rect c{r.x + (float)(i % 4) * (w + gap), r.y + (float)(i / 4) * (h + gap), w, h};
		ui.box(c, look::Raised.alpha(0.6f), 11);
		ui.icon(cells[i].icon, c.right() - 36, c.y + 36, 30, look::Shutter);
		ui.text(c.x + 22, c.y + 50, cells[i].value, sized(type::Number, 38));
		ui.text(c.x + 22, c.y + 94, cells[i].name, type::Soft);
	}
	const Rect a{r.x, r.y + 2 * (h + gap) + 8, (r.w - gap) * 0.5f, r.h - 2 * (h + gap) - 8}, b{a.right() + gap, a.y, a.w, a.h};
	ui.box(a, look::Raised.alpha(0.6f), 11);
	ui.text(a.x + 24, a.y + 34, "Reputatie", type::Head);
	ui.text(a.right() - 24, a.y + 34, num(s.reputation) + " van 100", type::Number, 1);
	ui.bar({a.x + 24, a.y + 66, a.w - 48, 9}, s.reputation / 100, look::Straw);
	ui.text(a.x + 24, a.y + 104, "Klanten betalen " + num(s.reputation / 2.2f) + "% meer dan bij een onbekend domein.", type::Body);
	ui.para(a.x + 24, a.y + 124, a.w - 48, "Je wordt bekender door goede wijn te verkopen, bestellingen op tijd te leveren, medailles te winnen en het wijnhuis op te knappen. Slechte wijn en gemiste bestellingen kosten reputatie.", type::Soft);
	ui.box(b, look::Raised.alpha(0.6f), 11);
	ui.text(b.x + 24, b.y + 34, "Wijn", type::Head);
	ui.text(b.x + 24, b.y + 78, "Beste wijn tot nu toe", type::Body);
	ui.text(b.right() - 24, b.y + 78, s.bestQuality > 0 ? num(s.bestQuality) + " punten" : "nog geen", tinted(type::Bold, s.bestQuality > 0 ? qualityColor(s.bestQuality) : look::Soft), 1);
	ui.text(b.x + 24, b.y + 112, "In totaal verdiend", type::Body);
	ui.text(b.right() - 24, b.y + 112, euro(s.earned), type::Bold, 1);
	ui.text(b.x + 24, b.y + 146, "Wijnwedstrijd", type::Body);
	const int to = (42 - s.dayOfYear() + YearDays) % YearDays;
	ui.text(b.right() - 24, b.y + 146, to == 0 ? "vandaag" : "over " + plural(to, "dag", "dagen"), type::Bold, 1);
	ui.para(b.x + 24, b.y + 170, b.w - 48, "Je beste eigen fles doet vanzelf mee. Vanaf 75 punten is er brons, vanaf 91 goud.", type::Soft);
}

void Interface::booksNews(Rect r)
{
	if (history.empty()) { ui.text(r.cx(), r.y + 160, "Er is nog geen nieuws.", type::Bold, 0.5f); return; }
	std::vector<float> hs;
	float total = 0;
	for (const Note& n : history) { hs.push_back(ui.para(0, 0, r.w - 120, n.text, type::Soft, 1.42f, false) + 52); total += hs.back(); }
	float y;
	ui.scrollBegin(Kit::id("news"), {r.x, r.y, r.w - 20, r.h}, total, y);
	for (size_t i = 0; i < history.size(); i++)
	{
		const Note n = history[i];
		if (y + hs[i] > r.y && y < r.bottom())
		{
			const Color c = n.tone == Tone::Good ? look::Good : n.tone == Tone::Bad ? look::Bad : n.tone == Tone::Letter ? look::Straw : look::Water;
			ui.icon(n.tone == Tone::Good ? "check" : n.tone == Tone::Bad ? "warning" : n.tone == Tone::Letter ? "mail" : "info", r.x + 24, y + 24, 23, c);
			ui.text(r.x + 54, y + 20, n.title, type::Bold);
			ui.para(r.x + 54, y + 34, r.w - 120, n.text, type::Soft);
			ui.rule(r.x, y + hs[i] - 1, r.w - 24);
			if (n.tone == Tone::Letter && ui.touch(Kit::id("news", (int)i), {r.x, y, r.w - 24, hs[i]}, true, false).clicked) letter(n.title, n.text);
		}
		y += hs[i];
	}
	ui.scrollEnd();
}

void Interface::booksLevels(Rect r)
{
	const int level = host.level();
	const std::vector<Unlock> all = host.unlocks();
	ui.box({r.x, r.y, r.w, 120}, look::Raised, 11);
	ui.box({r.x + 24, r.y + 20, 80, 80}, look::Sun, 40, hex(0xE59A12), 4);
	ui.text(r.x + 64, r.y + 60, num((float)level), {Face::Title, 40, look::Ink}, 0.5f);
	ui.text(r.x + 128, r.y + 42, "Op weg naar level " + num((float)level + 1), type::Head);
	ui.bar({r.x + 128, r.y + 70, r.w - 160, 18}, host.levelProgress(), look::Sun);
	const float w = (r.w - 20 - 3 * 16) / 4, h = 206;
	float y;
	ui.scrollBegin(Kit::id("levels"), {r.x, r.y + 140, r.w - 20, r.h - 140}, std::ceil((float)all.size() / 4) * (h + 16) - 16, y);
	for (size_t i = 0; i < all.size(); i++)
	{
		const Unlock& u = all[i];
		const bool open = u.level <= level;
		const Rect c{r.x + (float)(i % 4) * (w + 16), y + (float)(i / 4) * (h + 16), w, h};
		ui.box(c, open ? look::Raised : look::Sunk.alpha(0.55f), 11, open ? look::Leaf : look::Line, 2);
		if (!ui.picture(u.picture, {c.cx() - 58, c.y + 14, 116, 116}, open ? 1.f : 0.45f)) ui.icon(u.icon.c_str(), c.cx(), c.y + 72, 58, open ? look::Shutter : look::Faint);
		ui.text(c.cx(), c.y + 148, u.name, type::Bold, 0.5f, w - 24);
		ui.icon(open ? "check" : "lock", c.cx() - 38, c.y + 177, 17, open ? look::Good : look::Soft);
		ui.text(c.cx() - 24, c.y + 177, "level " + num((float)u.level), sized(tinted(type::Bold, open ? look::Good : look::Soft), 15));
	}
	ui.scrollEnd();
}

void Interface::booksAchievements(Rect r)
{
	const std::vector<Achievement> all = host.achievements();
	if (all.empty()) { ui.text(r.cx(), r.y + 160, "Er zijn nog geen prestaties.", type::Bold, 0.5f); return; }
	const float w = (r.w - 20 - 16) * 0.5f, h = 92;
	float y;
	ui.scrollBegin(Kit::id("achievements"), {r.x, r.y, r.w - 20, r.h}, std::ceil((float)all.size() / 2) * (h + 12) - 12, y);
	for (size_t i = 0; i < all.size(); i++)
	{
		const Achievement& a = all[i];
		const Rect c{r.x + (float)(i % 2) * (w + 16), y + (float)(i / 2) * (h + 12), w, h};
		ui.box(c, a.done ? look::Raised : look::Sunk.alpha(0.5f), 11);
		ui.box({c.x + 16, c.y + 18, 56, 56}, a.done ? look::Sun : look::Sunk, 28, a.done ? hex(0xE59A12) : look::Line, 3);
		ui.icon(a.done ? "trophy" : "lock", c.x + 44, c.y + 46, 28, a.done ? look::Ink : look::Faint);
		ui.text(c.x + 90, c.y + 28, a.title, type::Bold, 0, w - 110);
		ui.text(c.x + 90, c.y + 52, a.text, sized(type::Soft, 15), 0, w - 110);
		if (!a.done) ui.bar({c.x + 90, c.y + 70, w - 116, 8}, a.progress, look::Leaf);
	}
	ui.scrollEnd();
}

void Interface::booksMail(Rect r)
{
	const std::vector<Mailed> all = host.mail();
	if (all.empty()) { ui.text(r.cx(), r.y + 160, "Je brievenbus is leeg.", type::Bold, 0.5f); return; }
	float y;
	ui.scrollBegin(Kit::id("mail"), {r.x, r.y, r.w - 20, r.h}, (float)all.size() * 74 - 8, y);
	for (size_t i = 0; i < all.size(); i++)
	{
		const Mailed& m = all[i];
		const Rect c{r.x, y + (float)i * 74, r.w - 24, 66};
		const uint32_t id = Kit::id("mail", (int)i);
		const Touch t = ui.touch(id, c);
		ui.box(c, mix(look::Raised, look::Lifted, ui.ease(id, t.hover ? 1.f : 0.f, 18)), 10);
		ui.icon("mail", c.x + 36, c.cy(), 28, look::Must);
		ui.text(c.x + 70, c.cy() - 12, m.title, type::Bold, 0, r.w - 340);
		ui.text(c.x + 70, c.cy() + 13, m.from, sized(type::Soft, 15));
		ui.text(c.right() - 22, c.cy(), dateText(m.day % YearDays) + ", jaar " + num((float)(m.day / YearDays + 1)), type::Small, 1);
		if (t.clicked) { letter(m.title, m.text, m.from); break; }
	}
	ui.scrollEnd();
}

// ---------------------------------------------------------------- calendar

/// What can be done in which month, and why something has to wait.
void Interface::calendar()
{
	Rect r = sheet("Kalender", "calendar", 1500, 900);
	if (screen != Screen::Calendar) return;
	Sim& s = sim();
	const int today = s.dayOfYear();
	const float lx = r.x + 250, cw = (r.w - 250) / 12, dw = (r.w - 250) / YearDays;
	static const Color season[] = {hex(0xA6D67C), hex(0xFFD45E), hex(0xF0A45C), hex(0xA9D3E8)};
	for (int m = 0; m < 12; m++)
	{
		const Rect c{lx + (float)m * cw + 2, r.y, cw - 4, 44};
		const bool now = today * 12 / YearDays == m;
		ui.box(c, season[m / 3].alpha(now ? 1.f : 0.45f), 9, now ? look::Ink : Color{0, 0, 0, 0}, 2.5f);
		std::string n = monthName(m * YearDays / 12);
		ui.text(c.cx(), c.cy(), n, sized(type::Bold, 14), 0.5f, cw - 8);
	}
	struct Row { const char* icon; std::string name, picture; Color c; int from, to; std::string why; };
	std::vector<Row> rows = {
		{"plant", "Planten", "", look::Leaf, 0, 3 * SeasonDays, "In de winter is de grond te koud. Plant voor half april, dan heb je dit jaar al druiven."},
		{"prune", "Snoeien", "", look::Water, 3 * SeasonDays, YearDays + 4, "Snoeien kan alleen als de stokken slapen: van december tot begin maart."},
		{"spray", "Letten op ziekte", "", hex(0xD98B3A), 2, 36, "Meeldauw groeit in het groene seizoen, vooral na regen."},
		{"frost", "Kans op nachtvorst", "", hex(0x7DB9DC), 2, 9, "Vorst in maart en april kost je een deel van de oogst. Vorstkaarsen helpen."}};
	for (int v = 0; v < (int)Variety::Count; v++)
	{
		const VarietyInfo& f = info((Variety)v);
		rows.push_back({"harvest", f.name, std::string("grape_") + key((Variety)v), varietyColor((Variety)v), f.ripeDay, 38, std::string("Rijp vanaf ") + monthName(f.ripeDay) + ". Eerder geplukt is de wijn zuur. Vanaf 18 december is alles verrot."});
	}
	rows.push_back({"trophy", "Wijnwedstrijd", "", look::Sun, 42, 43, "In januari proeft de jury je beste fles. Zorg dat je dan eigen wijn gebotteld hebt."});
	const float rh = (r.h - 60 - 96) / (float)rows.size();
	std::string tip = "Beweeg over een rij om te zien waarom iets moet wachten.";
	for (size_t i = 0; i < rows.size(); i++)
	{
		const Row& w = rows[i];
		const Rect c{r.x, r.y + 56 + (float)i * rh, r.w, rh - 5};
		const Touch t = ui.touch(Kit::id("cal", (int)i), c, true, false);
		ui.box(c, t.hover ? look::Lifted : i % 2 ? look::Raised.alpha(0.45f) : look::Raised.alpha(0.8f), 9);
		if (w.picture.empty()) ui.icon(w.icon, c.x + 28, c.cy(), 25, look::Ink); else ui.picture(w.picture, {c.x + 4, c.cy() - 24, 48, 48});
		ui.text(c.x + 58, c.cy(), w.name, sized(type::Bold, 16), 0, 180);
		auto span = [&](int from, int to) { ui.box({lx + (float)from * dw + 2, c.cy() - 11, (float)(to - from) * dw - 4, 22}, w.c, 11); };
		if (w.to > YearDays) { span(w.from, YearDays); span(0, w.to - YearDays); } else span(w.from, w.to);
		if (t.hover) tip = w.why;
	}
	// Today
	const float x = lx + s.yearTime() * dw;
	ui.box({x - 2, r.y + 48, 4, r.h - 60 - 96 + 8}, look::Must, 2);
	ui.box({x - 9, r.y + 42, 18, 18}, look::Must, 9, look::White, 3);
	const Rect k{r.x, r.bottom() - 82, r.w, 82};
	ui.box(k, look::Raised, 11);
	ui.icon("info", k.x + 36, k.cy(), 30, look::Shutter);
	ui.text(k.x + 66, k.cy() - 14, "Vandaag is het " + dateText(today) + ".", type::Bold);
	ui.text(k.x + 66, k.cy() + 14, tip, type::Soft, 0, k.w - 90);
}

// ---------------------------------------------------------------- map

void Interface::map()
{
	Rect r = sheet("Kaart van het domein", "map", 1240, 900);
	if (screen != Screen::Map) return;
	Sim& s = sim();
	const float side = r.h, tile = side / GridTiles, cell = tile / PlotsPerTile;
	// X points up on the screen, Y to the right, just as in the world.
	auto spot = [&](float x, float y) { return Point{r.x + (y + WorldHalf) / (2 * WorldHalf) * side, r.y + side - (x + WorldHalf) / (2 * WorldHalf) * side}; };
	ui.box({r.x - 6, r.y - 6, side + 12, side + 12}, hex(0x9CCB62), 8);
	int over = -1;
	for (int i = 0; i < (int)s.plots.size(); i++)
	{
		const Plot& p = s.plots[(size_t)i];
		float x, y;
		Sim::plotCentre(i, x, y);
		const Point c = spot(x, y);
		const Rect q{c.x - cell * 0.5f + 1, c.y - cell * 0.5f + 1, cell - 2, cell - 2};
		const bool mine = s.plotOwned(i);
		Color f = p.state == PlotState::Blocked ? hex(0xE0CC9E) : p.state == PlotState::Overgrown ? hex(0x4F7F38) : p.state == PlotState::Cleared ? hex(0xB5BE6A) : p.state == PlotState::Tilled ? hex(0x9A6B45) : varietyColor(p.variety);
		if (!mine) f = hex(0x86B94F);
		ui.box(q, f, 2.5f);
		if (mine && p.planted() && !p.harvested && p.ripeness >= 1) ui.box({c.x - 3, c.y - 3, 6, 6}, look::Straw, 3);
		if (mine && s.jobForPlot(i)) ui.box(q, {0, 0, 0, 0}, 2.5f, look::Ink, 1.5f);
	}
	for (int tx = 0; tx < GridTiles; tx++) for (int ty = 0; ty < GridTiles; ty++)
	{
		const Point c = spot(((float)tx + 1) * TileSize - WorldHalf, (float)ty * TileSize - WorldHalf);
		const Rect q{c.x, c.y, tile, tile};
		const int id = ty * GridTiles + tx;
		const bool can = s.canBuyTile(tx, ty), mine = s.owned(tx, ty);
		const Touch t = ui.touch(Kit::id("tile", id), q, mine || can, can);
		if (mine) { ui.box(q, {0, 0, 0, 0}, 3, look::White.alpha(0.9f), 2.f); if (t.clicked) { const float my = (ui.in.x - r.x) / side * 2 * WorldHalf - WorldHalf, mx = (r.y + side - ui.in.y) / side * 2 * WorldHalf - WorldHalf; host.focus(mx, my); close(); return; } }
		if (can)
		{
			const float h = ui.ease(Kit::id("tile", id), t.hover || mapTile == id ? 1.f : 0.f, 18);
			ui.box(q.inset(3), look::White.alpha(0.28f + 0.3f * h), 8, look::White.alpha(0.7f + 0.3f * h), 2.5f);
			ui.icon("plus", q.cx(), q.cy(), 26 + 6 * h, look::Ink.alpha(0.65f + 0.35f * h));
			if (t.clicked) { mapTile = mapTile == id ? -1 : id; ui.cues.push_back("ui_click"); }
		}
		if (t.hover) over = id;
	}
	(void)over;
	const Point home = spot(62, 0);
	ui.box({home.x - 15, home.y - 15, 30, 30}, look::Glass, 15);
	ui.icon("house", home.x, home.y, 18, look::Ink);
	for (const Worker& w : s.workers) { const Point c = spot(w.x, w.y); ui.box({c.x - 4, c.y - 4, 8, 8}, look::Must, 4, look::White, 1.5f); }

	const float x = r.x + side + 36, w = r.right() - x;
	ui.text(x, r.y + 14, plural(s.ownedTiles(), "tile", "tiles") + " van jou", type::Head);
	ui.text(x, r.y + 44, num((float)s.ownedTiles()) + " hectare", type::Soft);
	float y = r.y + 84;
	int count[(int)Variety::Count] = {}, rest[3] = {};
	for (int i = 0; i < (int)s.plots.size(); i++) if (s.plotOwned(i))
	{
		const Plot& p = s.plots[(size_t)i];
		if (p.planted()) count[(int)p.variety]++; else if (p.state == PlotState::Overgrown) rest[0]++; else if (p.state == PlotState::Cleared) rest[1]++; else if (p.state == PlotState::Tilled) rest[2]++;
	}
	auto item = [&](Color c, const char* n, int k) { if (!k) return; ui.box({x, y + 6, 16, 16}, c, 4); ui.text(x + 28, y + 14, n, type::Body); ui.text(x + w, y + 14, num((float)k), type::Bold, 1); y += 34; };
	for (int v = 0; v < (int)Variety::Count; v++) item(varietyColor((Variety)v), info((Variety)v).name, count[v]);
	item(hex(0x9A6B45), "Geploegd", rest[2]); item(hex(0xB5BE6A), "Geruimd", rest[1]); item(hex(0x4F7F38), "Overwoekerd", rest[0]);
	const Rect b{x, r.bottom() - 178, w, 178};
	ui.box(b, look::Raised, 11, look::Line);
	const bool can = mapTile >= 0 && s.canBuyTile(mapTile % GridTiles, mapTile / GridTiles);
	ui.text(b.x + 20, b.y + 32, can ? "Deze tile kopen" : "Meer grond", type::Head);
	ui.para(b.x + 20, b.y + 52, w - 40, can ? "25 velden van 20 bij 20 meter. Je begint met ruimen." : "Kies een lichte tile met een plusje. Klik op je eigen grond om erheen te gaan.", type::Soft, 1.38f);
	if (ui.button(Kit::id("buytile"), {b.x + 16, b.bottom() - 60, w - 32, 44}, "Kopen voor " + euro(s.tilePrice()), Look::Main, can && s.money >= s.tilePrice()))
		if (attempt(s.buyTile(mapTile % GridTiles, mapTile / GridTiles))) close();
}
}
