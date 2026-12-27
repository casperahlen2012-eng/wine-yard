// The game as the interface sees it. AWYHud implements this on top of UWYGame; the tests have their own.
#pragma once
#include "../../Core/WineSim.h"
#include <string>
#include <vector>

namespace wy::ui
{
struct Selection { int plot = -1, building = -1, worker = -1, tileX = -1, tileY = -1; bool any() const { return plot >= 0 || building >= 0 || worker >= 0 || tileX >= 0; } };

struct Tool
{
	enum Kind { None, Work, Drip, BuyLand, Build } kind = None;
	Task task = Task::Clear;
	Variety variety = Variety::Merlot;
	bool cutting = false;
	Building building = Building::TankHall;
};

/// The story, copied from wherever it is kept, so the screens do not depend on it.
struct QuestStep { std::string text; float progress = 0; bool done = false; };
struct Quest { std::string title, text, from; std::vector<QuestStep> steps; float progress = 0, reward = 0; };
struct Achievement { std::string title, text; float progress = 0; bool done = false; };
/// Something that opens at a level. The picture is a name in Content/UI/Pictures, the icon is used when there is none.
struct Unlock { int level = 0; std::string name, picture, icon; };

struct Mailed { std::string title, text, from; int day = 0; };

struct SaveInfo { std::string slot, when; int year = 0, season = 0; float money = 0; bool used = false; };

struct Settings
{
	int window = 1;                                // 0 window, 1 borderless, 2 full screen
	int resolution = 0;                            // index in Host::resolutions()
	int quality = 2;                               // 0 low .. 3 very high
	int sharpness = 1;                             // 0 performance, 1 balanced, 2 quality, 3 native
	int fpsLimit = 0;                              // 0 none, 1 30, 2 60, 3 120
	bool vsync = true;
	float master = 0.8f, music = 0.6f, effects = 0.8f, ambience = 0.8f;
	float interfaceSize = 1.f;                     // 0.8 .. 1.3
	float cameraSpeed = 0.5f;
	bool edgeScroll = true, markers = true, autosave = true, pauseOnLetter = true;
};

class Host
{
public:
	virtual ~Host() = default;
	virtual Sim& sim() = 0;
	/// Passes on the answer of a Sim action. False, with a message on screen, when it was refused.
	virtual bool attempt(const std::string& reason) = 0;
	virtual float speed() const = 0;
	virtual void setSpeed(float s) = 0;
	virtual Selection selection() const = 0;
	virtual void select(const Selection& s) = 0;
	virtual Tool tool() const = 0;
	virtual void setTool(const Tool& t) = 0;
	/// Looks at a place in the world, in metres.
	virtual void focus(float x, float y) = 0;
	/// A place on the ground to interface units. False when it is behind the camera.
	virtual bool project(float x, float y, float height, float& sx, float& sy) const = 0;
	/// What the tool in hand would do under the cursor, or why it cannot. Empty when there is nothing to say.
	virtual std::string pointerHint(bool& allowed) const { allowed = true; return {}; }

	// The story. Without one the goals of the Sim are shown.
	virtual std::vector<Quest> quests() const { return {}; }      // the main quest first
	virtual std::string advice() const { return {}; }              // one sentence on what to do now
	virtual std::vector<Achievement> achievements() const { return {}; }
	virtual std::vector<Mailed> mail() const { return {}; }        // newest first
	virtual std::string domain() const { return "Domaine de Mamie"; }

	// Levels. Level 0 means that the rules have none.
	virtual int level() const { return 0; }
	virtual float levelProgress() const { return 0; }              // 0..1 to the next level
	virtual std::vector<Unlock> unlocks() const { return {}; }     // everything that opens at some level, lowest first
	virtual int levelFor(Building) const { return 0; }
	virtual int levelFor(Upgrade) const { return 0; }
	virtual int levelFor(Variety) const { return 0; }

	/// A sound with this name: ui_hover, ui_click, ui_back, ui_open, ui_buy, ui_sell, ui_refuse, ui_letter, ui_note.
	virtual void cue(const char* name) = 0;

	virtual void newGame() = 0;
	virtual std::vector<SaveInfo> saves() const = 0;   // the automatic save first, then the numbered ones
	virtual bool save(const std::string& slot) = 0;
	virtual bool load(const std::string& slot) = 0;
	virtual void erase(const std::string& slot) = 0;
	virtual void quit() = 0;

	virtual Settings settings() const = 0;
	virtual void apply(const Settings& s) = 0;
	virtual std::vector<std::string> resolutions() const = 0;
};
}
