// What the cursor points at, which fields a drag covers, and where a building fits.
// Plain C++ without Unreal types, tested in Tests/view_test.cpp.
#pragma once
#include "ViewRig.h"
#include "WineSim.h"

namespace wy
{
enum class PickKind : uint8_t { None, Plot, Building, House, Barn, Worker, TileForSale, Outside };
struct Pick
{
	PickKind kind = PickKind::None;
	int index = -1;                                // plot, building, worker, or tile (ty * GridTiles + tx)
	Vec3 at;                                       // where the ray hit
	bool same(const Pick& o) const { return kind == o.kind && index == o.index; }
};

/// Where a building stands. `turn` counts quarter turns, clockwise from above.
struct Site { float x = 0, y = 0; int turn = 0; };
struct Box { float x, y, hx, hy, height; };

/// The place a building gets when the player does not choose one.
Site usualSite(Building b);
std::vector<Site> usualSites();
Box boxOf(Building b, const Site& s);
Box houseBox();
Box barnBox();

/// `slack` in metres makes people easier to click from far away.
Pick pick(const Sim& sim, const std::vector<Site>& sites, const Ray& ray, float slack = 0.4f);

/// Whole metres, with the building inside one block of fields where that is close.
Site snapSite(Building b, float x, float y, int turn);
/// Empty when the building fits here, otherwise the reason in Dutch.
std::string siteProblem(const Sim& sim, const std::vector<Site>& sites, Building b, const Site& s);
/// Fields under a building.
std::vector<int> plotsUnder(const Box& b);

/// All fields in the rectangle between two corners, nearest to the first corner first.
std::vector<int> plotsBetween(float ax, float ay, float bx, float by);
struct Brush
{
	std::vector<int> doable;                       // fields that will get the job, in order
	std::vector<int> refused;                      // fields of yours where it is not possible
	float cost = 0;
	std::string why;                               // reason for the first refusal, when nothing is doable
};
/// What a job over several fields would do and cost, with the money that is there now.
Brush previewOrder(const Sim& sim, Task t, const std::vector<int>& plots, Variety v = Variety::Merlot, bool cutting = false);
Brush applyOrder(Sim& sim, Task t, const std::vector<int>& plots, Variety v = Variety::Merlot, bool cutting = false);
Brush previewDrip(const Sim& sim, const std::vector<int>& plots);
Brush applyDrip(Sim& sim, const std::vector<int>& plots);

/// The outline of the estate as closed loops of corner points in metres, your land on the right-hand side.
struct Loop { std::vector<float> xy; };
std::vector<Loop> estateOutline(const Sim& sim);
std::vector<int> tilesForSale(const Sim& sim);
void tileCentre(int tile, float& x, float& y);
int tileAt(float x, float y);                      // -1 outside the world
/// Room for the camera: the estate plus a margin.
ViewLimits estateLimits(const Sim& sim, float margin = 45.f);
}
