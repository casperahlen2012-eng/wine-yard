#include "Camera/WYCameraPawn.h"
#include "Camera/CameraComponent.h"
#include "Core/Placement.h"
#include "Game/WYGame.h"

AWYCameraPawn::AWYCameraPawn()
{
	PrimaryActorTick.bCanEverTick = true;
	Focus = CreateDefaultSubobject<USceneComponent>(TEXT("Focus"));
	RootComponent = Focus;
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Focus);
	Camera->bUsePawnControlRotation = false;
	Camera->SetFieldOfView(wy::ViewRig::FovDegrees);
	Camera->bOverrideAspectRatioAxisConstraint = true;
	Camera->SetAspectRatioAxisConstraint(EAspectRatioAxisConstraint::AspectRatio_MaintainXFOV);
	SpawnCollisionHandlingMethod = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
}

void AWYCameraPawn::BeginPlay()
{
	Super::BeginPlay();
	ResetView();
	if (UWYGame* Game = UWYGame::Get(this)) Game->OnLoaded.AddUObject(this, &AWYCameraPawn::ResetView);
}

void AWYCameraPawn::ResetView()
{
	if (const UWYGame* Game = UWYGame::Get(this)) Rig.setLimits(wy::estateLimits(Game->GetSim()));
	// Start high over the land and come down to the house.
	Rig.jump(0.f, 0.f, 260.f, -32.f);
	Rig.goTo(44.f, 0.f, 92.f);
	Rig.orbit(32.f, 0.f);
	Apply();
}

void AWYCameraPawn::GlideTo(FVector2D Metres, float Distance) { Rig.goTo(Metres.X, Metres.Y, Distance); }

void AWYCameraPawn::FocusOn(FVector2D Metres) { GlideTo(Metres, FMath::Min(Rig.distance(), 60.f)); }

void AWYCameraPawn::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Rig.update(FMath::Min(DeltaTime, 0.05f));
	Apply();
}

void AWYCameraPawn::Apply()
{
	const wy::Vec3 At = Rig.focus(), Eye = Rig.camera();
	SetActorLocation(FVector(At.x, At.y, At.z) * 100.0);
	Camera->SetWorldLocationAndRotation(FVector(Eye.x, Eye.y, Eye.z) * 100.0, FRotator(-Rig.pitch(), Rig.yaw(), 0.0));

	// A shallow focus close to the vines, everything sharp from high up.
	const float Far = Rig.height01();
	FPostProcessSettings& Lens = Camera->PostProcessSettings;
	Lens.bOverride_DepthOfFieldFocalDistance = Lens.bOverride_DepthOfFieldFstop = Lens.bOverride_DepthOfFieldSensorWidth = true;
	Lens.DepthOfFieldSensorWidth = 60.f;
	Lens.DepthOfFieldFocalDistance = FVector::Dist(FVector(Eye.x, Eye.y, Eye.z), FVector(At.x, At.y, At.z)) * 100.f;
	Lens.DepthOfFieldFstop = FMath::Lerp(2.2f, 22.f, FMath::SmoothStep(0.05f, 0.45f, Far));
}
