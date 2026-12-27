// The miniature world: hexagon tiles, coast, water, paths, fences, trees and flowers.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Core/WineLand.h"
#include "WYTerrain.generated.h"

class UInstancedStaticMeshComponent;
class UTexture2D;

UCLASS()
class AWYTerrain : public AActor
{
	GENERATED_BODY()
public:
	AWYTerrain();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	/** All that shows of a tile. */
	struct FLook
	{
		wy::Dress Dress = wy::Dress::Wild;
		bool bWet = false;                 // a watered field is dark
		bool operator==(const FLook& O) const { return Dress == O.Dress && bWet == O.bWet; }
	};
	using FBatch = TMap<FName, TArray<FTransform>>;

	/** The only place that reads the rules. */
	FLook LookOf(wy::Hex Hex) const;

	TArray<FLook> Looks;                   // by wy::hexIndex
	TArray<float> Age;                     // seconds since a tile changed; large when it is at rest
	bool bMoving = false;

	UPROPERTY() TMap<FName, TObjectPtr<UInstancedStaticMeshComponent>> Resting;
	UPROPERTY() TMap<FName, TObjectPtr<UInstancedStaticMeshComponent>> Moving;
	UPROPERTY() TObjectPtr<UTexture2D> Shore;

	void OnRulesChanged();
	void OnLoaded();
	/** Reads all tiles. bPop lets the ones that changed spring up. */
	void Look(bool bPop);
	void Dress(bool bMovingOnly);
	void Show(TMap<FName, TObjectPtr<UInstancedStaticMeshComponent>>& Parts, FBatch& Batch);
	void MakeCoast();
	void MakeSea();
};
