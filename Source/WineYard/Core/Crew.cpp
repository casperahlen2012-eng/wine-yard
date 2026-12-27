#include "Crew.h"
#include <algorithm>
#include <queue>

namespace wy
{
static constexpr float Pi = 3.14159265f;
static constexpr float WalkSpeed = 3.2f, CarrySpeed = 1.9f, DriveSpeed = 5.5f;
static float clamp01(float v) { return std::fmin(std::fmax(v, 0.f), 1.f); }

// ---------------------------------------------------------------- hexagons

void hex::at(float x, float y, int& q, int& r)
{
	const float fq = x / 18.f, fr = y / (2.f * Apothem) - 0.5f * fq, fs = -fq - fr;
	float rq = std::round(fq), rr = std::round(fr);
	const float rs = std::round(fs), dq = std::fabs(rq - fq), dr = std::fabs(rr - fr), ds = std::fabs(rs - fs);
	if (dq > dr && dq > ds) rq = -rr - rs;
	else if (dr > ds) rr = -rq - rs;
	q = (int)rq; r = (int)rr;
}
float hex::depth(float x, float y)
{
	int q, r;
	at(x, y, q, r);
	const Spot c = centre(q, r);
	const float dx = std::fabs(x - c.x), dy = std::fabs(y - c.y);
	return Apothem - std::fmax(dy, 0.8660254f * dx + 0.5f * dy);
}

float Place::facing() const { return Pi + (float)turn * Pi / 3.f; }
Spot Place::front(float out, float aside) const
{
	const Spot c = hex::centre(q, r);
	const float f = facing();
	return {c.x + std::cos(f) * out - std::sin(f) * aside, c.y + std::sin(f) * out + std::cos(f) * aside};
}

// ---------------------------------------------------------------- the paths along the edges

const Crew::Land* Crew::landAt(int q, int r) const { for (const Land& l : land) if (l.q == q && l.r == r) return &l; return nullptr; }

int Crew::nodeAt(Spot s)
{
	for (size_t i = 0; i < nodes.size(); i++) if (std::hypot(nodes[i].at.x - s.x, nodes[i].at.y - s.y) < 0.1f) return (int)i;
	nodes.push_back({s, {}, 0});
	return (int)nodes.size() - 1;
}
void Crew::join(int a, int b)
{
	for (int side = 0; side < 2; side++, std::swap(a, b))
	{
		Node& n = nodes[a];
		if (std::find(n.next, n.next + n.count, b) == n.next + n.count && n.count < 8) n.next[n.count++] = b;
	}
}
void Crew::setLand(const std::vector<Land>& owned)
{
	land = owned;
	nodes.clear();
	for (const Land& l : land)
		for (int i = 0; i < 6; i++)
		{
			const int corner = nodeAt(hex::corner(l.q, l.r, i)), gate = nodeAt(hex::gate(l.q, l.r, i)), next = nodeAt(hex::corner(l.q, l.r, i + 1));
			join(corner, gate);
			join(gate, next);
		}
}
void Crew::addBridge(Spot a, Spot b)
{
	int ends[2] = {-1, -1};
	for (int e = 0; e < 2; e++)
	{
		const Spot s = e ? b : a;
		float best = 1e9f;
		for (size_t i = 0; i < nodes.size(); i++)
		{
			const float d = std::hypot(nodes[i].at.x - s.x, nodes[i].at.y - s.y);
			if (d < best) { best = d; ends[e] = (int)i; }
		}
	}
	if (ends[0] >= 0 && ends[0] != ends[1]) join(ends[0], ends[1]);
}

// Ridges and the tracks between them, in metres from the middle of a field.
static constexpr float RidgeGap = 2.6f;
static float trackY(bool straddles, int i) { return RidgeGap * ((float)i - (straddles ? 2.5f : 2.f)); }
static int trackCount(bool straddles) { return straddles ? 6 : 5; }
static float trackEnd(float y) { return hex::Radius - std::fabs(y) / 1.7320508f - 1.1f; }   // just outside the bed

std::vector<float> Crew::findPath(float x, float y, float tx, float ty) const
{
	std::vector<float> path;
	auto add = [&](float px, float py) { path.push_back(px); path.push_back(py); };
	int fq, fr, gq, gr;
	hex::at(x, y, fq, fr);
	hex::at(tx, ty, gq, gr);
	const Land* from = landAt(fq, fr);
	const Land* to = landAt(gq, gr);
	const bool inside = from && hex::depth(x, y) > 0.7f, ends = to && hex::depth(tx, ty) > 0.7f;

	// Out of a field along the track, not across the vines.
	if (inside && from->field)
	{
		const Spot c = hex::centre(fq, fr);
		const float dy = y - c.y, end = trackEnd(dy);
		if (std::fabs(x - c.x) < end - 0.3f)
		{
			// The end on the side of the target.
			x = c.x + (tx < x ? -end : end);
			add(x, y);
		}
	}
	// Into a field the other way round: first to the end of the track.
	const float wantX = tx, wantY = ty;
	bool bed = false;
	if (ends && to->field)
	{
		const Spot c = hex::centre(gq, gr);
		const float end = trackEnd(ty - c.y);
		if (std::fabs(tx - c.x) < end - 0.3f)
		{
			bed = true;
			tx = c.x + (x < c.x ? -end : end);
		}
	}
	// From here to a gate in a straight line, but not through a building or over a bed.
	auto reach = [&](const Land* l, float px, float py, int gate)
	{
		const Spot g = hex::gate(l->q, l->r, gate), c = hex::centre(l->q, l->r);
		const float dx = g.x - px, dy = g.y - py, d = std::hypot(dx, dy);
		if (l->field)
		{
			if (std::fabs(g.x - c.x) < 1.f || (g.x - c.x) * (px - c.x) < 0 || (g.y - c.y) * (py - c.y) < -1.f) return 1e9f;   // not over the beds
			return d;
		}
		const float t = d > 0 ? clamp01(((c.x - px) * dx + (c.y - py) * dy) / (d * d)) : 0;
		const float miss = std::hypot(px + dx * t - c.x, py + dy * t - c.y);
		return d + (miss < 5.6f ? 200.f : 0.f);
	};
	if (inside && ends && from == to && !from->field)
	{
		add(tx, ty);
		return path;
	}

	// Dijkstra over corners and gates; the tiles are few.
	const size_t n = nodes.size();
	std::vector<float> cost(n, 1e9f), last(n, 1e9f);
	std::vector<int> before(n, -1);
	auto connect = [&](std::vector<float>& c, bool in, const Land* l, float px, float py)
	{
		for (size_t i = 0; i < n; i++)
		{
			const float d = std::hypot(nodes[i].at.x - px, nodes[i].at.y - py);
			if (!in) { if (d < 6.2f) c[i] = d; continue; }
			for (int g = 0; g < 6; g++)
			{
				const Spot s = hex::gate(l->q, l->r, g);
				if (std::hypot(nodes[i].at.x - s.x, nodes[i].at.y - s.y) < 0.1f) c[i] = reach(l, px, py, g);
			}
		}
		if (n && *std::min_element(c.begin(), c.end()) > 1e8f)
		{
			// Somewhere off the land: by way of the nearest corner.
			size_t best = 0;
			for (size_t i = 1; i < n; i++) if (std::hypot(nodes[i].at.x - px, nodes[i].at.y - py) < std::hypot(nodes[best].at.x - px, nodes[best].at.y - py)) best = i;
			c[best] = std::hypot(nodes[best].at.x - px, nodes[best].at.y - py);
		}
	};
	connect(cost, inside, from, x, y);
	connect(last, ends, to, tx, ty);
	using Item = std::pair<float, int>;
	std::priority_queue<Item, std::vector<Item>, std::greater<Item>> open;
	for (size_t i = 0; i < n; i++) if (cost[i] < 1e8f) open.push({cost[i], (int)i});
	while (!open.empty())
	{
		const auto [c, i] = open.top();
		open.pop();
		if (c > cost[i]) continue;
		for (int k = 0; k < nodes[i].count; k++)
		{
			const int j = nodes[i].next[k];
			const float d = c + std::hypot(nodes[j].at.x - nodes[i].at.x, nodes[j].at.y - nodes[i].at.y);
			if (d < cost[j]) { cost[j] = d; before[j] = i; open.push({d, j}); }
		}
	}
	int goal = -1;
	float best = 1e8f;
	for (size_t i = 0; i < n; i++) if (cost[i] + last[i] < best) { best = cost[i] + last[i]; goal = (int)i; }
	if (goal >= 0)
	{
		std::vector<int> back;
		for (int i = goal; i >= 0; i = before[i]) back.push_back(i);
		for (size_t i = back.size(); i-- > 0;) add(nodes[back[i]].at.x, nodes[back[i]].at.y);
	}
	add(tx, ty);
	if (bed) add(wantX, wantY);
	return path;
}

// ---------------------------------------------------------------- work in a field

FieldPose fieldPose(Act a, bool tractor, bool straddles, bool vines, int track, int side, float seconds, float pace)
{
	float stop = 0, stride = 0;                    // seconds at one spot, metres to the next
	if (!tractor) switch (a)
	{
	case Act::Harvest: stop = 3.4f; stride = 1.9f; break;
	case Act::Prune: stop = 3.0f; stride = 1.4f; break;
	case Act::Plant: stop = 2.6f; stride = 1.4f; break;
	case Act::Water: stop = 1.7f; stride = 1.4f; break;
	case Act::Weed: stop = 2.4f; stride = 1.3f; break;
	case Act::Till: stop = 2.4f; stride = 1.0f; break;
	case Act::Clear: stop = 2.6f; stride = 1.2f; break;
	case Act::Uproot: stop = 3.2f; stride = 1.4f; break;
	default: break;
	}
	FieldPose out;
	const int count = trackCount(straddles), round = 2 * (count - 1);
	auto at = [&](int k) { const int m = (track + k) % round; return trackY(straddles, m < count ? m : round - m); };

	seconds += 0.001f;
	float gone = seconds * pace;
	if (stop > 0)
	{
		const float lead = 1.3f / pace, cycle = stop + stride / pace;   // from the headland to the first plant
		if (seconds > lead)
		{
			const float n = std::floor((seconds - lead) / cycle), rest = seconds - lead - n * cycle;
			out.still = rest < stop;
			gone = 1.3f + n * stride + (out.still ? 0.f : (rest - stop) * pace);
		}
	}
	float dir = (float)-side;
	for (int k = 0;; k++, dir = -dir)
	{
		const float y = at(k), end = trackEnd(y), length = 2.f * end;
		if (gone <= length)
		{
			out.x = dir * (gone - end);
			out.y = y;
			out.heading = dir > 0 ? 0.f : Pi;
			if (std::fabs(out.x) > end - 1.2f) out.still = false;      // nothing to do on the headland
			if (out.still && vines && (a == Act::Harvest || a == Act::Prune || a == Act::Water || a == Act::Uproot || a == Act::Weed))
				out.heading = k % 2 ? Pi / 2 : -Pi / 2;                 // towards the vines
			return out;
		}
		gone -= length;
		const float y2 = at(k + 1), end2 = trackEnd(y2), dx = dir * (end2 - end), dy = y2 - y, across = std::hypot(dx, dy);
		if (gone <= across)
		{
			out.still = false;
			out.x = dir * end + dx * gone / across;
			out.y = y + dy * gone / across;
			out.heading = std::atan2(dy, dx);
			return out;
		}
		gone -= across;
	}
}
static float paceOf(Act a, bool tractor) { return tractor ? 3.f : a == Act::Spray || a == Act::Fertilize ? 0.8f : 1.3f; }

// ---------------------------------------------------------------- jobs

Crew::Crew()
{
	robot.id = -1;
	robot.name = "Zelfrijdende tractor";
	Hired me;
	me.name = "Jij";
	people.push_back(me);
}
int Crew::add(Work w)
{
	w.id = nextId++;
	w.progress = 0;
	w.worker = w.machine ? Alone : -1;
	jobs.push_back(w);
	return w.id;
}
const Work* Crew::find(int id) const { for (const Work& w : jobs) if (w.id == id) return &w; return nullptr; }
const Work* Crew::workOn(int q, int r) const { for (const Work& w : jobs) if (w.q == q && w.r == r && !w.machine) return &w; return nullptr; }

void Crew::letGo(Hired& w)
{
	for (Work& j : jobs) if (j.id == w.job) j.worker = -1;
	w.job = -1;
	w.working = w.moving = w.carrying = w.still = false;
	w.path.clear();
	// Someone on a tractor keeps it until the next job is known.
	if (w.vehicle >= 0 && !w.riding) { vehicles[w.vehicle].taken = false; w.vehicle = -1; }
}
bool Crew::cancel(int id)
{
	for (size_t i = 0; i < jobs.size(); i++) if (jobs[i].id == id)
	{
		for (Hired& w : people) if (w.job == id) letGo(w);
		if (robot.job == id) letGo(robot);
		jobs.erase(jobs.begin() + (long)i);
		return true;
	}
	return false;
}

void Crew::go(Hired& w, float x, float y) { w.path = findPath(w.x, w.y, x, y); w.moving = true; }

void Crew::enter(Hired& w, const Work& job)
{
	const Land* l = landAt(job.q, job.r);
	if (!l || !l->field)
	{
		// At a building the work is done in front of it.
		const Place& place = garage.exists && garage.q == job.q && garage.r == job.r ? garage : home;
		const Spot s = place.front(6.6f, (float)(job.id % 3 - 1) * 1.5f);
		go(w, s.x, s.y);
		return;
	}
	const Spot c = hex::centre(job.q, job.r);
	w.side = w.x < c.x ? -1 : 1;
	// The outer tracks start right at the gates.
	w.track = w.y < c.y ? 0 : trackCount(w.robot()) - 1;
	const FieldPose first = fieldPose(job.act, w.riding, w.robot(), false, w.track, w.side, 0, 1);
	go(w, c.x + first.x, c.y + first.y);
}

void Crew::start(Hired& w, Work& job, int index)
{
	job.worker = index;
	w.job = job.id;
	w.workTime = 0;
	w.carrying = false;
	if (w.riding && !job.tractor)
	{
		vehicles[w.vehicle].taken = false;         // it stays where it is; the next driver finds it there
		w.vehicle = -1;
		w.riding = false;
	}
	if (!job.tractor || w.riding) { enter(w, job); return; }
	float nearest = 1e9f;
	for (int v = 0; v < (int)vehicles.size(); v++)
	{
		const float d = std::hypot(vehicles[v].x - w.x, vehicles[v].y - w.y);
		if (!vehicles[v].taken && d < nearest) { nearest = d; w.vehicle = v; }
	}
	vehicles[w.vehicle].taken = true;
	go(w, vehicles[w.vehicle].x, vehicles[w.vehicle].y);
}

void Crew::assign(Hired& w, int index)
{
	if (w.job >= 0) return;
	bool tractorFree = w.riding;
	for (const Vehicle& v : vehicles) tractorFree |= !v.taken;
	Work* best = nullptr;
	float bestScore = 1e9f;
	for (Work& j : jobs)
	{
		if (j.worker != -1 || (w.barred >> (int)j.act & 1)) continue;
		if (j.tractor ? !tractorFree : w.robot()) continue;
		const Spot c = hex::centre(j.q, j.r);
		float score = std::hypot(c.x - w.x, c.y - w.y) + (float)(j.id % 1000) * 0.05f - (j.urgent ? 80.f : 0.f) - 30.f * w.practice[(int)j.act];
		if (w.specialty == j.act && w.id > 0) score -= 40.f;
		if (w.riding && j.tractor) score -= 40.f;
		if (score < bestScore) { bestScore = score; best = &j; }
	}
	if (best) start(w, *best, index);
}

void Crew::walk(Hired& w, float dt)
{
	float left = dt * (w.riding ? DriveSpeed : w.carrying ? CarrySpeed : WalkSpeed);
	while (left > 0 && !w.path.empty())
	{
		const float dx = w.path[0] - w.x, dy = w.path[1] - w.y, d = std::hypot(dx, dy);
		if (d > 0.01f) w.heading = std::atan2(dy, dx);
		if (d <= left) { w.x = w.path[0]; w.y = w.path[1]; left -= d; w.path.erase(w.path.begin(), w.path.begin() + 2); }
		else { w.x += dx / d * left; w.y += dy / d * left; left = 0; }
	}
	w.moving = !w.path.empty();
}

Spot Crew::parking(int v) const { return (garage.exists ? garage : home).front(7.f, garage.exists ? ((float)v - 1.f) * 2.4f : 4.f - 2.f * (float)v); }

void Crew::setVehicles(int count, bool driverless)
{
	while ((int)vehicles.size() < count)
	{
		Vehicle v;
		const Spot s = parking((int)vehicles.size());
		v.x = s.x; v.y = s.y; v.heading = (garage.exists ? garage : home).facing();
		vehicles.push_back(v);
	}
	if (!driverless || vehicles.empty() || robot.vehicle >= 0) return;
	Vehicle& v = vehicles.back();
	for (Hired& w : people) if (w.vehicle == (int)vehicles.size() - 1) { w.riding = false; letGo(w); w.vehicle = -1; }
	v.taken = v.driverless = true;
	robot.vehicle = (int)vehicles.size() - 1;
	robot.riding = true;
	robot.x = v.x; robot.y = v.y; robot.heading = v.heading;
}

void Crew::finish(size_t i)
{
	const Work done = jobs[i];
	jobs.erase(jobs.begin() + (long)i);
	finished.push_back(done);
}

void Crew::step(Hired& w, int index, float dt)
{
	w.working = w.still = false;
	auto carryVehicle = [&] { if (w.riding) { Vehicle& v = vehicles[w.vehicle]; v.x = w.x; v.y = w.y; v.heading = w.heading; } };
	if (w.moving) { walk(w, dt); carryVehicle(); return; }
	if (w.job < 0)
	{
		w.carrying = false;
		if (w.riding)
		{
			const Spot p = parking(w.vehicle);
			if (std::hypot(w.x - p.x, w.y - p.y) > 0.5f) { go(w, p.x, p.y); return; }
			w.heading = (garage.exists ? garage : home).facing();
			carryVehicle();
			if (!w.robot()) { vehicles[w.vehicle].taken = false; w.vehicle = -1; w.riding = false; }
			return;
		}
		if (!home.exists) return;
		// Everybody has a place of their own in front of the house.
		const Spot s = home.front(7.4f + 1.4f * (float)(index / 5 % 2), ((float)(index % 5) - 2.f) * 1.25f);
		if (std::hypot(w.x - s.x, w.y - s.y) > 0.8f) go(w, s.x, s.y);
		return;
	}
	size_t i = 0;
	while (i < jobs.size() && jobs[i].id != w.job) i++;
	if (i == jobs.size()) { letGo(w); return; }
	Work& job = jobs[i];
	if (w.vehicle >= 0 && !w.riding) { w.riding = true; enter(w, job); return; }

	w.working = true;
	w.workTime += dt;
	job.progress += dt * speedOf(w, job.act) / std::fmax(job.seconds, 0.1f);
	const Land* l = landAt(job.q, job.r);
	if (l && l->field)
	{
		const Spot c = hex::centre(job.q, job.r);
		const FieldPose p = fieldPose(job.act, w.riding, w.robot(), job.vines, w.track, w.side, w.workTime, paceOf(job.act, w.riding));
		w.x = c.x + p.x; w.y = c.y + p.y; w.heading = p.heading; w.still = p.still;
		carryVehicle();
	}
	else { w.still = true; w.heading = home.facing() + Pi; }           // facing the building
	if (job.progress < 1) return;
	const bool carries = job.act == Act::Harvest && !w.riding;
	float& practice = w.practice[(int)job.act];
	practice += (1.f - practice) * 0.02f;
	if (w.id > 0) w.skill = std::fmin(2.f, w.skill + 0.0015f);
	finish(i);
	w.job = -1;
	w.working = w.still = false;
	if (!carries || !home.exists) return;
	// With nothing else to do, the last crate goes to the winery on foot.
	for (const Work& j : jobs) if (j.worker == -1) return;
	const Spot door = home.front(6.6f);
	w.carrying = true;
	go(w, door.x, door.y);
}

void Crew::advance(float dt)
{
	if (robot.vehicle >= 0) assign(robot, Alone);
	for (int i = 0; i < (int)people.size(); i++) assign(people[i], i);
	if (robot.vehicle >= 0) step(robot, 0, dt);
	for (int i = 0; i < (int)people.size(); i++) step(people[i], i, dt);
	uint32_t busy = 0;
	for (size_t i = 0; i < jobs.size(); i++)
	{
		Work& j = jobs[i];
		if (!j.machine || (busy >> (int)j.act & 1)) continue;
		busy |= 1u << (int)j.act;
		j.progress += dt / std::fmax(j.seconds, 0.1f);
		if (j.progress >= 1) finish(i--);
	}
}

// ---------------------------------------------------------------- staff

std::string Crew::randomName(int first, int last)
{
	static const char* a[] = {"Amélie", "Luc", "Margaux", "Étienne", "Camille", "Baptiste", "Inès", "Rémi", "Solène", "Yanis", "Claire", "Mathieu", "Noémie", "Hugo", "Fatima", "Olivier"};
	static const char* b[] = {"Garnier", "Perrin", "Lefèvre", "Roux", "Blanc", "Marchand", "Benali", "Chevalier", "Fabre", "Girard"};
	return std::string(a[first & 15]) + " " + b[last % 10];
}
Spot Crew::farthest(Spot from) const
{
	Spot best = from;
	float far = -1;
	for (const Node& n : nodes)
	{
		const float d = std::hypot(n.at.x - from.x, n.at.y - from.y);
		if (d > far) { far = d; best = n.at; }
	}
	return best;
}
bool Crew::hire(int c)
{
	if (c < 0 || c >= (int)candidates.size()) return false;
	Hired w = candidates[c];
	candidates.erase(candidates.begin() + c);
	// They come walking from the far end of the estate.
	const Spot s = farthest(home.front(8));
	w.x = s.x; w.y = s.y;
	people.push_back(w);
	return true;
}
bool Crew::fire(int i)
{
	if (i <= 0 || i >= (int)people.size()) return false;
	letGo(people[i]);
	if (people[i].vehicle >= 0) vehicles[people[i].vehicle].taken = false;
	for (Work& j : jobs) if (j.worker > i) j.worker--;
	people.erase(people.begin() + i);
	return true;
}
float Crew::fairWage(const Hired& w) const
{
	const float s = w.skill + 0.25f * *std::max_element(w.practice, w.practice + (int)Act::Count);
	return std::round(25.f + 45.f * s * s);
}
float Crew::trainingCost(const Hired& w, Act a) const { return std::round((90.f + 210.f * w.practice[(int)a]) / 10.f) * 10.f; }
float Crew::speedOf(const Hired& w, Act a) const
{
	float s = w.skill * (1.f + 0.35f * w.practice[(int)a]);
	if (w.id > 0) s *= (0.85f + 0.3f * w.mood) * (w.specialty == a ? 1.3f : 1.f);
	return s;
}
float Crew::wages() const { float s = 0; for (const Hired& w : people) s += w.wage; return s; }
void Crew::raise(int i)
{
	if (i <= 0 || i >= (int)people.size()) return;
	Hired& w = people[i];
	w.wage = w.asks > 0 ? w.asks : std::fmax(w.wage + 3.f, std::round(w.wage * 1.1f));
	w.asks = 0; w.askedDays = 0;
	w.mood = clamp01(w.mood + 0.2f);
}
bool Crew::canTrain(int i, Act a) const { return i >= 0 && i < (int)people.size() && a < Act::Count && people[i].restDays <= 0 && people[i].practice[(int)a] <= 0.9f; }
void Crew::train(int i, Act a, int restDays)
{
	if (!canTrain(i, a)) return;
	Hired& w = people[i];
	w.practice[(int)a] = std::fmin(1.f, w.practice[(int)a] + 0.25f);
	w.mood = clamp01(w.mood + 0.05f);
	w.restDays = restDays;
}
void Crew::allow(int i, Act a, bool allowed)
{
	if (i < 0 || i >= (int)people.size() || a >= Act::Count) return;
	const uint32_t bit = 1u << (int)a;
	people[i].barred = allowed ? people[i].barred & ~bit : people[i].barred | bit;
}

void Crew::newDay(float comfort, bool inDebt)
{
	for (Hired& w : people) if (w.restDays > 0) w.restDays--;
	for (int i = (int)people.size(); i-- > 1;)
	{
		Hired& w = people[i];
		w.daysHere++;
		const float fair = fairWage(w);
		if (w.asks > 0) w.askedDays++;
		else if (w.daysHere % 60 == 0 && fair > w.wage * 1.12f)
		{
			w.asks = fair; w.askedDays = 0;
			events.push_back({CrewEvent::AsksRaise, w.name, w.wage, w.asks});
		}
		const float target = 0.55f + 0.2f * comfort + std::fmin(0.2f, 0.4f * (w.wage / fair - 1.f)) - (inDebt ? 0.4f : 0.f) - (w.askedDays > 20 ? 0.3f : 0.f);
		const float before = w.mood;
		w.mood = clamp01(w.mood + (clamp01(target) - w.mood) * 0.04f);
		if (before >= 0.3f && w.mood < 0.3f) events.push_back({CrewEvent::Unhappy, w.name, w.wage, w.asks});
		if (w.mood > 0.17f) continue;
		events.push_back({CrewEvent::Left, w.name, w.wage, w.asks});
		fire(i);
	}
}

std::string CrewEvent::title() const { return type == AsksRaise ? "Opslag gevraagd" : type == Unhappy ? "Een beetje verdrietig" : "Tot ziens"; }
std::string CrewEvent::text() const
{
	auto euro = [](float v) { return "€" + std::to_string((int)std::lround(v)); };
	if (type == AsksRaise) return name + " heeft veel geleerd en vraagt " + euro(asks) + " per maand in plaats van " + euro(wage) + ".";
	if (type == Unhappy) return name + " denkt erover om weg te gaan. Opslag kan helpen.";
	return name + " was hier niet meer gelukkig en is vertrokken.";
}
}
