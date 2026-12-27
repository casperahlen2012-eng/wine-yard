// Main menu, pause, new game, saves, settings, letters and questions.
#include "Interface.h"
#include <algorithm>
#include <cmath>

namespace wy::ui
{
static std::string saveLine(const SaveInfo& s) { return "Jaar " + num((float)s.year) + ", " + (s.season == 0 ? "lente" : s.season == 1 ? "zomer" : s.season == 2 ? "herfst" : "winter") + ", " + euro(s.money); }

void Interface::mainMenu()
{
	// The estate itself is the background; the menu is a wooden sign beside it.
	const SaveInfo* last = nullptr;
	for (const SaveInfo& s : saveList) if (s.used && (!last || s.when > last->when)) last = &s;
	const float w = 480, h = last ? 742.f : 662.f;
	const Rect r{std::fmax(70.f, ui.W * 0.06f), (ui.H - h) * 0.5f, w, h};
	ui.panel(r, 15, 0.97f);
	ui.picture("grape_merlot", {r.right() - 150, r.y - 62, 190, 190});
	const std::string name = host.domain();
	const size_t cut = name.find(' ');
	ui.text(r.x + 44, r.y + 84, name.substr(0, cut), {Face::Title, 62, look::Ink}, 0, w - 160);
	if (cut != std::string::npos) ui.text(r.x + 44, r.y + 146, name.substr(cut + 1), {Face::Title, 54, look::Must}, 0, w - 88);
	ui.text(r.x + 46, r.y + 198, "Oma's wijnhuis is nu van jou!", sized(type::Soft, 19));
	const float x = r.x + 40, bw = w - 80;
	float y = r.y + 236;
	if (last)
	{
		const std::string slot = last->slot;
		if (ui.button(Kit::id("continue"), {x, y, bw, 66}, "Verder spelen", Look::Main, true, "play")) { if (host.load(slot)) beginGame(); return; }
		ui.text(r.cx(), y + 84, saveLine(*last), type::Small, 0.5f);
		y += 106;
	}
	if (ui.button(Kit::id("new"), {x, y, bw, last ? 58.f : 66.f}, "Nieuw spel", last ? Look::Plain : Look::Main, true, "plant")) { if (last) open(Screen::NewGame); else { host.newGame(); beginGame(); } return; }
	y += last ? 72.f : 86.f;
	if (ui.button(Kit::id("load"), {x, y, bw, 58}, "Laden", Look::Plain, last != nullptr, "folder")) { savesForLoading = true; open(Screen::Saves); return; }
	y += 72;
	if (ui.button(Kit::id("settings"), {x, y, bw, 58}, "Instellingen", Look::Plain, true, "settings")) { open(Screen::Settings); return; }
	y += 72;
	if (ui.button(Kit::id("quit"), {x, y, bw, 58}, "Stoppen", Look::Plain, true, "exit")) host.quit();
}

void Interface::newGame()
{
	const float w = 720, h = 330;
	const Rect r{(ui.W - w) * 0.5f, (ui.H - h) * 0.5f, w, h};
	ui.panel(r, 14, 0.985f);
	ui.text(r.x + 40, r.y + 56, "Nieuw spel beginnen", type::Title);
	ui.para(r.x + 40, r.y + 92, w - 80, "Je begint met €200, een vervallen wijnhuis en drie veldjes oude stokken. Je genummerde opslagplekken blijven bewaard. De automatische opslag wordt overschreven.", sized(type::Soft, 18), 1.5f);
	if (ui.button(Kit::id("no"), {r.x + 40, r.bottom() - 90, 200, 52}, "Terug")) { close(); return; }
	if (ui.button(Kit::id("yes"), {r.right() - 40 - 260, r.bottom() - 90, 260, 52}, "Begin", Look::Main)) { host.newGame(); beginGame(); }
}

void Interface::pauseMenu()
{
	const float w = 420, h = 540;
	const Rect r{(ui.W - w) * 0.5f, (ui.H - h) * 0.5f, w, h};
	ui.panel(r, 14, 0.985f);
	ui.text(r.cx(), r.y + 56, "Pauze", type::Title, 0.5f);
	Sim& s = sim();
	ui.text(r.cx(), r.y + 92, dateText(s.dayOfYear()) + ", jaar " + num((float)s.year()), type::Soft, 0.5f);
	const char* names[] = {"Verder spelen", "Opslaan", "Laden", "Instellingen", "Naar het hoofdmenu", "Stoppen"};
	const char* icons[] = {"play", "save", "folder", "settings", "house", "exit"};
	for (int i = 0; i < 6; i++)
	{
		if (!ui.button(Kit::id("pause", i), {r.x + 36, r.y + 128 + (float)i * 63, w - 72, 53}, names[i], i == 0 ? Look::Main : Look::Plain, true, icons[i])) continue;
		if (i == 0) close();
		if (i == 1 || i == 2) { savesForLoading = i == 2; open(Screen::Saves); }
		if (i == 3) open(Screen::Settings);
		if (i == 4) { host.save("auto"); open(Screen::Main); }
		if (i == 5) { host.save("auto"); host.quit(); }
		return;
	}
}

void Interface::savesMenu()
{
	const float w = 860, h = 132 + 7 * 86;
	const Rect r{(ui.W - w) * 0.5f, (ui.H - h) * 0.5f, w, h};
	ui.panel(r, 14, 0.985f);
	ui.text(r.x + 40, r.y + 52, savesForLoading ? "Spel laden" : "Spel opslaan", type::Title);
	if (ui.iconButton(Kit::id("close"), {r.right() - 68, r.y + 30, 44, 44}, "close", "Terug (Esc)")) { close(); return; }
	for (size_t i = 0; i < saveList.size() && i < 7; i++)
	{
		const SaveInfo s = saveList[i];
		const bool automatic = s.slot == "auto";
		const Rect c{r.x + 32, r.y + 100 + (float)i * 86, w - 64, 78};
		const bool can = savesForLoading ? s.used : !automatic;
		const uint32_t id = Kit::id("slot", (int)i);
		const bool wipe = s.used && !automatic;
		const Touch t = ui.touch(id, {c.x, c.y, c.w - (wipe ? 64.f : 0.f), c.h}, can);
		const float o = ui.ease(id, t.hover && can ? 1.f : 0.f, 18);
		ui.box(c, mix(look::Raised.alpha(can ? 0.75f : 0.35f), look::Lifted, o), 10, look::Shutter.alpha(o * 0.8f), 1.5f);
		ui.icon(automatic ? "clock" : s.used ? "wine" : "plus", c.x + 40, c.cy(), 30, s.used ? look::Shutter : look::Faint);
		ui.text(c.x + 80, c.cy() - (s.used ? 13.f : 0.f), automatic ? "Automatisch opgeslagen" : "Opslagplek " + num((float)i), tinted(type::Bold, can ? look::Ink : look::Faint));
		if (s.used) { ui.text(c.x + 80, c.cy() + 14, saveLine(s), type::Soft); ui.text(c.right() - (wipe ? 76.f : 24.f), c.cy(), s.when, type::Small, 1); }
		else ui.text(c.right() - 24, c.cy(), "leeg", type::Small, 1);
		if (wipe && ui.iconButton(Kit::id("wipe", (int)i), {c.right() - 60, c.cy() - 22, 44, 44}, "trash", "Verwijderen"))
			confirm("Dit spel verwijderen?", saveLine(s) + ". Dit kun je niet terugdraaien.", "Verwijderen", [this, s] { host.erase(s.slot); saveList = host.saves(); });
		if (!t.clicked) continue;
		ui.cues.push_back("ui_click");
		if (!savesForLoading)
		{
			auto store = [this, s] { if (host.save(s.slot)) { saveList = host.saves(); if (screen == Screen::Saves) close(); notify({Tone::Good, "Opgeslagen", "Je domein is veilig bewaard."}); } };
			if (s.used) confirm("Overschrijven?", "Hier staat al een spel: " + saveLine(s) + ".", "Overschrijven", store); else store();
			return;
		}
		if (screen == Screen::Saves && before == Screen::Pause)
			confirm("Dit spel laden?", "Wat je sinds de laatste keer opslaan hebt gedaan, gaat verloren.", "Laden", [this, s] { if (host.load(s.slot)) beginGame(); });
		else if (host.load(s.slot)) beginGame();
		return;
	}
}

void Interface::settingsMenu()
{
	const float w = 1060, h = 880;
	const Rect r{(ui.W - w) * 0.5f, std::fmax(10.f, (ui.H - h) * 0.5f), w, std::fmin(h, ui.H - 20)};
	ui.panel(r, 14, 0.985f);
	ui.text(r.x + 40, r.y + 52, "Instellingen", type::Title);
	if (ui.iconButton(Kit::id("close"), {r.right() - 68, r.y + 30, 44, 44}, "close", "Opslaan en terug (Esc)")) { close(); return; }
	Settings& c = chosen;
	const Settings was = c;
	const float cw = (w - 80 - 56) * 0.5f, lx = r.x + 40, rx = lx + cw + 56;
	float y = r.y + 104;
	auto head = [&](float x, const char* ic, const char* n) { ui.icon(ic, x + 11, y + 14, 22, look::Shutter); ui.text(x + 32, y + 14, n, type::Head); y += 46; };
	auto pick = [&](float x, const char* n, const std::vector<std::string>& o, int v) { ui.text(x, y + 10, n, sized(type::Body, 16)); v = ui.choice(Kit::id(n), {x, y + 26, cw, 40}, o, v); y += 84; return v; };
	auto onOff = [&](float x, const char* n, const char* why, bool v) { ui.text(x, y + 12, n, sized(type::Body, 17)); ui.text(x, y + 35, why, type::Small, 0, cw - 70); v = ui.toggle(Kit::id(n), x + cw, y + 22, v); y += 60; return v; };
	auto slide = [&](float x, const char* n, float v, const std::string& shown) { ui.text(x, y + 18, n, sized(type::Body, 17)); v = ui.slider(Kit::id(n), {x + 170, y, cw - 170 - 66, 36}, v); ui.text(x + cw, y + 18, shown, sized(type::Bold, 16), 1); y += 44; return v; };

	head(lx, "screen", "Beeld");
	c.window = pick(lx, "Venster", {"Venster", "Randloos", "Volledig"}, c.window);
	const std::vector<std::string> res = host.resolutions();
	if (!res.empty())
	{
		c.resolution = std::min(std::max(c.resolution, 0), (int)res.size() - 1);
		ui.text(lx, y + 20, "Resolutie", sized(type::Body, 16));
		if (ui.iconButton(Kit::id("resless"), {lx + cw - 250, y, 40, 40}, "left", "Lager", false, c.resolution > 0 && c.window != 1)) c.resolution--;
		ui.text(lx + cw - 125, y + 20, c.window == 1 ? "Zoals je scherm" : res[(size_t)c.resolution], type::Bold, 0.5f);
		if (ui.iconButton(Kit::id("resmore"), {lx + cw - 40, y, 40, 40}, "right", "Hoger", false, c.resolution + 1 < (int)res.size() && c.window != 1)) c.resolution++;
		y += 56;
	}
	c.quality = pick(lx, "Kwaliteit", {"Laag", "Gemiddeld", "Hoog", "Zeer hoog"}, c.quality);
	c.sharpness = pick(lx, "Scherpte", {"Snel", "Gebalanceerd", "Mooi", "Volledig"}, c.sharpness);
	c.fpsLimit = pick(lx, "Beelden per seconde", {"Vrij", "30", "60", "120"}, c.fpsLimit);
	c.vsync = onOff(lx, "Verticale synchronisatie", "Voorkomt scheuren in het beeld", c.vsync);
	c.interfaceSize = std::round((0.8f + 0.5f * slide(lx, "Grootte van menu's", (c.interfaceSize - 0.8f) / 0.5f, num(c.interfaceSize * 100) + "%")) * 20) / 20;

	y = r.y + 104;
	head(rx, "sound", "Geluid");
	c.master = slide(rx, "Alles", c.master, num(c.master * 100) + "%");
	c.music = slide(rx, "Muziek", c.music, num(c.music * 100) + "%");
	c.effects = slide(rx, "Effecten", c.effects, num(c.effects * 100) + "%");
	c.ambience = slide(rx, "Omgeving", c.ambience, num(c.ambience * 100) + "%");
	y += 22;
	head(rx, "game", "Spel");
	c.cameraSpeed = slide(rx, "Camerasnelheid", c.cameraSpeed, num(c.cameraSpeed * 100) + "%");
	y += 8;
	c.edgeScroll = onOff(rx, "Schuiven aan de rand", "Beweeg de muis naar de rand van het scherm", c.edgeScroll);
	c.markers = onOff(rx, "Tekens boven velden", "Laat zien welk veld iets nodig heeft", c.markers);
	c.pauseOnLetter = onOff(rx, "Pauze bij een brief", "Het spel wacht tot je hem gelezen hebt", c.pauseOnLetter);
	c.autosave = onOff(rx, "Automatisch opslaan", "Elke drie dagen in het spel", c.autosave);
	if (ui.button(Kit::id("defaults"), {rx, r.bottom() - 84, 220, 48}, "Standaard", Look::Quiet, true, "undo")) c = Settings();
	if (ui.button(Kit::id("done"), {rx + cw - 220, r.bottom() - 84, 220, 48}, "Klaar", Look::Main)) { close(); return; }
	// Sound is heard at once. The picture changes when you close the page.
	if (was.master != c.master || was.music != c.music || was.effects != c.effects || was.ambience != c.ambience)
	{
		Settings now = host.settings();
		now.master = c.master; now.music = c.music; now.effects = c.effects; now.ambience = c.ambience;
		host.apply(now);
	}
}

// ---------------------------------------------------------------- letters and questions

void Interface::letterPage()
{
	const Letter l = letters.front();
	const Style hand{Face::Letter, 28, look::PaperInk};
	const float w = 720, inner = w - 144;
	const float th = ui.para(0, 0, inner, l.text, hand, 1.42f, false);
	const float h = std::fmin(ui.H - 60, th + 318);
	const Rect r{(ui.W - w) * 0.5f, (ui.H - h) * 0.5f, w, h};
	for (int i = 6; i > 0; i--) { const float d = (float)(i * i); ui.box({r.x - d, r.y - d + 10, r.w + 2 * d, r.h + 2 * d}, {0, 0, 0, 0.05f}, 3 + d); }
	ui.box(r, look::Paper, 3);
	ui.gradient({r.x, r.y, r.w, r.h}, hex(0xFFFFFF, 0.22f), hex(0xB59A62, 0.16f), true);
	// Folded in three
	for (int i = 1; i < 3; i++)
	{
		const float fy = r.y + r.h * (float)i / 3;
		ui.gradient({r.x, fy - 10, r.w, 10}, hex(0x5C4A28, 0.f), hex(0x5C4A28, 0.09f), true);
		ui.gradient({r.x, fy, r.w, 8}, hex(0xFFFFFF, 0.30f), hex(0xFFFFFF, 0.f), true);
	}
	const float x = r.x + 72;
	ui.text(x, r.y + 82, l.title, {Face::Title, 34, look::PaperInk}, 0, inner);
	ui.para(x, r.y + 124, inner, l.text, hand, 1.42f);
	if (!l.by.empty()) ui.text(r.right() - 84, r.y + 124 + th + 44, l.by, {Face::Letter, 42, look::PaperInk}, 1);
	const Rect b{r.cx() - 120, r.bottom() - 82, 240, 50};
	const bool more = letters.size() > 1;
	if (ui.button(Kit::id("letterdone"), b, more ? "Volgende brief" : "Lezen gedaan", Look::Main) || ui.key(KeyEscape) || ui.key(KeySpace) || ui.key(KeyEnter))
	{
		letters.erase(letters.begin());
		topOpened = more ? 0.3f : 1.f;
		ui.cues.push_back("ui_back");
		release();
	}
}

void Interface::questionPage()
{
	const Question q = questions.front();
	const bool plain = q.choices.size() == 2 && q.choices[0].detail.empty() && q.choices[1].detail.empty();
	const float w = plain ? 640.f : 860.f, inner = w - 88;
	const Style body = sized(type::Soft, 18);
	const float th = ui.para(0, 0, inner, q.text, body, 1.5f, false);
	const float ph = q.picture.empty() ? 0.f : 240.f;
	const float rowH = 78;
	const float h = ph + 98 + th + 34 + (plain ? 88.f : (float)q.choices.size() * (rowH + 10) + 26);
	const Rect r{(ui.W - w) * 0.5f, (ui.H - h) * 0.5f, w, h};
	ui.panel(r, 14, 0.99f);
	if (ph > 0) ui.picture(q.picture, {r.cx() - 115, r.y + 16, 230, 230});
	ui.text(r.x + 44, r.y + ph + 54, q.title, sized(type::Title, 34), 0, inner);
	ui.para(r.x + 44, r.y + ph + 86, inner, q.text, body, 1.5f);
	int chosenAnswer = -1;
	if (plain)
	{
		const float bw = (inner - 16) * 0.5f, y = r.bottom() - 86;
		if (ui.button(Kit::id("answer", 0), {r.x + 44, y, bw, 52}, q.choices[0].label, Look::Plain, q.choices[0].enabled)) chosenAnswer = 0;
		if (ui.button(Kit::id("answer", 1), {r.x + 60 + bw, y, bw, 52}, q.choices[1].label, Look::Main, q.choices[1].enabled)) chosenAnswer = 1;
		if (ui.key(KeyEscape)) chosenAnswer = 0;
	}
	else
		for (size_t i = 0; i < q.choices.size(); i++)
		{
			const Choice& c = q.choices[i];
			const Rect b{r.x + 44, r.y + ph + 98 + th + 24 + (float)i * (rowH + 10), inner, rowH};
			const uint32_t id = Kit::id("answer", (int)i);
			const Touch t = ui.touch(id, b, c.enabled);
			const float o = ui.ease(id, t.hover && c.enabled ? 1.f : 0.f, 18);
			ui.box(b, mix(look::Raised, look::Lifted, o).alpha(c.enabled ? 1.f : 0.45f), 10, mix(look::Line, look::Shutter, o), 1.5f);
			ui.text(b.x + 24, b.cy() - (c.detail.empty() ? 0.f : 14.f), c.label, sized(tinted(type::Bold, c.enabled ? look::Ink : look::Faint), 19), 0, inner - 80);
			if (!c.detail.empty()) ui.text(b.x + 24, b.cy() + 15, c.detail, sized(type::Soft, 16), 0, inner - 80);
			ui.icon(c.enabled ? "arrow" : "lock", b.right() - 32 + 4 * o, b.cy(), 22, c.enabled ? mix(look::Faint, look::Ink, o) : look::Faint);
			if (t.clicked) { chosenAnswer = (int)i; ui.cues.push_back("ui_click"); }
		}
	if (chosenAnswer < 0) return;
	questions.erase(questions.begin());
	topOpened = questions.empty() && letters.empty() ? 1.f : 0.f;
	ui.clearFocus();
	if (q.answer) q.answer(chosenAnswer);
	release();
}
}
