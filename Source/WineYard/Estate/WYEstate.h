// Grandmother's house in every stage of its restoration, the old barn, and the buildings the player adds.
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
		TWeakObjectPtr<UStaticMeshComponent> Component;
		TFunction<bool()> Visible;
		float Shown = 0.f;             // 0 hidden, 1 standing; in between it rises from the ground
	};
	TArray<FPiece> Pieces;
	bool bSettled = false;

	void Add(const TCHAR* Mesh, float X, float Y, float Yaw, TFunction<bool()> Visible);
	void Refresh();
	void Jump();                       // after loading there is nothing to animate
};
