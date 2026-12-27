// What the sky, the light and the ground look like at this moment. Plain C++17 without Unreal types: AWYSky passes in
// the date and the weather from the rules and draws the numbers that come out. Tests/sky_test.cpp checks it.
// The look is a warm miniature world, so the light is friendlier than real light. Full sun is 10 lux.
#pragma once
#include <cstdint>
#include <string>

namespace sky
{
struct Vec { float x = 0, y = 0, z = 0; };

/** In the same order as wy::Weather. */
enum class Weather : uint8_t { Sunny, Cloudy, Rain, Storm, Frost, Heat, Snow };

/** What the rules say. */
struct Input
{
	double time = 0;               // days since the start of the game, with the part of the day as fraction
	float month = 0;               // 0 is 1 January, 8.5 is halfway September, up to 12
	Weather today = Weather::Sunny, tomorrow = Weather::Sunny;
	float temperature = 14;
	float moisture = 0.5f;         // average of the player's fields
	float autumn = 0, leaf = 1;    // state of the vines
	float daySeconds = 40;         // real seconds that a day takes at speed 1
};

/** The state of the air. Every weather type has one of these, and days blend into each other. */
struct Air
{
	float cover = 0.25f;           // part of the sky with clouds
	float rain = 0, hail = 0, snowfall = 0;
	float fog = 0;                 // everywhere
	float mist = 0;                // low above the ground
	float haze = 0.3f;             // golden dust in the distance
	float wind = 0.25f;
	float gloom = 0;               // how much light the clouds take away
};

struct Look
{
	Air air;
	float hour = 8;                // the hour that is shown, 0..24
	Vec toSun, toMoon;             // unit vectors in the world of the game
	float sunLux = 10, moonLux = 0;
	Vec sunColour{ 1, 1, 1 }, skyColour{ 1, 1, 1 };
	float night = 0;               // 0 day, 1 dark
	float golden = 0;              // 1 when the sun is just above the horizon
	float wetness = 0, snow = 0, frost = 0, dryness = 0, autumn = 0, leaf = 0;
	float leaves = 0, petals = 0, motes = 0, fireflies = 0;    // what floats through the air
	float shimmer = 0, rainbow = 0;
	float flash = 0;               // lightning, 0..1
	float exposure = 1;            // EV100
	float kelvin = 6500;           // white balance; higher is warmer
	float saturation = 1.1f, contrast = 1.05f;
	Vec tint{ 1, 1, 1 };           // colour of the season over the whole picture
	float temperature = 14;        // degrees, with the time of day
	Vec cloudDrift;                // metres since the start
};

struct Strike { float metres = 0, bearing = 0; };

/** Times of sunrise and sunset in hours. */
void sunTimes(float month, float& rise, float& set);
/** The hour shown for a part of the day. Nights pass quicker than days. */
float clockHour(float month, float dayPart);
Vec sunDirection(float month, float hour);

class Model
{
public:
	/** Call every frame. seconds is real time, speed is the speed of the game (0 is paused). */
	void advance(const Input& in, float seconds, float speed);
	/** A game was started or loaded. An empty text gives a fresh start. */
	void load(const std::string& text);
	std::string save() const;
	const Look& look() const { return now; }
	/** True once for every lightning strike. */
	bool takeStrike(Strike& out);
	/** Turn off for players who are sensitive to flashing light. */
	bool flashes = true;
	/** For pictures and tuning: -1 follows the rules. */
	int forcedWeather = -1;
	float forcedHour = -1;

private:
	Look now;
	float wet = 0, snow = 0, rime = 0, dry = 0.2f, sinceRain = 1;
	int previous = -1, today = 0;
	long long seenDay = -1;
	double seenTime = -1;
	bool locked = true, settled = false;
	float shown = 0.3f;            // part of the day that is shown
	float nextStrike = 4, strikeAge = 9;
	bool pending = false;
	Strike strike;
	uint32_t rng = 77;
	float random();
	void moveClock(float part, float seconds, float speed, float daySeconds);
	void ground(const Input& in, const Air& air, float days, float clock, float temperature);
	void light(float month);
};
}
