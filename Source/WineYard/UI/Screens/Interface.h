// All screens of the game. Call frame() once per drawn frame.
#pragma once
#include "Host.h"
#include "Kit.h"
#include <functional>

namespace wy::ui
{
enum class Screen { None, Main, Pause, Shop, Cellar, Market, Crew, Books, Map, Calendar, Settings, Saves, NewGame };
enum class Layer { None, Ripeness, Water, Weeds, Disease, Soil, Fertility };

struct Choice { std::string label, detail; bool enabled = true; };

class Interface
{
public:
	explicit Interface(Host& h) : host(h) {}

	/// w and h in interface units (h is 1080 / interface size).
	void frame(Painter& p, const Input& in, float w, float h, float seconds);
	std::vector<std::string>& cues() { return ui.cues; }

	/// True when the mouse or keyboard is for the interface and not for the world.
	bool capturesMouse() const { return ui.overPanel() || busy(); }
	bool capturesKeys() const { return busy(); }
	/// True while a full screen or a dialog is open. The camera and the world should wait.
	bool busy() const { return screen != Screen::None || !letters.empty() || !questions.empty(); }

	void open(Screen s);
	void close();
	Screen current() const { return screen; }
	Layer layer() const { return mapLayer; }

	void notify(const Note& n);                    // letters open on paper, everything else shows on the right
	void refuse(const std::string& why);
	void loaded();                                 // the state was replaced
	void newDay();
	/// A page of handwriting. Signed is the name below it.
	void letter(const std::string& title, const std::string& text, const std::string& signedBy = "Mamie");
	/// A question with up to four answers. The picture is a name in Content/UI/Pictures, or empty.
	void ask(const std::string& title, const std::string& text, const std::vector<Choice>& choices, std::function<void(int)> answer, const std::string& picture = "");
	/// Other parts can add a page to the ledger, for example achievements. It draws inside the given area.
	void addBookPage(const std::string& title, std::function<void(Kit&, Rect)> draw) { pages.push_back({title, std::move(draw)}); }

	int shopTab = 0, marketTab = 0, crewTab = 0, bookTab = 0;
	int shopVariety = 0;

private:
	struct Toast { Note note; float age = 0; bool refusal = false; };
	struct Letter { std::string title, text, by; };
	struct Question { std::string title, text, picture; std::vector<Choice> choices; std::function<void(int)> answer; };
	struct Page { std::string title; std::function<void(Kit&, Rect)> draw; };

	Host& host;
	Kit ui;
	Screen screen = Screen::Main, before = Screen::None;
	Layer mapLayer = Layer::None;
	std::vector<Toast> toasts;
	std::vector<Letter> letters;
	std::vector<Question> questions;
	std::vector<Page> pages;
	std::vector<Note> history;
	float opened = 1, topOpened = 1, resume = 1, moneyShown = 0, saveFlash = 0;
	bool balloonCuttings = false, started = false, moneyKnown = false, savesForLoading = true, seedMenu = false;
	bool held = false;                             // the game was paused by a screen, not by the player
	int picked = 0, pickedLot = -1, amount = 6, lastDay = -1, mapTile = -1;
	struct Offer { int lot = -1, count = 0, day = -1; float money = 0, total = 0; } offer;
	std::vector<std::vector<float>> prices;        // market index per variety, last days
	std::vector<SaveInfo> saveList;
	Settings chosen;

	Sim& sim() { return host.sim(); }
	bool attempt(const std::string& why, const char* cue = "ui_buy");
	void refusals();
	void hold();                                   // stop the clock while a screen is open
	void release();
	void confirm(const std::string& title, const std::string& text, const std::string& yes, std::function<void()> act);

	// Hud.cpp
	void hud();
	void hudMoney();
	void hudTime();
	void hudNav();
	void hudTools();
	void hudGoal();
	void hudToasts(float top);
	float hudSelection();                          // returns the bottom of the panel on the right, if any
	void hudField(int plot);                       // the balloon above a field
	void hudWorld();
	// Panels.cpp and others
	Rect sheet(const char* title, const char* icon, float w, float h);
	void shop();
	void shopPlants(Rect r);
	void shopUpgrades(Rect r);
	void shopBuildings(Rect r);
	void market();
	void marketSell(Rect r);
	void marketOrders(Rect r);
	void cellar();
	void crew();
	void crewTeam(Rect r);
	void crewHire(Rect r);
	void crewAuto(Rect r);
	void books();
	void booksMoney(Rect r);
	void booksEstate(Rect r);
	void booksNews(Rect r);
	void map();
	void calendar();
	void booksLevels(Rect r);
	void booksAchievements(Rect r);
	void booksMail(Rect r);
	// Menus.cpp
	void mainMenu();
	void pauseMenu();
	void newGame();
	void savesMenu();
	void settingsMenu();
	void letterPage();
	void questionPage();
	void beginGame();
	float saleTotal(int lot, int count);
};

// Shared between the screens
const char* key(Variety v);                        // name of the pictures
const char* icon(Task t);
const char* icon(Weather w);
const char* icon(Upgrade u);
const char* icon(Building b);
const char* key(Building b);
const char* key(Upgrade u);
const char* seasonName(int s);
const char* monthName(int dayOfYear);              // the year starts in March, a month is four days
std::string dateText(int dayOfYear);               // "12 september"
Color varietyColor(Variety v);
Color qualityColor(float q);
Color weatherColor(Weather w);
std::string workerDoes(const Sim& s, const Worker& w);
}
