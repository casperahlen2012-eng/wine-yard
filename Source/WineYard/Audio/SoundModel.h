// Decides what can be heard at this moment: how loud every layer of ambience is, which music plays, when a rooster
// crows and when somebody at work makes a stroke. Plain C++17 without Unreal types; AWYAudio plays the result and
// Tests/run_audio.sh checks it. Names are files in Art/Audio without extension; see Docs/AUDIO.md.
#pragma once
#include "Core/Crew.h"
#include <cstdint>
#include <functional>
#include <map>
#include <string>
#include <vector>

namespace snd
{
/** Loops that play everywhere, without a place. */
enum class Layer : uint8_t { Spring, Summer, Cicadas, Autumn, Winter, Night, NightCold, Wind, Rain, Storm, River, Sea, Winery, Ferment, Count };
const char* name(Layer l);

/** What the ear needs to know, filled in every frame. */
struct Scene
{
	float hour = 12, night = 0;                    // as shown by the sky
	float month = 2;                               // 0 is 1 January, 8.5 halfway September
	float temperature = 14;
	float rain = 0, hail = 0, snowfall = 0, wind = 0.25f;   // 0..1
	float water = 0;                               // part of the neighbourhood of the view that is water
	float height = 0.4f;                           // 0 the camera is close to the ground, 1 far above it
	bool inside = false;                           // in the winery
	bool paused = false;
	int fermenting = 0;                            // vats that bubble
	bool ownThunder = true;                        // false when the sky says when lightning strikes
	struct Person { int id; wy::Act act; bool working; float x, y; };
	std::vector<Person> people;                    // everybody with a tool in hand; not those on a tractor
	std::vector<wy::Spot> sheep, yards;            // where animals live
};

/** A sound that has to start now. */
struct Shot { std::string name; float gain = 1, pitch = 1; bool placed = false; float x = 0, y = 0; };

/** One music player. It stops where it is when the other one takes over. */
struct Deck
{
	std::string track;                             // empty while it is quiet
	int serial = 0;                                // rises with every new track
	float gain = 0;                                // 0 means pause
	float left = 0, rest = 4;                      // seconds of music, and of quiet before the next piece
	std::vector<std::string> recent;
};

class Model
{
public:
	/** The length of a piece in seconds, 0 when it does not exist. */
	std::function<float(const std::string&)> length;

	void advance(const Scene& scene, float seconds);
	float gain(Layer l) const { return layers[(int)l]; }
	std::vector<Shot> shots;                       // the caller plays and clears these
	Deck outdoors, indoors;
	/** For both decks: makes room for a sting. */
	float duck = 1;
	/** A short piece of music of its own: the other music makes room for it. */
	void sting(const std::string& track, float gain = 1);
	void thunder(float metres);
	/** After loading: no fades from the old world. */
	void reset() { settled = false; strokes.clear(); lastHour = -1; }

private:
	float layers[(int)Layer::Count] = {};
	bool settled = false;
	float lastHour = -1, stinging = 0;
	float nextOwl = 12, nextDog = 50, nextNightingale = 8, nextAnimal = 6, nextThunder = 5;
	struct Later { float wait; Shot shot; };
	std::vector<Later> later;
	std::map<int, float> strokes;                  // per person: seconds to the next stroke
	uint32_t rng = 4242;
	float random();
	float random(float lo, float hi) { return lo + (hi - lo) * random(); }
	void play(const std::string& name, float gain = 1, float wait = 0);
	void ambience(const Scene& s, float seconds);
	void surprises(const Scene& s, float seconds);
	void work(const Scene& s, float seconds);
	void music(const Scene& s, float seconds);
	void turn(Deck& deck, bool on, const std::vector<std::string>& pieces, float seconds);
};
}
