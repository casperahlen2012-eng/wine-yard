#include "Estate/WYEstate.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Game/WYGame.h"

namespace
{
	constexpr float SiteSeconds = 1.3f;
	const FVector SailHub(5.75, 46, 845.25);           // FAN_AT in Art/Blender/buildings.py, in centimetres
	const FVector LampPlaces[] = { FVector(210, -540, 280), FVector(210, 0, 280), FVector(210, 540, 280), FVector(-420, 0, 520) };
}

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
	Game->OnInsideChanged.AddUObject(this, &AWYEstate::ShowRoom);
	MakeRoom();
	Refresh(false);
}

UStaticMeshComponent* AWYEstate::Add(const FString& Name, const FTransform& Place, USceneComponent* Parent)
{
	UStaticMesh* Asset = UWYGame::Mesh(Name);
	if (!Asset) return nullptr;
	UStaticMeshComponent* Component = NewObject<UStaticMeshComponent>(this);
	Component->SetStaticMesh(Asset);
	Component->SetMobility(EComponentMobility::Movable);
	Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Component->SetupAttachment(Parent);
	Component->SetRelativeTransform(Place);
	Component->RegisterComponent();
	return Component;
}

void AWYEstate::MakeRoom()
{
	const FTransform Origin(UWYGame::RoomOrigin());
	Add(TEXT("SM_Winery_Room"), Origin, RootComponent);
	Add(TEXT("SM_Winery_Backdrop"), Origin, RootComponent);
	for (const FVector& Place : LampPlaces)            // three under the beams, one over the open side
	{
		UPointLightComponent* Lamp = NewObject<UPointLightComponent>(this);
		Lamp->SetMobility(EComponentMobility::Movable);
		Lamp->SetupAttachment(RootComponent);
		Lamp->SetRelativeLocation(UWYGame::RoomOrigin() + Place);
		Lamp->SetIntensityUnits(ELightUnits::Candelas);
		Lamp->SetIntensity(Place.X > 0 ? 15.f : 60.f);
		Lamp->SetAttenuationRadius(1600.f);
		Lamp->SetSourceRadius(12.f);
		Lamp->SetLightColor(FLinearColor(1.f, 0.82f, 0.58f));
		Lamp->SetCastShadows(Place.X < 0);
		Lamp->RegisterComponent();
		Lamps.Add(Lamp);
	}
	ShowRoom();
}

void AWYEstate::ShowRoom()
{
	for (UPointLightComponent* Lamp : Lamps) Lamp->SetVisibility(UWYGame::Get(this)->IsInside());
}

void AWYEstate::Finish(FPiece& Piece)
{
	Piece.Site = 0.f;
	UStaticMeshComponent* Component = Piece.Component.Get();
	if (!Component) return;
	if (UStaticMesh* Asset = UWYGame::Mesh(Piece.Name)) Component->SetStaticMesh(Asset);
	if (Piece.Name == TEXT("SM_WindMachine")) Piece.Sails = Add(TEXT("SM_WindMachine_Sails"), FTransform(SailHub), Component);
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
		// A house that grows or a tile that turns is not a new building.
		const bool bNew = bPop && !Old;
		if (Old)
		{
			if (Old->Sails.IsValid()) Old->Sails->DestroyComponent();
			if (Old->Component.IsValid()) Old->Component->DestroyComponent();
			Pieces.Remove(i);
		}
		if (Name.IsEmpty()) continue;
		FPiece Piece;
		Piece.Name = Name;
		Piece.Turn = Tile.turn;
		Piece.Shown = bPop ? 0.f : 1.f;
		const bool bSite = bNew && UWYGame::Mesh(TEXT("SM_BuildSite"));
		float X, Y;
		wy::Sim::centre(i, X, Y);
		const FTransform Place(FRotator(0, Tile.turn * 60.f, 0), UWYGame::ToWorld(X, Y), FVector(bPop ? 0.01f : 1.f));
		Piece.Component = Add(bSite ? FString(TEXT("SM_BuildSite")) : Name, Place, RootComponent);
		if (bSite) Piece.Site = SiteSeconds;
		else Finish(Piece);
		Pieces.Add(i, MoveTemp(Piece));
	}
}

void AWYEstate::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const wy::Sim& Sim = UWYGame::Get(this)->GetSim();
	const bool bFrost = !Sim.forecast.empty() && Sim.forecast[0] == wy::Weather::Frost;
	SailSpeed = FMath::FInterpTo(SailSpeed, bFrost ? 150.f : 22.f, DeltaTime, 0.8f);
	SailAngle = FMath::Fmod(SailAngle + SailSpeed * DeltaTime, 360.f);
	for (auto& [Tile, Piece] : Pieces)
	{
		if (Piece.Sails.IsValid()) Piece.Sails->SetRelativeRotation(FRotator(0, 0, SailAngle));
		if (Piece.Site > 0.f && (Piece.Site -= DeltaTime) <= 0.f)
		{
			Finish(Piece);
			Piece.Shown = 0.f;
		}
		if (Piece.Shown >= 1.f || !Piece.Component.IsValid()) continue;
		Piece.Shown = FMath::Min(Piece.Shown + DeltaTime * 1.6f, 1.f);
		// Springs up a little too far and settles, wide while it is still low.
		const float T = Piece.Shown - 1.f, High = 1.f + T * T * (2.7f * T + 1.7f);
		Piece.Component->SetRelativeScale3D(FVector(FMath::Clamp(1.6f - 0.6f * High, 0.6f, 1.2f), FMath::Clamp(1.6f - 0.6f * High, 0.6f, 1.2f), FMath::Max(High, 0.01f)));
	}
}
