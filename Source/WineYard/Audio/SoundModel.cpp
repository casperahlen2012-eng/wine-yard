#include "Audio/SoundModel.h"
#include <algorithm>
#include <cmath>

namespace snd
{
static const char* LayerNames[] = { "amb_spring", "amb_summer", "amb_cicadas", "amb_autumn", "amb_winter", "amb_night", "amb_nightcold",
	"amb_wind", "amb_rain", "amb_storm", "amb_river", "amb_sea", "amb_winery", "amb_ferment" };
static_assert(sizeof(LayerNames) / sizeof(*LayerNames) == (size_t)Layer::Count, "Every layer needs a file");
const char* name(Layer l) { return LayerNames[(int)l]; }

static float clamp01(float x) { return std::min(1.f, std::max(0.f, x)); }
static float smooth(float a, float b, float x) { const float t = clamp01((x - a) / (b - a)); return t * t * (3.f - 2.f * t); }
/** 1 between two moments of the year, with soft ends of half a month. Works across New Year. */
static float months(float from, float to, float now)
{
	const float length = to - from + (to < from ? 12.f : 0.f), at = std::fmod(now - from + 24.25f, 12.f) - 0.25f;
	return smooth(-0.25f, 0.25f, at) * (1.f - smooth(length - 0.25f, length + 0.25f, at));
}

float Model::random()
{
	rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5;
	return (float)(rng >> 8) / 16777216.f;
}

void Model::play(const std::string& shot, float gain, float wait)
{
	later.push_back({ wait, { shot, gain, random(0.97f, 1.03f), false, 0, 0 } });
}

void Model::thunder(float metres) { play("far_thunder", 1.15f - 0.8f * clamp01(metres / 3000.f), metres / 340.f); }

void Model::sting(const std::string& track, float gain)
{
	if (stinging > 0.5f && track.rfind("music_season", 0) == 0) return;      // a new season can wait for a level or a medal
	shots.push_back({ track, gain, 1, false, 0, 0 });
	stinging = std::max(stinging, length ? length(track) : 0.f);
}

void Model::advance(const Scene& s, float seconds)
{
	ambience(s, seconds);
	if (!s.paused)
	{
		surprises(s, seconds);
		work(s, seconds);
	}
	for (Later& l : later)
	{
		l.wait -= seconds;
		if (l.wait <= 0 && !s.inside) shots.push_back(l.shot);               // thick walls keep far sounds out
	}
	later.erase(std::remove_if(later.begin(), later.end(), [](const Later& l) { return l.wait <= 0; }), later.end());
	music(s, seconds);
	settled = true;
}

void Model::ambience(const Scene& s, float seconds)
{
	float goal[(int)Layer::Count] = {};
	auto set = [&](Layer l, float g) { goal[(int)l] = g; };
	const float day = 1.f - s.night, dry = 1.f - 0.9f * clamp01(std::max(s.rain, s.hail) * 1.6f), hush = dry * (1.f - 0.6f * s.snowfall);
	const float close = 1.f - 0.45f * s.height;
	// Birds are loudest in the first hours of light.
	const float chorus = 0.75f + 0.45f * (1.f - smooth(8.f, 11.f, s.hour));
	set(Layer::Spring, months(1.8f, 5.6f, s.month) * day * hush * close * chorus);
	set(Layer::Summer, months(5.6f, 8.6f, s.month) * day * hush * close * chorus);
	set(Layer::Cicadas, months(5.4f, 8.4f, s.month) * day * dry * close * smooth(21.f, 29.f, s.temperature) * smooth(8.f, 11.f, s.hour) * 0.8f);
	set(Layer::Autumn, months(8.6f, 11.2f, s.month) * day * hush * close);
	set(Layer::Winter, months(11.2f, 1.8f, s.month) * (0.5f + 0.5f * day));
	const float warm = months(4.3f, 9.6f, s.month);
	set(Layer::Night, warm * s.night * dry * close);
	set(Layer::NightCold, (1.f - warm) * s.night);
	set(Layer::Wind, smooth(0.35f, 1.f, s.wind) + 0.12f * s.height);
	const float hail = clamp01(std::max(s.hail * 1.4f, smooth(0.75f, 1.f, s.rain)));
	set(Layer::Rain, std::pow(clamp01(s.rain), 0.6f) * (1.f - 0.6f * hail));
	set(Layer::Storm, hail);
	// A little water is a river between the tiles, a lot of it is the sea.
	const float river = smooth(0.02f, 0.25f, s.water), sea = smooth(0.35f, 0.75f, s.water);
	set(Layer::River, river * (1.f - 0.7f * sea) * (1.f - 0.35f * s.height));
	set(Layer::Sea, sea);
	if (s.inside)
	{
		for (float& g : goal) g = 0;
		set(Layer::Winery, 1);
		set(Layer::Ferment, s.fermenting ? std::min(1.f, 0.55f + 0.15f * (float)s.fermenting) : 0.f);
		set(Layer::Rain, 0.14f * clamp01(s.rain * 1.5f));                    // on the roof
	}
	const bool door = s.inside || layers[(int)Layer::Winery] > 0.02f;       // through the door everything changes quickly
	for (int i = 0; i < (int)Layer::Count; i++)
	{
		const float slow = door || i == (int)Layer::Winery || i == (int)Layer::Ferment ? 0.45f : 1.6f;
		layers[i] += (goal[i] - layers[i]) * (settled ? 1.f - std::exp(-seconds / slow) : 1.f);
		if (layers[i] < 0.002f) layers[i] = 0;
	}
}

void Model::surprises(const Scene& s, float seconds)
{
	auto due = [&](float& wait, bool possible, float lo, float hi)
	{
		if (!possible) return false;
		wait -= seconds;
		if (wait > 0) return false;
		wait = random(lo, hi);
		return true;
	};
	const bool dark = s.night > 0.6f, wet = s.rain > 0.25f || s.hail > 0.1f;
	if (due(nextThunder, s.ownThunder && (s.hail > 0.3f || s.rain > 0.85f), 7, 20)) thunder(random(300, 2600));
	if (due(nextOwl, dark && !wet, 22, 60)) play("far_owl", random(0.6f, 1));
	if (due(nextNightingale, dark && !wet && months(3.4f, 5.8f, s.month) > 0.5f, 9, 26)) play("far_nightingale", random(0.6f, 1));
	if (due(nextDog, !wet, 70, 170)) play("far_dog", random(0.5f, 0.9f));
	if (due(nextAnimal, !dark && !s.inside && !(s.sheep.empty() && s.yards.empty()), 7, 22))
	{
		const size_t n = s.sheep.size() * 2 + s.yards.size(), i = std::min(n - 1, (size_t)(random() * (float)n));
		const bool bleat = i < s.sheep.size() * 2;
		const wy::Spot at = bleat ? s.sheep[i / 2] : s.yards[i - s.sheep.size() * 2];
		const char* who = bleat ? (random() < 0.12f ? "animal_cow" : "animal_sheep") : random() < 0.75f ? "animal_chicken" : "animal_dog";
		shots.push_back({ who, random(0.6f, 1), random(0.94f, 1.08f), true, at.x, at.y });
	}

	// The clock. A jump, for example after loading, rings nothing.
	auto passed = [&](float h) { return lastHour >= 0 && lastHour < h && s.hour >= h && s.hour - lastHour < 1.5f; };
	if (passed(6.5f)) play("far_rooster", 1);
	if (passed(7.3f)) play("far_rooster", 0.6f);
	for (float h : { 8.f, 12.f, 18.f })
		if (passed(h)) for (int i = 0; i < 3; i++) play("far_bell", 0.9f, 1.7f * (float)i);
	lastHour = s.hour;
}

void Model::work(const Scene& s, float seconds)
{
	struct Stroke { const char* name; float every; };
	static const Stroke Strokes[] = {
		{ "work_clear", 0.85f }, { "work_till", 0.95f }, { "work_plant", 1.05f }, { "work_water", 1.45f }, { "work_fertilize", 0.9f }, { "work_weed", 0.8f },
		{ "work_prune", 0.65f }, { "work_spray", 1.0f }, { "work_harvest", 1.0f }, { "work_uproot", 1.35f }, { "winery_press", 2.6f }, { "winery_bottle", 1.7f } };
	static_assert(sizeof(Strokes) / sizeof(*Strokes) == (size_t)wy::Act::Count, "Every kind of work needs a sound");
	std::map<int, float> next;
	for (const Scene::Person& p : s.people)
	{
		if (!p.working || p.act >= wy::Act::Count) continue;
		const auto known = strokes.find(p.id);
		float wait = (known == strokes.end() ? 0.05f : known->second) - seconds;
		const bool cellar = p.act == wy::Act::Press || p.act == wy::Act::Bottle;
		if (wait <= 0)
		{
			const Stroke& stroke = Strokes[(int)p.act];
			wait = stroke.every * random(0.85f, 1.15f);
			if (cellar == s.inside)
			{
				shots.push_back({ stroke.name, random(0.75f, 1), random(0.94f, 1.06f), !cellar, p.x, p.y });
				if (p.act == wy::Act::Bottle) shots.push_back({ "winery_cork", 0.5f, random(0.95f, 1.05f), false, 0, 0 });
			}
		}
		next[p.id] = wait;
	}
	strokes.swap(next);
}

void Model::turn(Deck& d, bool on, const std::vector<std::string>& pieces, float seconds)
{
	const float goal = on && d.left > 0 ? 1.f : 0.f, step = seconds / 1.6f;
	d.gain += std::min(step, std::max(-step, goal - d.gain));
	if (!on && d.gain <= 0) return;                                          // paused halfway the piece
	if (d.left > 0)
	{
		d.left -= seconds;
		if (d.left > 0) return;
		d.track.clear(); d.gain = 0; d.left = 0;
		d.rest = random(14, 34);
	}
	if (!on || (d.rest -= seconds) > 0) return;

	std::vector<std::string> fresh;
	for (const std::string& p : pieces) if (std::find(d.recent.begin(), d.recent.end(), p) == d.recent.end()) fresh.push_back(p);
	if (fresh.empty()) for (const std::string& p : pieces) if (d.recent.empty() || p != d.recent.back()) fresh.push_back(p);
	if (fresh.empty()) fresh = pieces;
	const std::string pick = fresh[std::min(fresh.size() - 1, (size_t)(random() * (float)fresh.size()))];
	d.recent.push_back(pick);
	if (d.recent.size() > 2) d.recent.erase(d.recent.begin());
	const float duration = length ? length(pick) : 0.f;
	if (duration <= 0) { d.rest = 20; return; }                              // not imported: try another one later
	d.track = pick; d.left = duration; d.gain = 1; d.serial++;
}

void Model::music(const Scene& s, float seconds)
{
	std::vector<std::string> pieces;
	if (s.night > 0.6f) pieces = { "music_soir", "music_souvenir" };
	else if (months(1.9f, 5.f, s.month) > 0.5f) pieces = { "music_jardin", "music_printemps", "music_mamie" };
	else if (months(5.f, 8.f, s.month) > 0.5f) pieces = { "music_ete", "music_jardin", "music_mamie" };
	else if (months(8.f, 11.f, s.month) > 0.5f) pieces = { "music_vendange", "music_mamie", "music_ete" };
	else pieces = { "music_hiver", "music_souvenir", "music_mamie" };
	if (outdoors.serial == 0) pieces = { "music_mamie" };                    // the theme opens the game

	stinging = std::max(0.f, stinging - seconds);
	const float room = stinging > 1.5f ? 0.12f : 1.f;
	duck += (room - duck) * (1.f - std::exp(-seconds / (room < duck ? 0.25f : 1.2f)));
	turn(outdoors, !s.inside, pieces, seconds);
	turn(indoors, s.inside, { "music_cave", "music_souvenir" }, seconds);
}
}
