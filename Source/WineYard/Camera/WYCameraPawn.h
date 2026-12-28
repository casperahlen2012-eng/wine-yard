// The view on the world from above and the view into the winery. The movement itself is wy::ViewRig (Core/ViewRig.h).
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

	/** The middle of the winery floor, in metres. The room stands far below the world, so nothing has to load. */
	static const FVector RoomAt;

	/** Glides to a place in metres. A distance of 0 keeps the current one. Does nothing inside. */
	UFUNCTION(BlueprintCallable, Category = "Wine Yard")
	void GlideTo(FVector2D Metres, float Distance = 0.f);
	/** The same, close enough to see what is going on there. The interface calls this by name. */
	UFUNCTION(BlueprintCallable, Category = "Wine Yard")
	void FocusOn(FVector2D Metres);

	/** Goes through the door of the house, or back out: closer to the door, a short fade, and on the other side. */
	void SetInside(bool bNewInside, FVector2D Door);
	bool IsInside() const { return bInside; }
	bool IsBetween() const { return Passing > 0.f; }

	/** The view that is on the screen. */
	wy::ViewRig& Rig() { return bInside ? Room : World; }
	const wy::ViewRig& Rig() const { return bInside ? Room : World; }
	/** Height of the floor of the current view, in metres. */
	double Floor() const { return bInside ? RoomAt.Z : 0.0; }

	wy::ViewRig World, Room;

private:
	UPROPERTY() TObjectPtr<USceneComponent> Focus;
	UPROPERTY() TObjectPtr<UCameraComponent> Camera;
	bool bInside = false, bGoal = false;
	float Passing = 0.f;               // seconds left of the walk through the door
	float DistanceOutside = 0.f;
	void ResetView();
	void Apply();
	void Fade(float From, float To, float Seconds);
};
