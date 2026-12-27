// Plays the weather of a few years and checks that the light stays smooth, sane and never flickers.
#include "Sky/SkyModel.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <initializer_list>
#include <vector>

static int failures = 0;
#define CHECK(c, ...) do { if (!(c) && ++failures <= 30) { std::printf("FAILED %s:%d %s  ", __FILE__, __LINE__, #c); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)

static constexpr int YearDays = 48;

/** A calendar with some weather of every kind in its own season. */
struct Year
{
	double time = 0.25;
	std::vector<sky::Weather> days;
	explicit Year(uint32_t seed)
	{
		for (int d = 0; d < YearDays * 2 + 2; d++)
		{
			seed = seed * 1664525u + 1013904223u;
			const int r = (seed >> 16) % 100, m = d % YearDays / 4;
			const bool winter = m < 2 || m == 11, summer = m > 4 && m < 8;
			days.push_back(r < 40 ? sky::Weather::Sunny : r < 55 ? sky::Weather::Cloudy : r < 75 ? (winter ? sky::Weather::Snow : sky::Weather::Rain)
				: summer ? (r < 88 ? sky::Weather::Heat : sky::Weather::Storm) : m == 3 || winter ? sky::Weather::Frost : sky::Weather::Cloudy);
		}
	}
	int day() const { return (int)time; }
	sky::Input input() const
	{
		sky::Input in;
		in.time = time;
		in.month = (float)std::fmod(time, YearDays) / YearDays * 12.f;
		in.today = days[day()]; in.tomorrow = days[day() + 1];
		in.temperature = in.today == sky::Weather::Heat ? 36.f : in.today == sky::Weather::Frost || in.today == sky::Weather::Snow ? -3.f : 13.f - 9.f * std::cos(in.month / 12.f * 6.283f);
		in.moisture = in.today == sky::Weather::Heat ? 0.15f : 0.5f;
		in.autumn = in.month > 9 && in.month < 11 ? 1.f : 0.f;
		return in;
	}
	void step(float seconds) { time += seconds / 40.0; }
};

static float turn(sky::Vec a, sky::Vec b) { return std::acos(std::min(1.f, a.x * b.x + a.y * b.y + a.z * b.z)) * 57.3f; }

static void twoYears(float speed, uint32_t seed, bool print)
{
	static const char* names[] = { "sunny", "cloudy", "rain", "storm", "frost", "heat", "snow" };
	Year year(seed);
	sky::Model model;
	const float dt = 1.f / 30;
	sky::Look last;
	float dark = 0, frames = 0, maxTurn = 0, maxEv = 0, maxAir = 0, maxSnow = 0, maxRime = 0, maxWet = 0, maxDry = 0, bow = 0, lowEv = 99, highEv = -99, sinceStrike = 99;
	int strikes = 0, shownDay = -1;
	bool wasDark = false;
	float sinceDusk = 99, shortest = 99;
	for (int f = 0; year.day() < YearDays * 2; f++)
	{
		year.step(dt * speed);
		const sky::Input in = year.input();
		model.advance(in, dt, speed);
		const sky::Look& l = model.look();
		if (f > 0)
		{
			maxTurn = std::max(maxTurn, turn(l.toSun, last.toSun));
			maxEv = std::max(maxEv, std::fabs(l.exposure - last.exposure));
			maxAir = std::max({ maxAir, std::fabs(l.air.cover - last.air.cover), std::fabs(l.air.rain - last.air.rain), std::fabs(l.air.gloom - last.air.gloom), std::fabs(l.snow - last.snow) });
		}
		for (float v : { l.air.cover, l.air.rain, l.air.hail, l.air.snowfall, l.air.fog, l.air.mist, l.air.haze, l.air.wind, l.air.gloom, l.night, l.golden, l.wetness, l.snow,
			l.frost, l.dryness, l.autumn, l.leaf, l.leaves, l.petals, l.motes, l.fireflies, l.shimmer, l.rainbow, l.flash }) CHECK(v >= 0 && v <= 1.0001f, "value %f on day %d", v, year.day());
		CHECK(std::fabs(l.toSun.x * l.toSun.x + l.toSun.y * l.toSun.y + l.toSun.z * l.toSun.z - 1) < 0.01f, "sun is not a direction");
		CHECK(l.sunLux < 0.01f || l.moonLux < 0.01f, "sun and moon both cast shadows at %f", l.hour);
		if (in.month > 5 && in.month < 8.7f) CHECK(l.air.snowfall < 0.01f && l.snow < 0.35f && l.leaves == 0 && l.petals == 0, "winter in summer %f", l.snow);
		if (in.month > 0.2f && in.month < 1) CHECK(l.snow > 0.2f, "no snow in January %f", l.snow);
		const bool isDark = l.night > 0.5f;
		sinceDusk += dt;
		if (isDark && !wasDark) { shortest = std::min(shortest, sinceDusk); sinceDusk = 0; }
		wasDark = isDark;
		dark += isDark;
		frames++;
		maxSnow = std::max(maxSnow, l.snow); maxRime = std::max(maxRime, l.frost); maxWet = std::max(maxWet, l.wetness); maxDry = std::max(maxDry, l.dryness); bow = std::max(bow, l.rainbow);
		lowEv = std::min(lowEv, l.exposure); highEv = std::max(highEv, l.exposure);
		sinceStrike += dt;
		sky::Strike s;
		if (model.takeStrike(s)) { CHECK(sinceStrike > 3.5f, "strikes too close: %f", sinceStrike); sinceStrike = 0; strikes++; }
		if (print && year.day() != shownDay && in.time - year.day() > 0.5 && year.day() < YearDays)
		{
			shownDay = year.day();
			std::printf("month %4.1f %-6s h%5.1f sun%5.2f cover%5.2f rain%5.2f wet%5.2f snow%5.2f rime%5.2f dry%5.2f ev%5.2f K%5.0f leaves%5.2f petals%5.2f\n", in.month + 1, names[(int)in.today],
				l.hour, l.toSun.z, l.air.cover, l.air.rain, l.wetness, l.snow, l.frost, l.dryness, l.exposure, l.kelvin, l.leaves, l.petals);
		}
		last = l;
	}
	std::printf("speed %.0f: dark %.0f%%, shortest day %.0f s, sun %.2f deg a frame, ev step %.3f (%.1f..%.1f), air step %.3f, snow %.2f rime %.2f wet %.2f dry %.2f bow %.2f strikes %d\n",
		speed, 100 * dark / frames, shortest, maxTurn, maxEv, lowEv, highEv, maxAir, maxSnow, maxRime, maxWet, maxDry, bow, strikes);
	CHECK(maxTurn < 2.5f, "the sun jumps");
	CHECK(maxEv < 0.12f, "the exposure jumps");
	CHECK(maxAir < 0.05f, "the weather jumps");
	CHECK(shortest > 25, "days flicker past");
	CHECK(dark / frames > 0.08f && dark / frames < 0.3f, "nights are too long or short");
	CHECK(maxSnow > 0.7f && maxRime > 0.5f && maxWet > 0.7f && maxDry > 0.3f, "a kind of weather never shows");
}

int main(int argc, char**)
{
	float rise, set;
	sky::sunTimes(5.7f, rise, set);
	CHECK(rise > 4 && rise < 5, "summer sunrise %f", rise);
	sky::sunTimes(11.7f, rise, set);
	CHECK(set - rise > 8 && set - rise < 9.5f, "winter day %f", set - rise);
	for (float part = 0; part < 0.98f; part += 0.01f) CHECK(sky::clockHour(7, part + 0.01f) > sky::clockHour(7, part), "clock runs back at %f", part);
	for (float hour = 0; hour < 24; hour += 0.1f) CHECK(turn(sky::sunDirection(3, hour), sky::sunDirection(3, std::fmod(hour + 0.1f, 24.f))) < 6, "sun path breaks at %f", hour);

	for (uint32_t seed : { 3u, 11u }) for (float speed : { 1.f, 2.f, 4.f, 8.f }) twoYears(speed, seed, argc > 1 && seed == 3 && speed == 1);

	// Going from fast to slow and back must not jump, and must find the clock again.
	{
		Year year(5);
		sky::Model model;
		sky::Vec last;
		const float speeds[] = { 1, 8, 1, 4, 0, 2, 8, 0, 1 };
		for (int f = 0; f < 9 * 600; f++)
		{
			const float speed = speeds[f / 600];
			year.step(speed / 30);
			model.advance(year.input(), 1.f / 30, speed);
			if (f) CHECK(turn(last, model.look().toSun) < 3.2f, "jump of %f at speed %f", turn(last, model.look().toSun), speed);
			last = model.look().toSun;
		}
		const sky::Input in = year.input();
		CHECK(std::fabs(model.look().hour - sky::clockHour(in.month, (float)(in.time - std::floor(in.time)))) < 0.01f, "clock lost");
	}
	// Saving keeps the snow, and a damaged text gives a fresh start.
	{
		sky::Model a, b;
		a.load("1 0.5 0.8 0.1 0.3 0.2 6");
		b.load(a.save());
		CHECK(a.save() == b.save(), "%s / %s", a.save().c_str(), b.save().c_str());
		b.load("rubbish");
		sky::Input in; in.month = 6;
		b.advance(in, 0.03f, 1);
		CHECK(b.look().snow < 0.01f, "rubbish was read");
	}
	if (failures) std::printf("%d checks failed\n", failures); else std::printf("sky ok\n");
	return failures != 0;
}
