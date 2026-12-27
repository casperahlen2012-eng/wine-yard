// For the makers: poses the game and takes pictures, so that every build can be judged from the command line.
//   WineYard -game -WYShots=C:/shots [-WYDay=26] [-WYRich] [-WYView=x,y,yaw,pitch,distance;...]
// It also supplies plain light and ground while the sky and terrain parts are not merged yet.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WYPreview.generated.h"

UCLASS()
class AWYPreview : public AActor
{
	GENERATED_BODY()
public:
	AWYPreview();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	struct FView { FString Name; float X, Y, Yaw, Pitch, Distance; };
	TArray<FView> Views;
	FString Folder;
	UPROPERTY() TObjectPtr<class ACameraActor> Camera;
	int32 Index = 0;
	float Wait = 0.f;
	bool bTaken = false;

	void StandIns();
	void Prepare();
};
