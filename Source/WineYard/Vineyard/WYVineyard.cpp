#include "Vineyard/WYVineyard.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Game/WYGame.h"

namespace
{
constexpr int32 PlotsPerFrame = 3;     // spreads a change of season over a second or so
constexpr float WindRange = 7000.f;    // centimetres; further away the leaves stand still

enum ELeaf { Bare, Spring, Half, Full };

FTransform OnGround(float X, float Y, float Yaw, const FVector& Scale)
{
	return FTransform(FRotator(0, Yaw, 0), UWYGame::ToWorld(X, Y), Scale);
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
	Views.SetNum(wy::GridPlots * wy::GridPlots);
	for (int32 i = 0; i < Views.Num(); i++)
		if (LookOf(i) != Views[i].Look) Rebuild(i);
}

void AWYVineyard::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	for (int32 Seen = 0, Built = 0; Seen < Views.Num() && Built < PlotsPerFrame; Seen++)
	{
		Cursor = (Cursor + 1) % Views.Num();
		if (LookOf(Cursor) != Views[Cursor].Look) { Rebuild(Cursor); Built++; }
	}
}

// Packs all that is visible of a plot into one number, so that it is only rebuilt when something shows.
uint32 AWYVineyard::LookOf(int32 Plot) const
{
	const UWYGame* Game = UWYGame::Get(this);
	if (!Game) return 0;
	const wy::Sim& Sim = Game->GetSim();
	const wy::Plot& P = Sim.plots[Plot];
	if (!Sim.plotOwned(Plot) || P.state == wy::PlotState::Blocked) return 0;
	uint32 Look = 1 | uint32(P.state) << 1;                                         // 4 bits
	if (P.state != wy::PlotState::Overgrown) Look |= uint32(FMath::Clamp(int32(P.weeds * 5.f), 0, 4)) << 4;   // 3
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
	Look |= uint32(P.drip) << 21 | uint32(P.age > 15.f) << 22;
	Look |= uint32(P.crop < 0.5f ? 1 : 0) << 23;
	return Look;
}

UInstancedStaticMeshComponent* AWYVineyard::AddPart(FPlotView& View, const FString& Mesh, const TArray<FTransform>& Where, TConstArrayView<float> Custom, bool bShadow)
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

void AWYVineyard::Scatter(FPlotView& View, const TCHAR* Mesh, int32 Count, FRandomStream& Rng, float CentreX, float CentreY, float MinScale, float MaxScale, bool bBetweenRows)
{
	const float RowGap = 2.f * wy::PlotInner / wy::RowsPerPlot;
	TArray<FTransform> Where;
	for (int32 i = 0; i < Count; i++)
	{
		const float X = CentreX + Rng.FRandRange(-1.f, 1.f) * wy::PlotInner;
		float Y = CentreY + Rng.FRandRange(-1.f, 1.f) * wy::PlotInner;
		if (bBetweenRows) Y = CentreY - wy::PlotInner + (Rng.RandRange(0, wy::RowsPerPlot - 1) + 0.5f + Rng.FRandRange(-0.42f, 0.42f)) * RowGap;
		Where.Add(OnGround(X, Y, Rng.FRandRange(0.f, 360.f), FVector(Rng.FRandRange(MinScale, MaxScale))));
	}
	AddPart(View, Mesh, Where, {});
}

void AWYVineyard::Rebuild(int32 Plot)
{
	FPlotView& View = Views[Plot];
	for (const TWeakObjectPtr<UInstancedStaticMeshComponent>& Part : View.Parts)
		if (Part.IsValid()) Part->DestroyComponent();
	View.Parts.Reset();
	View.Look = LookOf(Plot);
	if (!View.Look) return;

	const wy::Sim& Sim = UWYGame::Get(this)->GetSim();
	const wy::Plot& P = Sim.plots[Plot];
	FRandomStream Rng(Plot * 7919 + 17);
	float CX, CY;
	wy::Sim::plotCentre(Plot, CX, CY);

	if (P.state == wy::PlotState::Overgrown)
	{
		Scatter(View, TEXT("SM_Bramble_A"), 9 + Rng.RandRange(0, 6), Rng, CX, CY, 0.7f, 1.35f, false);
		Scatter(View, TEXT("SM_Bramble_B"), 8 + Rng.RandRange(0, 5), Rng, CX, CY, 0.7f, 1.3f, false);
		Scatter(View, TEXT("SM_GrassTall"), 260, Rng, CX, CY, 0.8f, 1.5f, false);
		Scatter(View, TEXT("SM_Poppies"), Rng.RandRange(0, 14), Rng, CX, CY, 0.9f, 1.4f, false);
		return;
	}

	const int32 Weeds = FMath::Clamp(int32(P.weeds * 5.f), 0, 4);
	if (Weeds > 0)
	{
		Scatter(View, TEXT("SM_Weed"), Weeds * 38, Rng, CX, CY, 0.6f, 1.1f + 0.12f * Weeds, P.planted());
		Scatter(View, TEXT("SM_Grass_C"), Weeds * 75, Rng, CX, CY, 0.7f, 1.4f, P.planted());
	}
	if (!P.planted()) return;

	const uint32 Look = View.Look;
	const int32 Age = Look >> 10 & 3, Leaves = Look >> 12 & 3, Grapes = Look >> 15 & 7;
	const bool bCanes = Look >> 14 & 1, bOld = Look >> 22 & 1;
	const wy::VarietyInfo& Info = wy::info(P.variety);
	const float RowGap = 2.f * wy::PlotInner / wy::RowsPerPlot, VineGap = 2.f * wy::PlotInner / wy::VinesPerRow;

	TArray<FTransform> Vines[3], Rows;
	for (int32 r = 0; r < wy::RowsPerPlot; r++)
	{
		const float Y = CY - wy::PlotInner + (r + 0.5f) * RowGap;
		// A trellis is one long piece, so it leans with the slope of the hill.
		const FVector A = UWYGame::ToWorld(CX - wy::PlotInner, Y), B = UWYGame::ToWorld(CX + wy::PlotInner, Y);
		FVector Middle = UWYGame::ToWorld(CX, Y);
		Rows.Add(FTransform(FRotator(FMath::RadiansToDegrees(FMath::Atan2(B.Z - A.Z, B.X - A.X)), 0, 0), Middle));
		for (int32 v = 0; v < wy::VinesPerRow; v++)
		{
			const float X = CX - wy::PlotInner + (v + 0.5f) * VineGap;
			// Neglected fields have gaps where a vine has died.
			const bool bGap = bOld && Rng.FRand() < 0.10f;
			const float Size = (Age == 0 ? 0.9f : 0.70f + 0.11f * Age) * Rng.FRandRange(0.9f, 1.1f);
			const float Turn = Rng.FRand() < 0.5f ? 180.f : 0.f;
			const int32 Kind = Rng.RandRange(0, 2);
			if (!bGap) Vines[Kind].Add(OnGround(X, Y + Rng.FRandRange(-0.04f, 0.04f), Turn + Rng.FRandRange(-5.f, 5.f), FVector(1.f, 1.f, 1.f) * Size));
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
	AddPart(View, TEXT("SM_Trellis"), Rows, {});
	if (P.drip) AddPart(View, TEXT("SM_DripLine"), Rows, {}, false);
}
