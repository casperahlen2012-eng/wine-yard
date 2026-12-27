// Workers and tractors in the world of hexagons: who does which job, how they get there, and how they feel about it.
// Plain C++17. The Sim holds one Crew, puts jobs in it and reads what was finished; the Crew knows nothing of money or grapes.
//
//   crew.setLand(tiles);                          after every purchase
//   int id = crew.add({Act::Harvest, q, r, ...});  a job
//   crew.advance(dt);                             then look in crew.finished and clear it
//   crew.newDay(comfort, inDebt);                 then look in crew.events and clear it
#pragma once
#include <cmath>
#include <cstdint>
#include <string>
#include <vector>

namespace wy
{
/// Same order as Task, so (Act)(int)task is enough.
enum class Act : uint8_t { Clear, Till, Plant, Water, Fertilize, Weed, Prune, Spray, Harvest, Uproot, Press, Bottle, Count };

struct Spot { float x = 0, y = 0; };

// The hexagons: corners on +X and -X, 24 m from corner to corner.
namespace hex
{
constexpr float Radius = 12.f, Apothem = 10.3923f;
inline Spot centre(int q, int r) { return {18.f * (float)q, 2.f * Apothem * ((float)r + 0.5f * (float)q)}; }
inline Spot corner(int q, int r, int i) { const Spot c = centre(q, r); const float a = 1.0471976f * (float)i; return {c.x + Radius * std::cos(a), c.y + Radius * std::sin(a)}; }
/// Halfway edge i, which lies between corners i and i + 1. Fences are open here.
inline Spot gate(int q, int r, int i) { const Spot a = corner(q, r, i), b = corner(q, r, i + 1); return {(a.x + b.x) * 0.5f, (a.y + b.y) * 0.5f}; }
void at(float x, float y, int& q, int& r);
/// Metres to the nearest edge of the tile around this point.
float depth(float x, float y);
}

struct Hired                                       // somebody who works on the estate, or would like to
{
	int id = 0;                                    // stays the same while others come and go; the player is 0
	std::string name;
	float skill = 1, wage = 0;
	int look = 0;
	Act specialty = Act::Harvest;
	float practice[(int)Act::Count] = {};          // 0..1 for each kind of work, grows by doing it
	float mood = 0.6f;                             // 0..1; a happy worker is faster, a miserable one leaves
	uint32_t barred = 0;                           // one bit for each kind of work the player does not want from this one
	float asks = 0;                                // the wage asked for, 0 when content
	int askedDays = 0, daysHere = 0, restDays = 0; // restDays: days until the next course is possible
	float x = 0, y = 0, heading = 0;
	int job = -1;                                  // id of the job in hand
	bool working = false, moving = false;
	bool still = false;                            // working: standing at a plant, not walking on
	bool carrying = false;                         // a full crate on the way to the winery
	bool riding = false;
	int vehicle = -1;                              // index in vehicles, from the moment it is claimed
	int track = 0, side = -1;                      // where the work in a field starts
	float workTime = 0;
	std::vector<float> path;                       // x, y pairs still to walk
	bool player() const { return id == 0; }
	bool robot() const { return id < 0; }
};

struct Vehicle { float x = 0, y = 0, heading = 0; bool taken = false, driverless = false; };

struct Work
{
	Act act = Act::Clear;
	int q = 0, r = 0;                              // the tile
	float seconds = 10;                            // for somebody with skill 1
	bool tractor = false;                          // needs a tractor
	bool vines = false;                            // there are vines on the ridges
	bool machine = false;                          // a machine does it alone, one at a time for each kind
	bool urgent = false;
	int id = 0;
	float progress = 0;
	int worker = -1;                               // index in people, or Crew::Alone
};

struct CrewEvent
{
	enum Type : uint8_t { AsksRaise, Unhappy, Left } type = AsksRaise;
	std::string name;
	float wage = 0, asks = 0;
	std::string title() const;                     // Dutch, ready for a Note
	std::string text() const;
};

/// A tile with a building. turn counts sixths of a circle; at 0 the front looks along -X, towards the camera.
struct Place
{
	int q = 0, r = 0, turn = 0;
	bool exists = false;
	Spot front(float out, float aside = 0) const;
	float facing() const;                          // the direction the front looks in
};

class Crew
{
public:
	static constexpr int Alone = -2;               // Work.worker of a machine or the self-driving tractor

	Crew();

	struct Land { int q, r; bool field; };
	void setLand(const std::vector<Land>& owned);  // people walk over the edges of these tiles
	/// Two spots on the edges that are joined by a bridge.
	void addBridge(Spot a, Spot b);
	Place home, garage;                            // the winery, and the tractor barn once it is there

	// Jobs
	int add(Work w);                               // gives the id
	bool cancel(int id);
	const Work* find(int id) const;
	const Work* workOn(int q, int r) const;
	std::vector<Work> jobs;
	std::vector<Work> finished;                    // the Sim reads and clears these

	// Staff. The Sim checks the money and the level.
	bool hire(int candidate);
	bool fire(int person);                         // never the player
	void raise(int person);                        // pays what was asked, or 10% more
	bool canTrain(int person, Act a) const;
	void train(int person, Act a, int restDays);
	void allow(int person, Act a, bool allowed);
	float fairWage(const Hired& w) const;
	float trainingCost(const Hired& w, Act a) const;
	float speedOf(const Hired& w, Act a) const;    // 1 is somebody ordinary
	float wages() const;                           // a month
	template <class Random> void rollCandidates(int count, float reputation, Random random);
	std::vector<Hired> people;                     // [0] is the player
	std::vector<Hired> candidates;

	// Tractors
	void setVehicles(int count, bool driverless);  // driverless: the last one drives itself
	std::vector<Vehicle> vehicles;
	Hired robot;                                   // drives the last tractor when it is driverless

	void advance(float dt);                        // dt at most about half a second
	/// comfort: 0..1 for housing and good tools.
	void newDay(float comfort, bool inDebt);
	std::vector<CrewEvent> events;                 // the Sim turns these into notes and clears them

	std::vector<float> findPath(float x, float y, float tx, float ty) const;
	Spot farthest(Spot from) const;                // the corner of the land where strangers arrive

	template <class A> void io(A& a);              // saving and loading; call setLand afterwards

private:
	struct Node { Spot at; int next[8]; int count = 0; };
	std::vector<Node> nodes;
	std::vector<Land> land;
	int nextId = 1;

	const Land* landAt(int q, int r) const;
	int nodeAt(Spot s);
	void join(int a, int b);
	void letGo(Hired& w);
	void assign(Hired& w, int index);
	void start(Hired& w, Work& job, int index);
	void enter(Hired& w, const Work& job);
	void go(Hired& w, float x, float y);
	void walk(Hired& w, float dt);
	void step(Hired& w, int index, float dt);
	void finish(size_t job);
	Spot parking(int vehicle) const;
	static std::string randomName(int first, int last);
};

/// Where somebody is after so many seconds of work in a field: metres from the middle of the tile.
struct FieldPose { float x = 0, y = 0, heading = 0; bool still = false; };
FieldPose fieldPose(Act a, bool tractor, bool straddles, bool vines, int track, int side, float seconds, float pace);

// ---------------------------------------------------------------- templates

template <class Random> void Crew::rollCandidates(int count, float reputation, Random random)
{
	candidates.clear();
	auto between = [&](float lo, float hi) { return lo + (hi - lo) * random(); };
	auto pick = [&](int n) { const int i = (int)(random() * (float)n); return i >= n ? n - 1 : i; };
	for (int i = 0; i < count; i++)
	{
		Hired w;
		w.id = nextId++;
		const int first = pick(16), last = pick(10);
		w.name = randomName(first, last);
		w.skill = std::round(between(0.65f, 1.15f + reputation / 120.f) * 20.f) / 20.f;
		w.look = 1 + pick(12);
		w.specialty = (Act)pick((int)Act::Uproot);
		w.practice[(int)w.specialty] = std::round(between(0.05f, 0.4f) * 20.f) / 20.f;
		w.wage = std::round(fairWage(w) * between(0.9f, 1.1f));
		candidates.push_back(w);
	}
}

template <class A> void Crew::io(A& a)
{
	auto list = [&](auto& v, auto each)
	{
		const size_t n = a.size(v.size());
		if (A::reading) { v.clear(); v.resize(n); }
		for (auto& e : v) { if (!a.ok) return; each(e); }
	};
	auto person = [&](Hired& w)
	{
		a(w.id); a(w.name); a(w.skill); a(w.wage); a(w.look); a.enumeration(w.specialty);
		for (float& p : w.practice) a(p);
		a(w.mood); a(w.barred); a(w.asks); a(w.askedDays); a(w.daysHere); a(w.restDays); a(w.x); a(w.y); a(w.heading); a(w.job);
		a(w.working); a(w.moving); a(w.still); a(w.carrying); a(w.riding); a(w.vehicle); a(w.track); a(w.side); a(w.workTime);
		list(w.path, [&](float& f) { a(f); });
	};
	a(nextId);
	list(people, person);
	list(candidates, person);
	person(robot);
	list(vehicles, [&](Vehicle& v) { a(v.x); a(v.y); a(v.heading); a(v.taken); a(v.driverless); });
	list(jobs, [&](Work& w) { a.enumeration(w.act); a(w.q); a(w.r); a(w.seconds); a(w.tractor); a(w.vines); a(w.machine); a(w.urgent); a(w.id); a(w.progress); a(w.worker); });
	for (Place* p : {&home, &garage}) { a(p->q); a(p->r); a(p->turn); a(p->exists); }
	if (!A::reading) return;
	// Never trust an index from a file.
	const int tractors = (int)vehicles.size();
	auto check = [&](Hired& w)
	{
		if (w.vehicle < -1 || w.vehicle >= tractors || (w.riding && w.vehicle < 0) || w.path.size() % 2 || (int)w.specialty >= (int)Act::Count) a.ok = false;
	};
	for (Hired& w : people) check(w);
	for (Hired& w : candidates) check(w);
	check(robot);
	for (const Work& w : jobs) if ((int)w.act >= (int)Act::Count || w.worker < Alone || w.worker >= (int)people.size()) a.ok = false;
	if (people.empty() || people[0].id != 0) a.ok = false;
}
}
