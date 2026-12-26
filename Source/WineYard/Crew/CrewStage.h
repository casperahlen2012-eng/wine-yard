// Decides how everybody who moves on the estate looks at this moment: which clip, which tool, how fast.
// Plain C++ like the rules, so Tests/run_crew.sh can check it. AWYCrew shows the result in Unreal.
// The rules own where workers and tractors are. Visitors and animals live only here.
#pragma once
#include "Core/WineSim.h"
#include <map>

namespace wy
{
enum class Clip : uint8_t
{
	Idle, IdleLook, Walk, Run, WalkCarry, Prune, PickGrapes, Hoe, Plant, WaterCan, SprayWalk, Scatter, Scythe, Uproot,
	CrankPress, BottleTable, Drive, Talk, TasteWine, Wave, WipeSweat, Graze, Rest, Count
};
struct ClipInfo { const char* name; float speed; };     // speed: metres per second at rate 1, 0 when standing
const ClipInfo& info(Clip c);

enum class Tool : uint8_t { None, Secateurs, Hoe, Scythe, Spade, WateringCan, Sprayer, SeedBag, Crate, Count };
enum class Kind : uint8_t { Worker, Visitor, Sheep, Lamb, Hen, Rooster, Dog, Cat, Count };
enum class Implement : uint8_t { None, Mulcher, Plough, Spreader, Sprayer, Count };

struct Figure
{
	Kind kind = Kind::Worker;
	int key = 0;                                   // stays the same for as long as this figure exists
	int look = 0;
	int worker = -1;                               // index in Sim.workers
	float x = 0, y = 0, heading = 0, scale = 1;
	Clip clip = Clip::Idle;
	float rate = 1;                                // playing speed; 0 while the game is paused
	Tool tool = Tool::None;
	int vehicle = -1;                              // sits on this tractor
};
struct Machinery
{
	float x = 0, y = 0, heading = 0;
	float speed = 0, steer = 0, rolled = 0;        // m/s, radians, metres driven (turns the wheels)
	int level = 1;                                 // 1 grandmother's tractor, 2 modern, 3 self-driving
	Implement implement = Implement::None;
	bool working = false, running = false;         // implement lowered; engine on
};
struct Crate { float x = 0, y = 0, heading = 0; };
struct Jet                                         // water or mist in the air
{
	enum Type : uint8_t { Can, Mist, Boom, Sprinkler } type = Can;
	float x = 0, y = 0, heading = 0;
};

class CrewStage
{
public:
	/// real: seconds on the clock, speed: the speed of the game (0 is paused).
	void update(const Sim& sim, float real, float speed);
	void reset();                                  // after loading: everybody stands where they belong at once

	std::vector<Figure> figures;
	std::vector<Machinery> machines;               // one for each of Sim.vehicles
	std::vector<Crate> crates;
	std::vector<Jet> jets;

private:
	struct Mover                                   // a visitor or animal
	{
		Figure f;
		std::vector<float> path;
		float wait = 0;
		int step = 0, plot = -1;
	};
	std::map<int, Figure> people;                  // by Worker.id
	std::vector<Mover> visitors, sheep, yard;
	struct Pile { Crate c; float left; int job; };
	std::vector<Pile> piles;
	float clock = 0;
	int seenDay = -1, guestsToday = 0, nextKey = 1000;
	uint32_t rng = 77;

	float random();
	float random(float a, float b) { return a + (b - a) * random(); }
	void showWorkers(const Sim& sim, float real, float speed);
	void showMachines(const Sim& sim, float real, float speed);
	void showCrates(const Sim& sim, float game);
	void showJets(const Sim& sim, float speed);
	void runVisitors(const Sim& sim, float game);
	void runSheep(const Sim& sim, float game);
	void runYard(const Sim& sim, float game);
	bool walk(Mover& m, float game, float pace, Clip slow, Clip fast);
	void placeYard();
};
}
