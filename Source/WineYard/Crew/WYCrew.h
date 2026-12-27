// Shows everybody who moves on the estate: workers, visitors, animals and tractors, with their tools, crates and water.
// CrewStage decides what they do; this actor only draws it.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Crew/CrewStage.h"
#include "WYCrew.generated.h"

class UAnimSequence;
class UInstancedStaticMeshComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;
class UWYMachineComponent;

UCLASS()
class AWYCrew : public AActor
{
	GENERATED_BODY()
public:
	AWYCrew();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	/** What everybody is doing now, for sound and the interface. Positions are in metres. */
	const wy::CrewStage& GetStage() const { return Stage; }

private:
	struct FPerson
	{
		TWeakObjectPtr<USkeletalMeshComponent> Body;
		TWeakObjectPtr<UStaticMeshComponent> StandIn;   // a plain shape for a model that does not exist yet
		TWeakObjectPtr<UStaticMeshComponent> Held;
		wy::HandTool Tool = wy::HandTool::None;
		bool bSeen = false;
	};
	struct FTractor
	{
		TWeakObjectPtr<UWYMachineComponent> Body, Implement;
		int32 Level = 0;
		wy::Implement Hitched = wy::Implement::None;
	};
	struct FDrop { FVector At, Speed; float Life = 0.f, Size = 1.f; };

	wy::CrewStage Stage;
	wy::CrewScene Scene;
	TMap<int32, FPerson> People;
	TArray<FTractor> Tractors;
	TArray<FDrop> Drops;
	int32 NextDrop = 0;
	FRandomStream Rng{ 4711 };
	TWeakObjectPtr<UWYMachineComponent> Wreck;
	TArray<TWeakObjectPtr<UWYMachineComponent>> Sprinklers;

	UPROPERTY(Transient) TMap<FString, TObjectPtr<UAnimSequence>> Clips;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Crates;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Water;

	UAnimSequence* FindClip(const FString& Name);
	UWYMachineComponent* AddMachine(FName Name);
	UStaticMeshComponent* AddMesh(const FString& Name, USceneComponent* Parent);
	UInstancedStaticMeshComponent* AddMany(class UStaticMesh* Mesh);
	FTransform MachineAt(const wy::Machinery& M) const;
	void ReadScene();                  // copies from the rules what the stage needs to know
	void ShowPeople();
	void ShowTractors();
	void ShowProps();
	void ShowWater(float DeltaTime);
	void Restart();
};
