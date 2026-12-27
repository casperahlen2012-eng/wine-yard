// Brings wy::Story into the game: keeps it in step with the rules, saves it, and passes its news on.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Core/Story.h"
#include "WYStory.generated.h"

class UWYGame;

DECLARE_MULTICAST_DELEGATE(FWYStorySignal);
DECLARE_MULTICAST_DELEGATE_OneParam(FWYMailSignal, const wy::Mail&);
DECLARE_MULTICAST_DELEGATE_OneParam(FWYAchievementSignal, const wy::AchievementInfo&);

UCLASS()
class AWYStory : public AActor
{
	GENERATED_BODY()
public:
	AWYStory();

	/** The story of this world, or null when there is none. Read it freely; change it with the functions below. */
	static const wy::Story* Get(const UObject* Context);
	static AWYStory* Find(const UObject* Context);
	const wy::Story& GetStory() const { return *Story; }

	FWYMailSignal OnMail;                  // a letter, diary page, tip or result came in
	FWYAchievementSignal OnAchievement;
	FWYStorySignal OnEvent;                // GetStory().event() waits for an answer
	FWYStorySignal OnCompetition;          // the competition takes entries and there is wine to enter

	/** Player actions. They return false, with the reason through UWYGame::OnRefused, when something is not possible. */
	bool Choose(int32 Choice);
	bool EnterCompetition(int32 BottleLot);
	void ReadMail(int32 Id);
	void SkipTutorial();
	void RenameDomain(const FString& Name);

	/** Own wines that the jury accepts, best first. */
	TArray<wy::BottleLot> CompetitionWines() const;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void Restart();
	void Advanced();
	void Tell();                           // sends out what is new
	// On screen, in WYStoryScreens.cpp.
	void ShowMail(const wy::Mail& Mail);
	void ShowAchievement(const wy::AchievementInfo& Achievement);
	void ShowEvent();
	void ShowCompetition();

	UWYGame* Game = nullptr;
	TUniquePtr<wy::Story> Story;
	FDelegateHandle AdvancedHandle;
	bool bEventTold = false;
	int32 CompetitionToldYear = 0;
};
