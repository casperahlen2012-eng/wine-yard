#include "Game/WYPreview.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Game/WYGame.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UnrealClient.h"

AWYPreview::AWYPreview()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

template <class T> static T* Attach(AActor* Owner)
{
	T* C = NewObject<T>(Owner);
	C->SetMobility(EComponentMobility::Movable);
	C->SetupAttachment(Owner->GetRootComponent());
	return C;
}

void AWYPreview::StandIns()
{
	auto Exists = [](const TCHAR* Name) { return FindObject<UClass>(nullptr, *FString::Printf(TEXT("/Script/WineYard.%s"), Name)) != nullptr; };
	if (!Exists(TEXT("WYSky")))
	{
		UDirectionalLightComponent* Sun = Attach<UDirectionalLightComponent>(this);
		Sun->SetWorldRotation(FRotator(-34, 55, 0));
		Sun->SetIntensity(75000.f);
		Sun->bUseTemperature = true;
		Sun->Temperature = 5000.f;
		Sun->SetAtmosphereSunLight(true);
		Sun->RegisterComponent();
		Attach<USkyAtmosphereComponent>(this)->RegisterComponent();
		USkyLightComponent* Sky = Attach<USkyLightComponent>(this);
		Sky->bRealTimeCapture = true;
		Sky->RegisterComponent();
		UExponentialHeightFogComponent* Fog = Attach<UExponentialHeightFogComponent>(this);
		Fog->SetFogDensity(0.004f);
		Fog->RegisterComponent();
	}
	if (!Exists(TEXT("WYTerrain")))
	{
		UStaticMeshComponent* Ground = Attach<UStaticMeshComponent>(this);
		Ground->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")));
		Ground->SetMaterial(0, UWYGame::Material(TEXT("Ground")));
		Ground->SetWorldScale3D(FVector(800, 800, 1));
		Ground->SetWorldLocation(FVector(0, 0, -2));
		Ground->RegisterComponent();
	}
}

void AWYPreview::Prepare()
{
	wy::Sim& Sim = UWYGame::Get(this)->GetSim();
	int32 Day = 0;
	FParse::Value(FCommandLine::Get(), TEXT("WYDay="), Day);
	if (FParse::Param(FCommandLine::Get(), TEXT("WYRich")))
	{
		// A grown estate: everything built and most of the land planted, by way of the normal rules.
		Sim.money = 1e6f;
		for (int32 b = 0; b < int32(wy::Building::Count); b++) Sim.build(wy::Building(b));
		for (wy::Upgrade U : { wy::Upgrade::Tools, wy::Upgrade::Tractor, wy::Upgrade::House })
			while (Sim.upgradeCost(U) > 0) { Sim.money = 1e6f; Sim.upgrade(U); }
		while (int32(Sim.workers.size()) < Sim.workerLimit() && !Sim.candidates.empty()) Sim.hire(0);
		for (wy::Task T : { wy::Task::Clear, wy::Task::Till, wy::Task::Plant })
		{
			Sim.money = 1e6f;
			for (int32 i = 0; i < int32(Sim.plots.size()); i++) Sim.order(T, i, wy::Variety(i % 6), true);
			for (int32 n = 0; n < 4000 && !Sim.jobs.empty(); n++) Sim.advance(0.25f);
		}
		for (wy::Plot& P : Sim.plots) if (P.planted()) { P.maturity = 1.f; P.health = 0.95f; P.weeds = 0.05f; }
		Sim.money = 48250.f;
	}
	while (Sim.dayOfYear() < Day % wy::YearDays) Sim.advance(wy::DaySeconds * 0.25f);
	if (FParse::Param(FCommandLine::Get(), TEXT("WYRich")))
		for (wy::Plot& P : Sim.plots) if (P.planted()) { P.weeds = 0.05f; P.health = 0.95f; P.disease = 0; P.moisture = 0.6f; }
	Sim.plotRevision++;
	Sim.notes.clear();
	UWYGame::Get(this)->Speed = 0.f;
}

void AWYPreview::BeginPlay()
{
	Super::BeginPlay();
	StandIns();
	if (!FParse::Value(FCommandLine::Get(), TEXT("WYShots="), Folder)) { SetActorTickEnabled(false); return; }
	Prepare();
	FString Custom;
	if (FParse::Value(FCommandLine::Get(), TEXT("WYView="), Custom, false))
	{
		TArray<FString> Lines;
		Custom.ParseIntoArray(Lines, TEXT(";"));
		for (const FString& Line : Lines)
		{
			TArray<FString> N;
			Line.ParseIntoArray(N, TEXT(","));
			if (N.Num() == 5) Views.Add({ FString::Printf(TEXT("eigen%d"), Views.Num() + 1), FCString::Atof(*N[0]), FCString::Atof(*N[1]), FCString::Atof(*N[2]), FCString::Atof(*N[3]), FCString::Atof(*N[4]) });
		}
	}
	if (Views.IsEmpty())
		Views = { { TEXT("overzicht"), 20, 0, 0, 42, 190 }, { TEXT("huis"), 52, 0, 24, 26, 48 }, { TEXT("oude-stokken"), 30, -52, 30, 24, 16 }, { TEXT("velden"), -30, 30, -28, 24, 60 }, { TEXT("erf"), 40, 0, 38, 34, 95 } };
	Camera = GetWorld()->SpawnActor<ACameraActor>();
	Camera->GetCameraComponent()->SetFieldOfView(38.f);
	Camera->GetCameraComponent()->bConstrainAspectRatio = false;
	Wait = 12.f;                       // the first picture waits for textures and shaders
}

void AWYPreview::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (!Player) return;
	if (!Views.IsValidIndex(Index)) { UKismetSystemLibrary::QuitGame(this, Player, EQuitPreference::Quit, true); return; }
	const FView& V = Views[Index];
	const FRotator Aim(-V.Pitch, V.Yaw, 0);
	Camera->SetActorLocationAndRotation(UWYGame::ToWorld(V.X, V.Y, 1.5f) - Aim.Vector() * V.Distance * 100.f, Aim);
	if (Player->GetViewTarget() != Camera) Player->SetViewTarget(Camera);
	Wait -= FMath::Min(DeltaTime, 0.1f);
	if (Wait > 0.f) return;
	if (!bTaken) { FScreenshotRequest::RequestScreenshot(Folder / V.Name + TEXT(".png"), FParse::Param(FCommandLine::Get(), TEXT("WYUI")), false); bTaken = true; Wait = 1.f; }
	else { Index++; bTaken = false; Wait = 4.f; }
}
