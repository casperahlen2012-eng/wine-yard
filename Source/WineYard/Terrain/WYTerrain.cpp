#include "Terrain/WYTerrain.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Game/WYGame.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Math/Float16.h"

namespace
{
constexpr float PopTime = 0.7f;            // seconds in which a new tile springs up
constexpr float AtRest = 100.f;
constexpr float SwayRange = 12000.f;       // centimetres; further away the leaves stand still
constexpr int32 ShoreSize = 1024;          // pixels of the map with the distance to the shore
constexpr float ShoreHalf = 230.f;         // metres from the middle to its border; landscape_setup.py knows it too

const FName WetField(TEXT("SM_HexField_Wet"));

/** Height of a tile and size of what stands on it while it springs up: up from the water, a little too far, and back. */
float Spring(float T)
{
	T = FMath::Clamp(T, 0.f, 1.f) - 1.f;
	return 1.f + T * T * (2.7f * T + 1.7f);
}

FTransform At(float X, float Y, float Z, float Yaw, float Scale)
{
	return FTransform(FRotator(0, Yaw, 0), FVector(X, Y, Z) * 100.0, FVector(Scale));
}
}

AWYTerrain::AWYTerrain()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AWYTerrain::BeginPlay()
{
	Super::BeginPlay();
	Looks.SetNum(wy::TileCount);
	Age.Init(AtRest, wy::TileCount);
	MakeSea();
	if (UWYGame* Game = UWYGame::Get(this))
	{
		OnLoaded();
		Game->OnTilesChanged.AddUObject(this, &AWYTerrain::OnRulesChanged);
		Game->OnNewDay.AddUObject(this, &AWYTerrain::OnRulesChanged);
		Game->OnLoaded.AddUObject(this, &AWYTerrain::OnLoaded);
	}
}

AWYTerrain::FLook AWYTerrain::LookOf(int32 Tile) const
{
	const wy::Tile& T = UWYGame::Get(this)->GetSim().tiles[Tile];
	FLook Result;
	Result.bOwned = T.owned;
	if (T.owned) Result.Kind = T.kind;
	Result.bRidges = T.field() && (T.state == wy::FieldState::Tilled || T.state == wy::FieldState::Planted);
	// Drying takes longer than getting wet, so that a field does not flicker around one value.
	Result.bWet = Result.bRidges && T.moisture > (Looks[Tile].bWet ? 0.7f : 0.85f);
	return Result;
}

void AWYTerrain::OnRulesChanged() { Look(true); }
void AWYTerrain::OnLoaded()
{
	MakeCoast();
	MapShore();
	Look(false);
}

void AWYTerrain::Look(bool bPop)
{
	const wy::Sim& Sim = UWYGame::Get(this)->GetSim();
	bool bChanged = !bPop;
	for (int32 i = 0; i < wy::TileCount; i++)
	{
		if (!bPop) Age[i] = AtRest;
		if (!wy::isLand(Sim, i)) continue;
		const FLook Now = LookOf(i);
		if (Now == Looks[i]) continue;
		// A new tile or building springs up; working the soil or watering it does not move the ground.
		if (bPop && (Now.bOwned != Looks[i].bOwned || Now.Kind != Looks[i].Kind)) Age[i] = 0.f;
		Looks[i] = Now;
		bChanged = true;
	}
	if (!bChanged) return;
	bMoving = Age.ContainsByPredicate([](float A) { return A < PopTime; });
	Dress(false);
	Dress(true);
}

void AWYTerrain::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!bMoving) return;
	bool bLanded = false;
	bMoving = false;
	for (float& A : Age)
	{
		if (A >= PopTime) continue;
		A += DeltaTime;
		if (A >= PopTime) { A = AtRest; bLanded = true; }
		else bMoving = true;
	}
	if (bLanded) Dress(false);
	Dress(true);
}

// Tiles that spring up have their own instances, so that the rest of the world does not have to be sent again.
void AWYTerrain::Dress(bool bMovingOnly)
{
	const wy::Sim& Sim = UWYGame::Get(this)->GetSim();
	FBatch Batch;
	const auto Wanted = [&](int32 Tile) { return (Age[Tile] < PopTime) == bMovingOnly; };
	const auto Rise = [&](int32 Tile) { return Spring(Age[Tile] / PopTime); };
	for (int32 i = 0; i < wy::TileCount; i++)
	{
		if (!Wanted(i) || !wy::isLand(Sim, i)) continue;
		float X, Y;
		wy::Sim::centre(i, X, Y);
		const float Up = Rise(i), Z = (Up - 1.f) * 1.6f;
		Batch.FindOrAdd(Looks[i].bOwned ? TEXT("SM_HexGrass") : TEXT("SM_HexWild")).Add(At(X, Y, Z, 0, 1));
		if (Looks[i].bRidges) Batch.FindOrAdd(Looks[i].bWet ? WetField : FName(TEXT("SM_HexField"))).Add(At(X, Y, Z, 0, 1));
		for (const wy::Scenery& S : wy::scenery(Sim, i))
			Batch.FindOrAdd(wy::name(S.prop)).Add(At(S.x, S.y, S.z + Z, S.yaw, S.scale * FMath::Max(Up, 0.01f)));
	}
	for (const wy::Piece& P : wy::pathsAndFences(Sim))
		if (Wanted(P.tile)) Batch.FindOrAdd(P.mesh).Add(At(P.x, P.y, (Rise(P.tile) - 1.f) * 1.6f, P.yaw, 1));
	Show(bMovingOnly ? Moving : Resting, Batch);
}

void AWYTerrain::Show(TMap<FName, TObjectPtr<UInstancedStaticMeshComponent>>& Parts, FBatch& Batch)
{
	for (TPair<FName, TObjectPtr<UInstancedStaticMeshComponent>>& Part : Parts)
		if (Part.Value && Part.Value->GetInstanceCount() > 0) Part.Value->ClearInstances();
	for (TPair<FName, TArray<FTransform>>& Item : Batch)
	{
		TObjectPtr<UInstancedStaticMeshComponent>& Part = Parts.FindOrAdd(Item.Key);
		if (!Part)
		{
			const bool bWet = Item.Key == WetField;
			UStaticMesh* Asset = UWYGame::Mesh(bWet ? FString(TEXT("SM_HexField")) : Item.Key.ToString());
			if (!Asset) continue;
			Part = NewObject<UInstancedStaticMeshComponent>(this);
			Part->SetStaticMesh(Asset);
			Part->SetMobility(EComponentMobility::Movable);
			Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Part->WorldPositionOffsetDisableDistance = int32(SwayRange);
			if (bWet)
				if (UMaterialInterface* Wet = UWYGame::Material(TEXT("HexSoilWet")))
					for (int32 Slot = 0; Slot < Part->GetNumMaterials(); Slot++) Part->SetMaterial(Slot, Wet);
			Part->SetupAttachment(RootComponent);
			Part->RegisterComponent();
		}
		Part->AddInstances(Item.Value, false, true);
	}
}

void AWYTerrain::MakeCoast()
{
	const wy::Sim& Sim = UWYGame::Get(this)->GetSim();
	FBatch Batch;
	for (const wy::Piece& P : wy::coast(Sim)) Batch.FindOrAdd(P.mesh).Add(At(P.x, P.y, 0, P.yaw, 1));
	for (const wy::Scenery& S : wy::waterside(Sim)) Batch.FindOrAdd(wy::name(S.prop)).Add(At(S.x, S.y, S.z, S.yaw, S.scale));
	Show(Coast, Batch);
}

void AWYTerrain::MakeSea()
{
	Sea = NewObject<UStaticMeshComponent>(this);
	Sea->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")));
	Sea->SetMobility(EComponentMobility::Movable);
	Sea->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sea->SetCastShadow(false);
	Sea->SetupAttachment(RootComponent);
	Sea->SetWorldLocation(FVector(0, 0, wy::WaterLevel * 100.0));
	Sea->SetWorldScale3D(FVector(6000, 6000, 1));                      // six kilometres, to the horizon
	Sea->RegisterComponent();

	if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Generated/Terrain/M_Sea.M_Sea")))
		Sea->SetMaterial(0, UMaterialInstanceDynamic::Create(Base, this));
	else
		UE_LOG(LogTemp, Warning, TEXT("The sea has no material. Run Tools/setup.bat."));
}

// A new texture every time, because the pixels of the old one may be gone once the graphics card has them.
void AWYTerrain::MapShore()
{
	UMaterialInstanceDynamic* Material = Cast<UMaterialInstanceDynamic>(Sea->GetMaterial(0));
	Shore = Material ? UTexture2D::CreateTransient(ShoreSize, ShoreSize, PF_R16F) : nullptr;
	if (!Shore) return;
	Shore->SRGB = false;
	Shore->Filter = TF_Bilinear;
	Shore->AddressX = Shore->AddressY = TA_Clamp;
	Shore->NeverStream = true;
	const wy::ShoreMap Map(UWYGame::Get(this)->GetSim());
	FTexture2DMipMap& Mip = Shore->GetPlatformData()->Mips[0];
	FFloat16* Pixels = static_cast<FFloat16*>(Mip.BulkData.Lock(LOCK_READ_WRITE));
	for (int32 j = 0; j < ShoreSize; j++)
		for (int32 i = 0; i < ShoreSize; i++)
			Pixels[j * ShoreSize + i] = Map.distance((i + 0.5f) / ShoreSize * 2.f * ShoreHalf - ShoreHalf, (j + 0.5f) / ShoreSize * 2.f * ShoreHalf - ShoreHalf);
	Mip.BulkData.Unlock();
	Shore->UpdateResource();
	Material->SetTextureParameterValue(TEXT("ShoreMap"), Shore);
}
