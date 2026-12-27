// Prints the layout for many states of the game; Tests/equipment_check.py compares it with the models.
#include "Equipment/EquipmentLayout.h"
#include <cassert>
#include <cstdio>
#include <cstring>

using namespace wy;

static void print(const Sim& sim, const char* what)
{
	printf("state %s\n", what);
	for (const Machine& m : equipmentLayout(sim)) printf("%s %.3f %.3f %.3f %.1f %d\n", m.mesh, m.x, m.y, m.z, m.yaw, (int)m.motion);
}

static int count(const Sim& sim, const char* start)
{
	int n = 0;
	for (const Machine& m : equipmentLayout(sim)) n += strncmp(m.mesh, start, strlen(start)) == 0;
	return n;
}

int main()
{
	Sim sim(3);
	assert(equipmentLayout(sim) == equipmentLayout(sim));
	assert(wineryProgress(sim, Task::Press) < 0);
	print(sim, "start");
	for (int level = 1; level <= 3; level++)
	{
		for (Upgrade u : {Upgrade::Press, Upgrade::Bottling, Upgrade::Tools, Upgrade::Tanks, Upgrade::Barrels})
			sim.upgrades[(size_t)u] = std::min(level, info(u).maxLevel);
		// The room shows what the names of the upgrades promise.
		static const int steel[] = {0, 0, 3, 6}, barrels[] = {2, 4, 8, 16};
		assert(count(sim, "SM_Tank_") - count(sim, "SM_Tank_ConcreteEgg") == steel[level]);
		assert(count(sim, "SM_Barrel_Old") + 2 * count(sim, "SM_BarrelRack") == barrels[level]);
		GrapeLot red, white;
		red.kg = 260; white.kg = 900; white.variety = Variety::Chardonnay;
		sim.grapes = {red, white};
		BottleLot lot;
		lot.count = level * 500;
		sim.bottles = {lot};
		char name[16];
		snprintf(name, sizeof name, "level%d", level);
		print(sim, name);
	}
	Work work;
	work.act = Act::Press; work.worker = 0; work.progress = 0.4f;
	sim.crew.jobs.push_back(work);
	sim.crew.people[0].working = true;
	assert(wineryProgress(sim, Task::Press) == 0.4f && wineryProgress(sim, Task::Bottle) < 0);
	return 0;
}
