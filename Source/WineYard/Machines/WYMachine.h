// Builds a tractor, implement or pump from its parts and moves them. Made for the crew, but anybody can use it.
#pragma once
#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "WYMachine.generated.h"

class UStaticMeshComponent;

/**
 * Create it, attach it to your actor, call Build() and move it around: it looks at its own movement to roll and steer the wheels.
 *
 * Origin: on the ground midway between the rear wheels for anything that drives, below the coupling for implements,
 * the middle of the footprint for the rest. The nose points to +X.
 *
 * Names: TractorOldWreck, TractorOld, TractorModern, TractorRobot, Harvester, Plough, Mulcher, Spreader, Sprayer, Trailer,
 * PumpHand, RainBarrel, Sprinkler, DripStation, DripHose, SprayDrone.
 * PloughOld and Cultivator also give the Plough, MistSprayer the Sprayer.
 */
UCLASS(ClassGroup = WineYard)
class UWYMachineComponent : public USceneComponent
{
	GENERATED_BODY()
public:
	UWYMachineComponent();

	/** Replaces whatever was built before. False when the name is unknown; NAME_None leaves it empty. */
	bool Build(FName Machine);
	FName GetMachine() const { return Name; }

	/** Level of the tractor upgrade: 0 is the wreck. */
	static FName TractorForLevel(int32 Level);

	/** Couples an implement that was built with Build(); null uncouples. Trailers swing behind, mounted tools go up and down. */
	void Couple(UWYMachineComponent* NewImplement);
	void Attach(UWYMachineComponent* NewImplement) { Couple(NewImplement); }
	UWYMachineComponent* GetImplement() const { return Implement; }

	/**
	 * Tells which way the front wheels point, in degrees, positive to the right; without it they follow from the movement.
	 * The wheels always roll with the real movement, so that they never slip. The speed only says whether it stands still.
	 */
	void Drive(float Speed, float SteerDegrees);
	/** Call it on the implement: 0 is down in the ground, 1 is up for the road. Without it SetWorking() on the tractor decides. */
	void SetLift(float NewLift) { WantedLift = FMath::Clamp(NewLift, 0.f, 1.f); }

	/** Rotors, discs, fans, pump handles and rotor blades. Also puts a mounted implement down on the ground. Passed on to the implement. */
	void SetWorking(bool bNewWorking);
	/** 0 is empty, 1 is a full load of grapes or fertiliser. Passed on to the implement. */
	void SetLoad(float NewLoad);
	/** 0 is level, 1 is tipped out with the tailgate open. Eased; passed on to the implement. */
	void SetTip(float NewTip) { WantedTip = FMath::Clamp(NewTip, 0.f, 1.f); if (Implement) Implement->SetTip(NewTip); }
	/** After a teleport or a loaded game, so that the jump does not spin the wheels. */
	void ResetMovement();

	/** Places to put people, smoke and water: Driver, SteeringWheelCentre, Exhaust, Beacon, HeadlampL/R, SprayL/R, Water, Work, ... */
	bool HasSocket(FName Socket) const;
	FTransform GetMachineSocket(FName Socket) const;

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void OnComponentDestroyed(bool bDestroyingHierarchy) override;

private:
	UPROPERTY() TArray<TObjectPtr<USceneComponent>> Parts;
	UPROPERTY() TObjectPtr<UWYMachineComponent> Implement;
	FName Name;
	int32 Def = INDEX_NONE;
	TArray<float> Turn;          // current angle of each part, degrees
	FVector Offset = FVector::ZeroVector;
	FVector LastLocation = FVector::ZeroVector;
	FVector LastHitch = FVector::ZeroVector;
	float LastYaw = 0.f, Steer = 0.f, Lift = 1.f, Tip = 0.f, WantedTip = 0.f, Load = 1.f, Power = 0.f, Clock = 0.f;
	float WheelBase = 0.f, TrailLength = 0.f, TrailYaw = 0.f;
	float WantedLift = -1.f, WantedSteer = 0.f;      // a negative lift: nobody asked
	bool bWorking = false, bMoved = false, bDriven = false;

	void Clear();
	void PlaceImplement();
};
