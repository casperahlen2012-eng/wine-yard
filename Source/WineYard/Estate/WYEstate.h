// The building on every tile that has one. New buildings pop out of the ground.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WYEstate.generated.h"

class UStaticMeshComponent;

UCLASS()
class AWYEstate : public AActor
{
	GENERATED_BODY()
public:
	AWYEstate();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	struct FPiece
	{
		FString Name;
		int32 Turn = 0;
		float Shown = 1.f;             // 0..1 while it pops up
		TWeakObjectPtr<UStaticMeshComponent> Component;
	};
	TMap<int32, FPiece> Pieces;        // by tile
	void Refresh(bool bPop);
};
