// The view on the estate, angled from above. The movement itself is wy::ViewRig (Core/ViewRig.h).
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "Core/ViewRig.h"
#include "WYCameraPawn.generated.h"

class UCameraComponent;

UCLASS()
class AWYCameraPawn : public APawn
{
	GENERATED_BODY()
public:
	AWYCameraPawn();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	/** Glides to a place in metres. A distance of 0 keeps the current one. */
	UFUNCTION(BlueprintCallable, Category = "Wine Yard")
	void GlideTo(FVector2D Metres, float Distance = 0.f);

	/** The same, close enough to see what is going on there. The interface calls this by name. */
	UFUNCTION(BlueprintCallable, Category = "Wine Yard")
	void FocusOn(FVector2D Metres);

	wy::ViewRig Rig;

private:
	UPROPERTY() TObjectPtr<USceneComponent> Focus;
	UPROPERTY() TObjectPtr<UCameraComponent> Camera;
	void ResetView();
	void Apply();
};
