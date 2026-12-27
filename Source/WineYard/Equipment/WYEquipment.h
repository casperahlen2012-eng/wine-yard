// Presses, tanks, barrels, bottling, crates and bottles. EquipmentLayout decides what stands where.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Equipment/EquipmentLayout.h"
#include "WYEquipment.generated.h"

class UStaticMeshComponent;

UCLASS()
class AWYEquipment : public AActor
{
	GENERATED_BODY()
public:
	AWYEquipment();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	struct FMoving
	{
		wy::Machine Machine;
		TWeakObjectPtr<UStaticMeshComponent> Component;
	};
	std::vector<wy::Machine> Shown;
	TArray<TWeakObjectPtr<USceneComponent>> Parts;
	TArray<FMoving> Moving;
	float SinceCheck = 0.f;
	float PressTime = 0.f, BottleTime = 0.f;       // seconds that an automatic machine keeps running
	float DrumAngle = 0.f, CarouselAngle = 0.f, Strokes = 0.f;
	int32 SeenPressed = 0, SeenBottled = 0;

	void Rebuild(const std::vector<wy::Machine>& Wanted);
	void Forget();                                 // a loaded game must not look like fresh work
	void Animate(float DeltaTime);
};
