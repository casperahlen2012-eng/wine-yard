// Checks Audio/SoundModel and that every sound the game asks for is there.
#include "Audio/SoundModel.h"
#include <cmath>
#include <cstdio>
#include <filesystem>
#include <set>

static int failures = 0;
#define CHECK(x) do { if (!(x)) { failures++; std::printf("FAILED line %d: %s\n", __LINE__, #x); } } while (0)
static const std::filesystem::path Folder = "../Art/Audio";
static bool exists(const std::string& n)
{
	for (const char* end : { ".ogg", ".flac", "_1.flac" }) if (std::filesystem::exists(Folder / (n + end))) return true;
	return false;
}

struct Run
{
	snd::Model model;
	std::map<std::string, int> heard;
	Run() { model.length = [](const std::string& n) { return n.rfind("music_s", 0) == 0 && n != "music_soir" && n != "music_souvenir" ? 8.f : 120.f; }; }
	void go(const snd::Scene& s, float seconds)
	{
		for (float t = 0; t < seconds; t += 1 / 30.f)
		{
			model.advance(s, 1 / 30.f);
			for (const snd::Shot& x : model.shots) { heard[x.name]++; CHECK(exists(x.name)); CHECK(x.gain > 0 && x.gain < 1.3f && x.pitch > 0.8f && x.pitch < 1.2f); }
			model.shots.clear();
			for (int l = 0; l < (int)snd::Layer::Count; l++) { const float g = model.gain((snd::Layer)l); CHECK(std::isfinite(g) && g >= 0 && g < 1.4f); }
		}
	}
	float operator[](snd::Layer l) const { return model.gain(l); }
};

int main()
{
	using L = snd::Layer;
	for (int l = 0; l < (int)L::Count; l++) CHECK(exists(snd::name((L)l)));

	snd::Scene spring; spring.month = 3.5f; spring.hour = 9;
	{ Run r; r.go(spring, 5); CHECK(r[L::Spring] > 0.6f); CHECK(r[L::Cicadas] == 0); CHECK(r[L::Night] == 0); CHECK(r[L::Winery] == 0); CHECK(r.model.outdoors.track == "music_mamie"); }
	{ Run r; snd::Scene s = spring; s.rain = 0.7f; r.go(s, 5); CHECK(r[L::Rain] > 0.5f); CHECK(r[L::Spring] < 0.2f); }
	{ Run r; snd::Scene s; s.month = 6.5f; s.hour = 14; s.temperature = 32; r.go(s, 5); CHECK(r[L::Cicadas] > 0.4f); CHECK(r[L::Summer] > 0.4f); CHECK(r[L::Spring] == 0); }
	{ Run r; snd::Scene s; s.month = 6.5f; s.hour = 23; s.night = 1; r.go(s, 120); CHECK(r[L::Night] > 0.5f); CHECK(r[L::Summer] == 0); CHECK(r.heard["far_owl"] >= 1); CHECK(!r.heard.count("far_nightingale")); }
	for (float m : { 11.7f, 12.f, 0.f, 1.f }) { Run r; snd::Scene s; s.month = m; r.go(s, 3); CHECK(r[L::Winter] > 0.8f); CHECK(r[L::Autumn] == 0); CHECK(r[L::Spring] == 0); }
	// Some season is heard on every day of the year.
	for (float m = 0; m < 12; m += 0.1f) { Run r; snd::Scene s; s.month = m; r.go(s, 0.1f); CHECK(r[L::Spring] + r[L::Summer] + r[L::Autumn] + r[L::Winter] > 0.35f); }
	{ Run r; snd::Scene s = spring; s.rain = 1; r.go(s, 90); CHECK(r[L::Storm] > 0.8f); CHECK(r.heard["far_thunder"] >= 2); }
	{ Run r; snd::Scene s = spring; s.water = 0.12f; r.go(s, 2); CHECK(r[L::River] > 0.2f); CHECK(r[L::Sea] == 0); s.water = 0.9f; r.go(s, 12); CHECK(r[L::Sea] > 0.9f); CHECK(r[L::River] < 0.4f); }

	// Walking into the winery and out again: the piece outside goes on where it was.
	{
		Run r; r.go(spring, 30); const std::string track = r.model.outdoors.track; const int serial = r.model.outdoors.serial; const float left = r.model.outdoors.left;
		snd::Scene in = spring; in.inside = true; in.fermenting = 2; r.go(in, 20);
		CHECK(r[L::Winery] > 0.95f); CHECK(r[L::Ferment] > 0.5f); CHECK(r[L::Spring] == 0); CHECK(r.model.outdoors.gain == 0); CHECK(!r.model.indoors.track.empty());
		r.go(spring, 5); CHECK(r[L::Winery] == 0); CHECK(r.model.outdoors.track == track && r.model.outdoors.serial == serial); CHECK(std::fabs(r.model.outdoors.left - (left - 7)) < 2); CHECK(r.model.outdoors.gain > 0.9f);
	}
	// Work: strokes at a natural pace, in the field outside and in the winery inside.
	{
		Run r; snd::Scene s = spring;
		s.people = { { 0, wy::Act::Harvest, true, 18, 4 }, { 1, wy::Act::Press, true, 0, 0 }, { 2, wy::Act::Prune, false, 0, 0 } };
		r.go(s, 20); CHECK(r.heard["work_harvest"] >= 17 && r.heard["work_harvest"] <= 24); CHECK(!r.heard.count("winery_press")); CHECK(!r.heard.count("work_prune"));
		s.inside = true; r.heard.clear(); r.go(s, 20); CHECK(!r.heard.count("work_harvest")); CHECK(r.heard["winery_press"] >= 6);
		s.paused = true; r.heard.clear(); r.go(s, 20); CHECK(r.heard.empty());
		for (int a = 0; a < (int)wy::Act::Count; a++) for (bool in : { false, true }) { s.paused = false; s.inside = in; s.people = { { 5 + a, (wy::Act)a, true, 0, 0 } }; r.go(s, 4); }
	}
	// Two years at the pace of the sky: bells, rooster, animals and music all come by, and no piece comes twice in a row.
	{
		Run r; snd::Scene s; s.sheep = { { 18, 0 } }; s.yards = { { 0, 0 } };
		std::string last; int serial = 0; std::set<std::string> pieces;
		for (float t = 0; t < 2160; t += 0.5f)
		{
			s.month = std::fmod(2 + t / 90, 12.f); s.hour = std::fmod(t / 5, 24.f); s.night = s.hour < 6 || s.hour > 21 ? 1.f : 0.f;
			r.go(s, 0.5f);
			if (r.model.outdoors.serial != serial) { serial = r.model.outdoors.serial; CHECK(r.model.outdoors.track != last); last = r.model.outdoors.track; pieces.insert(last); CHECK(exists(last)); }
		}
		for (const char* n : { "far_bell", "far_rooster", "far_owl", "far_nightingale", "far_dog", "animal_sheep", "animal_chicken" }) CHECK(r.heard[n] > 0);
		CHECK(pieces.size() >= 6);
	}
	// A sting makes the music step back and come forward again. Missing music does no harm.
	{ Run r; r.go(spring, 10); r.model.sting("music_sting_level"); r.go(spring, 2); CHECK(r.model.duck < 0.2f); r.go(spring, 12); CHECK(r.model.duck > 0.95f); }
	{ Run r; r.model.length = nullptr; r.go(spring, 60); CHECK(r.model.outdoors.track.empty()); }

	for (const char* n : { "tile_click", "tile_place", "tile_build", "tile_rotate", "tile_ready", "xp_gain", "winery_enter", "winery_leave", "winery_taste", "winery_barrel", "tractor_start", "tractor_horn", "tractor_old_idle",
		"tractor_old_drive", "tractor_new_idle", "tractor_new_drive", "tractor_electric", "winery_machine", "animal_bees", "ui_hover", "ui_click", "ui_back", "ui_open", "ui_buy", "ui_sell", "ui_refuse", "ui_letter", "ui_note",
		"music_sting_level", "music_sting_goal", "music_sting_medal", "music_sting_bad", "music_season_spring", "music_season_summer", "music_season_autumn", "music_season_winter" }) CHECK(exists(n));
	std::printf(failures ? "%d checks failed\n" : "Audio: all checks passed\n", failures);
	return failures != 0;
}
