#include "Vineyard/WYVineyard.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Game/WYGame.h"

namespace
{
constexpr int32 TilesPerFrame = 3;     // spreads a change of season over a second or so
constexpr float WindRange = 7000.f;    // centimetres; further away the leaves stand still

enum ELeaf { Bare, Spring, Half, Full };

FTransform OnGround(float X, float Y, float Yaw, float Scale, float Height = 0.f)
{
	return FTransform(FRotator(0, Yaw, 0), UWYGame::ToWorld(X, Y, Height), FVector(Scale));
}
}

AWYVineyard::AWYVineyard()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AWYVineyard::BeginPlay()
{
	Super::BeginPlay();
	Views.SetNum(wy::TileCount);
	for (int32 i = 0; i < Views.Num(); i++)
		if (LookOf(i) != Views[i].Look) Rebuild(i);
}

void AWYVineyard::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	for (int32 Seen = 0, Built = 0; Seen < Views.Num() && Built < TilesPerFrame; Seen++)
	{
		Cursor = (Cursor + 1) % Views.Num();
		if (LookOf(Cursor) != Views[Cursor].Look) { Rebuild(Cursor); Built++; }
	}
}

// Packs all that is visible of a field into one number, so that it is only rebuilt when something shows.
uint32 AWYVineyard::LookOf(int32 Tile) const
{
	const UWYGame* Game = UWYGame::Get(this);
	if (!Game) return 0;
	const wy::Sim& Sim = Game->GetSim();
	const wy::Tile& P = Sim.tiles[Tile];
	if (!P.field()) return 0;
	uint32 Look = 1 | uint32(P.state) << 1;                                         // 4 bits
	if (P.state != wy::FieldState::Overgrown) Look |= uint32(FMath::Clamp(int32(P.weeds * 5.f), 0, 4)) << 4;   // 3
	if (!P.planted()) return Look;
	const float Leaf = Sim.leafAmount();
	const int32 Season = Sim.season();
	const uint32 Leaves = Leaf < 0.06f ? Bare : Leaf < 0.38f ? Spring : Leaf < 0.72f ? Half : Full;
	const bool bCanes = Leaves != Bare || (Season == 3 && !P.pruned);
	const bool bGrapes = !P.harvested && P.ripeness > 0.02f && P.maturity > 0.12f;
	Look |= uint32(P.variety) << 7;                                                 // 3
	Look |= uint32(P.maturity < 0.15f ? 0 : FMath::Clamp(1 + int32(P.maturity * 3.f), 1, 3)) << 10;           // 2
	Look |= Leaves << 12 | uint32(bCanes) << 14;                                    // 3
	Look |= uint32(bGrapes ? 1 + FMath::Clamp(int32(P.ripeness * 5.f), 0, 6) : 0) << 15;                      // 3
	Look |= uint32(FMath::Clamp(int32(P.health * 5.f), 0, 4)) << 18;                // 3
	Look |= uint32(P.age > 15.f) << 22;
	Look |= uint32(P.crop < 0.5f ? 1 : 0) << 23;
	return Look;
}

UInstancedStaticMeshComponent* AWYVineyard::AddPart(FFieldView& View, const FString& Mesh, const TArray<FTransform>& Where, TConstArrayView<float> Custom, bool bShadow)
{
	UStaticMesh* Asset = UWYGame::Mesh(Mesh);
	if (!Asset || Where.IsEmpty()) return nullptr;
	UInstancedStaticMeshComponent* Part = NewObject<UInstancedStaticMeshComponent>(this);
	Part->SetStaticMesh(Asset);
	Part->SetMobility(EComponentMobility::Movable);
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Part->SetCastShadow(bShadow);
	Part->WorldPositionOffsetDisableDistance = int32(WindRange);
	Part->SetNumCustomDataFloats(Custom.Num());
	Part->SetupAttachment(RootComponent);
	Part->RegisterComponent();
	Part->AddInstances(Where, false, true);
	for (int32 i = 0; i < Where.Num(); i++)
		for (int32 c = 0; c < Custom.Num(); c++) Part->SetCustomDataValue(i, c, Custom[c], false);
	Part->MarkRenderStateDirty();
	View.Parts.Add(Part);
	return Part;
}

void AWYVineyard::Scatter(FFieldView& View, const TCHAR* Mesh, int32 Count, FRandomStream& Rng, FVector2D Centre, float MinScale, float MaxScale, bool bBetweenRows)
{
	TArray<FTransform> Where;
	for (int32 i = 0; i < Count; i++)
	{
		// Anywhere on the ridges, or in the furrow beside one of them.
		const int32 Row = Rng.RandRange(0, wy::RowsPerField - 1);
		const float Aside = (bBetweenRows ? Rng.FRandRange(0.3f, 0.7f) : Rng.FRandRange(-0.5f, 0.5f)) * wy::RowGap;
		const float Y = FMath::Clamp(wy::Sim::rowY(Row) + Aside, -7.6f, 7.6f);
		const float X = Rng.FRandRange(-1.f, 1.f) * wy::Sim::rowHalfLength(Row);
		Where.Add(OnGround(Centre.X + X, Centre.Y + Y, Rng.FRandRange(0.f, 360.f), Rng.FRandRange(MinScale, MaxScale)));
	}
	AddPart(View, Mesh, Where, {});
}

void AWYVineyard::Rebuild(int32 Tile)
{
	FFieldView& View = Views[Tile];
	for (const TWeakObjectPtr<UInstancedStaticMeshComponent>& Part : View.Parts)
		if (Part.IsValid()) Part->DestroyComponent();
	View.Parts.Reset();
	View.Look = LookOf(Tile);
	if (!View.Look) return;

	const wy::Tile& P = UWYGame::Get(this)->GetSim().tiles[Tile];
	FRandomStream Rng(Tile * 7919 + 17);
	float CX, CY;
	wy::Sim::centre(Tile, CX, CY);
	const FVector2D Centre(CX, CY);

	if (P.state == wy::FieldState::Overgrown)
	{
		Scatter(View, TEXT("SM_Bramble_A"), Rng.RandRange(5, 7), Rng, Centre, 0.8f, 1.3f, false);
		Scatter(View, TEXT("SM_Bramble_B"), Rng.RandRange(4, 6), Rng, Centre, 0.8f, 1.3f, false);
		Scatter(View, TEXT("SM_GrassTuft"), 34, Rng, Centre, 0.9f, 1.6f, false);
		Scatter(View, TEXT("SM_Poppy"), Rng.RandRange(4, 12), Rng, Centre, 0.9f, 1.4f, false);
		return;
	}

	if (const int32 Weeds = View.Look >> 4 & 7)
	{
		Scatter(View, TEXT("SM_Weed"), Weeds * 9, Rng, Centre, 0.7f, 1.f + 0.12f * Weeds, P.planted());
		Scatter(View, TEXT("SM_GrassTuft"), Weeds * 7, Rng, Centre, 0.6f, 1.2f, P.planted());
	}
	if (!P.planted()) return;

	const uint32 Look = View.Look;
	const int32 Age = Look >> 10 & 3, Leaves = Look >> 12 & 3, Grapes = Look >> 15 & 7;
	const bool bCanes = Look >> 14 & 1, bOld = Look >> 22 & 1;
	const wy::VarietyInfo& Info = wy::info(P.variety);

	TArray<FTransform> Vines[3], Posts, Wires;
	for (int32 Row = 0; Row < wy::RowsPerField; Row++)
	{
		const int32 Count = wy::Sim::vinesInRow(Row);
		const float Y = CY + wy::Sim::rowY(Row), Half = Count * wy::VineGap * 0.5f;
		// The wire is one metre long and is stretched to the length of the row.
		Wires.Add(FTransform(FRotator::ZeroRotator, UWYGame::ToWorld(CX, Y, wy::RidgeHeight), FVector(Half * 2.f, 1.f, 1.f)));
		for (int32 v = 0; v <= Count; v += v + 2 > Count && v < Count ? 1 : 2) Posts.Add(OnGround(CX - Half + v * wy::VineGap, Y, 0, 1.f, wy::RidgeHeight));
		for (int32 v = 0; v < Count; v++)
		{
			// Neglected fields have gaps where a vine has died.
			const bool bGap = bOld && Rng.FRand() < 0.10f;
			const float Size = (Age == 0 ? 0.9f : 0.70f + 0.11f * Age) * Rng.FRandRange(0.92f, 1.08f);
			const float Turn = (Rng.FRand() < 0.5f ? 180.f : 0.f) + Rng.FRandRange(-6.f, 6.f);
			const int32 Kind = Rng.RandRange(0, 2);
			if (!bGap) Vines[Kind].Add(OnGround(CX - Half + (v + 0.5f) * wy::VineGap, Y, Turn, Size, wy::RidgeHeight));
		}
	}

	const float Sick = 1.f - (Look >> 18 & 7) / 4.f;
	const float Red = Info.red ? 0.75f : 0.05f;
	const float LeafData[] = { Sick * 0.8f, Red };
	if (Age == 0)
	{
		TArray<FTransform> All;
		for (const TArray<FTransform>& Kind : Vines) All.Append(Kind);
		AddPart(View, TEXT("SM_VineYoung_Wood"), All, {});
		if (Leaves != Bare) AddPart(View, TEXT("SM_VineYoung_Leaves"), All, LeafData);
	}
	else
	{
		static const TCHAR* LeafMesh[] = { TEXT(""), TEXT("SM_Vine_Spring_"), TEXT("SM_Vine_Half_"), TEXT("SM_Vine_Leaves_") };
		const float GrapeData[] = { FMath::Clamp((Grapes - 1) / 5.f, 0.f, 1.f), Info.red ? 1.f : 0.f };
		for (int32 k = 0; k < 3; k++)
		{
			const FString Letter = FString::Chr(TCHAR('A' + k));
			AddPart(View, bOld && k == 0 ? TEXT("SM_Vine_Old_Wood") : TEXT("SM_Vine_Wood_") + Letter, Vines[k], {});
			if (bCanes) AddPart(View, TEXT("SM_Vine_Canes_") + Letter, Vines[k], {}, false);
			if (Leaves != Bare) AddPart(View, LeafMesh[Leaves] + Letter, Vines[k], LeafData);
			if (Grapes > 0) AddPart(View, TEXT("SM_Vine_Grapes_") + Letter, Vines[k], GrapeData, false);
		}
	}
	AddPart(View, TEXT("SM_TrellisPost"), Posts, {});
	AddPart(View, TEXT("SM_TrellisWire"), Wires, {}, false);
}
