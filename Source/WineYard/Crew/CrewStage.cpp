#include "Crew/CrewStage.h"
#include <algorithm>
#include <cmath>

namespace wy
{
static constexpr float Pi = 3.14159265f;

const ClipInfo& info(Clip c)
{
	static const ClipInfo clips[] = {
		{"Idle", 0}, {"IdleLook", 0}, {"Walk", 1.3f}, {"Run", 3.2f}, {"WalkCarry", 1.1f}, {"Prune", 0}, {"PickGrapes", 0}, {"Hoe", 0}, {"Plant", 0},
		{"WaterCan", 0}, {"SprayWalk", 0.8f}, {"Scatter", 0}, {"Scythe", 0}, {"Uproot", 0}, {"CrankPress", 0}, {"BottleTable", 0}, {"Drive", 0},
		{"Talk", 0}, {"TasteWine", 0}, {"Wave", 0}, {"WipeSweat", 0}, {"Graze", 0}, {"Rest", 0}};
	static_assert(sizeof clips / sizeof clips[0] == (size_t)Clip::Count, "every clip needs a line");
	return clips[(int)c];
}

static float turnBy(float from, float to) { return std::remainder(to - from, 2.f * Pi); }
static float follow(float real, float strength) { return 1.f - std::exp(-real * strength); }

float CrewStage::random()
{
	rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5;
	return (float)(rng & 0xFFFFFF) / 16777216.f;
}

void CrewStage::reset()
{
	people.clear(); visitors.clear(); sheep.clear(); yard.clear(); piles.clear(); machines.clear();
	seenDay = -1; guestsToday = 0;
}

void CrewStage::update(const Sim& sim, float real, float speed)
{
	const float game = real * speed;
	clock += game;
	if (sim.day != seenDay)
	{
		seenDay = sim.day;
		guestsToday = sim.has(Building::TastingRoom) ? 2 + (int)random(0, 2.5f + sim.reputation / 25.f) : 0;
		if (sim.season() == 3) guestsToday /= 2;
	}
	figures.clear();
	showMachines(sim, real, speed);
	showWorkers(sim, real, speed);
	showCrates(sim, game);
	runVisitors(sim, game);
	runSheep(sim, game);
	runYard(sim, game);
	showJets(sim, speed);
	// Legs keep up with the ground until it would look silly.
	const float hurry = std::fmin(std::sqrt(std::fmax(speed, 0.f)), 1.8f);
	for (Figure& f : figures)
	{
		const float pace = info(f.clip).speed;
		if (speed <= 0) f.rate = 0;
		else if (pace <= 0) f.rate = hurry;
	}
}

// ---------------------------------------------------------------- workers

static Clip taskClip(Task t)
{
	switch (t)
	{
	case Task::Clear: return Clip::Scythe;
	case Task::Till: case Task::Weed: return Clip::Hoe;
	case Task::Plant: return Clip::Plant;
	case Task::Water: return Clip::WaterCan;
	case Task::Fertilize: return Clip::Scatter;
	case Task::Prune: return Clip::Prune;
	case Task::Spray: return Clip::SprayWalk;
	case Task::Harvest: return Clip::PickGrapes;
	case Task::Uproot: return Clip::Uproot;
	case Task::Press: return Clip::CrankPress;
	default: return Clip::BottleTable;
	}
}
static Tool taskTool(Task t)
{
	switch (t)
	{
	case Task::Clear: return Tool::Scythe;
	case Task::Till: case Task::Weed: return Tool::Hoe;
	case Task::Water: return Tool::WateringCan;
	case Task::Fertilize: return Tool::SeedBag;
	case Task::Prune: case Task::Harvest: return Tool::Secateurs;
	case Task::Spray: return Tool::Sprayer;
	case Task::Uproot: return Tool::Spade;
	default: return Tool::None;
	}
}

void CrewStage::showWorkers(const Sim& sim, float real, float speed)
{
	std::map<int, Figure> now;
	for (int i = 0; i < (int)sim.workers.size(); i++)
	{
		const Worker& w = sim.workers[i];
		const auto old = people.find(w.id);
		Figure f = old != people.end() ? old->second : Figure();
		if (old == people.end() || std::hypot(f.x - w.x, f.y - w.y) > 25.f) { f.x = w.x; f.y = w.y; f.heading = w.heading; }
		f.kind = Kind::Worker; f.key = w.id; f.look = w.look; f.worker = i;
		f.vehicle = w.riding ? w.vehicle : -1;
		f.tool = Tool::None;

		const float px = f.x, py = f.y;
		const float k = follow(real, 7.f * std::fmax(speed, 0.f));
		f.x += (w.x - f.x) * k; f.y += (w.y - f.y) * k;
		const float moved = real > 0 ? std::hypot(f.x - px, f.y - py) / real : 0;
		const Job* job = sim.jobById(w.job);
		float face = w.heading;
		bool turns = true;

		if (f.vehicle >= 0) f.clip = Clip::Drive;
		else if (w.working && job && w.stooping) { f.clip = taskClip(job->task); f.tool = taskTool(job->task); }
		else if (w.working && job)
		{
			// Sowing by hand and spraying go on while walking.
			const bool steady = job->task == Task::Spray || job->task == Task::Fertilize;
			f.clip = steady ? Clip::SprayWalk : Clip::Walk;
			f.tool = taskTool(job->task);
			if (job->task == Task::Fertilize) f.clip = Clip::Walk;
		}
		else if (w.moving)
		{
			f.clip = w.carrying ? Clip::WalkCarry : Clip::Run;
			f.tool = w.carrying ? Tool::Crate : job && !sim.usesTractor(job->task) ? taskTool(job->task) : Tool::None;
		}
		else
		{
			// Waiting in the courtyard: chat with a neighbour, look around, wipe the forehead.
			const Worker* mate = nullptr;
			for (const Worker& o : sim.workers)
				if (&o != &w && o.job < 0 && !o.moving && !o.riding && std::hypot(o.x - w.x, o.y - w.y) < 2.4f) mate = &o;
			const int mood = (int)(clock / 5.f + (float)w.id * 2.7f) % 6;
			f.clip = mood == 1 || mood == 4 ? Clip::IdleLook : mood == 5 ? Clip::WipeSweat : Clip::Idle;
			if (mate)
			{
				face = std::atan2(mate->y - w.y, mate->x - w.x);
				if ((mood + (w.id < mate->id ? 0 : 1)) % 2) f.clip = Clip::Talk;
			}
			else turns = false;
		}
		if (turns)
		{
			const float most = 6.f * std::fmax(1.f, speed) * real, by = turnBy(f.heading, face);
			if (speed > 0) f.heading += std::fmin(std::fmax(by, -most), most);
		}
		const float pace = info(f.clip).speed;
		if (pace > 0) f.rate = std::fmin(std::fmax(moved / pace, 0.5f), 1.9f);
		now[w.id] = f;
		figures.push_back(f);
	}
	people.swap(now);
}

// ---------------------------------------------------------------- tractors

void CrewStage::showMachines(const Sim& sim, float real, float speed)
{
	if (machines.size() > sim.vehicles.size()) machines.clear();
	while (machines.size() < sim.vehicles.size())
	{
		const Vehicle& v = sim.vehicles[machines.size()];
		Machinery m;
		m.x = v.x; m.y = v.y; m.heading = v.heading;
		machines.push_back(m);
	}
	for (int i = 0; i < (int)machines.size(); i++)
	{
		const Vehicle& v = sim.vehicles[i];
		Machinery& m = machines[i];
		m.level = v.driverless ? 3 : std::min(2, std::max(1, sim.level(Upgrade::Tractor)));
		const Worker* driver = v.driverless ? &sim.robot : nullptr;
		for (const Worker& w : sim.workers) if (w.riding && w.vehicle == i) driver = &w;
		const Job* job = driver ? sim.jobById(driver->job) : nullptr;
		m.working = driver && driver->working;
		m.running = driver && (job || driver->moving);
		if (job) m.implement = job->task == Task::Clear ? Implement::Mulcher : job->task == Task::Till ? Implement::Plough : job->task == Task::Spray ? Implement::Sprayer : Implement::Spreader;
		if (real <= 0 || speed <= 0) { m.speed = m.steer = 0; continue; }

		if (std::hypot(m.x - v.x, m.y - v.y) > 40.f) { m.x = v.x; m.y = v.y; m.heading = v.heading; }
		const float px = m.x, py = m.y;
		// Trailing the exact position a little turns square corners into bends.
		const float k = follow(real, 2.6f * speed);
		m.x += (v.x - m.x) * k; m.y += (v.y - m.y) * k;
		const float gone = std::hypot(m.x - px, m.y - py);
		const float goal = gone > 0.15f * real ? std::atan2(m.y - py, m.x - px) : m.running ? m.heading : v.heading;
		const float most = 2.4f * speed * real, by = turnBy(m.heading, goal), turned = std::fmin(std::fmax(by, -most), most);
		m.heading += turned;
		m.speed = gone / real;
		m.rolled += gone;
		// Front wheels point into the bend: tan(angle) = wheelbase x turn per metre.
		const float steer = gone > 0.001f ? std::fmin(std::fmax(std::atan(2.f * turned / gone), -0.65f), 0.65f) : 0.f;
		m.steer += (steer - m.steer) * follow(real, 8.f);
	}
}

// ---------------------------------------------------------------- crates, water and mist

void CrewStage::showCrates(const Sim& sim, float game)
{
	for (const Worker& w : sim.workers)
	{
		const Job* job = w.working ? sim.jobById(w.job) : nullptr;
		if (!job || job->task != Task::Harvest || !w.stooping || w.riding) continue;
		// A crate stands beside every second vine that has been picked.
		bool near = false;
		for (const Pile& p : piles) near |= p.job == job->id && std::hypot(p.c.x - w.x, p.c.y - w.y) < 3.2f;
		if (!near) piles.push_back({{w.x + 0.7f, w.y - std::sin(w.heading) * 0.35f, random(-0.25f, 0.25f)}, 9.f, job->id});
	}
	crates.clear();
	for (size_t i = piles.size(); i-- > 0;)
	{
		if (!sim.jobById(piles[i].job)) piles[i].left -= game;
		if (piles[i].left <= 0) piles.erase(piles.begin() + (long)i);
		else crates.push_back(piles[i].c);
	}
}

void CrewStage::showJets(const Sim& sim, float speed)
{
	jets.clear();
	if (speed <= 0) return;
	for (const Figure& f : figures)
	{
		const float c = std::cos(f.heading), s = std::sin(f.heading);
		if (f.clip == Clip::WaterCan) jets.push_back({Jet::Can, f.x + 0.6f * c, f.y + 0.6f * s, f.heading});
		if (f.clip == Clip::SprayWalk) jets.push_back({Jet::Mist, f.x + 0.8f * c, f.y + 0.8f * s, f.heading + 1.3f * std::sin(clock * 2.f)});
	}
	for (const Machinery& m : machines)
		if (m.working && m.implement == Implement::Sprayer) jets.push_back({Jet::Boom, m.x - 2.4f * std::cos(m.heading), m.y - 2.4f * std::sin(m.heading), m.heading});
	if (sim.dayPart > 0.02f && sim.dayPart < 0.22f)
		for (int plot : sim.sprinkled)
		{
			Jet j;
			j.type = Jet::Sprinkler;
			Sim::plotCentre(plot, j.x, j.y);
			j.heading = clock * 1.6f + (float)plot;
			jets.push_back(j);
		}
}

// ---------------------------------------------------------------- visitors and animals

// Follows the path. Returns true when the end is reached.
bool CrewStage::walk(Mover& m, float game, float pace, Clip slow, Clip fast)
{
	if (m.path.empty()) return true;
	float left = game * pace;
	while (left > 0 && !m.path.empty())
	{
		const float dx = m.path[0] - m.f.x, dy = m.path[1] - m.f.y, d = std::hypot(dx, dy);
		if (d > 0.02f)
		{
			const float by = turnBy(m.f.heading, std::atan2(dy, dx)), most = 5.f * game;
			m.f.heading += std::fmin(std::fmax(by, -most), most);
		}
		if (d <= left) { m.f.x = m.path[0]; m.f.y = m.path[1]; left -= d; m.path.erase(m.path.begin(), m.path.begin() + 2); }
		else { m.f.x += dx / d * left; m.f.y += dy / d * left; left = 0; }
	}
	m.f.clip = pace > 2.f ? fast : slow;
	return m.path.empty();
}

void CrewStage::runVisitors(const Sim& sim, float game)
{
	static const float terrace[][2] = {{8.5f, 22.6f}, {10.2f, 22.f}, {12.f, 22.8f}, {14.2f, 22.2f}, {16.2f, 22.8f}, {17.8f, 21.8f}};
	const BuildingInfo& room = info(Building::TastingRoom);
	const bool open = sim.has(Building::TastingRoom) && sim.dayPart > 0.3f && sim.dayPart < 0.75f;
	if (open && guestsToday > 0 && visitors.size() < 6 && random() < game * 0.35f)
	{
		guestsToday--;
		Mover m;
		m.f.kind = Kind::Visitor; m.f.key = nextKey++; m.f.look = (int)random(0, 5.99f);
		m.f.x = -26; m.f.y = random(-1.2f, 1.2f);
		// The first free place on the terrace.
		for (int s = 0; s < 6; s++)
		{
			bool used = false;
			for (const Mover& o : visitors) used |= o.plot == s && o.step < 2;
			if (!used) { m.plot = s; break; }
		}
		if (m.plot >= 0) { m.path = sim.findPath(m.f.x, m.f.y, terrace[m.plot][0], terrace[m.plot][1]); visitors.push_back(m); }
	}
	for (size_t i = visitors.size(); i-- > 0;)
	{
		Mover& m = visitors[i];
		m.f.scale = 1;
		if (m.step == 0)
		{
			if (walk(m, game, 1.8f, Clip::Walk, Clip::Walk)) { m.step = 1; m.wait = random(14, 26); }
			m.f.rate = 1.8f / info(Clip::Walk).speed;
		}
		else if (m.step == 1)
		{
			m.wait -= game;
			const int phase = (int)(clock / 4.f + (float)m.f.key * 1.7f) % 3;
			m.f.clip = phase == 0 ? Clip::Talk : phase == 1 ? Clip::TasteWine : Clip::Idle;
			const float by = turnBy(m.f.heading, std::atan2(room.y - 12.f - m.f.y, room.x - m.f.x));
			m.f.heading += by * follow(game, 3.f);
			if (m.wait <= 0 || !sim.has(Building::TastingRoom)) { m.step = 2; m.path = sim.findPath(m.f.x, m.f.y, -26, random(-1.2f, 1.2f)); }
		}
		else
		{
			const bool gone = walk(m, game, 1.8f, Clip::Walk, Clip::Walk);
			m.f.rate = 1.8f / info(Clip::Walk).speed;
			if (gone) { visitors.erase(visitors.begin() + (long)i); continue; }
		}
		figures.push_back(m.f);
	}
}

void CrewStage::runSheep(const Sim& sim, float game)
{
	const BuildingInfo& pen = info(Building::Sheep);
	if (!sim.has(Building::Sheep)) { sheep.clear(); return; }
	auto grazes = [&](int i) { return i >= 0 && sim.plotOwned(i) && sim.plots[i].planted(); };
	if (sheep.empty())
		for (int i = 0; i < 7; i++)
		{
			Mover m;
			m.f.kind = i < 5 ? Kind::Sheep : Kind::Lamb;
			m.f.key = nextKey++; m.f.look = i;
			m.f.scale = random(0.93f, 1.07f);
			m.f.x = pen.x - pen.halfX - 2.f - random(0, 3); m.f.y = pen.y + random(-3, 3);
			m.f.heading = random(-3, 3);
			m.wait = random(1, 6);
			sheep.push_back(m);
		}
	// The herd moves on every other day: the weediest field close by, one without people at work.
	const int turn = sim.day / 2;
	int field = sheep[0].plot;
	if (sheep[0].step != turn || !grazes(field))
	{
		field = -1;
		float best = -1e9f;
		for (int i = 0; i < (int)sim.plots.size(); i++)
		{
			if (!grazes(i) || sim.jobForPlot(i)) continue;
			float x, y;
			Sim::plotCentre(i, x, y);
			const float score = sim.plots[i].weeds * 60.f - std::hypot(x - sheep[0].f.x, y - sheep[0].f.y) - (i == sheep[0].plot ? 40.f : 0.f);
			if (score > best) { best = score; field = i; }
		}
		sheep[0].step = turn;
	}
	for (int i = 0; i < (int)sheep.size(); i++)
	{
		Mover& m = sheep[i];
		const float gap = 2.f * PlotInner / (float)RowsPerPlot;
		if (m.plot != field)
		{
			m.plot = field;
			if (field >= 0)
			{
				float cx, cy;
				Sim::plotCentre(field, cx, cy);
				const float lane = cy + (float)(i - 3) * gap, side = m.f.x < cx ? -1.f : 1.f;
				m.path = sim.findPath(m.f.x, m.f.y, cx + side * (PlotInner + 1.2f), lane);
				m.path.push_back(cx + side * random(1, PlotInner)); m.path.push_back(lane);
			}
		}
		if (!m.path.empty())
		{
			const float dx = m.path[m.path.size() - 2] - m.f.x, dy = m.path.back() - m.f.y;
			const float pace = std::hypot(dx, dy) > 14.f ? 2.6f + 0.15f * (float)(i % 3) : 0.7f;
			walk(m, game, pace, Clip::Walk, Clip::Run);
			m.f.rate = std::fmin(1.5f, pace / (pace > 2.f ? 2.2f : 0.7f));
			m.wait = random(4, 12);
		}
		else
		{
			m.wait -= game;
			m.f.clip = (m.f.key + (int)(clock / 15.f)) % 5 == 0 ? Clip::Rest : Clip::Graze;
			if (m.wait <= 0 && field >= 0 && m.f.clip != Clip::Rest)
			{
				// A few steps along the row.
				float cx, cy;
				Sim::plotCentre(field, cx, cy);
				const float x = std::fmin(cx + PlotInner, std::fmax(cx - PlotInner, m.f.x + random(-3, 3)));
				m.path = {x, m.f.y};
			}
		}
		figures.push_back(m.f);
	}
}

void CrewStage::placeYard()
{
	auto add = [&](Kind k, int look, float x, float y)
	{
		Mover m;
		m.f.kind = k; m.f.look = look; m.f.key = nextKey++; m.f.x = x; m.f.y = y; m.f.heading = random(-3, 3); m.wait = random(0, 5);
		yard.push_back(m);
	};
	add(Kind::Dog, 0, 50, -5);
	add(Kind::Cat, 0, 52.5f, 6);
	add(Kind::Rooster, 0, 22, -19);
	for (int i = 0; i < 6; i++) add(Kind::Hen, i, 22 + random(-4, 4), -19 + random(-4, 4));
}

void CrewStage::runYard(const Sim& sim, float game)
{
	if (yard.empty()) placeYard();
	const Worker& me = sim.workers[0];
	for (Mover& m : yard)
	{
		const bool dog = m.f.kind == Kind::Dog, cat = m.f.kind == Kind::Cat;
		if (dog)
		{
			// The dog stays with the player, except on a tractor and inside the vines.
			const float d = std::hypot(me.x - m.f.x, me.y - m.f.y);
			m.wait -= game;
			if (m.wait <= 0 && d > 7.f && !me.riding)
			{
				float x = me.x, y = me.y;
				if (!sim.open(x, y))
				{
					float cx, cy;
					Sim::plotCentre(Sim::plotAt(x, y), cx, cy);
					x = cx + (x < cx ? -1.f : 1.f) * (PlotInner + 1.5f);
				}
				else x -= 1.6f;
				if (std::hypot(x - m.f.x, y - m.f.y) > 3.f && sim.open(x, y)) m.path = sim.findPath(m.f.x, m.f.y, x, y);
				m.wait = 1.5f;
			}
		}
		if (!m.path.empty())
		{
			const float pace = dog ? 4.2f : cat ? 0.8f : 0.45f;
			walk(m, game, pace, Clip::Walk, Clip::Run);
			m.f.rate = 1;
			if (m.path.empty()) { if (!dog) m.wait = random(3, cat ? 30.f : 9.f); m.step = 0; }
		}
		else
		{
			if (!dog) m.wait -= game;
			const int phase = (m.f.key * 3 + (int)(clock / 6.f)) % 4;
			m.f.clip = cat || dog ? (phase == 0 ? Clip::Idle : Clip::Rest) : phase == 3 ? Clip::Idle : Clip::Graze;
			if (m.wait <= 0 && !dog)
			{
				const float hx = cat ? 48.f : 22.f, hy = cat ? 4.f : -19.f, r = cat ? 6.f : 4.5f;
				const float x = hx + random(-r, r), y = hy + random(-r, r);
				if (sim.open(x, y)) m.path = sim.findPath(m.f.x, m.f.y, x, y);
				m.wait = 2;
			}
		}
		figures.push_back(m.f);
	}
}
}
