#include "Crew/CrewStage.h"
#include <algorithm>
#include <cmath>

namespace wy
{
static constexpr float Pi = 3.14159265f;
// A day in the game lasts only three seconds, too short for a walk. Guests and sheep live by this slower clock.
static constexpr float OutingSeconds = 40.f;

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

CrewScene sceneOf(const Sim& sim)
{
	CrewScene scene;
	scene.winter = sim.season() == 3;
	scene.reputation = sim.reputation;
	scene.tractorLevel = sim.level(Upgrade::Tractor);
	const Weather sky = sim.forecast.empty() ? Weather::Sunny : sim.forecast[0];
	const bool dry = sky == Weather::Sunny || sky == Weather::Cloudy || sky == Weather::Heat;
	for (int i = 0; i < TileCount; i++)
	{
		const Tile& t = sim.tiles[i];
		if (!t.owned) continue;
		const int q = Sim::qOf(i), r = Sim::rOf(i);
		if (t.kind == Kind::TastingRoom) scene.tasting = {q, r, t.turn, true};
		if (t.kind == Kind::Sheep) scene.pen = {q, r, t.turn, true};
		if (!t.planted()) continue;
		scene.fields.push_back({q, r, t.weeds});
		// The water tower feeds the fields around it in turns, each for one spell of weather out of three.
		if (dry && !scene.winter && (sim.day / WeatherDays + i) % 3 == 0 && sim.near(i, Kind::WaterTower)) scene.sprinkled.push_back(hex::centre(q, r));
	}
	return scene;
}

void CrewStage::reset()
{
	people.clear(); visitors.clear(); sheep.clear(); yard.clear(); piles.clear(); machines.clear();
	outing = -1; guests = 0;
}

void CrewStage::update(const Crew& crew, const CrewScene& scene, float real, float speed)
{
	const float game = real * speed;
	clock += game;
	if ((int)(clock / OutingSeconds) != outing)
	{
		outing = (int)(clock / OutingSeconds);
		guests = scene.tasting.exists ? 2 + (int)random(0, 2.5f + scene.reputation / 25.f) : 0;
		if (scene.winter) guests /= 2;
	}
	figures.clear();
	showMachines(crew, scene, real, speed);
	showWorkers(crew, real, speed);
	showCrates(crew, game);
	runVisitors(crew, scene, game);
	runSheep(crew, scene, game);
	runYard(crew, game);
	showJets(scene, speed);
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

static Clip taskClip(Act t)
{
	switch (t)
	{
	case Act::Clear: return Clip::Scythe;
	case Act::Till: case Act::Weed: return Clip::Hoe;
	case Act::Plant: return Clip::Plant;
	case Act::Water: return Clip::WaterCan;
	case Act::Fertilize: return Clip::Scatter;
	case Act::Prune: return Clip::Prune;
	case Act::Spray: return Clip::SprayWalk;
	case Act::Harvest: return Clip::PickGrapes;
	case Act::Uproot: return Clip::Uproot;
	case Act::Press: return Clip::CrankPress;
	default: return Clip::BottleTable;
	}
}
static HandTool taskTool(Act t)
{
	switch (t)
	{
	case Act::Clear: return HandTool::Scythe;
	case Act::Till: case Act::Weed: return HandTool::Hoe;
	case Act::Water: return HandTool::WateringCan;
	case Act::Fertilize: return HandTool::SeedBag;
	case Act::Prune: case Act::Harvest: return HandTool::Secateurs;
	case Act::Spray: return HandTool::Sprayer;
	case Act::Uproot: return HandTool::Spade;
	default: return HandTool::None;
	}
}

void CrewStage::showWorkers(const Crew& crew, float real, float speed)
{
	std::map<int, Figure> now;
	for (int i = 0; i < (int)crew.people.size(); i++)
	{
		const Hired& w = crew.people[i];
		const auto old = people.find(w.id);
		Figure f = old != people.end() ? old->second : Figure();
		if (old == people.end() || std::hypot(f.x - w.x, f.y - w.y) > 25.f) { f.x = w.x; f.y = w.y; f.heading = w.heading; f.scale = 0.05f; }
		f.kind = Creature::Worker; f.key = w.id; f.look = w.look; f.worker = i;
		f.vehicle = w.riding ? w.vehicle : -1;
		f.tool = HandTool::None;

		const float px = f.x, py = f.y;
		const float k = follow(real, 7.f * std::fmax(speed, 0.f));
		f.x += (w.x - f.x) * k; f.y += (w.y - f.y) * k;
		const float moved = real > 0 ? std::hypot(f.x - px, f.y - py) / real : 0;
		const Work* job = crew.find(w.job);
		// Work in the winery happens indoors: they pop in at the door, and out again.
		const bool indoors = w.working && job && job->act >= Act::Press;
		f.scale += ((indoors ? 0.f : 1.f) - f.scale) * follow(real, 9.f * std::fmax(speed, 0.f));
		float face = w.heading;
		bool turns = true;

		if (f.vehicle >= 0) f.clip = Clip::Drive;
		else if (w.working && job && w.still) { f.clip = taskClip(job->act); f.tool = taskTool(job->act); }
		else if (w.working && job)
		{
			// Sowing by hand and spraying go on while walking.
			const bool steady = job->act == Act::Spray || job->act == Act::Fertilize;
			f.clip = steady ? Clip::SprayWalk : Clip::Walk;
			f.tool = taskTool(job->act);
			if (job->act == Act::Fertilize) f.clip = Clip::Walk;
		}
		else if (w.moving)
		{
			f.clip = w.carrying ? Clip::WalkCarry : Clip::Run;
			f.tool = w.carrying ? HandTool::Crate : job && !job->tractor ? taskTool(job->act) : HandTool::None;
		}
		else
		{
			// Waiting in the courtyard: chat with a neighbour, look around, wipe the forehead.
			const Hired* mate = nullptr;
			for (const Hired& o : crew.people)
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
		if (f.scale > 0.06f || !indoors) figures.push_back(f);
	}
	people.swap(now);
}

// ---------------------------------------------------------------- tractors

void CrewStage::showMachines(const Crew& crew, const CrewScene& scene, float real, float speed)
{
	if (machines.size() > crew.vehicles.size()) machines.clear();
	while (machines.size() < crew.vehicles.size())
	{
		const Vehicle& v = crew.vehicles[machines.size()];
		Machinery m;
		m.x = v.x; m.y = v.y; m.heading = v.heading;
		machines.push_back(m);
	}
	for (int i = 0; i < (int)machines.size(); i++)
	{
		const Vehicle& v = crew.vehicles[i];
		Machinery& m = machines[i];
		m.level = v.driverless ? 3 : std::min(2, std::max(1, scene.tractorLevel));
		const Hired* driver = v.driverless ? &crew.robot : nullptr;
		for (const Hired& w : crew.people) if (w.riding && w.vehicle == i) driver = &w;
		const Work* job = driver ? crew.find(driver->job) : nullptr;
		m.working = driver && driver->working;
		m.running = driver && (job || driver->moving);
		if (job) m.implement = job->act == Act::Clear ? Implement::Mulcher : job->act == Act::Till ? Implement::Plough : job->act == Act::Spray ? Implement::Sprayer : Implement::Spreader;
		if (real <= 0 || speed <= 0) { m.speed = 0; continue; }

		if (std::hypot(m.x - v.x, m.y - v.y) > 40.f) { m.x = v.x; m.y = v.y; m.heading = v.heading; }
		const float px = m.x, py = m.y;
		// Trailing the exact position a little turns square corners into bends.
		const float k = follow(real, 2.6f * speed);
		m.x += (v.x - m.x) * k; m.y += (v.y - m.y) * k;
		const float gone = std::hypot(m.x - px, m.y - py);
		const float goal = gone > 0.15f * real ? std::atan2(m.y - py, m.x - px) : m.running ? m.heading : v.heading;
		const float most = 2.4f * speed * real, by = turnBy(m.heading, goal);
		m.heading += std::fmin(std::fmax(by, -most), most);
		m.speed = gone / real;
	}
}

// ---------------------------------------------------------------- crates, water and mist

void CrewStage::showCrates(const Crew& crew, float game)
{
	for (const Hired& w : crew.people)
	{
		const Work* job = w.working ? crew.find(w.job) : nullptr;
		if (!job || job->act != Act::Harvest || !w.still || w.riding) continue;
		// A crate stands beside every second vine that has been picked.
		bool near = false;
		for (const Pile& p : piles) near |= p.job == job->id && std::hypot(p.c.x - w.x, p.c.y - w.y) < 3.2f;
		if (!near) piles.push_back({{w.x + 0.7f, w.y - std::sin(w.heading) * 0.35f, random(-0.25f, 0.25f)}, 9.f, job->id});
	}
	crates.clear();
	for (size_t i = piles.size(); i-- > 0;)
	{
		if (!crew.find(piles[i].job)) piles[i].left -= game;
		if (piles[i].left <= 0) piles.erase(piles.begin() + (long)i);
		else crates.push_back(piles[i].c);
	}
}

void CrewStage::showJets(const CrewScene& scene, float speed)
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
	for (const Spot& s : scene.sprinkled) jets.push_back({Jet::Sprinkler, s.x, s.y, clock * 1.6f + s.x});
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

void CrewStage::runVisitors(const Crew& crew, const CrewScene& scene, float game)
{
	constexpr float Pace = 1.8f;
	const Place& room = scene.tasting;
	if (!room.exists && visitors.empty()) return;
	auto terrace = [&](int s) { return room.front(s % 2 ? 6.9f : 8.1f, ((float)s - 2.5f) * 1.15f); };
	const Spot arrive = crew.farthest(room.front(8));
	if (room.exists && guests > 0 && visitors.size() < 6 && random() < game * 0.35f)
	{
		Mover m;
		m.f.kind = Creature::Visitor; m.f.key = nextKey++; m.f.look = (int)random(0, 5.99f);
		m.f.x = arrive.x; m.f.y = arrive.y; m.f.scale = 0.05f;
		for (int s = 0; s < 6 && m.place < 0; s++)
		{
			bool used = false;
			for (const Mover& o : visitors) used |= o.place == s && o.step < 2;
			if (!used) m.place = s;
		}
		if (m.place >= 0)
		{
			guests--;
			const Spot t = terrace(m.place);
			m.path = crew.findPath(m.f.x, m.f.y, t.x, t.y);
			visitors.push_back(m);
		}
	}
	for (size_t i = visitors.size(); i-- > 0;)
	{
		Mover& m = visitors[i];
		const bool leaving = m.step == 2 && m.path.size() <= 2;
		m.f.scale += ((leaving ? 0.f : 1.f) - m.f.scale) * follow(game, leaving ? 1.5f : 6.f);
		m.f.rate = Pace / info(Clip::Walk).speed;
		if (m.step == 0)
		{
			if (walk(m, game, Pace, Clip::Walk, Clip::Walk)) { m.step = 1; m.wait = random(14, 26); }
		}
		else if (m.step == 1)
		{
			m.wait -= game;
			const int phase = (int)(clock / 4.f + (float)m.f.key * 1.7f) % 3;
			m.f.clip = phase == 0 ? Clip::Talk : phase == 1 ? Clip::TasteWine : Clip::Idle;
			// Neighbours look at each other a little, everybody else at the view.
			m.f.heading += turnBy(m.f.heading, room.facing() + (m.place % 2 ? 0.7f : -0.7f)) * follow(game, 3.f);
			if (m.wait <= 0 || !room.exists) { m.step = 2; m.path = crew.findPath(m.f.x, m.f.y, arrive.x, arrive.y); }
		}
		else if (walk(m, game, Pace, Clip::Walk, Clip::Walk)) { visitors.erase(visitors.begin() + (long)i); continue; }
		figures.push_back(m.f);
	}
}

void CrewStage::runSheep(const Crew& crew, const CrewScene& scene, float game)
{
	const Place& pen = scene.pen;
	if (!pen.exists) { sheep.clear(); return; }
	if (sheep.empty())
		for (int i = 0; i < 5; i++)
		{
			Mover m;
			m.f.kind = i < 3 ? Creature::Sheep : Creature::Lamb;
			m.f.key = nextKey++; m.f.look = i;
			m.f.scale = random(0.93f, 1.07f);
			const Spot s = pen.front(7.f + (float)(i % 2), ((float)i - 2.f) * 1.2f);
			m.f.x = s.x; m.f.y = s.y; m.f.heading = random(-3, 3);
			m.wait = random(1, 6);
			sheep.push_back(m);
		}
	// The herd moves on every other outing: a weedy field close by without people at work.
	const int turn = outing / 2;
	auto known = [&](int key) { for (const CrewScene::Field& f : scene.fields) if (f.q * 1000 + f.r == key) return true; return false; };
	int field = sheep[0].place;
	if (sheep[0].step != turn || !known(field))
	{
		int next = -1;
		float best = -1e9f;
		for (const CrewScene::Field& f : scene.fields)
		{
			if (crew.workOn(f.q, f.r)) continue;
			const Spot c = hex::centre(f.q, f.r);
			const int key = f.q * 1000 + f.r;
			const float score = f.weeds * 60.f - std::hypot(c.x - sheep[0].f.x, c.y - sheep[0].f.y) - (key == field ? 40.f : 0.f);
			if (score > best) { best = score; next = key; }
		}
		field = next;
		sheep[0].step = turn;
	}
	const int q = (int)std::floor((float)field / 1000.f + 0.5f), r = field - q * 1000;
	const Spot c = hex::centre(q, r);
	for (int i = 0; i < (int)sheep.size(); i++)
	{
		Mover& m = sheep[i];
		const bool moved = m.place != field;
		if (moved)
		{
			m.place = field;
			m.path.clear();
			if (field != -1)
			{
				const float y = ((float)i - 2.f) * 2.6f, side = m.f.x < c.x ? -1.f : 1.f;
				const float end = hex::Radius - std::fabs(y) / 1.7320508f - 1.1f;
				m.path = crew.findPath(m.f.x, m.f.y, c.x + side * end, c.y + y);
				m.path.push_back(c.x + side * random(0.5f, 6)); m.path.push_back(c.y + y);
			}
		}
		if (!m.path.empty())
		{
			const float far = std::hypot(m.path[m.path.size() - 2] - m.f.x, m.path.back() - m.f.y);
			const float pace = m.path.size() > 2 || far > 8.f ? 2.4f + 0.12f * (float)(i % 3) : 0.7f;
			walk(m, game, pace, Clip::Walk, Clip::Run);
			m.f.rate = pace / (pace > 2.f ? 2.2f : 0.7f);
			m.wait = random(4, 12);
		}
		else
		{
			m.wait -= game;
			m.f.clip = (m.f.key + (int)(clock / 15.f)) % 5 == 0 ? Clip::Rest : Clip::Graze;
			if (m.wait <= 0 && field != -1 && m.f.clip != Clip::Rest)      // a few steps along the row
				m.path = {std::fmin(c.x + 6.5f, std::fmax(c.x - 6.5f, m.f.x + random(-3, 3))), m.f.y};
		}
		figures.push_back(m.f);
	}
}

// Hens, the cat and the dog live around the house, in a ring that keeps clear of its walls.
static Spot around(const Place& home, float angle, float radius)
{
	const Spot c = hex::centre(home.q, home.r);
	const float a = home.facing() + angle;
	return {c.x + std::cos(a) * radius, c.y + std::sin(a) * radius};
}

void CrewStage::placeYard(const Place& home)
{
	auto add = [&](Creature k, int look, float angle)
	{
		Mover m;
		const Spot s = around(home, angle, 7.6f);
		m.f.kind = k; m.f.look = look; m.f.key = nextKey++; m.f.x = s.x; m.f.y = s.y; m.f.heading = random(-3, 3);
		m.angle = angle; m.wait = random(0, 5);
		yard.push_back(m);
	};
	add(Creature::Dog, 0, 0.55f);
	add(Creature::Cat, 0, -0.6f);
	add(Creature::Rooster, 0, 1.5f);
	for (int i = 0; i < 4; i++) add(Creature::Hen, i, 1.1f + 0.35f * (float)i);
}

void CrewStage::runYard(const Crew& crew, float game)
{
	if (!crew.home.exists) { yard.clear(); return; }
	if (yard.empty()) placeYard(crew.home);
	const Hired& me = crew.people[0];
	for (Mover& m : yard)
	{
		const bool dog = m.f.kind == Creature::Dog, cat = m.f.kind == Creature::Cat;
		m.wait -= game;
		if (dog && m.wait <= 0)
		{
			m.wait = 1.2f;
			// The dog stays with the player, and waits at the gate of a field.
			int q, r;
			hex::at(me.x, me.y, q, r);
			Spot to{me.x, me.y};
			if (q == crew.home.q && r == crew.home.r && hex::depth(me.x, me.y) > 0.7f) to = around(crew.home, 0.55f, 7.6f);
			else if (hex::depth(me.x, me.y) > 0.7f)
			{
				float best = 1e9f;
				for (int i = 0; i < 6; i++)
				{
					const Spot g = hex::gate(q, r, i);
					const float d = std::hypot(g.x - me.x, g.y - me.y);
					if (d < best) { best = d; to = g; }
				}
			}
			if (!me.riding && std::hypot(to.x - m.f.x, to.y - m.f.y) > 2.5f) m.path = crew.findPath(m.f.x, m.f.y, to.x, to.y);
		}
		else if (!dog && m.path.empty() && m.wait <= 0)
		{
			// A little way around the ring. Hens keep to the side of the house, the cat to the front.
			const float lo = cat ? -1.1f : 0.95f, hi = cat ? -0.3f : 2.4f;
			m.angle = std::fmin(hi, std::fmax(lo, m.angle + random(-0.4f, 0.4f)));
			const Spot s = around(crew.home, m.angle, random(7.f, 8.6f));
			m.path = {s.x, s.y};
		}
		if (!m.path.empty())
		{
			walk(m, game, dog ? 4.2f : cat ? 0.8f : 0.45f, Clip::Walk, Clip::Run);
			m.f.rate = 1;
			if (m.path.empty() && !dog) m.wait = random(3, cat ? 30.f : 9.f);
		}
		else
		{
			const int phase = (m.f.key * 3 + (int)(clock / 6.f)) % 4;
			m.f.clip = cat || dog ? (phase == 0 ? Clip::Idle : Clip::Rest) : phase == 3 ? Clip::Idle : Clip::Graze;
		}
		figures.push_back(m.f);
	}
}
}
