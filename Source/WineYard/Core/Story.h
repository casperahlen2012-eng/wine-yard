// Story, tutorial, quests, events, clients, competition and achievements.
// Plain C++17 like the Sim. The Story watches a Sim and changes it only through
// its public state, so the Sim works without it. All texts live in StoryData.cpp.
//
// Use: story.begin(sim) on a new game, then story.update(sim) after every sim.advance().
#pragma once
#include "WineSim.h"

namespace wy
{
enum class Person : uint8_t { Mamie, Bernard, Fournier, Theo, Colette, Josiane, Delmas, Lucie, Village, Count };

/// Everything a quest, letter, event or achievement can wait for. `param` is a Variety, Kind, Upgrade or Person where noted.
enum class Metric : uint8_t
{
	Always, Day /*since the start*/, Year, Season, Month /*1..12*/, Money, MoneyBelow, Earned, Reputation, NoLoan, LoanShare,
	BottlesSold, BottlesInStock, Harvests, Pressed, Bottled, WinesStarted, BestQuality, MamieQuality, ContractsDone, LoyalClients, ClientsServed, Visitors,
	Workers, PlayerLevel, Tiles, Fields, Kinds, HasKind /*Kind*/, Level /*Upgrade*/,
	WildFields, WeededPlots, OpenedPlots, Planted, NewVines, HealthyPlots, WinterPruned, UnprunedInWinter, Varieties, MamiePlots, FullyGrown,
	DryPlots, SickPlots, WeedyPlots, RipePlots, PoorPlots,
	GrapesWaiting, OldGrapes, WineReady, BarrelLitres, TankShare,
	FrostTomorrow, HeatTomorrow, StormsSeen, FrostsSeen,
	CompetitionDay, Entered, Medals, Gold, Wins, Friendship /*Person*/, EventsAnswered, DiaryPages, QuestsDone, Count
};

/// Where the tutorial points. The screen highlights the panel, or the field in Hint::tile. Winery is inside the house.
enum class Focus : uint8_t { None, Field, Market, Shop, Winery, Orders, People, Land, House, Mail, Competition };

enum class MailKind : uint8_t { Letter, Diary, Tip, Post, Result };

struct Condition { Metric metric = Metric::Always; int param = 0; float target = 0; };
struct Objective { const char* text; Condition when; Focus focus; };

struct PersonInfo { const char* name; const char* role; const char* blurb; };
struct ChapterInfo { const char* title; const char* text; };
struct QuestInfo
{
	const char* id; int chapter; const char* after;    // after: id of the quest that must be done first, or null
	Person from; const char* title; const char* text; const char* done;
	Objective goals[3]; float money; float reputation; float xp;
	const char* event;                                 // story event that follows when the quest is done, or null
};
struct LetterInfo { const char* id; MailKind kind; Person from; const char* title; const char* text; Condition when; };
struct AchievementInfo { const char* id; const char* title; const char* text; Condition when; bool hidden; };
struct ClientInfo { const char* name; const char* contact; const char* blurb; const char* thanks; const char* loyal; const char* angry; };
struct RivalInfo { const char* estate; const char* wine; float score; float spread; float growth; };

/// What an event does. Money amounts grow with the size of the estate.
enum class Do : uint8_t { Nothing, Money, Reputation, Friendship /*Person*/, Weeds, Disease, Moisture, Fertility, Health, Crop, Demand /*Variety or -1*/, Bottles /*quality*/, Skill, ClearPlots, SpecialOrder, Xp };
struct Effect { Do what = Do::Nothing; float amount = 0; int param = 0; };  // param is the number of fields for effects on fields, 0 for all
struct Outcome { const char* text; Effect effects[3]; const char* next; int nextDays; };
struct Choice { const char* label; float cost; int bottles; float chance; Outcome good, bad; };
struct EventInfo
{
	const char* id; Person from; const char* title; const char* text;
	int seasons;                                       // bits: 1 spring, 2 summer, 4 autumn, 8 winter. 0 means only as a follow-up
	Condition needs[2]; float weight; int cooldown;
	Choice choices[3];                                 // the last choice with a label is what happens when nobody answers
};

const PersonInfo& info(Person p);
const std::vector<ChapterInfo>& chapters();
const std::vector<QuestInfo>& quests();
const std::vector<LetterInfo>& letters();
const std::vector<EventInfo>& events();
const std::vector<AchievementInfo>& achievements();
const std::vector<ClientInfo>& clients();
const std::vector<RivalInfo>& rivals();

struct Mail { int id = 0; MailKind kind{}; Person from{}; int day = 0; bool read = false; std::string title, text; };
struct ActiveEvent { int event = -1; int daysLeft = 0; float scale = 1; std::string worker; bool open() const { return event >= 0; } };
struct Hint { std::string text; Focus focus = Focus::None; int tile = -1; };
struct Standing { std::string estate, wine; float score = 0; bool own = false; };
struct CompetitionResult { int year = 0; int place = 0; int medal = 0; float prize = 0; std::string jury; std::vector<Standing> ranking; };  // medal: 0 none, 1 bronze, 2 silver, 3 gold
struct Step { std::string text; float progress = 0; bool done = false; };
struct QuestCard { std::string title, text, from, chapter; std::vector<Step> steps; float progress = 0, reward = 0, xp = 0; };   // progress is 0..1
struct AchievementCard { std::string title, text; float progress = 0; bool done = false; };
struct YearReport { int year = 0; float earned = 0, bestQuality = 0; int bottlesSold = 0, contracts = 0, visitors = 0; };

class Story
{
public:
	explicit Story(uint32_t seed = 1);
	void begin(Sim& sim);                          // a new game: hands goals and competition over to the Story
	void update(Sim& sim);                         // after every sim.advance()

	// Player actions. Like in the Sim: empty when it worked, otherwise the reason in Dutch.
	std::string canChoose(const Sim& sim, int choice) const;
	std::string choose(Sim& sim, int choice);      // answers the open event
	std::string enterCompetition(const Sim& sim, int bottleLot);
	void readMail(int id);
	void skipTutorial(Sim& sim);                   // closes chapter 1 without its rewards

	// Questions the screen asks.
	const EventInfo* event() const { return current.open() ? &events()[(size_t)current.event] : nullptr; }
	std::string eventText() const;                 // names filled in
	std::string choiceLabel(int choice) const;     // with the price
	float choiceCost(int choice) const;
	int choiceCount() const;
	std::vector<int> activeQuests() const;         // indices in quests(), main quest first
	QuestCard questCard(const Sim& sim, int quest) const;
	std::vector<AchievementCard> achievementCards(const Sim& sim) const;   // hidden ones stay a mystery until they are done
	bool questDone(int quest) const { return done[(size_t)quest] != 0; }
	int chapter() const;                           // chapter of the main quest
	float value(const Sim& sim, const Condition& c) const;
	bool met(const Sim& sim, const Condition& c) const { return value(sim, c) >= c.target; }
	Hint hint(const Sim& sim) const;               // what to do now, for the main quest
	int unread() const;
	int friendship(Person p) const { return friends[(size_t)p]; }   // 0..100
	int deliveries(int client) const { return served[(size_t)client]; }
	bool loyal(int client) const { return served[(size_t)client] >= LoyalAt; }
	bool achieved(int achievement) const { return earnedAchievements[(size_t)achievement] != 0; }
	bool competitionOpen(const Sim& sim) const;
	int entry() const { return entryLot; }         // bottle lot sent to the jury, or -1

	std::string save() const;
	bool load(const std::string& text);

	static constexpr int LoyalAt = 3;              // deliveries before a client becomes a regular
	static constexpr int AnnounceDay = 330, CompetitionDay = 14;   // entries from 1 December, the jury tastes on 15 January
	static constexpr int EventXp = 8;              // for every event that the player answers
	/** The January in which the open or next competition is judged, as a year number. */
	static int competitionYear(const Sim& sim) { return (sim.day - CompetitionDay + YearDays - 1) / YearDays + 1; }

	std::string domain = "Domaine Marguerite";     // the player can rename the estate
	std::vector<Mail> mail;
	ActiveEvent current;
	CompetitionResult lastCompetition;
	std::vector<YearReport> years;
	std::vector<int> freshAchievements;            // the screen reads and clears these two
	std::vector<Mail> freshMail;

private:
	struct Census                                  // counted once per update, so that every condition is cheap
	{
		int fields = 0, wild = 0, weeded = 0, opened = 0, planted = 0, young = 0, healthy = 0, pruned = 0, unpruned = 0, varieties = 0, mamie = 0, grown = 0;
		int dry = 0, sick = 0, weedy = 0, ripe = 0, poor = 0;
	};
	struct Due { std::string event; int day = 0; };
	struct Seen { int id = 0; std::string client; int daysLeft = 0; bool accepted = false; };

	Census count(const Sim& sim) const;
	void newDay(Sim& sim);
	void watchContracts(Sim& sim);
	void advanceQuests(Sim& sim);
	void sendLetters(Sim& sim);
	void checkAchievements(const Sim& sim);
	void startEvent(Sim& sim, int event);
	void pickEvent(Sim& sim);
	void resolve(Sim& sim, int choice);
	std::string apply(Sim& sim, const Effect& e);  // returns a short summary
	void specialOrder(Sim& sim, const std::string& client, float priceFactor, int days);
	void runCompetition(Sim& sim);
	void closeYear(Sim& sim);
	void post(Sim& sim, MailKind kind, Person from, const std::string& title, const std::string& text);
	void openQuest(Sim& sim, int quest);
	bool available(int quest) const;
	std::string fill(std::string text) const;
	void befriend(Person p, int amount);
	float random();
	float random(float lo, float hi) { return lo + (hi - lo) * random(); }
	int pick(int n) { int i = (int)(random() * (float)n); return i >= n ? n - 1 : i; }

	uint32_t rng = 1;
	int nextMail = 1, nextId = 1000000;            // ids of orders and bottles made here stay clear of the Sim's own
	int today = 0, nextEventDay = 0;
	int answered = 0, entered = 0, medals = 0, gold = 0, wins = 0, storms = 0, frosts = 0, entryLot = -1;
	int contractsSeen = 0;
	float mamieQuality = 0;
	int mamieFrom = 2000000000;                    // only bottles made after the last letter count, so lots with a higher id
	YearReport yearStart;                          // the counters when this year began
	Census census;
	std::vector<int> friends, served;
	std::vector<uint8_t> done, opened, sent, earnedAchievements;
	std::vector<int> lastRun;                      // day on which each event last happened
	std::vector<Due> due;
	std::vector<Seen> seen;
};
}
