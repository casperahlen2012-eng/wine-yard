#include "Equipment/EquipmentLayout.h"
#include <algorithm>

// The presses, crushers and bottling stand on the west side of the barn, around the spot where the rules send the
// workers. Vats stand along the front of the barn, steel tanks beside the tank hall, barrels around the barrel cellar.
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
		const int column = i / 3 % 4, row = i / 12, up = i % 3;
		out.push_back({crates[(size_t)i], 26.5f - row * 0.5f, -24.6f + column * 0.68f, up * 0.295f, 180.f + (float)((i * 7) % 5 - 2)});
	}
}

static void addBottles(const Sim& sim, std::vector<Machine>& out)
{
	int count = 0;
	for (const BottleLot& lot : sim.bottles) count += lot.count;
	if (count <= 72)
	{
		for (int i = 0; i < (count + 5) / 6; i++)
			out.push_back({"SM_Carton", 41.4f + (i % 6) * 0.32f, -22.6f, (i / 6) * 0.32f, 90.f + (float)((i * 5) % 7 - 3)});
		return;
	}
	static const float places[] = {42.0f, 43.3f, 49.2f, 50.5f};
	for (int i = 0; i < std::min(4, (count + 371) / 372); i++) out.push_back({"SM_Pallet_Cartons", places[i], -22.2f, 0, 90});
}

std::vector<Machine> equipmentLayout(const Sim& sim)
{
	std::vector<Machine> out;
	auto put = [&out](const char* mesh, float x, float y, float yaw = 180, float z = 0) { out.push_back({mesh, x, y, z, yaw}); };
	auto part = [&out](const char* mesh, float x, float y, Motion motion, float px = 0, float py = 0, float pz = 0) { out.push_back({mesh, x, y, 0, 180, motion, px, py, pz}); };

	constexpr float PressX = 29, PressY = -27;
	const int press = sim.level(Upgrade::Press);
	switch (press)
	{
	case 0: put("SM_Press_Old", PressX, PressY); part("SM_Press_Old_Head", PressX, PressY, Motion::PressHead); break;
	case 1: put("SM_Press_Restored", PressX, PressY); part("SM_Press_Restored_Head", PressX, PressY, Motion::PressHead); break;
	case 2: put("SM_Press_Hydraulic", PressX, PressY); part("SM_Press_Hydraulic_Head", PressX, PressY, Motion::PressHead); break;
	default: put("SM_Press_Pneumatic", PressX, PressY); part("SM_Press_Pneumatic_Drum", PressX, PressY, Motion::PressDrum, 0, 0, 1.42f); break;
	}
	put(press < 2 ? "SM_Crusher_Old" : "SM_Destemmer", 29, press < 2 ? -30.5f : -31.5f);
	if (press < 2) put("SM_Pump_Old", 30.4f, -32.4f); else put("SM_Pump_Modern", 31.6f, -34.2f);
	if (press >= 1) put("SM_Hose", 26.6f, -32.6f);
	if (press >= 3) put("SM_SortingTable", 26.2f, -29);

	switch (sim.level(Upgrade::Bottling))
	{
	case 0: put("SM_Bottling_Old", 29.2f, -23.2f); break;
	case 1: put("SM_Bottling_Semi", 29.2f, -23.2f); break;
	case 2: put("SM_Bottling_Machine", 29.2f, -23.1f); part("SM_Bottling_Machine_Carousel", 29.2f, -23.1f, Motion::Carousel, -0.07f, 0.26f); break;
	default:
		put("SM_Bottling_Line", 23, -28);
		part("SM_Bottling_Line_Carousel", 23, -28, Motion::Carousel, -0.10f, 1.85f);
		part("SM_Bottling_Line_Turntable", 23, -28, Motion::Carousel, 0, 3.85f);
	}
	addCrates(sim, out);
	addBottles(sim, out);

	const int tanks = sim.level(Upgrade::Tanks);
	put("SM_Vat_Old", 35, -22.1f, 90);
	if (tanks >= 1) put("SM_Vat_Oak", 36.8f, -22.1f, 90);
	if (tanks >= 2) { put("SM_Tank_Small", 31.2f, 24.2f); put("SM_Tank_Small", 31.2f, 25.7f); put("SM_Pump_Modern", 28.8f, 28.6f); put("SM_Hose", 28.6f, 30.8f); }
	if (tanks >= 3) { put("SM_Tank_Medium", 31.2f, 27.6f); put("SM_Tank_Medium", 31.2f, 29.5f); }
	if (tanks >= 4) { put("SM_Tank_Large", 31.0f, 31.9f); put("SM_Tank_Large", 31.0f, 34.4f); put("SM_Tank_ConcreteEgg", 28.6f, 24.6f); }

	put("SM_Barrel_Old_Lying", 32.2f, -30.2f); put("SM_Barrel_Old_Lying", 32.2f, -31.2f);
	const int barrels = sim.level(Upgrade::Barrels);
	static const float stacks[] = {-33.3f, -30.8f, -24.6f};
	for (int i = 0; i < (barrels == 0 ? 0 : barrels == 1 ? 1 : 3); i++) put("SM_BarrelStack", 78.2f, stacks[i]);
	for (int i = 0; i < (barrels < 3 ? 0 : barrels == 3 ? 4 : 11); i++)
		for (int up = 0; up < 4; up++) put("SM_BarrelRack", 81 + i * 1.15f, -36.7f, 180, up * 0.80f);
	return out;
}

float wineryProgress(const Sim& sim, Task task)
{
	for (const Job& job : sim.jobs)
		if (job.task == task && job.worker >= 0 && job.worker < (int)sim.workers.size() && sim.workers[(size_t)job.worker].working)
			return std::min(std::max(job.progress, 0.f), 1.f);
	return -1;
}
}
