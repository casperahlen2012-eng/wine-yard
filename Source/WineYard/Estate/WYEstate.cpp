#include "Estate/WYEstate.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Game/WYGame.h"

static FString ModelOf(const wy::Sim& Sim, const wy::Tile& Tile)
{
	switch (Tile.owned ? Tile.kind : wy::Kind::None)
	{
	case wy::Kind::House: return FString::Printf(TEXT("SM_House_%d"), Sim.level(wy::Upgrade::House));
	case wy::Kind::Market: return TEXT("SM_Market");
	case wy::Kind::Bees: return TEXT("SM_Bees");
	case wy::Kind::WaterTower: return TEXT("SM_WaterTower");
	case wy::Kind::Sheep: return TEXT("SM_SheepPen");
	case wy::Kind::WorkerHouse: return TEXT("SM_WorkerHouse");
	case wy::Kind::Orchard: return TEXT("SM_Orchard");
	case wy::Kind::BarrelCellar: return TEXT("SM_BarrelCellar");
	case wy::Kind::TractorBarn: return TEXT("SM_TractorBarn");
	case wy::Kind::TankHall: return TEXT("SM_TankHall");
	case wy::Kind::TastingRoom: return TEXT("SM_TastingRoom");
	case wy::Kind::Nursery: return TEXT("SM_Nursery");
	case wy::Kind::WindMachine: return TEXT("SM_WindMachine");
	case wy::Kind::Chapel: return TEXT("SM_Chapel");
	case wy::Kind::Solar: return TEXT("SM_Solar");
	case wy::Kind::Castle: return TEXT("SM_Castle");
	default: return FString();
	}
}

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
	Game->OnTilesChanged.AddWeakLambda(this, [this] { Refresh(true); });
	Game->OnLoaded.AddWeakLambda(this, [this] { Refresh(false); });
	Refresh(false);
}

void AWYEstate::Refresh(bool bPop)
{
	const wy::Sim& Sim = UWYGame::Get(this)->GetSim();
	for (int32 i = 0; i < wy::TileCount; i++)
	{
		const wy::Tile& Tile = Sim.tiles[i];
		const FString Name = ModelOf(Sim, Tile);
		FPiece* Old = Pieces.Find(i);
		if (Old ? Old->Name == Name && Old->Turn == Tile.turn : Name.IsEmpty()) continue;
		if (Old && Old->Component.IsValid()) Old->Component->DestroyComponent();
		Pieces.Remove(i);
		if (Name.IsEmpty()) continue;
		FPiece Piece;
		Piece.Name = Name;
		Piece.Turn = Tile.turn;
		Piece.Shown = bPop ? 0.f : 1.f;
		if (UStaticMesh* Asset = UWYGame::Mesh(Name))
		{
			UStaticMeshComponent* Component = NewObject<UStaticMeshComponent>(this);
			Component->SetStaticMesh(Asset);
			Component->SetMobility(EComponentMobility::Movable);
			Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Component->SetupAttachment(RootComponent);
			float X, Y;
			wy::Sim::centre(i, X, Y);
			Component->SetWorldLocationAndRotation(UWYGame::ToWorld(X, Y), FRotator(0, Tile.turn * 60.f, 0));
			if (bPop) Component->SetRelativeScale3D(FVector(0.01f));
			Component->RegisterComponent();
			Piece.Component = Component;
		}
		Pieces.Add(i, MoveTemp(Piece));
	}
}

void AWYEstate::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	for (auto& [Tile, Piece] : Pieces)
	{
		if (Piece.Shown >= 1.f || !Piece.Component.IsValid()) continue;
		Piece.Shown = FMath::Min(Piece.Shown + DeltaTime * 1.6f, 1.f);
		// Springs up a little too far and settles, wide while it is still low.
		const float T = Piece.Shown - 1.f, High = 1.f + T * T * (2.7f * T + 1.7f);
		Piece.Component->SetRelativeScale3D(FVector(FMath::Clamp(1.6f - 0.6f * High, 0.6f, 1.2f), FMath::Clamp(1.6f - 0.6f * High, 0.6f, 1.2f), FMath::Max(High, 0.01f)));
	}
}
