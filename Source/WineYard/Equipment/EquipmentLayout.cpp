#include "Equipment/EquipmentLayout.h"
#include <algorithm>

// The winery room is open at the front (x = -5) and the camera looks in along +X. Work runs from the left to the right:
// grapes come in at the door and are pressed (y -8 to -3), ferment in the middle (y -3 to 3) and age in oak on the
// right (y 3 to 8). Bottling and full boxes stand along the front, and x -2 to -0.5 stays free to walk.
namespace wy
{
static void addCrates(const Sim& sim, std::vector<Machine>& out)
{
	const bool modern = sim.level(Upgrade::Tools) >= 2;
	std::vector<const char*> crates;
	for (const GrapeLot& lot : sim.grapes)
	{
		const char* mesh = info(lot.variety).red ? (modern ? "SM_CrateModern_Grapes" : "SM_Crate_Grapes")
		                                         : (modern ? "SM_CrateModern_GrapesWhite" : "SM_Crate_GrapesWhite");
		for (float kg = lot.kg; kg > 0 && crates.size() < 24; kg -= 25) crates.push_back(mesh);
	}
	if (crates.empty()) crates.assign(3, modern ? "SM_CrateModern" : "SM_Crate");
	for (int i = 0; i < (int)crates.size(); i++)
	{
		const int column = i / 3 % 3, row = i / 9, up = i % 3;
		out.push_back({crates[(size_t)i], 0.05f + row * 0.55f, -7.6f + column * 0.7f, up * 0.295f, 180.f + (float)((i * 7) % 5 - 2)});
	}
}

static void addBottles(const Sim& sim, std::vector<Machine>& out)
{
	int count = 0;
	for (const BottleLot& lot : sim.bottles) count += lot.count;
	if (count > 0) out.push_back({"SM_WineCase", -3.2f, -5.2f, 0, 180});
	if (count <= 72)
	{
		for (int i = 0; i < (count + 5) / 6; i++)
			out.push_back({"SM_Carton", -3.2f, -7.7f + (i % 6) * 0.32f, (i / 6) * 0.32f, 180.f + (float)((i * 5) % 7 - 3)});
		return;
	}
	static const float places[][2] = {{-2.95f, -7.4f}, {-2.95f, -6.5f}, {-4.25f, -7.4f}, {-4.25f, -6.5f}};
	for (int i = 0; i < std::min(4, (count + 371) / 372); i++) out.push_back({"SM_Pallet_Cartons", places[i][0], places[i][1], 0, 180});
}

std::vector<Machine> equipmentLayout(const Sim& sim)
{
	std::vector<Machine> out;
	auto put = [&out](const char* mesh, float x, float y, float yaw = 180, float z = 0) { out.push_back({mesh, x, y, z, yaw}); };
	auto part = [&out](const char* mesh, float x, float y, Motion motion, float px = 0, float py = 0, float pz = 0) { out.push_back({mesh, x, y, 0, 180, motion, px, py, pz}); };

	// Pressing
	switch (sim.level(Upgrade::Press))
	{
	case 0: put("SM_Press_Old", 2.9f, -4.5f); part("SM_Press_Old_Head", 2.9f, -4.5f, Motion::PressHead); break;
	case 1: put("SM_Press_Restored", 2.9f, -4.5f); part("SM_Press_Restored_Head", 2.9f, -4.5f, Motion::PressHead); break;
	case 2: put("SM_Press_Hydraulic", 3.2f, -4.4f); part("SM_Press_Hydraulic_Head", 3.2f, -4.4f, Motion::PressHead); break;
	default: put("SM_Press_Pneumatic", 4.05f, -4.95f); part("SM_Press_Pneumatic_Drum", 4.05f, -4.95f, Motion::PressDrum, 0, 0, 1.42f); break;
	}
	const int press = sim.level(Upgrade::Press);
	if (press < 2) { put("SM_Crusher_Old", 3.6f, -6.9f); put("SM_Pump_Old", 2.3f, -6.6f); }
	else { put("SM_Destemmer", 2.3f, -6.6f); put("SM_Pump_Modern", press == 2 ? 1.2f : 2.6f, -4.1f); }
	if (press >= 1) put("SM_Hose", 0.5f, 4.6f);
	if (press >= 3) put("SM_SortingTable", 1.0f, -4.2f);

	// Bottling
	switch (sim.level(Upgrade::Bottling))
	{
	case 0: put("SM_Bottling_Old", -3.5f, 0); break;
	case 1: put("SM_Bottling_Semi", -3.5f, 0); break;
	case 2: put("SM_Bottling_Machine", -3.5f, 0); part("SM_Bottling_Machine_Carousel", -3.5f, 0, Motion::Carousel, -0.07f, 0.26f); break;
	default:
		put("SM_Bottling_Line", -3.5f, 0);
		part("SM_Bottling_Line_Carousel", -3.5f, 0, Motion::Carousel, -0.10f, 1.85f);
		part("SM_Bottling_Line_Turntable", -3.5f, 0, Motion::Carousel, 0, 3.85f);
	}
	put("SM_BottleRack", -3.3f, 7.8f, -90);
	addCrates(sim, out);
	addBottles(sim, out);

	// Fermenting: grandma's vats keep their place until the big tanks need it, then retire to the front corner.
	const int tanks = sim.level(Upgrade::Tanks);
	const bool retired = tanks >= 4;
	put("SM_Vat_Old", retired ? -3.5f : 3.7f, retired ? 5.35f : -1.9f);
	if (tanks >= 1) put("SM_Vat_Oak", retired ? -3.5f : 3.7f, retired ? 6.96f : -0.1f);
	if (tanks >= 2) { put("SM_Tank_Small", 1.0f, 1.35f); put("SM_Tank_Small", 1.0f, 2.52f); }
	if (tanks >= 3) { put("SM_Tank_Medium", 1.1f, -1.85f); put("SM_Tank_Medium", 1.1f, -0.1f); }
	if (retired) { put("SM_Tank_Large", 3.7f, -1.85f); put("SM_Tank_Large", 3.7f, 0.45f); put("SM_Tank_ConcreteEgg", 3.8f, 2.4f); }

	// Ageing: more oak at every level, and at the end racks that go down like stairs towards the camera.
	put("SM_Barrel_Old_Lying", 0.4f, 6.6f); put("SM_Barrel_Old_Lying", 0.4f, 7.4f);
	const int barrels = sim.level(Upgrade::Barrels);
	if (barrels == 1 || barrels == 2) put("SM_BarrelStack", 4.4f, 4.4f);
	if (barrels == 2) { put("SM_BarrelStack", 4.4f, 6.78f); put("SM_BarrelStack", 3.2f, 6.78f); }
	for (int row = 0; row < barrels - 1 && barrels >= 3; row++)
		for (int column = 0; column < 3; column++)
			for (int up = 0; up < barrels - row; up++) put("SM_BarrelRack", 4.4f - row * 1.1f, 3.95f + column * 1.55f, 180, up * 0.80f);
	return out;
}

float wineryProgress(const Sim& sim, Task task)
{
	for (const Work& work : sim.crew.jobs)
	{
		if (work.act != (Act)(int)task || work.worker == -1) continue;
		const bool busy = work.machine || (work.worker >= 0 && work.worker < (int)sim.crew.people.size() && sim.crew.people[(size_t)work.worker].working);
		if (busy) return std::min(std::max(work.progress, 0.f), 1.f);
	}
	return -1;
}
}
