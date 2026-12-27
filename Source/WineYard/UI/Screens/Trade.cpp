// Selling: the market and orders. Making: the cellar.
#include "Interface.h"
#include <algorithm>
#include <cmath>

namespace wy::ui
{
static std::string vintage(const BottleLot& b) { return b.old ? "oude voorraad van opa" : "oogst jaar " + num((float)b.vintage); }

static void score(Kit& ui, float x, float cy, float q)
{
	const Rect r{x, cy - 16, 46, 32};
	ui.box(r, qualityColor(q).alpha(0.16f), 7);
	ui.text(r.cx(), cy, num(q), {Face::Bold, 17, qualityColor(q)}, 0.5f);
}

void Interface::market()
{
	Rect r = sheet("Markt", "market", 1500, 900);
	if (screen != Screen::Market) return;
	int open = 0;
	for (const Contract& c : sim().contracts) open += c.accepted;
	marketTab = ui.tabs(Kit::id("markettab"), r.x - 18, r.y, {"Verkopen", open ? "Bestellingen (" + num((float)open) + ")" : "Bestellingen"}, marketTab);
	ui.rule(r.x, r.y + 44, r.w);
	r = {r.x, r.y + 64, r.w, r.h - 64};
	if (marketTab == 0) marketSell(r); else marketOrders(r);
}

void Interface::marketSell(Rect r)
{
	Sim& s = sim();
	// Left: what every wine is worth today
	const float lw = 600;
	ui.text(r.x, r.y + 14, "Prijzen vandaag", type::Head);
	ui.text(r.x + lw, r.y + 16, "fles van 75 punten", type::Small, 1);
	for (int v = 0; v < (int)Variety::Count; v++)
	{
		const float y = r.y + 44 + (float)v * 76;
		const Rect b{r.x, y, lw, 68};
		ui.box(b, look::Raised.alpha(0.55f), 9);
		ui.picture(std::string("bottle_") + key((Variety)v), {b.x + 2, b.y + 3, 62, 62});
		ui.text(b.x + 72, b.cy() - 12, info((Variety)v).name, sized(type::Bold, 18));
		const float d = s.demand[(size_t)v];
		ui.text(b.x + 72, b.cy() + 13, d > 0.92f ? "Veel vraag" : d > 0.65f ? "Vraag zakt" : "De markt is verzadigd", sized(tinted(type::Small, d > 0.92f ? look::Good : d > 0.65f ? look::Straw : look::Bad), 15));
		// The last days, 1.0 in the middle
		if ((size_t)v < prices.size() && prices[(size_t)v].size() > 1)
		{
			const std::vector<float>& h = prices[(size_t)v];
			std::vector<Point> p;
			const float gx = b.x + 270, gw = 190;
			for (size_t i = 0; i < h.size(); i++) p.push_back({gx + gw * (float)i / (float)(h.size() - 1), b.cy() - (std::fmin(1.5f, h[i]) - 0.9f) * 38});
			ui.box({gx, b.cy() + 0.9f * 0 - 0.1f * 38, gw, 1}, look::Line);
			ui.line(p, 2.5f, h.back() >= h.front() ? look::Good : look::Bad);
		}
		else ui.text(b.x + 365, b.cy(), "vanaf morgen zie je hier de prijs lopen", sized(type::Small, 13), 0.5f, 200);
		ui.text(b.right() - 18, b.cy(), euro(s.bottlePrice((Variety)v, 75), 2), sized(tinted(type::Bold, look::Straw), 20), 1);
		if (ui.touch(Kit::id("price", v), b, true, false).hover) ui.hint("Prijzen gaan op en neer. Verkoop je veel van één wijn, dan zakt de vraag. Na een week is die weer terug.");
	}

	// Right: your stock
	const Rect d{r.x + lw + 32, r.y, r.w - lw - 32, r.h};
	int total = 0;
	for (const BottleLot& b : s.bottles) total += b.count;
	ui.text(d.x, d.y + 14, "Jouw voorraad", type::Head);
	ui.text(d.right(), d.y + 16, plural(total, "fles", "flessen"), type::Soft, 1);
	const BottleLot* lot = nullptr;
	for (const BottleLot& b : s.bottles) if (b.id == pickedLot) lot = &b;
	if (!lot && !s.bottles.empty()) { lot = &s.bottles[0]; pickedLot = lot->id; amount = std::min(6, lot->count); }
	const float deal = lot ? 208.f : 0.f;
	const Rect list{d.x, d.y + 44, d.w - 20, d.h - 44 - deal - (lot ? 20.f : 0.f)};
	const float content = (float)(s.bottles.size() + s.grapes.size()) * 76;
	float y;
	if (s.bottles.empty() && s.grapes.empty())
	{
		ui.box({d.x, d.y + 44, d.w, 260}, look::Raised.alpha(0.4f), 11);
		ui.icon("basket", d.cx(), d.y + 130, 54, look::Faint);
		ui.text(d.cx(), d.y + 190, "Je hebt niets om te verkopen.", type::Bold, 0.5f);
		ui.text(d.cx(), d.y + 218, "Oogst druiven, of bottel de wijn in je kelder.", type::Soft, 0.5f);
	}
	ui.scrollBegin(Kit::id("stock"), list, content - 8, y);
	for (const BottleLot& b : s.bottles)
	{
		const Rect c{list.x, y, list.w, 68};
		const uint32_t id = Kit::id("lot", b.id);
		const Touch t = ui.touch(id, c);
		const float o = ui.ease(id, b.id == pickedLot ? 1.f : t.hover ? 0.5f : 0.f, 18);
		ui.box(c, mix(look::Raised.alpha(0.45f), look::Lifted, o), 9, look::Shutter.alpha(b.id == pickedLot ? 0.9f : 0.f), 1.5f);
		ui.picture(std::string("bottle_") + key(b.variety), {c.x + 2, c.y + 3, 62, 62});
		ui.text(c.x + 72, c.cy() - 12, info(b.variety).name, sized(type::Bold, 18));
		ui.text(c.x + 72, c.cy() + 13, vintage(b), sized(type::Small, 15));
		score(ui, c.right() - 330, c.cy(), b.quality);
		ui.text(c.right() - 150, c.cy(), plural(b.count, "fles", "flessen"), sized(type::Body, 17), 1);
		ui.text(c.right() - 18, c.cy(), euro(s.bottlePrice(b.variety, b.quality), 2), sized(tinted(type::Bold, look::Straw), 19), 1);
		if (t.clicked && b.id != pickedLot) { pickedLot = b.id; amount = std::min(6, b.count); ui.cues.push_back("ui_click"); }
		y += 76;
	}
	for (size_t i = 0; i < s.grapes.size(); i++)
	{
		const GrapeLot g = s.grapes[i];
		const Rect c{list.x, y, list.w, 68};
		ui.box(c, look::Raised.alpha(0.45f), 9);
		ui.picture(std::string("grape_") + key(g.variety), {c.x + 2, c.y + 3, 62, 62});
		ui.text(c.x + 72, c.cy() - 12, std::string("Druiven, ") + info(g.variety).name, sized(type::Bold, 18));
		ui.text(c.x + 72, c.cy() + 13, num(g.kg) + " kg, wijn levert meer op", sized(type::Small, 15));
		score(ui, c.right() - 330, c.cy(), g.quality);
		if (ui.button(Kit::id("sellgrapes", g.id), {c.right() - 212, c.y + 14, 198, 40}, "Verkoop, " + euro(s.grapePrice(g)))) { attempt(s.sellGrapes(g.id), "ui_sell"); break; }
		y += 76;
	}
	ui.scrollEnd();
	lot = nullptr;
	for (const BottleLot& b : s.bottles) if (b.id == pickedLot) lot = &b;
	if (!lot) return;

	// The deal
	const Rect k{d.x, d.bottom() - deal, d.w, deal};
	ui.box(k, look::Raised, 11, look::Line);
	amount = std::min(std::max(amount, 1), lot->count);
	ui.text(k.x + 26, k.y + 34, "Hoeveel flessen " + std::string(info(lot->variety).name) + "?", type::Bold);
	const float most = (float)lot->count;
	if (ui.iconButton(Kit::id("less"), {k.x + 20, k.y + 58, 40, 40}, "minus", "Eén minder", false, amount > 1)) amount--;
	const float sx = k.x + 76, sw = k.w - 76 * 2 - 90;
	const float at = ui.slider(Kit::id("amount"), {sx, k.y + 58, sw, 40}, most > 1 ? ((float)amount - 1) / (most - 1) : 1.f);
	if (most > 1) amount = 1 + (int)std::lround(at * (most - 1));
	if (ui.iconButton(Kit::id("more"), {sx + sw + 16, k.y + 58, 40, 40}, "plus", "Eén meer", false, amount < lot->count)) amount++;
	ui.text(k.right() - 26, k.y + 78, num((float)amount), sized(type::Number, 30), 1);
	const float sum = saleTotal(lot->id, amount), each = sum / (float)amount;
	ui.text(k.x + 26, k.y + 136, euro(sum), sized(tinted(type::Number, look::Straw), 32));
	ui.text(k.x + 26, k.y + 170, "gemiddeld " + euro(each, 2) + " per fles", type::Soft);
	float bx = k.right() - 24 - 240;
	if (ui.button(Kit::id("sell"), {bx, k.y + 124, 240, 56}, "Verkopen", Look::Main)) { attempt(s.sellBottles(lot->id, amount), "ui_sell"); return; }
	bx -= 104;
	if (ui.button(Kit::id("all"), {bx, k.y + 130, 92, 44}, "Alles", Look::Plain, amount < lot->count)) amount = lot->count;
	bx -= 100;
	if (ui.button(Kit::id("half"), {bx, k.y + 130, 92, 44}, "Helft")) amount = std::max(1, lot->count / 2);
}

void Interface::marketOrders(Rect r)
{
	Sim& s = sim();
	if (s.contracts.empty())
	{
		ui.icon("order", r.cx(), r.y + 200, 60, look::Faint);
		ui.text(r.cx(), r.y + 262, "Er zijn nu geen bestellingen.", type::Bold, 0.5f);
		ui.text(r.cx(), r.y + 292, "Om de drie dagen vraagt er iemand om wijn.", type::Soft, 0.5f);
		return;
	}
	std::vector<Contract> all = s.contracts;
	std::stable_sort(all.begin(), all.end(), [](const Contract& a, const Contract& b) { return a.accepted != b.accepted ? a.accepted : a.daysLeft < b.daysLeft; });
	const float gap = 18, w = (r.w - 20 - gap) * 0.5f, h = 214;
	float y0;
	ui.scrollBegin(Kit::id("orders"), {r.x, r.y, r.w - 20, r.h}, std::ceil((float)all.size() / 2) * (h + gap) - gap, y0);
	for (size_t i = 0; i < all.size(); i++)
	{
		const Contract& c = all[i];
		int have = 0;
		for (const BottleLot& b : s.bottles) if ((c.variety < 0 || (int)b.variety == c.variety) && b.quality >= (float)c.minQuality) have += b.count;
		const Rect k{r.x + (float)(i % 2) * (w + gap), y0 + (float)(i / 2) * (h + gap), w, h};
		ui.box(k, look::Raised.alpha(0.75f), 11, c.accepted ? look::Shutter.alpha(0.6f) : look::Line);
		if (c.variety >= 0) ui.picture(std::string("bottle_") + key((Variety)c.variety), {k.x + 4, k.y + 16, 170, 170});
		else ui.icon("wine", k.x + 88, k.y + 100, 74, look::Shutter.alpha(0.75f));
		const float x = k.x + 178, tw = k.right() - x - 22;
		ui.text(x, k.y + 34, c.client, sized(type::Head, 23), 0, tw);
		ui.text(x, k.y + 66, num((float)c.count) + " flessen " + (c.variety < 0 ? "wijn, soort maakt niet uit" : info((Variety)c.variety).name), sized(type::Body, 17), 0, tw);
		ui.text(x, k.y + 92, "minstens " + num((float)c.minQuality) + " punten", type::Soft);
		const float left = ui.text(k.right() - 22, k.y + 92, "nog " + plural(c.daysLeft, "dag", "dagen"), sized(tinted(type::Bold, c.daysLeft <= 4 ? look::Bad : look::Soft), 15), 1);
		ui.icon("clock", k.right() - 22 - left - 15, k.y + 92, 17, c.daysLeft <= 4 ? look::Bad : look::Soft);
		ui.bar({x, k.y + 115, tw, 6}, (float)have / (float)c.count, have >= c.count ? look::Good : look::Straw);
		ui.text(x, k.y + 134, "Je hebt " + num((float)have) + " passende", type::Small);
		ui.text(x, k.y + 174, euro(c.pricePer * (float)c.count), sized(tinted(type::Number, look::Straw), 26));
		ui.text(k.right() - 22, k.y + 134, euro(c.pricePer, 2) + " per fles", type::Small, 1);
		const Rect b{k.right() - 22 - 178, k.y + 152, 178, 44};
		if (have >= c.count) { if (ui.button(Kit::id("deliver", c.id), b, "Leveren", Look::Main)) { attempt(s.deliverContract(c.id), "ui_sell"); break; } }
		else if (!c.accepted) { if (ui.button(Kit::id("accept", c.id), b, "Aannemen")) attempt(s.acceptContract(c.id), "ui_click"); }
		else ui.button(Kit::id("wait", c.id), b, "Nog te weinig", Look::Main, false);
		if (!c.accepted && ui.touch(Kit::id("orderinfo", c.id), {k.x, k.y, 170, k.h}, true, false).hover) ui.hint("Neem een bestelling aan om hem te bewaren. Lever je daarna niet op tijd, dan kost dat reputatie.");
	}
	ui.scrollEnd();
}

// ---------------------------------------------------------------- cellar

void Interface::cellar()
{
	Rect r = sheet("Wijnmakerij", "barrel", 1640, 900);
	if (screen != Screen::Cellar) return;
	Sim& s = sim();
	const float gap = 44, w = (r.w - 3 * gap) / 4;
	int bottleCount = 0, still = 0;
	for (const BottleLot& b : s.bottles) bottleCount += b.count;
	float kg = 0;
	for (const GrapeLot& g : s.grapes) kg += g.kg;
	const std::string heads[] = {"Druiven", "Tanks", "Vaten", "Flessen"};
	const std::string subs[] = {num(kg) + " kg te persen", num(s.tankUsed()) + " van " + num(s.tankCapacity()) + " liter", num(s.barrelUsed()) + " van " + num(s.barrelCapacity()) + " liter", plural(bottleCount, "fles", "flessen")};
	const char* icons[] = {"harvest", "tank", "barrel", "bottle"};
	const float fill[] = {-1, s.tankUsed() / s.tankCapacity(), s.barrelUsed() / s.barrelCapacity(), -1};
	const char* empty[] = {"Oogst eerst een rijp veld.", "Hier gist geperst sap in vijf dagen tot wijn.", "Leg wijn op vat om hem beter te maken.", "Bottel wijn om hem te verkopen."};
	auto working = [&](Task t, int lot) -> const Job* { for (const Job& j : s.jobs) if (j.task == t && j.lot == lot) return &j; return nullptr; };
	for (int c = 0; c < 4; c++)
	{
		const float x = r.x + (float)c * (w + gap);
		if (c) ui.icon("right", x - gap * 0.5f, r.y + 34, 26, look::Faint);
		ui.icon(icons[c], x + 14, r.y + 22, 28, look::Shutter);
		ui.text(x + 38, r.y + 12, heads[c], type::Head);
		ui.text(x + 38, r.y + 38, subs[c], type::Soft);
		if (fill[c] >= 0) ui.bar({x, r.y + 60, w, 6}, fill[c], fill[c] > 0.95f ? look::Bad : look::Shutter);
		else ui.box({x, r.y + 63, w, 1}, look::Line);
		const Rect col{x, r.y + 82, w, r.h - 82};
		std::vector<int> ids;
		if (c == 0) for (const GrapeLot& g : s.grapes) ids.push_back(g.id);
		else if (c == 1) for (const WineLot& l : s.wines) { if (!l.barrel) ids.push_back(l.id); }
		else if (c == 2) for (const WineLot& l : s.wines) { if (l.barrel) ids.push_back(l.id); }
		else for (const BottleLot& b : s.bottles) ids.push_back(b.id);
		if (ids.empty())
		{
			ui.box({x, col.y, w, 132}, {0, 0, 0, 0}, 10, look::Line, 1.5f);
			ui.para(x + 24, col.y + 40, w - 48, empty[c], type::Soft);
			continue;
		}
		const float h = c == 3 ? 104.f : 188.f;
		float y;
		ui.scrollBegin(Kit::id("cellar", c), col, (float)ids.size() * (h + 12) - 12, y);
		for (int lot : ids)
		{
			const Rect k{x, y, w, h};
			y += h + 12;
			if (k.bottom() < col.y || k.y > col.bottom()) continue;
			ui.box(k, look::Raised.alpha(0.75f), 10, look::Line);
			Variety v = Variety::Merlot;
			std::string sub;
			float q = 0;
			const WineLot* wine = nullptr;
			if (c == 0) for (const GrapeLot& g : s.grapes) { if (g.id == lot) { v = g.variety; q = g.quality; sub = num(g.kg) + " kg"; if (g.age > 1) sub += ", pers snel"; } }
			if (c == 1 || c == 2) for (const WineLot& l : s.wines) if (l.id == lot) { wine = &l; v = l.variety; q = l.quality; sub = num(l.litres) + " liter"; }
			if (c == 3) for (const BottleLot& b : s.bottles) if (b.id == lot) { v = b.variety; q = b.quality; sub = plural(b.count, "fles", "flessen"); still = b.old ? 0 : (int)std::fmax(0.f, info(v).ageCap * 0.35f - b.gained); }
			ui.picture(std::string(c == 3 ? "bottle_" : "grape_") + key(v), {k.x + 4, k.y + 8, 84, 84});
			ui.text(k.x + 94, k.y + 32, info(v).name, sized(type::Bold, 17), 0, w - 162);
			ui.text(k.x + 94, k.y + 58, sub, sized(type::Soft, 16), 0, w - 162);
			score(ui, k.right() - 60, k.y + 44, q);
			if (c == 3) { ui.text(k.x + 94, k.y + 81, still > 0 ? "rijpt nog door in de fles" : "op zijn best", type::Small); continue; }
			const float by = k.bottom() - 56, half = (w - 40) * 0.5f;
			if (c == 0)
			{
				if (const Job* j = working(Task::Press, lot)) { ui.text(k.x + 16, by - 4, j->worker >= 0 ? "Wordt geperst" : "Wacht op iemand die perst", type::Small); ui.bar({k.x + 16, by + 20, w - 32, 6}, j->progress, look::Shutter); }
				else if (ui.button(Kit::id("press", lot), {k.x + 14, by, w - 28, 42}, "Persen", Look::Main, true, "press")) { attempt(s.orderPress(lot), "ui_click"); break; }
				continue;
			}
			if (!wine) continue;
			if (wine->fermenting)
			{
				ui.text(k.x + 16, by - 4, "Gist nog " + plural(5 - (int)wine->days, "dag", "dagen"), type::Small);
				ui.bar({k.x + 16, by + 20, w - 32, 6}, (wine->days + s.dayPart) / 5, varietyColor(v));
				continue;
			}
			if (const Job* j = working(Task::Bottle, lot)) { ui.text(k.x + 16, by - 4, j->worker >= 0 ? "Wordt gebotteld" : "Wacht op iemand die bottelt", type::Small); ui.bar({k.x + 16, by + 20, w - 32, 6}, j->progress, look::Shutter); continue; }
			const std::string cost = euro(std::floor(wine->litres / 0.75f) * 0.45f);
			if (c == 1)
			{
				ui.text(k.x + 16, by - 18, "Klaar. Op vat kan hij nog tot " + num(info(v).ageCap) + " punten winnen.", type::Small, 0, w - 32);
				if (ui.button(Kit::id("barrel", lot), {k.x + 14, by, half, 42}, "Op vat")) { attempt(s.moveToBarrel(lot), "ui_click"); break; }
				if (ui.button(Kit::id("bottle", lot), {k.x + 26 + half, by, half, 42}, "Bottelen", Look::Main)) { attempt(s.orderBottle(lot), "ui_click"); break; }
			}
			else
			{
				ui.text(k.x + 16, by - 18, plural((int)wine->days, "dag", "dagen") + " op vat, al " + num(wine->gained, 1) + " punten gewonnen", type::Small, 0, w - 32);
				if (ui.button(Kit::id("bottle", lot), {k.x + 14, by, w - 28, 42}, "Bottelen", Look::Main)) { attempt(s.orderBottle(lot), "ui_click"); break; }
			}
			if (ui.touch(Kit::id("bottleinfo", lot), {k.x, k.y, w, h - 60}, true, false).hover) ui.hint("Bottelen kost " + cost + " aan flessen, kurken en etiketten.");
		}
		ui.scrollEnd();
	}
}
}
