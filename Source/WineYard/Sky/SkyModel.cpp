#include "Sky/SkyModel.h"
#include <algorithm>
#include <cmath>
#include <sstream>

namespace sky
{
static constexpr float Pi = 3.14159265f, Degree = Pi / 180.f;
static constexpr float NightShare = 0.10f;             // part of the day before sunrise, and again after sunset
static constexpr float CalmDay = 150.f;                // seconds that a day seems to take when the calendar flies past
static constexpr float CatchUp = 10.f;                 // seconds in which the sun finds the clock again

static float saturate(float v) { return std::min(std::max(v, 0.f), 1.f); }
static float mix(float a, float b, float t) { return a + (b - a) * t; }
static float smooth(float lo, float hi, float v) { const float t = saturate((v - lo) / (hi - lo)); return t * t * (3.f - 2.f * t); }
/** Rises from lo to top and falls again until hi. */
static float bump(float lo, float top, float hi, float v) { return smooth(lo, top, v) * (1.f - smooth(top, hi, v)); }
/** The same over the months of the year, also across New Year (use 13 for the start of February). */
static float season(float lo, float top, float hi, float month) { return std::max(bump(lo, top, hi, month), bump(lo, top, hi, month + 12.f)); }
static float approach(float from, float to, float seconds, float tau) { return to + (from - to) * std::exp(-seconds / tau); }
static Vec mix(Vec a, Vec b, float t) { return { mix(a.x, b.x, t), mix(a.y, b.y, t), mix(a.z, b.z, t) }; }

template <class F> static void eachField(Air& a, const Air& b, F f)
{
	f(a.cover, b.cover); f(a.rain, b.rain); f(a.hail, b.hail); f(a.snowfall, b.snowfall); f(a.fog, b.fog);
	f(a.mist, b.mist); f(a.haze, b.haze); f(a.wind, b.wind); f(a.gloom, b.gloom);
}
static Air mixAir(Air a, const Air& b, float t) { eachField(a, b, [t](float& x, float y) { x = mix(x, y, t); }); return a; }

/** -1 around Christmas, 1 around 21 June. */
static float height(float month) { return -std::cos((month + 0.33f) / 12.f * 2.f * Pi); }

void sunTimes(float month, float& rise, float& set)
{
	const float half = 6.f + 1.7f * height(month);
	rise = 12.f - half;
	set = 12.f + half;
}

float clockHour(float month, float dayPart)
{
	float rise, set;
	sunTimes(month, rise, set);
	if (dayPart < NightShare) return dayPart / NightShare * rise;
	if (dayPart > 1.f - NightShare) return mix(set, 24.f, (dayPart - 1.f + NightShare) / NightShare);
	return mix(rise, set, (dayPart - NightShare) / (1.f - 2.f * NightShare));
}

/**
 * The sun starts behind the camera, stands to the left at noon and sets ahead on the left, so that fronts are lit and
 * evenings glow from behind. It never climbs very high: long soft shadows make the world look small.
 */
Vec sunDirection(float month, float hour)
{
	float rise, set;
	sunTimes(month, rise, set);
	const float noon = (43.f + 9.f * height(month)) * Degree;
	float up, turn;
	if (hour >= rise && hour <= set)
	{
		const float t = (hour - rise) / (set - rise);
		up = noon * std::sin(Pi * t);
		turn = mix(-72.f, 72.f, t);
	}
	else
	{
		const float t = (hour > set ? hour - set : hour + 24.f - set) / (24.f - set + rise);
		up = -35.f * Degree * std::sin(Pi * t);
		turn = mix(72.f, 288.f, t);
	}
	const float a = (238.f + turn) * Degree;
	return { std::cos(up) * std::cos(a), std::cos(up) * std::sin(a), std::sin(up) };
}

static Air airOf(Weather w)
{
	Air a;
	auto set = [&a](float cover, float rain, float hail, float snowfall, float fog, float haze, float wind, float gloom) {
		a.cover = cover; a.rain = rain; a.hail = hail; a.snowfall = snowfall; a.fog = fog; a.haze = haze; a.wind = wind; a.gloom = gloom; };
	switch (w)
	{
	case Weather::Sunny:  set(0.25f, 0, 0, 0, 0.00f, 0.35f, 0.25f, 0.00f); break;
	case Weather::Cloudy: set(0.62f, 0, 0, 0, 0.10f, 0.25f, 0.40f, 0.30f); break;
	case Weather::Rain:   set(0.85f, 0.65f, 0, 0, 0.35f, 0.10f, 0.45f, 0.62f); break;
	case Weather::Storm:  set(1.00f, 1, 1, 0, 0.35f, 0.10f, 1.00f, 0.92f); break;
	case Weather::Frost:  set(0.06f, 0, 0, 0, 0.12f, 0.10f, 0.06f, 0.00f); break;
	case Weather::Heat:   set(0.03f, 0, 0, 0, 0.00f, 1.00f, 0.08f, 0.00f); break;
	case Weather::Snow:   set(0.80f, 0, 0, 0.8f, 0.35f, 0.05f, 0.25f, 0.40f); break;
	}
	return a;
}

/** The weather of one day at one moment of it: showers come and go, a storm builds up and clears. */
static Air airOn(Weather w, float dayPart, double time)
{
	Air a = airOf(w);
	const float t = (float)std::fmod(time, 1000.0);
	const float shower = 0.76f + 0.24f * std::sin(t * 19.f) * std::sin(t * 7.3f + 1.f);
	a.rain *= shower;
	a.snowfall *= shower;
	a.cover = saturate(a.cover + 0.05f * std::sin(t * 11.f + 2.f));
	if (w == Weather::Storm)
	{
		const float force = smooth(0.30f, 0.46f, dayPart) * (1.f - smooth(0.62f, 0.74f, dayPart));
		const float build = smooth(0.12f, 0.42f, dayPart) * (1.f - smooth(0.66f, 0.80f, dayPart));
		const Air fair = airOf(Weather::Sunny);
		a.rain = force;
		a.hail = bump(0.42f, 0.50f, 0.60f, dayPart);
		a.cover = mix(fair.cover, 1.f, build);
		a.gloom = 0.92f * build;
		a.fog = 0.35f * force;
		a.wind = mix(0.3f, 1.f, build);
	}
	return a;
}

float Model::random()
{
	rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5;
	return (rng >> 8) / 16777216.f;
}

/**
 * The sun follows the clock as long as a day takes a comfortable time. When the calendar runs faster, days and nights
 * would flicker past, so the sun then keeps its own slow rhythm until the player slows down. It never jumps.
 */
void Model::moveClock(float part, float seconds, float speed, float daySeconds)
{
	auto wrap = [](float p) { return p - std::floor(p); };
	if (!settled) { shown = part; locked = true; }
	if (speed > 0.f && daySeconds / speed < 25.f)
	{
		shown = wrap(shown + seconds / CalmDay);
		locked = false;
		return;
	}
	if (!locked)
	{
		const float gap = wrap(part - shown), step = seconds * (1.f / CatchUp + speed / daySeconds);
		if (gap <= step || gap > 0.995f) locked = true; else shown = wrap(shown + step);
	}
	if (locked) shown = part;
}

void Model::ground(const Input& in, const Air& air, float days, float clock, float temperature)
{
	float rise, set;
	sunTimes(in.month, rise, set);
	const float sun = bump(rise, 12.5f, set, clock) * (1.f - air.gloom);
	if (air.rain > 0.05f) sinceRain = 0; else sinceRain += days;
	const float drying = (0.6f + 4.5f * sun + air.wind) * saturate(temperature / 18.f + 0.25f);
	wet = saturate(wet + days * (air.rain * 14.f + air.snowfall * 0.6f - drying));
	const float melted = std::min(snow, days * (saturate((temperature - 0.5f) / 12.f) * 2.4f + air.rain * 1.5f));
	snow = saturate(snow - melted + days * air.snowfall * 2.6f);
	if (air.hail > 0) snow = std::max(snow, std::min(0.3f, snow + days * air.hail * 5.f));
	wet = saturate(wet + melted * 1.5f);

	// Rime forms in a clear cold night and is gone a few hours after sunrise.
	const float cold = smooth(1.5f, -1.f, temperature) * (1.f - 0.6f * air.cover);
	const float target = cold * (clock > set + 2.f ? 1.f : 1.f - smooth(rise + 1.f, rise + 4.f, clock));
	rime = target > rime ? std::min(target, rime + days * 9.f) : std::max(target, rime - days * 8.f);

	const float summer = season(4.5f, 7.3f, 9.5f, in.month);
	const float parched = saturate((0.45f - in.moisture) / 0.4f) * mix(0.3f, 1.f, summer) + 0.25f * summer;
	dry += (saturate(parched) * (1.f - 0.6f * wet) - dry) * saturate(days * 0.9f);
}

void Model::light(float month)
{
	Look& l = now;
	l.toSun = sunDirection(month, l.hour);
	const float up = l.toSun.z;
	// The moon is always full and stands on the left ahead: a cool rim along the roofs.
	const float moonTurn = (300.f + 25.f * std::sin(l.hour / 24.f * 2.f * Pi)) * Degree;
	l.toMoon = { std::cos(moonTurn) * 0.69f, std::sin(moonTurn) * 0.69f, 0.72f };
	l.night = smooth(0.06f, -0.16f, up);
	l.golden = smooth(-0.05f, 0.08f, up) * (1.f - smooth(0.20f, 0.50f, up));
	const float gloom = l.air.gloom;
	l.sunLux = 10.f * (1.f - 0.8f * gloom) * smooth(-0.04f, 0.10f, up);
	l.moonLux = 0.55f * (1.f - 0.5f * gloom) * smooth(-0.04f, -0.16f, up);

	const float spring = season(2.f, 3.9f, 6.f, month), summer = season(4.8f, 6.8f, 9.f, month);
	const float autumn = season(8.f, 9.8f, 11.5f, month), winter = season(10.8f, 12.8f, 14.8f, month);
	// The atmosphere already reddens a low sun; this adds the honey of a model village.
	l.sunColour = mix(Vec{ 1.f, 0.93f, 0.80f }, Vec{ 1.f, 0.80f, 0.55f }, saturate(l.golden + 0.35f * autumn));
	l.sunColour = mix(l.sunColour, Vec{ 1.f, 0.95f, 0.90f }, 0.6f * winter);
	l.skyColour = mix(Vec{ 1.f, 1.f, 1.f }, Vec{ 0.86f, 0.92f, 1.f }, saturate(gloom + 0.6f * l.night));
	l.tint = { 1.f + 0.035f * autumn + 0.02f * summer - 0.035f * winter, 1.f + 0.015f * spring + 0.01f * summer, 1.f - 0.05f * autumn - 0.03f * summer + 0.045f * winter };

	// Light on a flat field: direct, then the sky. 18% grey in it becomes middle grey, but the eye does not adapt
	// fully, so rain and night stay darker than a sunny day.
	const float s = std::max(up, 0.f);
	const float field = l.sunLux * s * std::exp(-0.12f / (s + 0.05f)) + 1.7f * smooth(-0.18f, 0.5f, up) + l.moonLux * 0.7f + 0.05f;
	const float exact = std::log2(field / 3.77f), noon = 1.1f;
	l.exposure = noon + (exact - noon) * 0.82f + 0.4f * l.snow * (1.f - 0.5f * l.night);
	l.kelvin = 6650.f + 260.f * l.golden + 200.f * autumn - 250.f * winter - 500.f * l.night - 200.f * gloom;
	l.saturation = 1.12f + 0.06f * spring + 0.05f * autumn - 0.06f * winter - 0.14f * gloom - 0.08f * l.night;
	l.contrast = 1.05f + 0.02f * l.golden - 0.04f * l.air.fog;
}

void Model::advance(const Input& in, float seconds, float speed)
{
	seconds = std::min(std::max(seconds, 0.f), 0.1f);
	const long long day = (long long)std::floor(in.time);
	const float part = (float)(in.time - (double)day), month = in.month;
	if (day != seenDay)
	{
		if (seenDay >= 0) previous = day == seenDay + 1 ? today : -1;
		seenDay = day;
	}
	today = (int)in.today;
	const float days = seenTime < 0 || in.time < seenTime || in.time - seenTime > 0.75 ? 0.f : (float)(in.time - seenTime);
	seenTime = in.time;

	// Around midnight the weather is halfway between two days.
	Air goal = airOn(in.today, part, in.time);
	if (forcedWeather >= 0) goal = airOn((Weather)std::min(forcedWeather, (int)Weather::Snow), 0.52f, 0);
	else if (part > 0.86f) goal = mixAir(goal, airOn(in.tomorrow, 0.f, in.time), 0.5f * smooth(0.86f, 1.f, part));
	else if (part < 0.14f && previous >= 0) goal = mixAir(goal, airOn((Weather)previous, 1.f, in.time), 0.5f * (1.f - smooth(0.f, 0.14f, part)));

	const float clock = clockHour(month, part);
	const float temperature = in.temperature + 5.f * std::sin((clock - 9.f) / 24.f * 2.f * Pi) * (1.f - 0.6f * goal.cover);
	ground(in, goal, days, clock, temperature);

	moveClock(part, seconds, speed, in.daySeconds);
	now.hour = forcedHour >= 0 ? std::fmod(forcedHour, 24.f) : clockHour(month, shown);

	// Mist hangs above the ground and the water on quiet, damp mornings.
	float rise, set;
	sunTimes(month, rise, set);
	const float dawn = smooth(rise - 3.f, rise - 0.2f, now.hour) * (1.f - smooth(rise + 0.6f, rise + 3.f, now.hour));
	const float damp = saturate(0.2f + 0.7f * season(7.8f, 9.5f, 11.8f, month) + 0.4f * season(1.5f, 3.f, 5.f, month) + 0.5f * wet + (in.today == Weather::Frost ? 0.5f : 0.f));
	goal.mist = saturate(dawn * damp * saturate(1.f - 1.3f * goal.wind) + 0.25f * goal.fog);

	auto follow = [&](float& x, float y, float tau) { x = settled ? approach(x, y, seconds, tau) : y; };
	eachField(now.air, goal, [&](float& x, float y) { follow(x, y, 1.5f); });
	// In the heart of the winter there is always some snow, so that the season shows at a glance.
	follow(now.snow, std::max(snow, 0.42f * season(10.9f, 12.4f, 14.3f, month)), 1.5f);
	follow(now.wetness, wet, 1.f);
	follow(now.frost, rime, 1.f);
	follow(now.dryness, dry, 1.f);
	follow(now.autumn, saturate(in.autumn), 1.f);
	follow(now.leaf, saturate(in.leaf), 1.f);
	follow(now.temperature, temperature, 1.f);
	light(month);

	const float quiet = 1.f - saturate(now.air.rain * 3.f + now.air.snowfall * 3.f), day01 = 1.f - now.night;
	now.leaves = season(8.8f, 10.f, 11.4f, month) * mix(0.45f, 1.f, now.air.wind);
	now.petals = season(2.6f, 3.6f, 4.8f, month) * mix(0.5f, 1.f, now.air.wind) * (1.f - now.air.rain);
	now.motes = quiet * day01 * mix(0.25f, 1.f, now.golden) * season(3.5f, 6.5f, 10.f, month);
	now.fireflies = quiet * now.night * season(4.3f, 6.3f, 8.6f, month);
	now.shimmer = saturate((now.temperature - 32.f) / 6.f) * day01 * quiet * smooth(0.3f, 0.6f, now.toSun.z);
	const float drops = saturate(now.air.rain * 2.f + 0.9f * smooth(0.16f, 0.03f, sinceRain));
	now.rainbow = drops * (1.f - smooth(0.45f, 0.8f, now.air.gloom)) * smooth(0.02f, 0.12f, now.toSun.z);

	const float drift = (2.5f + 7.f * now.air.wind) * (speed <= 0.f ? 0.5f : 1.f + 0.08f * (speed - 1.f)) * seconds;
	now.cloudDrift.x += drift * 0.42f;
	now.cloudDrift.y += drift * 0.91f;

	// Lightning: at most two soft pulses every few seconds.
	strikeAge += seconds;
	if (now.air.rain > 0.5f && now.air.gloom > 0.75f)
	{
		nextStrike -= seconds;
		if (nextStrike <= 0)
		{
			nextStrike = 4.f + 6.f * random();
			const float away = random();
			strike = { 90.f + 350.f * away * away, 360.f * random() };
			strikeAge = 0;
			pending = true;
		}
	}
	const float pulse = std::exp(-strikeAge * 8.f) + (strikeAge > 0.4f ? 0.5f * std::exp(-(strikeAge - 0.4f) * 6.f) : 0.f);
	now.flash = flashes && pulse > 0.01f ? saturate(pulse) * (1.f - 0.6f * saturate(strike.metres / 450.f)) : 0.f;
	settled = true;
}

bool Model::takeStrike(Strike& out)
{
	if (!pending) return false;
	pending = false;
	out = strike;
	return true;
}

std::string Model::save() const
{
	std::ostringstream s;
	s << "1 " << wet << ' ' << snow << ' ' << rime << ' ' << dry << ' ' << sinceRain << ' ' << previous;
	return s.str();
}

void Model::load(const std::string& text)
{
	Model fresh;
	fresh.flashes = flashes; fresh.forcedWeather = forcedWeather; fresh.forcedHour = forcedHour;
	*this = fresh;
	std::istringstream s(text);
	int version = 0, before = -1;
	float a[5];
	if (s >> version >> a[0] >> a[1] >> a[2] >> a[3] >> a[4] >> before && version == 1)
	{
		wet = saturate(a[0]); snow = saturate(a[1]); rime = saturate(a[2]); dry = saturate(a[3]); sinceRain = std::max(a[4], 0.f);
		previous = before >= 0 && before <= (int)Weather::Snow ? before : -1;
	}
}
}
