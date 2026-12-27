// Decides which winemaking equipment stands where. Plain C++17 without Unreal, so Tests/run_equipment.sh can check it.
#pragma once
#include "Core/WineSim.h"
#include <vector>

namespace wy
{
enum class Motion : uint8_t { None, PressHead, PressDrum, Carousel };

/// One model in the winery room. Metres from the middle of the floor, and degrees; yaw 180 has the front towards the camera.
struct Machine
{
	const char* mesh;
	float x, y, z, yaw;
	Motion motion = Motion::None;
	float pivotX = 0, pivotY = 0, pivotZ = 0;      // centre of the movement, in the space of the model
	bool operator==(const Machine& o) const { return mesh == o.mesh && x == o.x && y == o.y && z == o.z && yaw == o.yaw; }
};

/// Everything to draw in the winery for this state of the game.
std::vector<Machine> equipmentLayout(const Sim& sim);

/// 0..1 while somebody is busy with this winery task, -1 when nobody is.
float wineryProgress(const Sim& sim, Task task);
}
