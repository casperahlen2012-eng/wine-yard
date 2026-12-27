// Rules of the vineyard game. Plain C++17 without Unreal types, so the whole
// economy can be compiled and tested on any machine (see Tests/).
// Units: metres, euros, litres, kilograms and calendar days (12 months of 30 days).
#pragma once
#include "Crew.h"
#include <cstdint>
#include <string>
#include <vector>

namespace wy
{
// ---- The world is a honeycomb. Every tile has one purpose.
constexpr int WorldRadius = 12;                    // hexagon rings around the house tile
constexpr int GridSize = WorldRadius * 2 + 1;
constexpr int TileCount = GridSize * GridSize;     // some of these fall outside the world, see Sim::valid
constexpr float HexRadius = 12.f;                  // centre to corner; two corners point along X, so x = 18 q
constexpr float FieldRadius = 9.2f;                // the part inside the path and the fence
constexpr int RowsPerField = 6;                    // vine rows run along X
constexpr float RowGap = 2.6f, VineGap = 2.f;
constexpr float RidgeHeight = 0.25f;               // the vines stand on a ridge of earth
constexpr int MaxLevel = 30;

// ---- The calendar follows a real French wine year. Day 0 is 1 January.
constexpr int MonthDays = 30;
constexpr int YearDays = MonthDays * 12;
constexpr float DaySeconds = 3.f;                  // real seconds per day at speed 1: a year is 18 minutes
constexpr int WeatherDays = 4;                     // the weather changes every four days
constexpr int StartDay = 60;                       // the game begins on 1 March

enum class Variety : uint8_t { Merlot, PinotNoir, Cabernet, Syrah, Chardonnay, Sauvignon, Mamie, Count };
enum class Soil : uint8_t { Clay, Limestone, Gravel, Count };
enum class Ground : uint8_t { Land, Water, Rock }; // what nature put there; only Land can be bought
enum class Kind : uint8_t { None, House, Field, Market, Bees, WaterTower, Sheep, WorkerHouse, Orchard, BarrelCellar, TractorBarn, TankHall, TastingRoom, Nursery, WindMachine, Chapel, Solar, Castle, Count };
enum class FieldState : uint8_t { Overgrown, Cleared, Tilled, Planted };
enum class Task : uint8_t { Clear, Till, Plant, Water, Fertilize, Weed, Prune, Spray, Harvest, Uproot, Press, Bottle, Count };
enum class Weather : uint8_t { Sunny, Cloudy, Rain, Storm, Frost, Heat, Snow };
enum class Upgrade : uint8_t { Tools, Tractor, Press, Bottling, House, Tanks, Barrels, Foreman, Count };
enum class Tone : uint8_t { Info, Good, Bad, Letter };
/** Red grapes ferment with their skins and are pressed afterwards. White grapes are pressed first. */
enum class Stage : uint8_t { Fermenting, ToPress, Resting, Ready, Barrel };

struct VarietyInfo { const char* name; bool red; float seedCost, cuttingCost, price, yieldKg; int ripeDay; Soil soil; float resist; int barrelMonths; int level; const char* blurb; };
struct KindInfo { const char* name; int level; float cost, upkeep; int limit; const char* blurb; };   // limit 0 means as many as you like
struct UpgradeInfo { const char* name; int maxLevel; float cost[5]; int unlock[5]; const char* levels[6]; const char* blurb; };
struct TaskInfo { const char* name; float seconds; float materialCost; };

const VarietyInfo& info(Variety v);
const KindInfo& info(Kind k);
const UpgradeInfo& info(Upgrade u);
const TaskInfo& info(Task t);
const char* name(Soil s);
const char* name(Weather w);
const char* name(Stage s);
const char* monthName(int month);                  // 0 is januari

struct Tile
{
	Ground ground = Ground::Land;
	Soil soil = Soil::Clay;
	bool owned = false;
	Kind kind = Kind::None;                        // an owned tile always has a kind
	int turn = 0;                                  // 0..5, steps of 60 degrees from +X towards +Y
	// The rest is for Kind::Field.
	FieldState state = FieldState::Overgrown;
	Variety variety = Variety::Merlot;
	float maturity = 0, age = 0;                   // maturity 0..1 sets the yield, age in years adds quality
	float moisture = 0.6f, fertility = 0.6f, weeds = 0, disease = 0, health = 1;
	float ripeness = 0, crop = 1;                  // 1 is ripe; crop is the part that survived frost and hail
	bool pruned = false, harvested = false;
	bool field() const { return owned && kind == Kind::Field; }
	bool planted() const { return field() && state == FieldState::Planted; }
};

struct Job                                         // what the work is for; who does it and how far it is, is in Sim::crew
{
	int id = 0;                                    // the same as Work::id
	Task task = Task::Clear;
	int tile = -1;                                 // -1 for work inside the winery
	int lot = -1;
	Variety variety = Variety::Merlot;
	bool cutting = false;
	float paid = 0;
};

struct GrapeLot { int id = 0; Variety variety{}; float kg = 0, quality = 0, age = 0; };
struct WineLot { int id = 0; Variety variety{}; int vintage = 1; float litres = 0, quality = 0, days = 0; Stage stage = Stage::Fermenting; };
struct BottleLot { int id = 0; Variety variety{}; int vintage = 1; int count = 0; float quality = 0, days = 0; bool old = false; };
struct Contract { int id = 0; std::string client; int variety = -1, count = 0, minQuality = 0, daysLeft = 0; float pricePer = 0; bool accepted = false; };
struct Note { Tone tone = Tone::Info; std::string title, text; float x = 0, y = 0; bool located = false; };
struct AutoRules { bool water = false, weed = false, prune = false, spray = false, fertilize = false, harvest = false, winery = false; };

class Sim
{
public:
	explicit Sim(uint32_t seed = 1);

	// ---- Actions. Each returns an empty string, or the reason (in Dutch) why it is not possible.
	std::string canOrder(Task t, int tile, Variety v = Variety::Merlot, bool cutting = false) const;
	std::string order(Task t, int tile, Variety v = Variety::Merlot, bool cutting = false);
	std::string cancel(int tile);
	std::string canPlace(Kind k, int tile) const;
	std::string place(Kind k, int tile, int turn = 0);   // buys the land and puts this tile on it
	std::string move(int from, int to, int turn = 0);            // any tile but the house may move to free land next to the estate
	std::string upgrade(Upgrade u);
	std::string hire(int candidate);
	std::string fire(int worker);
	std::string raise(int worker);
	std::string train(int worker, Task t);         // a course, which costs money
	void allow(int worker, Task t, bool allowed) { crew.allow(worker, (Act)(int)t, allowed); }
	// Inside the winery
	std::string startWine(int grapeLot);           // red goes to the vat, white to the press
	std::string pressWine(int wineLot);            // red, after fermenting on the skins
	std::string toBarrel(int wineLot);
	std::string bottle(int wineLot);
	// Selling
	std::string sellBottles(int lot, int count);
	std::string sellGrapes(int lot);
	std::string acceptContract(int id);
	std::string deliverContract(int id);
	std::string borrow(float amount);
	std::string repay(float amount);
	/** For letters, quests and events. */
	void reward(float euros, float xpGained, float reputationGained = 0);
	void addXp(float amount);

	void advance(float seconds);                   // game seconds, already multiplied by the speed

	// ---- Questions the screen asks
	static bool valid(int tile);
	static int index(int q, int r) { return (r + WorldRadius) * GridSize + q + WorldRadius; }
	static int qOf(int tile) { return tile % GridSize - WorldRadius; }
	static int rOf(int tile) { return tile / GridSize - WorldRadius; }
	static int tileAt(float x, float y);           // -1 outside the world
	static void centre(int tile, float& x, float& y);
	static void corner(int tile, int n, float& x, float& y);       // n 0..5, from +X towards +Y
	static int neighbour(int tile, int side);      // side 0..5 lies between corners n and n + 1; -1 outside the world
	static float rowHalfLength(int row);           // of a vine row, with its y from rowY
	static float rowY(int row) { return ((float)row - (RowsPerField - 1) * 0.5f) * RowGap; }
	static int vinesInRow(int row);
	static int vinesPerField();
	bool besideEstate(int tile) const;
	int count(Kind k) const;
	bool has(Kind k) const { return count(k) > 0; }
	int near(int tile, Kind k) const;              // how many of the six neighbours are of this kind
	float placeCost(Kind k) const;
	bool unlocked(Kind k) const { return level() >= info(k).level; }
	bool unlocked(Variety v) const { return level() >= info(v).level; }
	int level() const { return playerLevel; }
	int level(Upgrade u) const { return upgrades[(int)u]; }
	static float xpForLevel(int level);            // needed to go from this level to the next
	std::vector<std::string> unlocksAt(int level) const;

	int dayOfYear() const { return day % YearDays; }
	int month() const { return dayOfYear() / MonthDays; }
	int dayOfMonth() const { return dayOfYear() % MonthDays + 1; }
	int year() const { return day / YearDays + 1; }
	int season() const { return (month() + 10) % 12 / 3; }         // 0 spring from March, 1 summer, 2 autumn, 3 winter
	float yearTime() const { return (float)dayOfYear() + dayPart; }
	float leafAmount() const;                      // 0 bare vines, 1 full canopy
	float autumnAmount() const;                    // 0 green, 1 fully coloured
	/** What there is to do this month, in Dutch, for the calendar. */
	static const char* monthAdvice(int month);
	bool inSeason(Task t) const;
	/** The obvious job for a plain click on a field; Task::Count when there is nothing to do. */
	Task nextTask(int tile) const;

	float expectedQuality(const Tile& t) const;
	float expectedKg(int tile) const;
	float taskSeconds(Task t) const;               // for somebody with skill 1
	float progress(const Job& j) const;            // 0..1
	float bottlePrice(Variety v, float quality) const;
	float grapePrice(const GrapeLot& g) const;
	float stageDays(const WineLot& w) const;       // length of this stage; 0 when it waits for the player
	float upgradeCost(Upgrade u) const;            // 0 when at the top level
	float seedPrice(Variety v, bool cutting) const;
	float loanLimit() const;
	float monthlyCosts() const;
	float tankCapacity() const;
	float tankUsed() const;
	float barrelCapacity() const;
	float barrelUsed() const;
	int workerLimit() const;
	bool usesTractor(Task t) const;
	const Job* jobForTile(int tile) const;
	const Job* jobById(int id) const;

	std::string save() const;
	bool load(const std::string& text);

	// ---- State. Read it freely; change it only through the actions above.
	float money = 200, loan = 0, reputation = 5, xp = 0;
	int playerLevel = 1;
	int day = StartDay;
	float dayPart = 0;
	std::vector<Tile> tiles;
	Crew crew;                                     // people and tractors; people[0] is the player
	std::vector<Job> jobs;
	std::vector<GrapeLot> grapes;
	std::vector<WineLot> wines;
	std::vector<BottleLot> bottles;
	std::vector<Contract> contracts;
	std::vector<int> upgrades;
	std::vector<float> marketIndex, demand;
	std::vector<Weather> forecast;                 // [0] is now, each entry lasts WeatherDays
	float temperature = 9;
	AutoRules rules;
	float earned = 0, bestQuality = 0;
	int bottlesSold = 0, harvests = 0, pressed = 0, bottled = 0, visitors = 0, contractsDone = 0;

	std::vector<Note> notes;                       // UWYGame reads and clears these
	uint32_t revision = 0;                         // rises when a tile changes visibly

private:
	uint32_t rng = 1;
	int nextId = 1;
	float random();
	float random(float lo, float hi) { return lo + (hi - lo) * random(); }
	int pick(int n) { int i = (int)(random() * n); return i >= n ? n - 1 : i; }
	void say(Tone t, const std::string& title, const std::string& text);
	void sayAt(Tone t, const std::string& title, const std::string& text, int tile);
	void makeWorld();
	void newDay();
	void newMonth();
	void growField(int i, Weather w);
	Weather weatherFor(int dayNumber);
	void changeWeather();
	void rollContract();
	void runRules();
	void runWinery();
	void tellCrew();                               // after a change of land, buildings or tractors
	void finish(const Job& job);
	void pressNow(int grapeLot, int wineLot);
	void bottleNow(int lot);
	void addBottles(Variety v, int vintage, int count, float quality, bool old);
	void addJob(Task t, int tile, int lot, float paid, Variety v = Variety::Merlot, bool cutting = false);
	bool lotBusy(int lot) const;
	void earn(float amount) { money += amount; earned += amount; }
	template <class A> void io(A& a);
};
}
