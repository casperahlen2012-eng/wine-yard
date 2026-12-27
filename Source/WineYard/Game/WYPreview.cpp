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
		Sun->SetIntensity(10.f);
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
		Ground->SetMaterial(0, UWYGame::Material(TEXT("Water")));
		Ground->SetWorldScale3D(FVector(800, 800, 1));
		Ground->SetWorldLocation(FVector(0, 0, -100));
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
		// A grown estate: every kind of tile and a dozen fields, by way of the normal rules.
		Sim.playerLevel = wy::MaxLevel;
		int32 Turn = 0;
		for (int32 n = 0; n < 26; n++)
		{
			const wy::Kind Kind = n % 2 ? wy::Kind(3 + n / 2 % (int32(wy::Kind::Count) - 3)) : wy::Kind::Field;
			int32 Best = INDEX_NONE;
			float Near = 1e9f;
			for (int32 i = 0; i < wy::TileCount; i++)
			{
				Sim.money = 1e6f;
				if (!Sim.canPlace(Kind, i).empty()) continue;
				float X, Y;
				wy::Sim::centre(i, X, Y);
				if (FMath::Square(X) + FMath::Square(Y) < Near) { Near = FMath::Square(X) + FMath::Square(Y); Best = i; }
			}
			if (Best != INDEX_NONE) Sim.place(Kind, Best, Turn++ % 2 ? 0 : 1);
		}
		for (wy::Upgrade U : { wy::Upgrade::Tools, wy::Upgrade::Tractor, wy::Upgrade::House, wy::Upgrade::Tanks, wy::Upgrade::Barrels, wy::Upgrade::Press, wy::Upgrade::Bottling })
			while (Sim.upgradeCost(U) > 0) { Sim.money = 1e6f; if (!Sim.upgrade(U).empty()) break; }
		for (wy::Task T : { wy::Task::Clear, wy::Task::Till, wy::Task::Plant })
		{
			Sim.money = 1e6f;
			for (int32 i = 0; i < wy::TileCount; i++) Sim.order(T, i, wy::Variety(i % 6), true);
			for (int32 n = 0; n < 4000 && !Sim.jobs.empty(); n++) Sim.advance(0.25f);
		}
		for (wy::Tile& T : Sim.tiles) if (T.planted()) T.maturity = 1.f;
		Sim.money = 48250.f;
	}
	if (Day > 0) while (Sim.dayOfYear() != Day % wy::YearDays) Sim.advance(wy::DaySeconds * 0.25f);
	if (FParse::Param(FCommandLine::Get(), TEXT("WYRich")))
	{
		while (int32(Sim.crew.people.size()) < Sim.workerLimit() && !Sim.crew.candidates.empty()) Sim.hire(0);
		for (wy::Tile& T : Sim.tiles) if (T.planted()) { T.weeds = 0.05f; T.health = 0.95f; T.disease = 0; T.moisture = 0.6f; }
	}
	Sim.revision++;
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
		Views = { { TEXT("overzicht"), 0, 0, 0, 45, 120 }, { TEXT("huis"), 0, 0, 0, 38, 42 }, { TEXT("oude-stokken"), -18, -10, 25, 32, 34 }, { TEXT("wereld"), 0, 0, 30, 50, 300 } };
	Camera = GetWorld()->SpawnActor<ACameraActor>();
	Camera->GetCameraComponent()->SetFieldOfView(30.f);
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
