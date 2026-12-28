#include "Camera/WYCameraPawn.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Game/WYGame.h"
#include "GameFramework/PlayerController.h"

const FVector AWYCameraPawn::RoomAt(0.0, 0.0, -200.0);
static constexpr float FadeSeconds = 0.38f;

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
	bInside = bGoal = false;
	Passing = 0.f;
	// Start high over the water and come down to the house.
	World.jump(0.f, 0.f, 210.f, -38.f);
	World.goTo(0.f, 0.f, 92.f);
	World.orbit(38.f, 0.f);

	// The room is a doll's house: it is open on the side of the camera, so the view only swings a little.
	wy::ViewLimits Walls;
	Walls.minX = -3.f; Walls.maxX = 3.f; Walls.minY = -5.f; Walls.maxY = 5.f;
	Walls.nearest = 9.f; Walls.farthest = 30.f;
	Room.setLimits(Walls);
	Room.setSwing(28.f);
	Room.jump(0.f, 0.f, 25.f, 0.f);
	Apply();
}

void AWYCameraPawn::GlideTo(FVector2D Metres, float Distance) { if (!bInside && Passing <= 0.f) World.goTo(Metres.X, Metres.Y, Distance); }
void AWYCameraPawn::FocusOn(FVector2D Metres) { GlideTo(Metres, FMath::Min(World.distance(), 48.f)); }

void AWYCameraPawn::Fade(float From, float To, float Seconds)
{
	const APlayerController* Player = Cast<APlayerController>(GetController());
	if (Player && Player->PlayerCameraManager)
		Player->PlayerCameraManager->StartCameraFade(From, To, Seconds, FLinearColor(0.035f, 0.018f, 0.01f), false, To > 0.f);
}

void AWYCameraPawn::SetInside(bool bNewInside, FVector2D Door)
{
	if (bNewInside == bGoal) return;
	bGoal = bNewInside;
	if (bNewInside)
	{
		DistanceOutside = World.distance();
		World.goTo(Door.X, Door.Y, 16.f);
	}
	else Room.goTo(-3.f, 0.f, 30.f);
	Passing = FadeSeconds;
	Fade(0.f, 1.f, FadeSeconds);
}

void AWYCameraPawn::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Step = FMath::Min(DeltaTime, 0.05f);
	if (Passing > 0.f)
	{
		Passing -= Step;
		if (Passing <= 0.f)
		{
			// Behind the dark: on the other side of the door, and still moving.
			bInside = bGoal;
			if (bInside) { Room.jump(1.5f, 0.f, 12.f, 0.f); Room.goTo(0.f, 0.f, 25.f); }
			else World.goTo(World.focus().x, World.focus().y, FMath::Max(DistanceOutside, 40.f));
			Fade(1.f, 0.f, FadeSeconds * 1.4f);
		}
	}
	World.update(Step);
	Room.update(Step);
	Apply();
}

void AWYCameraPawn::Apply()
{
	const wy::ViewRig& View = Rig();
	const wy::Vec3 At = View.focus(), Eye = View.camera();
	const FVector Origin = bInside ? RoomAt : FVector::ZeroVector;
	SetActorLocation((Origin + FVector(At.x, At.y, At.z)) * 100.0);
	Camera->SetWorldLocationAndRotation((Origin + FVector(Eye.x, Eye.y, Eye.z)) * 100.0, FRotator(-View.pitch(), View.yaw(), 0.0));

	// A shallow focus, at every distance, makes the world look like a small model on a table.
	const float Distance = View.distance();
	FPostProcessSettings& Lens = Camera->PostProcessSettings;
	Lens.bOverride_DepthOfFieldFocalDistance = Lens.bOverride_DepthOfFieldFstop = Lens.bOverride_DepthOfFieldSensorWidth = true;
	Lens.DepthOfFieldSensorWidth = 24.9f * Distance / 14.f;
	Lens.DepthOfFieldFocalDistance = Distance * 100.f;
	Lens.DepthOfFieldFstop = bInside ? 9.f : 4.f;
}
