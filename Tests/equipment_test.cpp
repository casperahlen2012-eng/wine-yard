// Prints the layout for many states of the estate; Tests/equipment_check.py compares it with the models.
#include "Equipment/EquipmentLayout.h"
#include <cassert>
#include <cstdio>

using namespace wy;

static void print(const Sim& sim, const char* what)
{
	printf("state %s hall=%d cellar=%d\n", what, sim.has(Building::TankHall), sim.has(Building::BarrelCellar));
	for (const Machine& m : equipmentLayout(sim)) printf("%s %.3f %.3f %.3f %.1f %d\n", m.mesh, m.x, m.y, m.z, m.yaw, (int)m.motion);
}

int main()
{
	Sim sim(3);
	assert(equipmentLayout(sim) == equipmentLayout(sim));
	assert(wineryProgress(sim, Task::Press) < 0);
	print(sim, "start");
	for (int level = 1; level <= 4; level++)
	{
		for (Upgrade u : {Upgrade::Press, Upgrade::Bottling, Upgrade::Tools, Upgrade::Tanks, Upgrade::Barrels})
			sim.upgrades[(size_t)u] = std::min(level, info(u).maxLevel);
		sim.buildings[(size_t)Building::TankHall] = level >= 2;
		sim.buildings[(size_t)Building::BarrelCellar] = 1;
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
	Job job;
	job.task = Task::Press; job.worker = 0; job.progress = 0.4f;
	sim.jobs.push_back(job);
	sim.workers[0].working = true;
	assert(wineryProgress(sim, Task::Press) == 0.4f && wineryProgress(sim, Task::Bottle) < 0);
	return 0;
}
