// The building on every tile that has one, and the winery room under the house. A new tile is a building site for a moment.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WYEstate.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;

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
		float Site = 0.f;              // seconds left as a building site
		float Shown = 1.f;             // 0..1 while it pops up
		TWeakObjectPtr<UStaticMeshComponent> Component;
		TWeakObjectPtr<UStaticMeshComponent> Sails;    // only on the wind machine
	};
	TMap<int32, FPiece> Pieces;        // by tile
	float SailAngle = 0.f, SailSpeed = 0.f;            // degrees, degrees per second
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Lamps;

	void Refresh(bool bPop);
	void MakeRoom();
	void ShowRoom();
	void Finish(FPiece& Piece);                        // the site becomes the building
	UStaticMeshComponent* Add(const FString& Name, const FTransform& Place, USceneComponent* Parent);
};
