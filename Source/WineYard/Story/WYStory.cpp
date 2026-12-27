#include "Story/WYStory.h"
#include "Game/WYGame.h"
#include "EngineUtils.h"

AWYStory::AWYStory()
{
	PrimaryActorTick.bCanEverTick = false;
	Story = MakeUnique<wy::Story>(1u);
}

AWYStory* AWYStory::Find(const UObject* Context)
{
	UWorld* World = Context ? Context->GetWorld() : nullptr;
	if (!World) return nullptr;
	TActorIterator<AWYStory> It(World);
	return It ? *It : nullptr;
}
const wy::Story* AWYStory::Get(const UObject* Context)
{
	const AWYStory* Actor = Find(Context);
	return Actor ? Actor->Story.Get() : nullptr;
}

void AWYStory::BeginPlay()
{
	Super::BeginPlay();
	Game = UWYGame::Get(this);
	if (!Game) return;
	Restart();
	const TWeakObjectPtr<AWYStory> Weak(this);
	Game->RegisterSaved(TEXT("story"),
		[Weak]() { return Weak.IsValid() ? Weak->Story->save() : std::string(); },
		[Weak](const std::string& Text)
		{
			AWYStory* Self = Weak.Get();
			if (!Self) return;
			if (Text.empty() || !Self->Story->load(Text)) Self->Restart();
			Self->bEventTold = false;
			Self->CompetitionToldYear = 0;
		});
	AdvancedHandle = Game->OnAdvanced.AddUObject(this, &AWYStory::Advanced);
}

void AWYStory::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Game) Game->OnAdvanced.Remove(AdvancedHandle);
	Super::EndPlay(Reason);
}

void AWYStory::Restart()
{
	*Story = wy::Story(FPlatformTime::Cycles() | 1u);
	Story->begin(Game->GetSim());
	bEventTold = false;
	CompetitionToldYear = 0;
}

void AWYStory::Advanced()
{
	Story->update(Game->GetSim());
	Tell();
}

void AWYStory::Tell()
{
	// Copies, because a listener may answer at once and so cause more news.
	const std::vector<wy::Mail> Mail = MoveTemp(Story->freshMail);
	Story->freshMail.clear();
	for (const wy::Mail& Letter : Mail)
	{
		OnMail.Broadcast(Letter);
		ShowMail(Letter);
	}

	const std::vector<int> Achievements = MoveTemp(Story->freshAchievements);
	Story->freshAchievements.clear();
	for (const int Index : Achievements)
	{
		OnAchievement.Broadcast(wy::achievements()[Index]);
		ShowAchievement(wy::achievements()[Index]);
	}

	if (!Story->event()) bEventTold = false;
	else if (!bEventTold)
	{
		bEventTold = true;
		OnEvent.Broadcast();
		ShowEvent();
	}

	const wy::Sim& Sim = Game->GetSim();
	if (CompetitionToldYear != wy::Story::competitionYear(Sim) && Story->competitionOpen(Sim) && Story->entry() < 0 && !Story->event() && CompetitionWines().Num() > 0)
	{
		CompetitionToldYear = wy::Story::competitionYear(Sim);
		OnCompetition.Broadcast();
		ShowCompetition();
	}
}

bool AWYStory::Choose(int32 Choice)
{
	if (!Game || !Game->Try(Story->choose(Game->GetSim(), Choice))) return false;
	bEventTold = false;
	Tell();                                // the game may be paused, so do not wait for the next step
	return true;
}
bool AWYStory::EnterCompetition(int32 BottleLot) { return Game && Game->Try(Story->enterCompetition(Game->GetSim(), BottleLot)); }
void AWYStory::ReadMail(int32 Id) { Story->readMail(Id); }
void AWYStory::SkipTutorial() { if (Game) Story->skipTutorial(Game->GetSim()); }
void AWYStory::RenameDomain(const FString& Name)
{
	const FString Clean = Name.TrimStartAndEnd().Left(40);
	if (!Clean.IsEmpty()) Story->domain = TCHAR_TO_UTF8(*Clean);
}

TArray<wy::BottleLot> AWYStory::CompetitionWines() const
{
	TArray<wy::BottleLot> Wines;
	if (Game) for (const wy::BottleLot& Lot : Game->GetSim().bottles) if (!Lot.old && Lot.count >= 3) Wines.Add(Lot);
	Wines.Sort([](const wy::BottleLot& A, const wy::BottleLot& B) { return A.quality > B.quality; });
	return Wines;
}
