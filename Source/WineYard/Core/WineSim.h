// Rules of the vineyard game. Plain C++17 without Unreal types, so the whole
// economy can be compiled and tested on any machine (see Tests/).
// Units: metres, euros, litres, kilograms and game days.
#pragma once
#include <cstdint>
#include <string>
#include <vector>

namespace wy
{
constexpr int GridTiles = 6;                       // the world is 6 x 6 tiles
constexpr int PlotsPerTile = 5;                    // each tile holds 5 x 5 plots
constexpr int GridPlots = GridTiles * PlotsPerTile;
constexpr float TileSize = 100.f;
constexpr float PlotSize = 20.f;
constexpr float PlotInner = 8.2f;                  // half size of the planted part
constexpr float WorldHalf = GridTiles * TileSize * 0.5f;
constexpr int RowsPerPlot = 8;
constexpr int VinesPerRow = 14;
constexpr int VinesPerPlot = RowsPerPlot * VinesPerRow;
constexpr int SeasonDays = 12;
constexpr int YearDays = SeasonDays * 4;
constexpr float DaySeconds = 40.f;                 // real seconds per day at speed 1
constexpr int Machine = -2;                        // Job.worker of work that needs nobody

enum class Variety : uint8_t { Merlot, PinotNoir, Cabernet, Syrah, Chardonnay, Sauvignon, Mamie, Count };
enum class Soil : uint8_t { Clay, Limestone, Gravel, Count };
enum class PlotState : uint8_t { Overgrown, Cleared, Tilled, Planted, Blocked };
enum class Task : uint8_t { Clear, Till, Plant, Water, Fertilize, Weed, Prune, Spray, Harvest, Uproot, Press, Bottle, Count };
enum class Weather : uint8_t { Sunny, Cloudy, Rain, Storm, Frost, Heat, Snow };
enum class Building : uint8_t { TankHall, BarrelCellar, WorkerHouse, WaterTower, TastingRoom, Nursery, Bees, Sheep, WeatherStation, FrostGuard, Solar, Count };
enum class Upgrade : uint8_t { Tools, Tractor, Press, Bottling, House, Tanks, Barrels, Foreman, Irrigation, Count };
enum class Tone : uint8_t { Info, Good, Bad, Letter };

struct VarietyInfo { const char* name; bool red; float seedCost; float cuttingCost; float price; float yieldKg; int ripeDay; Soil soil; float resist; float ageCap; const char* blurb; };
struct BuildingInfo { const char* name; float cost; float upkeep; float x, y, halfX, halfY; const char* blurb; };
struct UpgradeInfo { const char* name; int maxLevel; float cost[5]; const char* levels[6]; const char* blurb; };
struct TaskInfo { const char* name; float seconds; float materialCost; };

const VarietyInfo& info(Variety v);
const BuildingInfo& info(Building b);
const UpgradeInfo& info(Upgrade u);
const TaskInfo& info(Task t);
const char* name(Soil s);
const char* name(Weather w);

/// Gentle hills. The Blender terrain uses the same formula (Art/Blender/terrain.py).
float terrainHeight(float x, float y);

struct Plot
{
	PlotState state = PlotState::Overgrown;
	Variety variety = Variety::Merlot;
	Soil soil = Soil::Clay;
	float maturity = 0, age = 0;                   // maturity 0..1 sets the yield, age in years adds quality
	float moisture = 0.5f, fertility = 0.6f, weeds = 0, disease = 0, health = 1;
	float ripeness = 0, crop = 1;                  // crop is the part that survived frost and hail
	bool pruned = false, harvested = false, drip = false;
	bool planted() const { return state == PlotState::Planted; }
};

struct Worker
{
	std::string name;
	int id = 0;                                    // stays the same while others come and go; the player is 0
	float skill = 1, wage = 0;
	int look = 0;
	Task specialty = Task::Harvest;
	bool self = false;
	float x = 30, y = 0, heading = 0;
	int job = -1;                                  // id of the job in hand
	bool working = false, moving = false;
	std::vector<float> path;                       // x, y pairs still to walk
	float practice[(int)Task::Count] = {};         // 0..1 for each task, grows by doing it
	float mood = 0.6f;                             // 0..1; a happy worker is faster, a miserable one leaves
	uint32_t barred = 0;                           // one bit for each task the player does not want this worker to do
	float asks = 0;                                // the wage this worker asks for, 0 when content
	int askedDays = 0, daysHere = 0, restDays = 0; // restDays: days until the next training is possible
	int vehicle = -1;                              // index in Sim.vehicles, from the moment it is claimed
	bool riding = false, carrying = false;         // carrying: a full crate on the way to the barn
	int lane = 0, side = -1;                       // where the work in a plot starts
	float workTime = 0;                            // seconds spent on the job in hand
	bool stooping = false;                         // working: standing at a vine or patch, not walking on
};

struct Vehicle { float x = 0, y = 0, heading = 0; bool taken = false, driverless = false; };

/// Where somebody is while working a plot: metres from its centre. Used by the rules, so the screen can simply follow.
struct WorkPose { float x = 0, y = 0, heading = 0; bool still = false; };
WorkPose workPose(Task t, bool tractor, bool vines, int lane, int side, float seconds, float pace);

struct Job
{
	int id = 0;
	Task task = Task::Clear;
	int plot = -1;                                 // plot index, or -1 for work in the winery
	int lot = -1;                                  // id of the grapes or wine worked on
	Variety variety = Variety::Merlot;
	bool cutting = false;
	float progress = 0;
	int worker = -1;
	float paid = 0;
};

struct GrapeLot { int id = 0; Variety variety{}; float kg = 0, quality = 0, age = 0; };
struct WineLot { int id = 0; Variety variety{}; int vintage = 1; float litres = 0, quality = 0, days = 0; bool fermenting = true, barrel = false; float gained = 0; };
struct BottleLot { int id = 0; Variety variety{}; int vintage = 1; int count = 0; float quality = 0; float gained = 0; bool old = false; };

struct Contract
{
	int id = 0;
	std::string client;
	int variety = -1;                              // -1 accepts every variety
	int count = 0, minQuality = 0, daysLeft = 0;
	float pricePer = 0;
	bool accepted = false;
};

struct Note { Tone tone = Tone::Info; std::string title, text; float x = 0, y = 0; bool located = false; };
struct Goal { const char* title; const char* text; float reward; };

struct AutoRules { bool water = false, weed = false, prune = false, spray = false, fertilize = false, harvest = false, winery = false, bottle = false; };

class Sim
{
public:
	explicit Sim(uint32_t seed = 1);

	// Player actions. Each returns an empty string, or the reason (in Dutch) why it is not possible.
	std::string canOrder(Task t, int plot, Variety v = Variety::Merlot, bool cutting = false) const;
	std::string order(Task t, int plot, Variety v = Variety::Merlot, bool cutting = false);
	std::string orderPress(int lot);
	std::string orderBottle(int wineLot);
	std::string moveToBarrel(int wineLot);
	std::string cancel(int plot);
	std::string buyTile(int tx, int ty);
	std::string buyDrip(int plot);
	std::string build(Building b);
	std::string upgrade(Upgrade u);
	std::string hire(int candidate);
	std::string fire(int worker);
	std::string raise(int worker);                 // pays what was asked, or 10% more
	std::string train(int worker, Task t);
	std::string allowTask(int worker, Task t, bool allowed);
	std::string sellBottles(int lot, int count);
	std::string sellGrapes(int lot);
	std::string acceptContract(int id);
	std::string deliverContract(int id);
	std::string borrow(float amount);
	std::string repay(float amount);

	void advance(float seconds);                   // game seconds, already multiplied by the speed

	// Questions the screen asks.
	bool owned(int tx, int ty) const;
	bool canBuyTile(int tx, int ty) const;
	float tilePrice() const;
	int ownedTiles() const;
	bool plotOwned(int plot) const;
	static int plotAt(float x, float y);           // -1 outside the world
	static void plotCentre(int plot, float& x, float& y);
	int season() const { return dayOfYear() / SeasonDays; }
	int dayOfYear() const { return day % YearDays; }
	int year() const { return day / YearDays + 1; }
	float yearTime() const { return (float)dayOfYear() + dayPart; }
	float leafAmount() const;                      // 0 bare vines, 1 full canopy
	float autumnAmount() const;                    // 0 green, 1 fully coloured
	float expectedQuality(const Plot& p) const;
	float expectedKg(const Plot& p) const;
	float taskSeconds(Task t, const Worker& w) const;
	float bottlePrice(Variety v, float quality) const;
	float grapePrice(const GrapeLot& g) const;
	float upgradeCost(Upgrade u) const;            // 0 when at the top level
	float seedPrice(Variety v, bool cutting) const;
	float loanLimit() const;
	float dailyCosts() const;
	float tankCapacity() const;
	float tankUsed() const;
	float barrelCapacity() const;
	float barrelUsed() const;
	int workerLimit() const;
	bool usesTractor(Task t) const;
	float fairWage(const Worker& w) const;
	float trainingCost(const Worker& w, Task t) const;
	/// The way over the lanes, around buildings and never through the vines. Pairs of x, y; ends at the target.
	std::vector<float> findPath(float x, float y, float tx, float ty, bool other = false) const;
	bool open(float x, float y) const;             // free ground for a shortcut
	const Job* jobForPlot(int plot) const;
	const Job* jobById(int id) const;
	const Goal* goal() const;
	static int goalCount();
	bool has(Building b) const { return buildings[(int)b]; }
	int level(Upgrade u) const { return upgrades[(int)u]; }

	std::string save() const;
	bool load(const std::string& text);

	// State. Read it freely; change it only through the actions above.
	float money = 200, loan = 0, reputation = 5;
	int day = 0;
	float dayPart = 0.25f;
	std::vector<Plot> plots;
	std::vector<uint8_t> tiles;
	std::vector<Worker> workers;
	std::vector<Worker> candidates;
	std::vector<Vehicle> vehicles;                 // working tractors
	Worker robot;                                  // drives the self-driving tractor; not in workers
	std::vector<int> sprinkled;                    // plots the sprinklers watered this morning
	std::vector<Job> jobs;
	std::vector<GrapeLot> grapes;
	std::vector<WineLot> wines;
	std::vector<BottleLot> bottles;
	std::vector<Contract> contracts;
	std::vector<int> buildings, upgrades;
	std::vector<float> marketIndex, demand;
	std::vector<Weather> forecast;                 // [0] is today
	float temperature = 14;
	AutoRules rules;
	int goalIndex = 0, medals = 0;
	float earned = 0, bestQuality = 0;
	int bottlesSold = 0, harvests = 0, pressed = 0, bottled = 0, visitors = 0, contractsDone = 0;
	float cash30[YearDays] = {};                   // money at the end of each day this year

	std::vector<Note> notes;                       // the screen reads and clears these
	uint32_t plotRevision = 0;                     // rises when a plot changes visibly

private:
	uint32_t rng = 1;
	int nextId = 1;
	float random();
	float random(float lo, float hi) { return lo + (hi - lo) * random(); }
	int pick(int n) { int i = (int)(random() * n); return i >= n ? n - 1 : i; }
	void say(Tone t, const std::string& title, const std::string& text);
	void sayAt(Tone t, const std::string& title, const std::string& text, int plot);
	void newDay();
	void growPlot(int i, Weather w);
	void rollWeather();
	Weather weatherFor(int dayNumber);
	void rollCandidates();
	void rollContracts();
	void competition();
	void runRules();
	void runWinery();
	void checkGoals();
	void assignJobs();
	void assign(Worker& w, int index);
	void start(Worker& w, Job& job, int index);
	void enterPlot(Worker& w, const Job& job);
	void letGo(Worker& w);
	void step(Worker& w, int index, float dt);
	void runMachines(float dt);
	void parkVehicles();
	void irrigate();
	void crewDay();
	void moveWorker(Worker& w, float seconds);
	void route(Worker& w, float tx, float ty);
	bool walkable(float x, float y) const;
	void finish(Job job, Worker& w);
	void pressLot(int lot);
	void bottleLot(int lot);
	void addBottles(Variety v, int vintage, int count, float quality, bool old);
	void addJob(Task t, int plot, int lot, float paid, Variety v = Variety::Merlot, bool cutting = false);
	void earn(float amount) { money += amount; earned += amount; }
	template <class A> void io(A& a);
};
}
