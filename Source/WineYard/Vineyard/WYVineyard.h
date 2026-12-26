// Everything that grows in a plot: vines in each season, trellises, grapes, weeds and brambles.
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
	struct FPlotView
	{
		uint32 Look = 0;               // what is on the screen; 0 is an empty plot
		TArray<TWeakObjectPtr<UInstancedStaticMeshComponent>> Parts;
	};
	TArray<FPlotView> Views;
	int32 Cursor = 0;

	uint32 LookOf(int32 Plot) const;
	void Rebuild(int32 Plot);
	void Scatter(FPlotView& View, const TCHAR* Mesh, int32 Count, FRandomStream& Rng, float CentreX, float CentreY, float MinScale, float MaxScale, bool bBetweenRows);
	UInstancedStaticMeshComponent* AddPart(FPlotView& View, const FString& Mesh, const TArray<FTransform>& Where, TConstArrayView<float> Custom, bool bShadow = true);
};
