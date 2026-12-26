// The estate as a piece of land: the wall around it, signs on land that is for sale, the way new land
// opens up, and everything that lights up on the ground under the cursor.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Core/Placement.h"
#include "WYLand.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPostProcessComponent;
class UStaticMeshComponent;
class UTexture2D;
class AWYPlayerController;

UCLASS()
class AWYLand : public AActor
{
	GENERATED_BODY()
public:
	AWYLand();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	/** One stretch of wall or one sign. It rises out of the ground and sinks back when it goes. */
	struct FPiece { FTransform Place; int32 Kind = 0; float Up = 0.f, Delay = 0.f; bool bWanted = true; };

	UPROPERTY() TObjectPtr<UPostProcessComponent> Overlay;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> View;
	UPROPERTY() TObjectPtr<UTexture2D> TileTexture;
	UPROPERTY() TObjectPtr<UTexture2D> PlotTexture;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Shapes;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Ghost;

	TMap<int64, FPiece> Pieces;
	TArray<float> Reveal;                      // per tile, 0 wild and 1 yours
	TArray<FVector2f> RevealFrom;              // where the new land starts to open up, in metres
	TArray<FVector4f> PlotLight;               // hover, selected, possible, not possible
	int32 GhostBuilding = INDEX_NONE;
	float SaleGlow = 0.f, GhostTurn = 0.f;
	FVector2f SaleTile = FVector2f::ZeroVector;
	bool bMoving = false;

	void OnLand(bool bAtOnce);
	void PlanPieces(bool bAtOnce);
	void MovePieces(float DeltaTime);
	void DrawTiles();
	void LightPlots(const AWYPlayerController* Player, float DeltaTime);
	void LightThings(const AWYPlayerController* Player, float DeltaTime);
	void ShowGhost(const AWYPlayerController* Player, float DeltaTime);
	static void Send(UTexture2D* Texture, const TArray<FColor>& Pixels);
};
