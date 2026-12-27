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
	Looks.SetNum(wy::HexCount);
	Age.Init(AtRest, wy::HexCount);
	MakeSea();
	MakeCoast();
	OnLoaded();
	if (UWYGame* Game = UWYGame::Get(this))
	{
		Game->OnPlotsChanged.AddUObject(this, &AWYTerrain::OnRulesChanged);
		Game->OnNewDay.AddUObject(this, &AWYTerrain::OnRulesChanged);
		Game->OnLoaded.AddUObject(this, &AWYTerrain::OnLoaded);
	}
}

AWYTerrain::FLook AWYTerrain::LookOf(wy::Hex Hex) const
{
	// The start of the game, until the rules know hexagons.
	FLook Result;
	if (Hex == wy::Hex{ 0, 0 }) Result.Dress = wy::Dress::Garden;
	else if (Hex == wy::Hex{ 0, 1 } || Hex == wy::Hex{ -1, 1 }) Result.Dress = wy::Dress::Field;
	else if (Hex == wy::Hex{ -1, 0 }) Result.Dress = wy::Dress::Meadow;
	return Result;
}

void AWYTerrain::OnRulesChanged() { Look(true); }
void AWYTerrain::OnLoaded() { Look(false); }

void AWYTerrain::Look(bool bPop)
{
	bool bChanged = !bPop;
	for (int32 i = 0; i < wy::HexCount; i++)
	{
		const wy::Hex Hex = wy::hexFromIndex(i);
		if (wy::hexIndex(Hex) < 0 || !wy::isLand(Hex)) continue;
		const FLook Now = LookOf(Hex);
		if (!bPop) Age[i] = AtRest;
		if (Now == Looks[i]) continue;
		if (bPop && Now.Dress != Looks[i].Dress) Age[i] = 0.f;     // water only changes the colour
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
	FBatch Batch;
	const auto Wanted = [&](int32 Tile) { return (Age[Tile] < PopTime) == bMovingOnly; };
	const auto Rise = [&](int32 Tile) { return Spring(Age[Tile] / PopTime); };
	for (int32 i = 0; i < wy::HexCount; i++)
	{
		const wy::Hex Hex = wy::hexFromIndex(i);
		if (wy::hexIndex(Hex) < 0 || !wy::isLand(Hex) || !Wanted(i)) continue;
		float X, Y;
		wy::hexCentre(Hex, X, Y);
		const float Up = Rise(i), Z = (Up - 1.f) * 1.6f;
		const wy::Dress Kind = Looks[i].Dress;
		Batch.FindOrAdd(Kind == wy::Dress::Wild ? TEXT("SM_HexWild") : TEXT("SM_HexGrass")).Add(At(X, Y, Z, 0, 1));
		if (Kind == wy::Dress::Field) Batch.FindOrAdd(Looks[i].bWet ? WetField : FName(TEXT("SM_HexField"))).Add(At(X, Y, Z, 0, 1));
		for (const wy::Scenery& S : wy::scenery(Hex, Kind))
			Batch.FindOrAdd(wy::name(S.prop)).Add(At(S.x, S.y, S.z + Z, S.yaw, S.scale * FMath::Max(Up, 0.01f)));
	}
	const auto DressOf = [this](wy::Hex Hex) { return Looks[wy::hexIndex(Hex)].Dress; };
	for (const wy::Piece& P : wy::pathsAndFences(DressOf))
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
	FBatch Batch;
	for (const wy::Piece& P : wy::coast()) Batch.FindOrAdd(P.mesh).Add(At(P.x, P.y, 0, P.yaw, 1));
	for (const wy::Scenery& S : wy::waterside()) Batch.FindOrAdd(wy::name(S.prop)).Add(At(S.x, S.y, S.z, S.yaw, S.scale));
	// These never change, so their components do not have to be remembered.
	TMap<FName, TObjectPtr<UInstancedStaticMeshComponent>> Fixed;
	Show(Fixed, Batch);
}

void AWYTerrain::MakeSea()
{
	UStaticMeshComponent* Sea = NewObject<UStaticMeshComponent>(this);
	Sea->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")));
	Sea->SetMobility(EComponentMobility::Movable);
	Sea->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sea->SetCastShadow(false);
	Sea->SetupAttachment(RootComponent);
	Sea->SetWorldLocation(FVector(0, 0, wy::WaterLevel * 100.0));
	Sea->SetWorldScale3D(FVector(6000, 6000, 1));                      // six kilometres, to the horizon
	Sea->RegisterComponent();

	Shore = UTexture2D::CreateTransient(ShoreSize, ShoreSize, PF_R16F);
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Generated/Terrain/M_Sea.M_Sea"));
	if (!Shore || !Base)
	{
		UE_LOG(LogTemp, Warning, TEXT("The sea has no material. Run Tools/setup.bat."));
		return;
	}
	Shore->SRGB = false;
	Shore->Filter = TF_Bilinear;
	Shore->AddressX = Shore->AddressY = TA_Clamp;
	Shore->NeverStream = true;
	FTexture2DMipMap& Mip = Shore->GetPlatformData()->Mips[0];
	FFloat16* Pixels = static_cast<FFloat16*>(Mip.BulkData.Lock(LOCK_READ_WRITE));
	for (int32 j = 0; j < ShoreSize; j++)
		for (int32 i = 0; i < ShoreSize; i++)
			Pixels[j * ShoreSize + i] = wy::shoreDistance((i + 0.5f) / ShoreSize * 2.f * ShoreHalf - ShoreHalf, (j + 0.5f) / ShoreSize * 2.f * ShoreHalf - ShoreHalf);
	Mip.BulkData.Unlock();
	Shore->UpdateResource();
	UMaterialInstanceDynamic* Material = UMaterialInstanceDynamic::Create(Base, this);
	Material->SetTextureParameterValue(TEXT("ShoreMap"), Shore);
	Sea->SetMaterial(0, Material);
}
