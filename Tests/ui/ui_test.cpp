// Shows every screen without Unreal and clicks through them. Tests/ui/run.sh writes the pictures.
#include "../../Source/WineYard/UI/Screens/Interface.h"
#include "cairo_painter.h"
#include <cstdlib>
#include <functional>
using namespace wy;
using namespace wy::ui;
#define EXPECT(c) do { if (!(c)) { std::printf("FAILED %s:%d  %s\n", __FILE__, __LINE__, #c); std::exit(1); } } while (0)

struct TestHost : Host
{
	Sim s{7};
	Interface* screens = nullptr;
	float rate = 1;
	Selection sel;
	Tool hand;
	Settings set;
	std::vector<SaveInfo> slots;
	std::map<std::string, std::string> files;
	bool stopped = false, levels = true;
	int refused = 0;
	float view = 3.1f;
	TestHost() { for (int i = 0; i < 7; i++) { SaveInfo f; f.slot = i ? "spel" + std::to_string(i) : "auto"; slots.push_back(f); } }
	Sim& sim() override { return s; }
	bool attempt(const std::string& why) override { if (why.empty()) return true; refused++; screens->refuse(why); return false; }
	float speed() const override { return rate; }
	void setSpeed(float v) override { rate = v; }
	Selection selection() const override { return sel; }
	void select(const Selection& v) override { sel = v; }
	Tool tool() const override { return hand; }
	void setTool(const Tool& t) override { hand = t; }
	void focus(float, float) override {}
	bool project(float x, float y, float h, float& sx, float& sy) const override { sx = 960 + (y - 0.18f * (x - 20)) * view * 1.0f; sy = 560 - (x - 40) * view * 0.62f - h * view; return true; }
	void cue(const char*) override {}
	void newGame() override { s = Sim(7); sel = {}; screens->loaded(); }
	std::vector<SaveInfo> saves() const override { return slots; }
	bool save(const std::string& n) override { files[n] = s.save(); for (SaveInfo& f : slots) if (f.slot == n) { f.used = true; f.when = "vandaag, 21:04"; f.year = s.year(); f.season = s.season(); f.money = s.money; } return true; }
	bool load(const std::string& n) override { if (!s.load(files[n])) return false; screens->loaded(); return true; }
	void erase(const std::string& n) override { files.erase(n); for (SaveInfo& f : slots) if (f.slot == n) f.used = false; }
	void quit() override { stopped = true; }
	Settings settings() const override { return set; }
	void apply(const Settings& v) override { set = v; }
	std::vector<std::string> resolutions() const override { return {"1280 × 720", "1920 × 1080", "2560 × 1440"}; }
	int level() const override { return levels ? 4 : 0; }
	float levelProgress() const override { return 0.62f; }
	std::vector<Unlock> unlocks() const override { return {{1, "Merlot", "grape_merlot", "harvest"}, {3, "Chardonnay", "grape_chardonnay", "harvest"}, {5, "Pinot Noir", "grape_pinotnoir", "harvest"}, {10, "Tractorschuur", "", "tractor"}}; }
	int levelFor(Building b) const override { return levels && b == Building::TastingRoom ? 8 : 0; }
	int levelFor(Upgrade u) const override { return levels && u == Upgrade::Tractor ? 10 : 0; }
	int levelFor(Variety v) const override { return levels && v == Variety::PinotNoir ? 5 : 0; }
};

struct Player
{
	TestHost host;
	Interface screens{host};
	CairoPainter pen;
	Input in;
	float W, H;
	bool draw;
	explicit Player(bool shots, float w = 1920, float h = 1080) : pen((int)w, (int)h, 1, "Content/UI"), W(w), H(h), draw(shots) { host.screens = &screens; }
	void meadow()
	{
		pen.gradient({0, 0, W, H}, hex(0x9CCB62), hex(0x6FA844), true);
		for (int i = 0; i < (int)host.s.plots.size(); i++) if (host.s.plotOwned(i))
		{
			float x, y; Sim::plotCentre(i, x, y);
			Point q[4]; const float e = 9.4f, cx[] = {-e, e, e, -e}, cy[] = {-e, -e, e, e};
			for (int k = 0; k < 4; k++) host.project(x + cx[k], y + cy[k], 0, q[k].x, q[k].y);
			const Plot& p = host.s.plots[(size_t)i];
			pen.quad(q, p.state == PlotState::Blocked ? hex(0xD8C59A) : p.state == PlotState::Overgrown ? hex(0x55803A) : p.state == PlotState::Cleared ? hex(0x98A85A) : p.state == PlotState::Tilled ? hex(0x8A6242) : hex(0x4C7A34));
		}
	}
	void step(float dt = 0.05f)
	{
		meadow();
		for (const Note& n : host.s.notes) screens.notify(n);
		host.s.notes.clear();
		screens.frame(pen, in, W, H, dt);
		in.pressed = in.released = in.back = false; in.wheel = 0; in.keys.clear();
	}
	void settle(int n = 24) { const bool ink = pen.ink; pen.ink = false; for (int i = 0; i < n; i++) step(); pen.ink = ink; step(); }
	void click(float x, float y) { in.x = x; in.y = y; step(); in.down = in.pressed = true; step(); in.down = false; in.released = true; step(); }
	void press(int k) { in.keys.push_back(k); step(); }
	void away() { in.x = 958; in.y = 1078; }
	void shot(const char* name)
	{
		settle();
		if (draw) cairo_surface_write_to_png(pen.surface, (std::string("/tmp/ui/") + name + ".png").c_str());
	}
	void readAll() { for (int i = 0; i < 20 && screens.current() == Screen::None && screens.busy(); i++) press(KeyEnter); }
	void begin() { step(); host.newGame(); click(-5, -5); press(KeyDown); while (screens.current() == Screen::Main) { press(KeyEnter); break; } }
};

// An estate some years on: every list has something in it.
static void grow(Sim& s)
{
	s.money = 60000; s.reputation = 38;
	for (int b = 0; b < 8; b++) s.build((Building)b);
	s.upgrade(Upgrade::Tools); s.upgrade(Upgrade::Press); s.upgrade(Upgrade::House); s.upgrade(Upgrade::Foreman);
	s.hire(0); s.hire(0); s.hire(0);
	s.buyTile(1, 2); s.buyTile(4, 3);
	for (int d = 0; d < 48 + 34; d++)
	{
		for (int i = 0, n = 0; i < (int)s.plots.size() && n < 9; i++)
		{
			const Plot& p = s.plots[(size_t)i];
			if (!s.plotOwned(i)) continue;
			if (p.state == PlotState::Overgrown || p.state == PlotState::Cleared) n += s.order(p.state == PlotState::Cleared ? Task::Till : Task::Clear, i).empty();
			else if (p.state == PlotState::Tilled) n += s.order(Task::Plant, i, (Variety)(i % 7), true).empty();
		}
		s.advance(DaySeconds);
	}
	s.money = 8460;
}

int main(int argc, char**)
{
	const bool shots = argc > 1;
	{
		Player p(shots);
		p.away(); p.shot("01_hoofdmenu");
		p.host.save("auto"); p.host.save("spel1");
		p.screens.open(Screen::Saves); p.shot("02_laden"); p.press(KeyEscape);
		EXPECT(p.screens.current() == Screen::Main);
		p.screens.open(Screen::Settings); p.shot("03_instellingen"); p.press(KeyEscape);
	}
	{
		// A first game, only by mouse.
		Player p(shots);
		p.step();
		const float top = (1080 - 662) * 0.5f;
		p.click(1920 * 0.06f + 200, top + 236 + 30);
		EXPECT(p.screens.current() == Screen::None);
		p.step();
		EXPECT(p.screens.busy() && p.host.rate == 0);
		p.away(); p.shot("04_brief");
		p.press(KeyEnter);
		EXPECT(!p.screens.busy() && p.host.rate == 1);
		p.shot("05_begin");
		const int wild = Sim::plotAt(-50, 50);
		p.host.sel.plot = wild; p.shot("06_wild_veld");
		// The big button does the most useful thing.
		float sx, sy; p.host.project(-50, 50, 3.5f, sx, sy);
		p.host.s.jobs.clear();
		p.click(sx, sy - 40 - 14 - 24);
		EXPECT(p.host.s.jobForPlot(wild) && p.host.s.jobForPlot(wild)->task == Task::Clear);
		EXPECT(p.screens.capturesMouse());
		p.away(); p.step();
		p.host.s.jobs.clear();
		p.host.s.plots[(size_t)wild].state = PlotState::Tilled;
		p.host.s.money = 200;
		p.shot("07_planten");
		p.click(sx - 160, sy - 40 - 14 - 170);
		EXPECT(p.host.s.jobForPlot(wild) && p.host.s.jobForPlot(wild)->task == Task::Plant);
		// Through the house into the winery
		p.host.sel = {}; p.host.sel.building = 100; p.step();
		EXPECT(p.screens.current() == Screen::Cellar && p.host.rate == 0);
		p.away(); p.shot("08_wijnmakerij_leeg");
		p.press(KeyEscape);
		EXPECT(p.screens.current() == Screen::None && p.host.rate == 1);
		p.press('1'); EXPECT(p.host.hand.kind == Tool::Work && p.host.hand.task == Task::Clear);
		p.press('3'); p.shot("09_plantgereedschap");
		p.press(KeyEscape); EXPECT(p.host.hand.kind == Tool::None);
		p.press(KeySpace); EXPECT(p.host.rate == 0); p.press(KeySpace); EXPECT(p.host.rate == 1);
		p.press(KeyEscape); EXPECT(p.screens.current() == Screen::Pause); p.shot("10_pauze"); p.press(KeyEscape);
	}
	{
		Player p(shots);
		p.begin();
		grow(p.host.s);
		p.host.s.notes.clear();
		p.screens.newDay(); for (int i = 0; i < 12; i++) { p.host.s.day++; for (float& m : p.host.s.marketIndex) m *= 1 + 0.03f * (float)((i * 7 + (int)(m * 1000)) % 5 - 2); p.screens.newDay(); } p.host.s.day -= 12;
		p.readAll();
		p.away();
		for (int i = 0; i < (int)p.host.s.plots.size(); i++) { const Plot& q = p.host.s.plots[(size_t)i]; if (q.planted() && q.ripeness > 0.4f && !p.host.s.jobForPlot(i) && i % 30 > 10 && i % 30 < 16) { p.host.sel.plot = i; if (i / 30 > 9) break; } }
		p.screens.notify({Tone::Good, "Rijpe druiven", "Merlot is klaar om te plukken.", 0, 0, true});
		p.screens.notify({Tone::Bad, "Hagelstorm", "De hagel heeft schade gedaan aan je wijnstokken."});
		p.shot("11_spel");
		p.host.sel = {};
		p.press(KeyTab); p.press(KeyTab); p.shot("12_kaartlaag"); for (int i = 0; i < 5; i++) p.press(KeyTab);
		const struct { Screen s; int tab; const char* name; } all[] = {
			{Screen::Shop, 0, "20_winkel_zaden"}, {Screen::Shop, 1, "21_winkel_materieel"}, {Screen::Shop, 2, "22_winkel_gebouwen"}, {Screen::Market, 0, "23_markt"}, {Screen::Market, 1, "24_bestellingen"},
			{Screen::Cellar, 0, "25_wijnmakerij"}, {Screen::Crew, 0, "26_ploeg"}, {Screen::Crew, 1, "27_aannemen"}, {Screen::Crew, 2, "28_automatisch"}, {Screen::Books, 0, "29_geld"}, {Screen::Books, 1, "30_levels"},
			{Screen::Books, 2, "31_domein"}, {Screen::Books, 3, "32_nieuws"}, {Screen::Map, 0, "33_kaart"}, {Screen::Calendar, 0, "34_kalender"}};
		for (const auto& a : all)
		{
			p.screens.shopTab = p.screens.marketTab = p.screens.crewTab = p.screens.bookTab = a.tab;
			p.screens.open(a.s); p.shot(a.name);
			EXPECT(p.screens.current() == a.s);
			p.press(KeyEscape); EXPECT(p.screens.current() == Screen::None);
		}
		int answer = -1;
		p.screens.ask("Een vreemde kat op het erf", "Een grijze kat zit al drie dagen op de drempel van de schuur. Ze heeft honger, maar ze vangt ook muizen.", {{"Geef haar melk en een mand", "Kost €5 per week"}, {"Laat haar met rust", ""}, {"Breng haar naar het dorp", "Je hebt geen auto", false}}, [&](int n) { answer = n; });
		p.away(); p.shot("40_vraag");
		p.press(KeyDown); p.press(KeyDown); p.press(KeyEnter); EXPECT(answer == 1 && !p.screens.busy());
		// Everything stays on screen and nothing crashes, wherever you click.
		std::srand(5);
		p.pen.ink = false;
		for (int i = 0; i < 6000; i++)
		{
			p.in.wheel = i % 9 == 0 ? (float)(std::rand() % 3 - 1) : 0;
			if (i % 40 == 0) { p.readAll(); p.screens.open((Screen)(1 + std::rand() % 12)); p.screens.shopTab = std::rand() % 3; p.screens.marketTab = std::rand() % 2; p.screens.crewTab = std::rand() % 3; p.screens.bookTab = std::rand() % 6; p.host.sel.plot = std::rand() % 900; }
			if (i % 57 == 0) p.press(KeyEscape);
			if (i % 5 == 0) p.host.s.advance(3);
			p.in.x = (float)(std::rand() % 1920); p.in.y = (float)(std::rand() % 1080);
			p.in.down = p.in.pressed = true; p.screens.frame(p.pen, p.in, 1920, 1080, 0.05f); p.in.pressed = false;
			p.in.down = false; p.in.released = true; p.screens.frame(p.pen, p.in, 1920, 1080, 0.05f); p.in.released = false; p.in.keys.clear();
			EXPECT(std::isfinite(p.host.s.money));
		}
		EXPECT(p.pen.missingIcons == 0);
	}
	{
		Player p(shots, 1366, 1080 * 1366.f / 1366);   // a narrow screen
		p.begin(); p.readAll(); p.away(); p.shot("50_smal");
	}
	std::printf("alle schermen goed\n");
}
