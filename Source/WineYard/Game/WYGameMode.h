// Starts the game: spawns one actor for every part of the game that exists in this build.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "WYGameMode.generated.h"

UCLASS()
class AWYGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	AWYGameMode();
	virtual void StartPlay() override;
};
