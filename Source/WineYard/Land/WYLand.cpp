#include "Land/WYLand.h"
#include "Camera/WYCameraPawn.h"
#include "Camera/WYPlayerController.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Game/WYGame.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
	const TCHAR* const LandShapeNames[] = {TEXT("SM_FieldWall_A"), TEXT("SM_FieldWall_B"), TEXT("SM_FieldWall_C"), TEXT("SM_FieldWallEnd"), TEXT("SM_SaleSign")};
	enum ELandShape { LandWallA, LandWallB, LandWallC, LandWallEnd, LandSign, LandShapeCount };
	constexpr int32 LandTilePixels = 128, LandWallsPerSide = 25;
	constexpr float LandWallLength = wy::TileSize / LandWallsPerSide;   // the wall models are 4 m long
	constexpr float LandRevealSeconds = 3.2f;
	constexpr int32 LandTileCount = wy::GridTiles * wy::GridTiles, LandPlotCount = wy::GridPlots * wy::GridPlots;
	uint8 LandByte(float V) { return uint8(FMath::Clamp(V, 0.f, 1.f) * 255.f + 0.5f); }
}

AWYLand::AWYLand()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;   // after the mouse and the camera
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Overlay = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Overlay"));
	Overlay->SetupAttachment(RootComponent);
	Overlay->bUnbound = true;
	Ghost = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ghost"));
	Ghost->SetupAttachment(RootComponent);
	Ghost->SetMobility(EComponentMobility::Movable);
	Ghost->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ghost->SetVisibility(false);
	for (int32 i = 0; i < LandShapeCount; i++)
	{
		UInstancedStaticMeshComponent* Shape = CreateDefaultSubobject<UInstancedStaticMeshComponent>(LandShapeNames[i]);
		Shape->SetupAttachment(RootComponent);
		Shape->SetMobility(EComponentMobility::Movable);
		Shape->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Shapes.Add(Shape);
	}
}

void AWYLand::BeginPlay()
{
	Super::BeginPlay();
	for (int32 i = 0; i < LandShapeCount; i++) Shapes[i]->SetStaticMesh(UWYGame::Mesh(LandShapeNames[i]));

	auto MakeTexture = [](int32 Size, TextureFilter Filter)
	{
		UTexture2D* T = UTexture2D::CreateTransient(Size, Size, PF_B8G8R8A8);
		T->SRGB = false;
		T->Filter = Filter;
		T->AddressX = TA_Clamp;
		T->AddressY = TA_Clamp;
		T->UpdateResource();
		return T;
	};
	TileTexture = MakeTexture(LandTilePixels, TF_Bilinear);
	PlotTexture = MakeTexture(wy::GridPlots, TF_Nearest);
	if (UMaterialInterface* Look = UWYGame::Material(TEXT("LandView")))
	{
		View = UMaterialInstanceDynamic::Create(Look, this);
		View->SetTextureParameterValue(TEXT("Tiles"), TileTexture);
		View->SetTextureParameterValue(TEXT("Plots"), PlotTexture);
		Overlay->AddOrUpdateBlendable(View.Get(), 1.f);
	}

	Reveal.Init(0.f, LandTileCount);
	RevealFrom.Init(FVector2f::ZeroVector, LandTileCount);
	PlotLight.Init(FVector4f(0, 0, 0, 0), LandPlotCount);
	Send(PlotTexture, {});               // all dark
	OnLand(true);
	if (UWYGame* Game = UWYGame::Get(this))
	{
		Game->OnPlotsChanged.AddWeakLambda(this, [this] { OnLand(false); });
		Game->OnLoaded.AddWeakLambda(this, [this] { OnLand(true); });
	}
}

// ---------------------------------------------------------------- the estate changes

void AWYLand::OnLand(bool bAtOnce)
{
	const UWYGame* Game = UWYGame::Get(this);
	if (!Game) return;
	const wy::Sim& Sim = Game->GetSim();
	bool bChanged = bAtOnce;
	for (int32 i = 0; i < LandTileCount; i++)
	{
		const bool bOwned = Sim.tiles[i] != 0;
		if (bAtOnce) { Reveal[i] = bOwned ? 1.f : 0.f; continue; }
		if (!bOwned || Reveal[i] > 0.f) continue;
		// New land. It opens up from the side where it touches the estate.
		bChanged = true;
		float X, Y;
		wy::tileCentre(i, X, Y);
		FVector2f From(X, Y);
		const int32 TX = i % wy::GridTiles, TY = i / wy::GridTiles;
		const FIntPoint Sides[] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
		for (const FIntPoint& Side : Sides)
		{
			const int32 NX = TX + Side.X, NY = TY + Side.Y;
			if (Sim.owned(NX, NY) && Reveal[NY * wy::GridTiles + NX] >= 1.f) { From += FVector2f(Side.X, Side.Y) * (wy::TileSize * 0.5f); break; }
		}
		RevealFrom[i] = From;
		Reveal[i] = 0.001f;
		if (const AWYPlayerController* Player = Cast<AWYPlayerController>(GetWorld()->GetFirstPlayerController()))
			if (AWYCameraPawn* Camera = Player->GetCameraPawn())
				Camera->GlideTo(FVector2D(X, Y), FMath::Max(Camera->Rig.distance(), 165.f));
	}
	if (!bChanged) return;
	PlanPieces(bAtOnce);
	DrawTiles();
}

void AWYLand::PlanPieces(bool bAtOnce)
{
	const wy::Sim& Sim = UWYGame::Get(this)->GetSim();
	if (bAtOnce) Pieces.Reset();
	for (TPair<int64, FPiece>& P : Pieces) P.Value.bWanted = false;

	auto Want = [&](int64 Key, int32 Kind, const FTransform& Place, float X, float Y)
	{
		if (FPiece* Old = Pieces.Find(Key)) { Old->bWanted = true; return; }
		FPiece New;
		New.Kind = Kind;
		New.Place = Place;
		New.Up = bAtOnce ? 1.f : 0.f;
		// Pieces around new land come up as the opening reaches them.
		if (!bAtOnce)
			for (int32 i = 0; i < LandTileCount; i++)
				if (Reveal[i] > 0.f && Reveal[i] < 1.f) New.Delay = 0.6f + FVector2f::Distance(RevealFrom[i], FVector2f(X, Y)) / 115.f * LandRevealSeconds * 0.8f;
		Pieces.Add(Key, New);
	};

	for (const wy::Loop& Loop : wy::estateOutline(Sim))
	{
		const int32 Corners = int32(Loop.xy.size()) / 2;
		for (int32 c = 0; c < Corners; c++)
		{
			const FVector2f A(Loop.xy[c * 2], Loop.xy[c * 2 + 1]), B(Loop.xy[(c + 1) % Corners * 2], Loop.xy[(c + 1) % Corners * 2 + 1]);
			const FVector2f Along = (B - A).GetSafeNormal();
			const int32 Count = FMath::RoundToInt((B - A).Size() / LandWallLength);
			auto KeyOf = [](const FVector2f& P, int32 Kind) { return (int64(FMath::RoundToInt(P.X * 2.f)) + 4096) * 1048576 + (int64(FMath::RoundToInt(P.Y * 2.f)) + 4096) * 16 + Kind; };
			for (int32 i = 0; i < Count; i++)
			{
				const FVector2f P = A + Along * (LandWallLength * (i + 0.5f));
				// The drive comes in from the front of the estate.
				if (FMath::Abs(Along.X) < 0.5f && P.X < 0.f && FMath::Abs(P.Y) < LandWallLength) continue;
				const FVector2f P0 = P - Along * (LandWallLength * 0.5f), P1 = P + Along * (LandWallLength * 0.5f);
				const float H0 = wy::terrainHeight(P0.X, P0.Y), H1 = wy::terrainHeight(P1.X, P1.Y);
				const uint32 Dice = HashCombine(GetTypeHash(FMath::RoundToInt(P.X)), GetTypeHash(FMath::RoundToInt(P.Y) * 7919));
				const FVector Line(Along.X * LandWallLength, Along.Y * LandWallLength, H1 - H0);
				const FTransform Place(Line.Rotation(), FVector(P.X, P.Y, (H0 + H1) * 0.5f) * 100.0);
				// One stretch in seven has partly fallen down.
				const int32 Kind = Dice % 7 == 0 ? LandWallC : Dice % 2 ? LandWallB : LandWallA;
				Want(KeyOf(P, 0), Kind, Place, P.X, P.Y);
			}
			const FVector Corner(A.X, A.Y, wy::terrainHeight(A.X, A.Y));
			Want(KeyOf(A, 1), LandWallEnd, FTransform(FRotator::ZeroRotator, Corner * 100.0), A.X, A.Y);
		}
	}
	// Pillars on both sides of the drive.
	for (int32 TX = 0; TX < wy::GridTiles; TX++)
	{
		const float X = TX * wy::TileSize - wy::WorldHalf;
		const int32 Row = wy::GridTiles / 2;
		if (X >= 0.f || Sim.owned(TX - 1, Row) || !Sim.owned(TX, Row)) continue;
		for (const float Y : {-LandWallLength, LandWallLength})
			Want(int64(9'000'000'000'000) + TX * 2 + (Y > 0.f ? 1 : 0), LandWallEnd, FTransform(FRotator::ZeroRotator, FVector(X, Y, wy::terrainHeight(X, Y)) * 100.0), X, Y);
	}
	// A sign on every piece of land that is for sale, just behind the wall and facing the estate.
	for (const int Tile : wy::tilesForSale(Sim))
	{
		float X, Y;
		wy::tileCentre(Tile, X, Y);
		const int32 TX = Tile % wy::GridTiles, TY = Tile / wy::GridTiles;
		const FIntPoint Sides[] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
		for (const FIntPoint& Side : Sides)
		{
			if (!Sim.owned(TX + Side.X, TY + Side.Y)) continue;
			const FVector2f P(X + Side.X * (wy::TileSize * 0.5f - 3.f) + Side.Y * 9.f, Y + Side.Y * (wy::TileSize * 0.5f - 3.f) + Side.X * 9.f);
			const FRotator Turn(0.0, FMath::RadiansToDegrees(FMath::Atan2(double(Side.Y), double(Side.X))), 0.0);
			Want(int64(8'000'000'000'000) + Tile, LandSign, FTransform(Turn, FVector(P.X, P.Y, wy::terrainHeight(P.X, P.Y)) * 100.0), P.X, P.Y);
			break;
		}
	}
	bMoving = true;
}

void AWYLand::MovePieces(float DeltaTime)
{
	if (!bMoving) return;
	bMoving = false;
	TArray<FTransform> Places[LandShapeCount];
	for (auto It = Pieces.CreateIterator(); It; ++It)
	{
		FPiece& P = It.Value();
		if (P.bWanted && P.Delay > 0.f) { P.Delay -= DeltaTime; bMoving = true; continue; }
		const float Goal = P.bWanted ? 1.f : 0.f;
		if (P.Up != Goal)
		{
			P.Up = FMath::FInterpConstantTo(P.Up, Goal, DeltaTime, 1.6f);
			bMoving = true;
		}
		if (!P.bWanted && P.Up <= 0.f) { It.RemoveCurrent(); continue; }
		FTransform T = P.Place;
		T.AddToTranslation(FVector(0.0, 0.0, -230.0 * (1.0 - FMath::InterpEaseOut(0.f, 1.f, P.Up, 3.f))));
		Places[P.Kind].Add(T);
	}
	for (int32 i = 0; i < LandShapeCount; i++)
	{
		if (!Shapes[i]->GetStaticMesh()) continue;
		if (Shapes[i]->GetInstanceCount() == Places[i].Num())
		{
			if (Places[i].Num()) Shapes[i]->BatchUpdateInstancesTransforms(0, Places[i], true, true, true);
			continue;
		}
		Shapes[i]->ClearInstances();
		Shapes[i]->AddInstances(Places[i], false, true);
	}
}

void AWYLand::DrawTiles()
{
	// Red: how much the land belongs to the estate. It fades out over the first metres outside the wall.
	TArray<FColor> Pixels;
	Pixels.Init(FColor(0, 0, 0, 255), LandTilePixels * LandTilePixels);
	constexpr float Step = 2.f * wy::WorldHalf / LandTilePixels, Fade = 16.f;
	for (int32 Tile = 0; Tile < LandTileCount; Tile++)
	{
		if (Reveal[Tile] <= 0.f) continue;
		float X, Y;
		wy::tileCentre(Tile, X, Y);
		const float Front = Reveal[Tile] * 150.f;
		auto Range = [](float Centre, int32& From, int32& To)
		{
			From = FMath::Max(0, FMath::FloorToInt((Centre - 50.f - Fade + wy::WorldHalf) / Step));
			To = FMath::Min(LandTilePixels - 1, FMath::CeilToInt((Centre + 50.f + Fade + wy::WorldHalf) / Step));
		};
		int32 X0, X1, Y0, Y1;
		Range(X, X0, X1);
		Range(Y, Y0, Y1);
		for (int32 PY = Y0; PY <= Y1; PY++) for (int32 PX = X0; PX <= X1; PX++)
		{
			const FVector2f P((PX + 0.5f) * Step - wy::WorldHalf, (PY + 0.5f) * Step - wy::WorldHalf);
			const FVector2f Out(FMath::Max(FMath::Abs(P.X - X) - 50.f, 0.f), FMath::Max(FMath::Abs(P.Y - Y) - 50.f, 0.f));
			float Clear = 1.f - FMath::SmoothStep(0.f, Fade, Out.Size());
			if (Reveal[Tile] < 1.f) Clear *= 1.f - FMath::SmoothStep(Front - 30.f, Front, FVector2f::Distance(P, RevealFrom[Tile]));
			uint8& Red = Pixels[PY * LandTilePixels + PX].R;
			Red = FMath::Max(Red, LandByte(Clear));
		}
	}
	Send(TileTexture, Pixels);
}

void AWYLand::Send(UTexture2D* Texture, const TArray<FColor>& Pixels)
{
	if (!Texture) return;
	const int32 Size = Texture->GetSizeX(), Bytes = Size * Size * int32(sizeof(FColor));
	// The render thread copies this later, so it gets its own memory.
	uint8* Data = static_cast<uint8*>(FMemory::MallocZeroed(Bytes));
	if (Pixels.Num() == Size * Size) FMemory::Memcpy(Data, Pixels.GetData(), Bytes);
	FUpdateTextureRegion2D* Region = new FUpdateTextureRegion2D(0, 0, 0, 0, Size, Size);
	Texture->UpdateTextureRegions(0, 1, Region, Size * sizeof(FColor), sizeof(FColor), Data, [](uint8* D, const FUpdateTextureRegion2D* R) { FMemory::Free(D); delete R; });
}

// ---------------------------------------------------------------- every frame

void AWYLand::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Step = FMath::Min(DeltaTime, 0.05f);
	bool bOpening = false;
	for (float& R : Reveal)
		if (R > 0.f && R < 1.f) { R = FMath::Min(1.f, R + Step / LandRevealSeconds); bOpening = true; }
	if (bOpening) DrawTiles();
	MovePieces(Step);

	const AWYPlayerController* Player = Cast<AWYPlayerController>(GetWorld()->GetFirstPlayerController());
	if (!Player || !UWYGame::Get(this)) return;
	ShowGhost(Player, Step);
	if (!View) return;
	LightPlots(Player, Step);
	LightThings(Player, Step);
}

void AWYLand::LightPlots(const AWYPlayerController* Player, float DeltaTime)
{
	const UWYGame* Game = UWYGame::Get(this);
	const FWYPointer& Pointer = Player->GetPointer();
	const bool bTool = Game->GetTool().Kind != FWYTool::EKind::None;
	TArray<FVector4f, TInlineAllocator<LandPlotCount>> Goal;
	Goal.Init(FVector4f(0, 0, 0, 0), LandPlotCount);
	if (!bTool && Pointer.Hover.kind == wy::PickKind::Plot && Game->GetSim().plots[Pointer.Hover.index].state != wy::PlotState::Blocked) Goal[Pointer.Hover.index].X = 1.f;
	if (Game->GetSelection().Plot != INDEX_NONE) Goal[Game->GetSelection().Plot].Y = 1.f;
	for (const int P : Pointer.Brush.doable) Goal[P].Z = 1.f;
	for (const int P : Pointer.Brush.refused) Goal[P].W = 1.f;

	bool bChanged = false;
	const float K = 1.f - FMath::Exp(-16.f * DeltaTime);
	for (int32 i = 0; i < LandPlotCount; i++)
	{
		if (PlotLight[i] == Goal[i]) continue;
		bChanged = true;
		PlotLight[i] += (Goal[i] - PlotLight[i]) * K;
		if (PlotLight[i].Equals(Goal[i], 0.004f)) PlotLight[i] = Goal[i];
	}
	if (!bChanged) return;
	TArray<FColor> Pixels;
	Pixels.SetNumUninitialized(LandPlotCount);
	for (int32 i = 0; i < LandPlotCount; i++) Pixels[i] = FColor(LandByte(PlotLight[i].X), LandByte(PlotLight[i].Y), LandByte(PlotLight[i].Z), LandByte(PlotLight[i].W));
	Send(PlotTexture, Pixels);
}

void AWYLand::LightThings(const AWYPlayerController* Player, float DeltaTime)
{
	const UWYGame* Game = UWYGame::Get(this);
	const wy::Sim& Sim = Game->GetSim();
	const FWYPointer& Pointer = Player->GetPointer();
	const FWYSelection& Selected = Game->GetSelection();
	const FWYTool::EKind Tool = Game->GetTool().Kind;

	// Land for sale glows when you point at it, or when you have chosen it.
	int32 Sale = Selected.TileX != INDEX_NONE ? Selected.TileY * wy::GridTiles + Selected.TileX : INDEX_NONE;
	if (Pointer.Hover.kind == wy::PickKind::TileForSale && (Tool == FWYTool::EKind::None || Tool == FWYTool::EKind::BuyLand)) Sale = Pointer.Hover.index;
	if (Sale != INDEX_NONE && Sim.canBuyTile(Sale % wy::GridTiles, Sale / wy::GridTiles))
	{
		float X, Y;
		wy::tileCentre(Sale, X, Y);
		if (FVector2f(X, Y) != SaleTile) { SaleTile = FVector2f(X, Y); SaleGlow = 0.f; }
	}
	else Sale = INDEX_NONE;
	SaleGlow = FMath::FInterpTo(SaleGlow, Sale != INDEX_NONE ? 1.f : 0.f, DeltaTime, 9.f);
	View->SetVectorParameterValue(TEXT("Sale"), FLinearColor(SaleTile.X, SaleTile.Y, SaleGlow, Sim.money >= Sim.tilePrice() ? 1.f : 0.f));

	// A line around a building and a ring around a person: x, y and half sizes, then corner radius and strength.
	auto Around = [&](const TCHAR* Box, const TCHAR* More, const wy::Footprint* Shape, float Margin, float Radius)
	{
		if (Shape) View->SetVectorParameterValue(Box, FLinearColor(Shape->x, Shape->y, Shape->halfX + Margin, Shape->halfY + Margin));
		View->SetVectorParameterValue(More, FLinearColor(Radius, Shape ? 1.f : 0.f, 0.f, 0.f));
	};
	auto Mark = [&](const TCHAR* Box, const TCHAR* More, int32 Building, int32 Worker)
	{
		if (Worker >= 0 && Worker < int32(Sim.workers.size()))
		{
			const wy::Footprint F{Sim.workers[Worker].x, Sim.workers[Worker].y, 0.f, 0.f};
			Around(Box, More, &F, 0.75f, 0.75f);
			return;
		}
		wy::Footprint F;
		if (Building == FWYSelection::HouseId) F = wy::Sim::houseFootprint();
		else if (Building == FWYSelection::BarnId) F = wy::Sim::barnFootprint();
		else if (Building >= 0 && Building < int32(wy::Building::Count) && Sim.has(wy::Building(Building))) F = Sim.footprint(wy::Building(Building));
		else { Around(Box, More, nullptr, 0.f, 0.f); return; }
		Around(Box, More, &F, 1.f, 1.2f);
	};
	int32 Building = INDEX_NONE, Worker = INDEX_NONE;
	if (Tool == FWYTool::EKind::None)
	{
		if (Pointer.Hover.kind == wy::PickKind::Building) Building = Pointer.Hover.index;
		if (Pointer.Hover.kind == wy::PickKind::House) Building = FWYSelection::HouseId;
		if (Pointer.Hover.kind == wy::PickKind::Barn) Building = FWYSelection::BarnId;
		if (Pointer.Hover.kind == wy::PickKind::Worker) Worker = Pointer.Hover.index;
	}
	Mark(TEXT("HoverBox"), TEXT("HoverMore"), Building, Worker);
	Mark(TEXT("ChosenBox"), TEXT("ChosenMore"), Selected.Building, Selected.Worker);

	if (Pointer.bPlacing)
	{
		const wy::Footprint F = wy::Sim::footprintAt(Game->GetTool().Building, Pointer.Site);
		View->SetVectorParameterValue(TEXT("SiteBox"), FLinearColor(F.x, F.y, F.halfX, F.halfY));
	}
	View->SetVectorParameterValue(TEXT("SiteState"), FLinearColor(Pointer.bPlacing ? 1.f : 0.f, Pointer.bAllowed ? 1.f : 0.f, 0.f, 0.f));
}

/** The real building, standing where it would come. The overlay colours it when it does not fit. */
void AWYLand::ShowGhost(const AWYPlayerController* Player, float DeltaTime)
{
	const FWYPointer& Pointer = Player->GetPointer();
	Ghost->SetVisibility(Pointer.bPlacing);
	if (!Pointer.bPlacing) { GhostBuilding = INDEX_NONE; return; }
	static const TCHAR* const Names[] = {TEXT("SM_TankHall"), TEXT("SM_BarrelCellar"), TEXT("SM_WorkerHouse"), TEXT("SM_WaterTower"), TEXT("SM_TastingRoom"),
		TEXT("SM_Nursery"), TEXT("SM_Bees"), TEXT("SM_SheepPen"), TEXT("SM_WeatherStation"), TEXT("SM_FrostGuard"), TEXT("SM_Solar")};
	static_assert(UE_ARRAY_COUNT(Names) == int32(wy::Building::Count), "name the model of every building");

	const int32 Building = int32(UWYGame::Get(this)->GetTool().Building);
	const FVector Goal = UWYGame::ToWorld(Pointer.Site.x, Pointer.Site.y, 0.25f);
	const float GoalTurn = Pointer.Site.turn * 90.f;
	if (Building != GhostBuilding)
	{
		GhostBuilding = Building;
		GhostTurn = GoalTurn;
		Ghost->SetStaticMesh(UWYGame::Mesh(Names[Building]));
		Ghost->SetWorldLocation(Goal);
	}
	// Whole metres would jump, so it slides to the next one.
	GhostTurn += FMath::FindDeltaAngleDegrees(GhostTurn, GoalTurn) * (1.f - FMath::Exp(-14.f * DeltaTime));
	Ghost->SetWorldLocationAndRotation(FMath::VInterpTo(Ghost->GetComponentLocation(), Goal, DeltaTime, 18.f), FRotator(0.f, GhostTurn, 0.f));
}
