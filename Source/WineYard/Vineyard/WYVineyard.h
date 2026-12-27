// Everything that grows in a field: vines in each season, trellises, grapes, weeds and brambles.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WYVineyard.generated.h"

class UInstancedStaticMeshComponent;

UCLASS()
class AWYVineyard : public AActor
{
	GENERATED_BODY()
public:
	AWYVineyard();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	struct FFieldView
	{
		uint32 Look = 0;               // what is on the screen; 0 is an empty tile
		TArray<TWeakObjectPtr<UInstancedStaticMeshComponent>> Parts;
	};
	TArray<FFieldView> Views;
	int32 Cursor = 0;

	uint32 LookOf(int32 Tile) const;
	void Rebuild(int32 Tile);
	void Scatter(FFieldView& View, const TCHAR* Mesh, int32 Count, FRandomStream& Rng, FVector2D Centre, float MinScale, float MaxScale, bool bBetweenRows);
	UInstancedStaticMeshComponent* AddPart(FFieldView& View, const FString& Mesh, const TArray<FTransform>& Where, TConstArrayView<float> Custom, bool bShadow = true);
};
