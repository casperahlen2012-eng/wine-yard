#include "Game/WYGameMode.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"

// Found by name, so that every part can be written and merged on its own.
// A class that does not exist yet is skipped.
static UClass* Part(const TCHAR* Name) { return FindObject<UClass>(nullptr, *FString::Printf(TEXT("/Script/WineYard.%s"), Name)); }

AWYGameMode::AWYGameMode()
{
	if (UClass* C = Part(TEXT("WYCameraPawn"))) DefaultPawnClass = C;
	if (UClass* C = Part(TEXT("WYPlayerController"))) PlayerControllerClass = C;
	if (UClass* C = Part(TEXT("WYHud"))) HUDClass = C;
}

void AWYGameMode::StartPlay()
{
	static const TCHAR* Parts[] = {
		TEXT("WYTerrain"), TEXT("WYSky"), TEXT("WYVineyard"), TEXT("WYEstate"), TEXT("WYEquipment"),
		TEXT("WYCrew"), TEXT("WYLand"), TEXT("WYAudio"), TEXT("WYStory"), TEXT("WYPreview") };
	for (const TCHAR* Name : Parts)
		if (UClass* C = Part(Name)) GetWorld()->SpawnActor<AActor>(C);
	Super::StartPlay();
}
