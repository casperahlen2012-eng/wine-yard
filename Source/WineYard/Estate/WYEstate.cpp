#include "Estate/WYEstate.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Game/WYGame.h"

AWYEstate::AWYEstate()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AWYEstate::BeginPlay()
{
	Super::BeginPlay();
	UWYGame* Game = UWYGame::Get(this);
	if (!Game) return;
	auto House = [Game] { return Game->GetSim().level(wy::Upgrade::House); };

	Add(TEXT("SM_House"), 62, 0, 0, [] { return true; });
	Add(TEXT("SM_House_Decay"), 62, 0, 0, [House] { return House() == 0; });
	Add(TEXT("SM_House_Shutters"), 62, 0, 0, [House] { return House() >= 1; });
	Add(TEXT("SM_House_Flowers"), 62, 0, 0, [House] { return House() >= 2; });
	Add(TEXT("SM_Grand_Garden"), 45, 0, 0, [House] { return House() >= 3; });
	Add(TEXT("SM_Barn"), 42, -29, 0, [] { return true; });

	static const TCHAR* Names[] = {
		TEXT("SM_TankHall"), TEXT("SM_BarrelCellar"), TEXT("SM_WorkerHouse"), TEXT("SM_WaterTower"), TEXT("SM_TastingRoom"), TEXT("SM_Nursery"),
		TEXT("SM_Bees"), TEXT("SM_SheepPen"), TEXT("SM_WeatherStation"), TEXT("SM_FrostGuard"), TEXT("SM_Solar") };
	static_assert(UE_ARRAY_COUNT(Names) == int32(wy::Building::Count), "Every building needs a model name");
	for (int32 b = 0; b < int32(wy::Building::Count); b++)
	{
		const wy::BuildingInfo& Info = wy::info(wy::Building(b));
		Add(Names[b], Info.x, Info.y, 0, [Game, b] { return Game->GetSim().has(wy::Building(b)); });
	}

	Game->OnPlotsChanged.AddUObject(this, &AWYEstate::Refresh);
	Game->OnLoaded.AddUObject(this, &AWYEstate::Jump);
	Jump();
}

void AWYEstate::Add(const TCHAR* Mesh, float X, float Y, float Yaw, TFunction<bool()> Visible)
{
	UStaticMesh* Asset = UWYGame::Mesh(Mesh);
	if (!Asset) return;
	UStaticMeshComponent* Component = NewObject<UStaticMeshComponent>(this);
	Component->SetStaticMesh(Asset);
	Component->SetMobility(EComponentMobility::Movable);
	Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Component->SetupAttachment(RootComponent);
	Component->SetWorldLocationAndRotation(UWYGame::ToWorld(X, Y), FRotator(0, Yaw, 0));
	Component->RegisterComponent();
	Pieces.Add({ Component, MoveTemp(Visible), 0.f });
}

void AWYEstate::Refresh() { bSettled = false; }

void AWYEstate::Jump()
{
	for (FPiece& Piece : Pieces) Piece.Shown = Piece.Visible() ? 0.999f : 0.001f;
	bSettled = false;
}

void AWYEstate::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (bSettled) return;
	bSettled = true;
	for (FPiece& Piece : Pieces)
	{
		UStaticMeshComponent* Component = Piece.Component.Get();
		if (!Component) continue;
		const float Goal = Piece.Visible() ? 1.f : 0.f;
		Piece.Shown = FMath::FInterpConstantTo(Piece.Shown, Goal, DeltaTime, Goal > 0.f ? 0.8f : 3.f);
		if (Piece.Shown != Goal) bSettled = false;
		Component->SetVisibility(Piece.Shown > 0.f);
		const float Rise = FMath::InterpEaseOut(0.f, 1.f, Piece.Shown, 3.f);
		Component->SetRelativeScale3D(FVector(1.f, 1.f, FMath::Max(Rise, 0.01f)));
	}
}
