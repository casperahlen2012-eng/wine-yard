#include "Crew/WYCrew.h"
#include "Animation/AnimSequence.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Crew/WYFigureAnim.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Game/WYGame.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
// The machines come from another part of the game. Until that is merged, tractors and sprinklers are not drawn.
#if __has_include("Machines/WYMachine.h")
#include "Machines/WYMachine.h"
#define WY_MACHINES 1
#else
#define WY_MACHINES 0
#endif

// Set to 1 once wy::Sim has its `Crew crew` member; until then this actor stays empty.
#define WY_CREW_IN_SIM 0

namespace
{
constexpr int32 MaxDrops = 700;
constexpr double WaterRange = 14000.0;         // centimetres from the camera; further away drops are not visible

/** Measures of the tractors, in metres. The origin is on the ground between the rear wheels. */
struct FTractorShape { FName Name; float WheelBase, HalfRear; FVector Seat; };
const FTractorShape& Shape(int32 Level)
{
	static const FTractorShape Shapes[] = {
		{ "TractorOld", 1.80f, 0.50f, FVector(-0.06, 0, 1.11) },
		{ "TractorModern", 2.00f, 0.545f, FVector(0.24, 0, 1.29) },
		{ "TractorRobot", 2.04f, 0.66f, FVector::ZeroVector } };
	return Shapes[FMath::Clamp(Level, 1, 3) - 1];
}

const TCHAR* ToolMesh(wy::HandTool Tool)
{
	static const TCHAR* Names[] = { TEXT(""), TEXT("SM_Tool_Secateurs"), TEXT("SM_Tool_Hoe"), TEXT("SM_Tool_Scythe"), TEXT("SM_Tool_Spade"),
		TEXT("SM_Tool_WateringCan"), TEXT("SM_Tool_Sprayer"), TEXT("SM_Tool_SeedBag"), TEXT("SM_Tool_Crate") };
	static_assert(UE_ARRAY_COUNT(Names) == int32(wy::HandTool::Count), "Every tool needs a model name");
	return Names[int32(Tool)];
}
FName ToolBone(wy::HandTool Tool)
{
	return Tool == wy::HandTool::Sprayer ? FName("tool_back") : Tool == wy::HandTool::SeedBag ? FName("tool_l") : Tool == wy::HandTool::Crate ? FName("tool_both") : FName("tool_r");
}
FName ImplementName(wy::Implement Implement, int32 Level)
{
	switch (Implement)
	{
	case wy::Implement::Mulcher: return "Mulcher";
	case wy::Implement::Plough: return Level == 1 ? "PloughOld" : "Cultivator";
	case wy::Implement::Spreader: return "Spreader";
	case wy::Implement::Sprayer: return "MistSprayer";
	default: return NAME_None;
	}
}

FString BodyName(const wy::Figure& F)
{
	switch (F.kind)
	{
	case wy::Kind::Worker: return FString::Printf(TEXT("SK_Worker_%d"), F.look);
	case wy::Kind::Visitor: return FString::Printf(TEXT("SK_Visitor_%d"), F.look);
	case wy::Kind::Sheep: return TEXT("SK_Sheep");
	case wy::Kind::Lamb: return TEXT("SK_Lamb");
	case wy::Kind::Hen: return TEXT("SK_Hen");
	case wy::Kind::Rooster: return TEXT("SK_Rooster");
	case wy::Kind::Dog: return TEXT("SK_Dog");
	default: return TEXT("SK_Cat");
	}
}
/** People share their clips, every animal has its own: A_Walk and A_Sheep_Walk. */
FString ClipName(const wy::Figure& F)
{
	const FString Name(wy::info(F.clip).name);
	if (F.kind == wy::Kind::Worker || F.kind == wy::Kind::Visitor) return TEXT("A_") + Name;
	return TEXT("A_") + BodyName(F).RightChop(3) + TEXT("_") + Name;
}
FVector StandInSize(wy::Kind Kind)
{
	switch (Kind)
	{
	case wy::Kind::Worker: case wy::Kind::Visitor: return FVector(0.4, 0.4, 1.75);
	case wy::Kind::Sheep: return FVector(1.0, 0.45, 0.8);
	case wy::Kind::Lamb: case wy::Kind::Dog: return FVector(0.7, 0.3, 0.55);
	default: return FVector(0.35, 0.2, 0.3);
	}
}
template <class T> T* LoadCharacter(const FString& Name)
{
	static TSet<FString> Missing;
	if (Missing.Contains(Name)) return nullptr;
	T* Asset = LoadObject<T>(nullptr, *FString::Printf(TEXT("/Game/Generated/Characters/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Asset) Missing.Add(Name);
	return Asset;
}
}

AWYCrew::AWYCrew()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AWYCrew::BeginPlay()
{
	Super::BeginPlay();
	UWYGame* Game = UWYGame::Get(this);
	if (!Game) { SetActorTickEnabled(false); return; }
	Game->OnLoaded.AddUObject(this, &AWYCrew::Restart);

	Crates = AddMany(UWYGame::Mesh(ToolMesh(wy::HandTool::Crate)));
	Water = AddMany(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
	if (Water)
	{
		Water->SetMaterial(0, UWYGame::Material(TEXT("Water")));
		Water->SetCastShadow(false);
		Drops.SetNum(MaxDrops);
		TArray<FTransform> Hidden;
		Hidden.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), MaxDrops);
		Water->AddInstances(Hidden, false, true);
	}
	Wreck = AddMachine("TractorOldWreck");
}

void AWYCrew::Restart() { Stage.reset(); }

void AWYCrew::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const UWYGame* Game = UWYGame::Get(this);
	if (!Game) return;
#if WY_CREW_IN_SIM
	// The same limit as in UWYGame::Tick, so that figures and rules cover the same time.
	const float Step = FMath::Min(DeltaTime, 0.1f);
	const wy::Crew& Crew = Game->GetSim().crew;
	ReadScene();
	Stage.update(Crew, Scene, Step, Game->Speed);
	ShowTractors();
	ShowPeople();
	ShowProps();
	ShowWater(Step * FMath::Min(Game->Speed, 2.f));
	if (Wreck.IsValid())
	{
		// Grandmother's tractor rusts away beside the house until there is a barn to repair it in.
		const wy::Spot S = Crew.home.front(6.8f, 5.2f);
		Wreck->SetWorldLocationAndRotation(UWYGame::ToWorld(S.x, S.y), FRotator(0, FMath::RadiansToDegrees(Crew.home.facing()) + 25.f, 0));
		Wreck->SetVisibility(Crew.vehicles.empty(), true);
	}
#endif
}

void AWYCrew::ReadScene()
{
	// Day, season, fields, tasting room, sheep and sprinklers are copied here when the hexagon rules are in.
	Scene = wy::CrewScene();
}

// ---------------------------------------------------------------- pieces

UWYMachineComponent* AWYCrew::AddMachine(FName Name)
{
#if WY_MACHINES
	UWYMachineComponent* Machine = NewObject<UWYMachineComponent>(this);
	Machine->SetMobility(EComponentMobility::Movable);
	Machine->SetupAttachment(RootComponent);
	Machine->RegisterComponent();
	Machine->Build(Name);
	return Machine;
#else
	return nullptr;
#endif
}

UStaticMeshComponent* AWYCrew::AddMesh(const FString& Name, USceneComponent* Parent)
{
	UStaticMesh* Asset = UWYGame::Mesh(Name);
	if (!Asset) return nullptr;
	UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
	Part->SetStaticMesh(Asset);
	Part->SetMobility(EComponentMobility::Movable);
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Part->SetupAttachment(Parent);
	Part->RegisterComponent();
	return Part;
}

UInstancedStaticMeshComponent* AWYCrew::AddMany(UStaticMesh* Mesh)
{
	if (!Mesh) return nullptr;
	UInstancedStaticMeshComponent* Many = NewObject<UInstancedStaticMeshComponent>(this);
	Many->SetStaticMesh(Mesh);
	Many->SetMobility(EComponentMobility::Movable);
	Many->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Many->SetupAttachment(RootComponent);
	Many->RegisterComponent();
	return Many;
}

UAnimSequence* AWYCrew::FindClip(const FString& Name)
{
	if (const TObjectPtr<UAnimSequence>* Known = Clips.Find(Name)) return *Known;
	UAnimSequence* Clip = LoadCharacter<UAnimSequence>(Name);
	Clips.Add(Name, Clip);
	return Clip;
}

// ---------------------------------------------------------------- people and animals

void AWYCrew::ShowPeople()
{
	const bool bNewTools = UWYGame::Get(this)->GetSim().level(wy::Upgrade::Tools) > 0;
	for (TPair<int32, FPerson>& P : People) P.Value.bSeen = false;
	for (const wy::Figure& F : Stage.figures)
	{
		FPerson* Known = People.Find(F.key);
		if (!Known)
		{
			Known = &People.Add(F.key);
			FString Name = BodyName(F);
			USkeletalMesh* Mesh = LoadCharacter<USkeletalMesh>(Name);
			if (!Mesh && F.kind == wy::Kind::Worker) Mesh = LoadCharacter<USkeletalMesh>(TEXT("SK_Worker_0"));
			if (Mesh)
			{
				USkeletalMeshComponent* Body = NewObject<USkeletalMeshComponent>(this);
				Body->SetSkeletalMeshAsset(Mesh);
				Body->SetAnimInstanceClass(UWYFigureAnim::StaticClass());
				Body->SetMobility(EComponentMobility::Movable);
				Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
				Body->bEnableUpdateRateOptimizations = true;
				Body->SetupAttachment(RootComponent);
				Body->RegisterComponent();
				Known->Body = Body;
			}
			else if (UStaticMesh* Plain = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
			{
				UStaticMeshComponent* StandIn = NewObject<UStaticMeshComponent>(this);
				StandIn->SetStaticMesh(Plain);
				StandIn->SetMobility(EComponentMobility::Movable);
				StandIn->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				StandIn->SetWorldScale3D(StandInSize(F.kind));
				StandIn->SetupAttachment(RootComponent);
				StandIn->RegisterComponent();
				Known->StandIn = StandIn;
			}
		}
		FPerson& Person = *Known;
		Person.bSeen = true;

		FTransform At(FRotator(0, FMath::RadiansToDegrees(F.heading), 0), UWYGame::ToWorld(F.x, F.y), FVector(F.scale));
		if (F.vehicle >= 0 && F.vehicle < int32(Stage.machines.size()))
		{
			const wy::Machinery& M = Stage.machines[F.vehicle];
			At = FTransform(FQuat::Identity, Shape(M.level).Seat * 100.0) * MachineAt(M);
		}
		if (UStaticMeshComponent* StandIn = Person.StandIn.Get())
			StandIn->SetWorldLocationAndRotation(At.GetLocation() + FVector(0, 0, StandInSize(F.kind).Z * 50.0), At.GetRotation());

		USkeletalMeshComponent* Body = Person.Body.Get();
		if (!Body) continue;
		Body->SetWorldTransform(At);
		if (UWYFigureAnim* Anim = Cast<UWYFigureAnim>(Body->GetAnimInstance()))
		{
			UAnimSequence* Clip = FindClip(ClipName(F));
			if (!Clip && F.clip != wy::Clip::Idle)
			{
				wy::Figure Still = F;
				Still.clip = wy::Clip::Idle;
				Clip = FindClip(ClipName(Still));
			}
			Anim->Play(Clip, F.rate, FMath::Frac(F.key * 0.618f));
		}
		if (Person.Tool != F.tool)
		{
			Person.Tool = F.tool;
			if (Person.Held.IsValid()) Person.Held->DestroyComponent();
			Person.Held = nullptr;
			if (F.tool != wy::HandTool::None)
			{
				UStaticMeshComponent* Held = bNewTools ? AddMesh(FString(ToolMesh(F.tool)) + TEXT("_New"), Body) : nullptr;
				if (!Held) Held = AddMesh(ToolMesh(F.tool), Body);
				if (Held)
				{
					Held->AttachToComponent(Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale, ToolBone(F.tool));
					Person.Held = Held;
				}
			}
		}
	}
	for (auto It = People.CreateIterator(); It; ++It)
	{
		if (It.Value().bSeen) continue;
		if (It.Value().Held.IsValid()) It.Value().Held->DestroyComponent();
		if (It.Value().Body.IsValid()) It.Value().Body->DestroyComponent();
		if (It.Value().StandIn.IsValid()) It.Value().StandIn->DestroyComponent();
		It.RemoveCurrent();
	}
}

// ---------------------------------------------------------------- tractors

/** Stands on the slope with all four wheels. */
FTransform AWYCrew::MachineAt(const wy::Machinery& M) const
{
	const FTractorShape& S = Shape(M.level);
	const float C = FMath::Cos(M.heading), N = FMath::Sin(M.heading);
	const FVector Rear = UWYGame::ToWorld(M.x, M.y), Front = UWYGame::ToWorld(M.x + C * S.WheelBase, M.y + N * S.WheelBase);
	const FVector Left = UWYGame::ToWorld(M.x + N * S.HalfRear, M.y - C * S.HalfRear), Right = UWYGame::ToWorld(M.x - N * S.HalfRear, M.y + C * S.HalfRear);
	return FTransform(FRotationMatrix::MakeFromXY(Front - Rear, Right - Left).ToQuat(), Rear);
}

void AWYCrew::ShowTractors()
{
#if WY_MACHINES
	// Children that a machine made for itself go with it.
	auto Remove = [](TWeakObjectPtr<UWYMachineComponent>& Machine)
	{
		if (!Machine.IsValid()) return;
		TArray<USceneComponent*> Parts;
		Machine->GetChildrenComponents(true, Parts);
		for (USceneComponent* Part : Parts) if (Part) Part->DestroyComponent();
		Machine->DestroyComponent();
		Machine = nullptr;
	};
	while (Tractors.Num() > int32(Stage.machines.size()))   // after loading an older game
	{
		Remove(Tractors.Last().Implement);
		Remove(Tractors.Last().Body);
		Tractors.Pop();
	}
	for (int32 i = 0; i < int32(Stage.machines.size()); i++)
	{
		const wy::Machinery& M = Stage.machines[i];
		if (!Tractors.IsValidIndex(i)) Tractors.AddDefaulted();
		FTractor& T = Tractors[i];
		if (T.Level != M.level)
		{
			Remove(T.Implement);
			Remove(T.Body);
			T.Level = M.level;
			T.Hitched = wy::Implement::None;
			T.Body = AddMachine(Shape(M.level).Name);
		}
		if (!T.Body.IsValid()) continue;
		T.Body->SetWorldTransform(MachineAt(M));
		T.Body->Drive(M.speed, FMath::RadiansToDegrees(M.steer));
		if (T.Hitched != M.implement)
		{
			Remove(T.Implement);
			T.Hitched = M.implement;
			T.Implement = AddMachine(ImplementName(M.implement, M.level));
			if (T.Implement.IsValid()) T.Body->Attach(T.Implement.Get());
		}
		if (T.Implement.IsValid())
		{
			T.Implement->SetWorking(M.working);
			T.Implement->SetLift(M.working ? 0.f : 1.f);     // up on the road, down in the field
		}
	}
#endif
}

// ---------------------------------------------------------------- crates, sprinklers and water

static void Place(UInstancedStaticMeshComponent* Many, const TArray<FTransform>& Where)
{
	if (!Many) return;
	if (Many->GetInstanceCount() == Where.Num())
	{
		if (Where.Num() > 0) Many->BatchUpdateInstancesTransforms(0, Where, true, true, true);
		return;
	}
	Many->ClearInstances();
	if (Where.Num() > 0) Many->AddInstances(Where, false, true);
}

void AWYCrew::ShowProps()
{
	TArray<FTransform> Where;
	for (const wy::Crate& C : Stage.crates) Where.Add(FTransform(FRotator(0, FMath::RadiansToDegrees(C.heading), 0), UWYGame::ToWorld(C.x, C.y)));
	// The crate is held at its middle, so it stands half its height above the ground.
	if (Crates && Crates->GetStaticMesh())
		for (FTransform& T : Where) T.AddToTranslation(FVector(0, 0, -Crates->GetStaticMesh()->GetBoundingBox().Min.Z));
	Place(Crates, Where);

#if WY_MACHINES
	const std::vector<wy::Spot>& Wet = Scene.sprinkled;
	while (Sprinklers.Num() < int32(Wet.size())) Sprinklers.Add(AddMachine("Sprinkler"));
	for (int32 i = 0; i < Sprinklers.Num(); i++)
	{
		if (!Sprinklers[i].IsValid()) continue;
		const bool bUsed = i < int32(Wet.size());
		Sprinklers[i]->SetVisibility(bUsed, true);
		if (!bUsed) continue;
		Sprinklers[i]->SetWorldLocation(UWYGame::ToWorld(Wet[i].x, Wet[i].y));
		Sprinklers[i]->SetWorking(true);
	}
#endif
}

void AWYCrew::ShowWater(float DeltaTime)
{
	if (!Water || DeltaTime <= 0.f) return;
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const FVector Eye = Player && Player->PlayerCameraManager ? Player->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;

	auto Spray = [&](const FVector& From, float PerSecond, TFunctionRef<FVector()> Speed, float Size, float Life)
	{
		const float Wanted = PerSecond * DeltaTime;
		for (int32 n = int32(Wanted) + (Rng.FRand() < FMath::Frac(Wanted) ? 1 : 0); n > 0; n--)
		{
			Drops[NextDrop] = { From, Speed() * 100.0, Life, Size };
			NextDrop = (NextDrop + 1) % MaxDrops;
		}
	};
	for (const wy::Jet& J : Stage.jets)
	{
		const FVector Ground = UWYGame::ToWorld(J.x, J.y);
		if (FVector::DistSquared(Ground, Eye) > FMath::Square(WaterRange)) continue;
		const FVector Ahead(FMath::Cos(J.heading), FMath::Sin(J.heading), 0), Side(-Ahead.Y, Ahead.X, 0);
		auto Jitter = [this](float Amount) { return Rng.VRand() * Amount; };
		switch (J.type)
		{
		case wy::Jet::Can:
			Spray(Ground + FVector(0, 0, 65), 70, [&] { return Ahead * 0.9 + Jitter(0.25f); }, 1.f, 0.5f);
			break;
		case wy::Jet::Mist:
			Spray(Ground + FVector(0, 0, 95), 60, [&] { return Ahead * 2.4 + Jitter(0.7f); }, 0.6f, 0.45f);
			break;
		case wy::Jet::Boom:
			for (int32 s = -1; s <= 1; s += 2) Spray(Ground + FVector(0, 0, 90) + Side * (s * 40.0), 90, [&] { return Side * (s * 3.0) + Jitter(0.9f); }, 0.6f, 0.5f);
			break;
		default:
			for (int32 s = -1; s <= 1; s += 2) Spray(Ground + FVector(0, 0, 120), 70, [&] { return Ahead * (s * Rng.FRandRange(4.f, 8.f)) + FVector(0, 0, 4.2) + Jitter(0.3f); }, 1.3f, 1.1f);
		}
	}

	TArray<FTransform> Where;
	Where.Reserve(MaxDrops);
	bool bAny = false;
	for (FDrop& D : Drops)
	{
		if (D.Life <= 0.f) { Where.Add(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector)); continue; }
		bAny = true;
		D.Life -= DeltaTime;
		D.Speed.Z -= 981.0 * DeltaTime;
		D.At += D.Speed * DeltaTime;
		// The basic sphere is one metre: 1.4 cm wide drops, drawn out along their way.
		const double Long = FMath::Clamp(D.Speed.Size() / 100.0, 1.0, 6.0);
		Where.Add(FTransform(D.Speed.ToOrientationQuat(), D.At, FVector(0.014 * Long, 0.014, 0.014) * D.Size));
	}
	Water->SetVisibility(bAny);
	if (bAny) Water->BatchUpdateInstancesTransforms(0, Where, true, true, true);
}
