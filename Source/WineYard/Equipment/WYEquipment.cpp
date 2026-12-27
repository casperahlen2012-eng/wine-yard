#include "Equipment/WYEquipment.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Game/WYGame.h"

namespace
{
constexpr float CheckEvery = 0.25f;     // seconds between looks at the rules
constexpr float RunTime = 14.f;         // an automatic machine runs this long for one batch
constexpr float HeadTravel = 25.f;      // centimetres that a press head comes down
}

AWYEquipment::AWYEquipment()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AWYEquipment::BeginPlay()
{
	Super::BeginPlay();
	UWYGame* Game = UWYGame::Get(this);
	if (!Game) return;
	Game->OnLoaded.AddUObject(this, &AWYEquipment::Forget);
	Forget();
	if (!bHasRoom) SetRoom(FTransform(UWYGame::RoomOrigin()));
}

void AWYEquipment::SetRoom(const FTransform& Origin)
{
	Room = Origin;
	bHasRoom = true;
	if (const UWYGame* Game = UWYGame::Get(this)) Rebuild(wy::equipmentLayout(Game->GetSim()));
}

FTransform AWYEquipment::Place(const wy::Machine& Machine) const
{
	return FTransform(FRotator(0, Machine.yaw, 0), FVector(Machine.x, Machine.y, Machine.z) * 100.0) * Room;
}

void AWYEquipment::Forget()
{
	const UWYGame* Game = UWYGame::Get(this);
	if (!Game) return;
	SeenPressed = Game->GetSim().pressed;
	SeenBottled = Game->GetSim().bottled;
	PressTime = BottleTime = 0.f;
}

void AWYEquipment::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const UWYGame* Game = UWYGame::Get(this);
	if (!Game || !bHasRoom) return;
	SinceCheck += DeltaTime;
	if (SinceCheck >= CheckEvery)
	{
		SinceCheck = 0.f;
		const wy::Sim& Sim = Game->GetSim();
		std::vector<wy::Machine> Wanted = wy::equipmentLayout(Sim);
		if (!(Wanted == Shown)) Rebuild(Wanted);
		if (Sim.pressed > SeenPressed) PressTime = RunTime;
		if (Sim.bottled > SeenBottled) BottleTime = RunTime;
		SeenPressed = Sim.pressed;
		SeenBottled = Sim.bottled;
	}
	if (Game->Speed > 0.f) Animate(DeltaTime);
}

void AWYEquipment::Rebuild(const std::vector<wy::Machine>& Wanted)
{
	for (const TWeakObjectPtr<USceneComponent>& Part : Parts)
		if (Part.IsValid()) Part->DestroyComponent();
	Parts.Reset();
	Moving.Reset();
	Shown = Wanted;

	auto Start = [this](UStaticMeshComponent* Component, UStaticMesh* Asset)
	{
		Component->SetStaticMesh(Asset);
		Component->SetMobility(EComponentMobility::Movable);
		Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Component->SetupAttachment(RootComponent);
		Component->RegisterComponent();
		Parts.Add(Component);
	};
	TMap<FString, TArray<FTransform>> Still;
	for (const wy::Machine& M : Wanted)
	{
		if (M.motion == wy::Motion::None) { Still.FindOrAdd(UTF8_TO_TCHAR(M.mesh)).Add(Place(M)); continue; }
		UStaticMesh* Asset = UWYGame::Mesh(UTF8_TO_TCHAR(M.mesh));
		if (!Asset) continue;
		UStaticMeshComponent* Component = NewObject<UStaticMeshComponent>(this);
		Start(Component, Asset);
		Component->SetWorldTransform(Place(M));
		Moving.Add({ M, Component });
	}
	for (const TPair<FString, TArray<FTransform>>& Group : Still)
	{
		UStaticMesh* Asset = UWYGame::Mesh(Group.Key);
		if (!Asset) continue;
		UInstancedStaticMeshComponent* Component = NewObject<UInstancedStaticMeshComponent>(this);
		Start(Component, Asset);
		Component->AddInstances(Group.Value, false, true);
	}
}

void AWYEquipment::Animate(float DeltaTime)
{
	const wy::Sim& Sim = UWYGame::Get(this)->GetSim();
	const float Pressing = wy::wineryProgress(Sim, wy::Task::Press), Bottling = wy::wineryProgress(Sim, wy::Task::Bottle);
	PressTime = FMath::Max(PressTime - DeltaTime, 0.f);
	BottleTime = FMath::Max(BottleTime - DeltaTime, 0.f);
	if (Pressing >= 0.f || PressTime > 0.f) DrumAngle = FMath::Fmod(DrumAngle + DeltaTime * 0.7f, UE_TWO_PI);
	if (Bottling >= 0.f || BottleTime > 0.f) CarouselAngle = FMath::Fmod(CarouselAngle + DeltaTime * 0.8f, UE_TWO_PI);
	if (Pressing >= 0.f) Strokes += DeltaTime;

	for (const FMoving& Part : Moving)
	{
		UStaticMeshComponent* Component = Part.Component.Get();
		if (!Component) continue;
		const wy::Machine& M = Part.Machine;
		const FVector Pivot = FVector(M.pivotX, M.pivotY, M.pivotZ) * 100.0;
		FQuat Turn = FQuat::Identity;
		FVector Shift = FVector::ZeroVector;
		if (M.motion == wy::Motion::PressDrum) Turn = FQuat(FVector::YAxisVector, DrumAngle);
		else if (M.motion == wy::Motion::Carousel) Turn = FQuat(FVector::ZAxisVector, CarouselAngle);
		else if (Pressing >= 0.f)
		{
			// The head sinks with the work. On a basket press the lever goes to and fro on its ratchet.
			Shift.Z = HeadTravel * (1.f - Pressing);
			if (Sim.level(wy::Upgrade::Press) < 2) Turn = FQuat(FVector::ZAxisVector, FMath::Sin(Strokes * 2.4f) * 0.45f);
		}
		const FTransform Local = FTransform(-Pivot) * FTransform(Turn, Pivot + Shift);
		Component->SetWorldTransform(Local * Place(M));
	}
}
