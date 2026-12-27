#include "Sky/WYSky.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/WYGame.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Rendering/ExponentialHeightFogData.h"

static_assert(int(sky::Weather::Sunny) == int(wy::Weather::Sunny) && int(sky::Weather::Storm) == int(wy::Weather::Storm)
	&& int(sky::Weather::Snow) == int(wy::Weather::Snow), "sky::Weather has to keep the order of wy::Weather");

static FVector SkyVector(const sky::Vec& V) { return FVector(V.x, V.y, V.z); }
static FLinearColor SkyColour(const sky::Vec& V) { return FLinearColor(V.x, V.y, V.z); }

/** The rules, in the words of the sky model. */
static sky::Input ReadRules(const wy::Sim& Sim)
{
	sky::Input In;
	In.time = (double(Sim.day) + Sim.dayPart) / wy::WeatherDays;
	In.month = Sim.yearTime() / wy::MonthDays;
	if (Sim.forecast.size() > 0) In.now = sky::Weather(Sim.forecast[0]);
	In.next = Sim.forecast.size() > 1 ? sky::Weather(Sim.forecast[1]) : In.now;
	In.temperature = Sim.temperature;
	In.autumn = Sim.autumnAmount();
	In.leaf = Sim.leafAmount();
	float Sum = 0;
	int32 Count = 0;
	for (const wy::Tile& Tile : Sim.tiles)
		if (Tile.field()) { Sum += Tile.moisture; Count++; }
	if (Count) In.moisture = Sum / Count;
	return In;
}

template <class T> static T* SkyPart(AActor* Owner, const TCHAR* Name)
{
	T* C = Owner->CreateDefaultSubobject<T>(Name);
	C->SetMobility(EComponentMobility::Movable);
	C->SetupAttachment(Owner->GetRootComponent());
	return C;
}

static UMaterialInstanceDynamic* SkyPaint(UObject* Owner, const TCHAR* Name)
{
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Generated/Sky/%s.%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Base) UE_LOG(LogTemp, Warning, TEXT("Missing sky material %s. Run Tools/setup.bat."), Name);
	return Base ? UMaterialInstanceDynamic::Create(Base, Owner) : nullptr;
}

AWYSky::AWYSky()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;        // after the camera has moved
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	Sun = SkyPart<UDirectionalLightComponent>(this, TEXT("Sun"));
	Sun->SetAtmosphereSunLight(true);
	Sun->SetAtmosphereSunLightIndex(0);
	Sun->LightSourceAngle = 1.2f;                          // a large sun gives soft, friendly shadows
	Moon = SkyPart<UDirectionalLightComponent>(this, TEXT("Moon"));
	Moon->SetAtmosphereSunLight(true);
	Moon->SetAtmosphereSunLightIndex(1);
	Moon->SetLightColor(FLinearColor(0.55f, 0.72f, 1.f));
	Moon->LightSourceAngle = 1.6f;
	Flash = SkyPart<UDirectionalLightComponent>(this, TEXT("Flash"));
	Flash->SetLightColor(FLinearColor(0.78f, 0.84f, 1.f));
	Flash->SetCastShadows(false);
	Flash->SetVisibility(false);

	Atmosphere = SkyPart<USkyAtmosphereComponent>(this, TEXT("Atmosphere"));
	SkyLight = SkyPart<USkyLightComponent>(this, TEXT("SkyLight"));
	SkyLight->bRealTimeCapture = true;
	SkyLight->bLowerHemisphereIsBlack = false;
	Fog = SkyPart<UExponentialHeightFogComponent>(this, TEXT("Fog"));
	Fog->SetVolumetricFog(true);
	Fog->SetVolumetricFogDistance(20000.f);
	Fog->SetVolumetricFogScatteringDistribution(0.35f);
	Post = SkyPart<UPostProcessComponent>(this, TEXT("Post"));
	Post->bUnbound = true;
	Post->Priority = 1.f;
}

AWYSky* AWYSky::Get(const UObject* Context)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	if (World) for (TActorIterator<AWYSky> It(World); It; ++It) return *It;
	return nullptr;
}

// The layers, in the order in which BeginPlay adds them.
namespace SkyLayer { enum { Rain, RainNear, Snow, SnowNear, Hail, Bounce, Splash, Leaf, Petal, Mote }; }

void AWYSky::BeginPlay()
{
	Super::BeginPlay();

	Shadows = SkyPaint(this, TEXT("M_SkyShadows"));
	if (Shadows)
	{
		Sun->SetLightFunctionMaterial(Shadows);
		Sun->SetLightFunctionFadeDistance(1.0e6f);
	}
	Lens = SkyPaint(this, TEXT("M_SkyLens"));
	if (Lens) Post->AddOrUpdateBlendable(Lens, 1.f);

	CloudPaint = SkyPaint(this, TEXT("M_SkyCloud"));
	BoltPaint = SkyPaint(this, TEXT("M_SkyBolt"));
	auto AddMesh = [this](const FString& Name, UMaterialInterface* Material)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetMobility(EComponentMobility::Movable);
		C->SetupAttachment(RootComponent);
		C->SetStaticMesh(UWYGame::Mesh(Name));
		if (Material) C->SetMaterial(0, Material);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->bAffectDistanceFieldLighting = false;
		C->bAffectDynamicIndirectLighting = false;
		C->SetVisibility(false);
		C->RegisterComponent();
		return C;
	};
	for (int32 i = 0; i < 14; i++) Clouds.Add(AddMesh(FString::Printf(TEXT("SM_SkyCloud%d"), i % 3 + 1), CloudPaint));
	Bolt = AddMesh(TEXT("SM_SkyBolt"), BoltPaint);

	const FVector Wide(15000, 15000, 5000), Close(5000, 5000, 5000), Land(12000, 12000, 1);
	AddFall(TEXT("SM_SkyDrop"), TEXT("M_SkyRain"), 5000, Wide);
	AddFall(TEXT("SM_SkyDrop"), TEXT("M_SkyRain"), 700, Close, true);
	AddFall(TEXT("SM_SkyFlake"), TEXT("M_SkySnow"), 6000, Wide);
	AddFall(TEXT("SM_SkyFlake"), TEXT("M_SkySnow"), 500, Close, true);
	AddFall(TEXT("SM_SkyHail"), TEXT("M_SkyHail"), 1800, Wide);
	AddFall(TEXT("SM_SkyHail"), TEXT("M_SkyBounce"), 1200, Land);
	AddFall(TEXT("SM_SkySplash"), TEXT("M_SkySplash"), 1500, Land);
	AddFall(TEXT("SM_SkyLeaf"), TEXT("M_SkyLeaf"), 260, FVector(12000, 12000, 2000));
	AddFall(TEXT("SM_SkyPetal"), TEXT("M_SkyPetal"), 420, FVector(12000, 12000, 1800));
	AddFall(TEXT("SM_SkyFlake"), TEXT("M_SkyMote"), 420, FVector(10000, 10000, 700));
	if (Falls[SkyLayer::Petal].Material) Falls[SkyLayer::Petal].Material->SetScalarParameterValue(TEXT("BigAs"), 16.f);

	float Hour = -1;
	int32 Weather = -1;
	FParse::Value(FCommandLine::Get(), TEXT("WYHour="), Hour);
	FParse::Value(FCommandLine::Get(), TEXT("WYWeather="), Weather);
	Force(Weather, Hour);

	if (UWYGame* Game = UWYGame::Get(this))
		Game->RegisterSaved(TEXT("sky"), [this] { return Model.save(); }, [this](const std::string& Text) { Model.load(Text); });
}

int32 AWYSky::AddFall(const TCHAR* MeshName, const TCHAR* MaterialName, int32 Count, const FVector& Size, bool bNearCamera)
{
	FWYFall& Fall = Falls.AddDefaulted_GetRef();
	Fall.Size = Size;
	Fall.bNearCamera = bNearCamera;
	Fall.Material = SkyPaint(this, MaterialName);
	UStaticMesh* Mesh = UWYGame::Mesh(MeshName);
	if (!Mesh || !Fall.Material) return Falls.Num() - 1;

	UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetupAttachment(RootComponent);
	C->SetStaticMesh(Mesh);
	C->SetMaterial(0, Fall.Material);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(false);
	C->bAffectDistanceFieldLighting = false;
	C->bAffectDynamicIndirectLighting = false;
	C->SetNumCustomDataFloats(4);
	C->SetVisibility(false);
	C->RegisterComponent();
	TArray<FTransform> Places;
	Places.Init(FTransform::Identity, Count);
	C->AddInstances(Places, false, true, false);
	FRandomStream Random(Falls.Num() * 7919);
	for (int32 i = 0; i < Count; i++)
	{
		const float Data[4] = { Random.FRand(), Random.FRand(), Random.FRand(), Random.FRand() };
		C->SetCustomData(i, i, MakeArrayView(Data, 4), false);
	}
	C->MarkRenderStateDirty();
	Fall.Mesh = C;
	Fall.Material->SetVectorParameterValue(TEXT("Size"), FLinearColor(Size.X, Size.Y, Size.Z));
	Fall.Material->SetScalarParameterValue(TEXT("Ground"), 4.f);
	return Falls.Num() - 1;
}

AWYSky::FView AWYSky::FindView() const
{
	FView View;
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (!Player || !Player->PlayerCameraManager) return View;
	View.Eye = Player->PlayerCameraManager->GetCameraLocation();
	View.Aim = Player->PlayerCameraManager->GetCameraRotation();
	const FVector Ahead = View.Aim.Vector();
	View.Distance = Ahead.Z < -0.05 && View.Eye.Z > 0 ? FMath::Clamp(-View.Eye.Z / Ahead.Z, 500.0, 40000.0) : 10000.0;
	View.Focus = View.Eye + Ahead * View.Distance;
	int32 Width = 0, Height = 0;
	Player->GetViewportSize(Width, Height);
	View.Pixel = 2.f * FMath::Tan(FMath::DegreesToRadians(Player->PlayerCameraManager->GetFOVAngle() * 0.5f)) / FMath::Max(Width, 640);
	return View;
}

void AWYSky::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	UWYGame* Game = UWYGame::Get(this);
	if (!Game) return;
	bIndoors = Game->IsInside();
	Model.advance(ReadRules(Game->GetSim()), DeltaTime, Game->Speed);
	const sky::Look& Look = Model.look();

	const TPair<const TCHAR*, float> World[] = {
		{ TEXT("Autumn"), Look.autumn }, { TEXT("Leaf"), Look.leaf }, { TEXT("Wetness"), Look.wetness }, { TEXT("Snow"), Look.snow },
		{ TEXT("Dryness"), Look.dryness }, { TEXT("Wind"), Look.air.wind }, { TEXT("Frost"), Look.frost }, { TEXT("Night"), Look.night } };
	for (const auto& Value : World) Game->SetWorldScalar(Value.Key, Value.Value);

	const FView View = FindView();
	// What shows as white in the picture. Things that glow by themselves use it to look the same day and night.
	const float Glow = 1.2f * FMath::Pow(2.f, Look.exposure);
	DrawLight(Look);
	DrawFog(Look);
	DrawClouds(Look, View, Glow);
	DrawFalls(Look, View, Glow, DeltaTime);
	DrawLens(Look, View, Glow);

	sky::Strike Strike;
	if (Model.takeStrike(Strike))
	{
		if (Bolt->GetStaticMesh())
		{
			const float Angle = FMath::DegreesToRadians(View.Aim.Yaw + Strike.bearing);
			const FVector Spot = FVector(View.Focus.X, View.Focus.Y, 0) + FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0) * Strike.metres * 100.f;
			Bolt->SetWorldLocationAndRotation(Spot, FRotator(0, (View.Eye - Spot).Rotation().Yaw, 0));
			Bolt->SetWorldScale3D(FVector(1.f + Strike.metres / 200.f));
		}
		OnStrike.Broadcast(Strike.metres, Strike.bearing);
	}
}

void AWYSky::DrawLight(const sky::Look& Look)
{
	auto Shine = [](UDirectionalLightComponent* Light, const sky::Vec& Towards, float Lux)
	{
		const bool bOn = Lux > 0.002f;
		if (Light->IsVisible() != bOn) Light->SetVisibility(bOn);
		if (!bOn) return;
		Light->SetWorldRotation((-SkyVector(Towards)).Rotation());
		Light->SetIntensity(Lux);
	};
	Shine(Sun, Look.toSun, bIndoors ? 0.f : Look.sunLux);
	Shine(Moon, Look.toMoon, bIndoors ? 0.f : Look.moonLux);
	// The winery lies deep under the world. There this light is a soft glow from the side of the camera, under the lamps.
	Shine(Flash, { -0.55f, -0.4f, 0.73f }, bIndoors ? 1.1f : Look.flash * FMath::Pow(2.f, Look.exposure) * 3.f);
	Flash->SetLightColor(bIndoors ? FLinearColor(1.f, 0.84f, 0.64f) : FLinearColor(0.78f, 0.84f, 1.f));
	Sun->SetLightColor(SkyColour(Look.sunColour));
	SkyLight->SetLightColor(SkyColour(Look.skyColour));
	if (Shadows)
	{
		// The pattern is 240 metres wide and repeats.
		Shadows->SetVectorParameterValue(TEXT("Drift"), FLinearColor(FMath::Fmod(Look.cloudDrift.x, 240.f), FMath::Fmod(Look.cloudDrift.y, 240.f), 0));
		Shadows->SetScalarParameterValue(TEXT("Cover"), FMath::Min(Look.air.cover, 0.6f) * 0.8f);
		Shadows->SetScalarParameterValue(TEXT("Strength"), bIndoors ? 0.f : 0.42f * (1.f - Look.air.gloom));
	}
	const float Light = FMath::Pow(2.f, Look.exposure);
	if (BoltPaint) { BoltPaint->SetScalarParameterValue(TEXT("Glow"), 1.2f * Light); BoltPaint->SetScalarParameterValue(TEXT("Flash"), Look.flash); }
	const bool bBolt = !bIndoors && Look.flash > 0.02f;
	if (Bolt->IsVisible() != bBolt) Bolt->SetVisibility(bBolt);
}

void AWYSky::DrawFog(const sky::Look& Look)
{
	// Changing the fog rebuilds it, so only do that when the difference can be seen.
	const float Now[4] = { bIndoors ? 0.f : Look.air.fog, bIndoors ? 0.f : Look.air.mist, bIndoors ? 0.f : Look.air.haze, bIndoors ? 0.f : Look.golden };
	bool bSame = true;
	for (int32 i = 0; i < 4; i++) bSame &= FMath::Abs(Now[i] - FogSet[i]) < 0.01f;
	if (bSame) return;
	FMemory::Memcpy(FogSet, Now, sizeof(Now));
	Fog->SetFogDensity(0.002f + 0.006f * Now[2] + 0.004f * Now[3] + 0.05f * Now[0]);
	Fog->SetFogHeightFalloff(0.12f);
	FExponentialHeightFogData Low;
	Low.FogDensity = 0.30f * Now[1];
	Low.FogHeightFalloff = 2.2f;
	Low.FogHeightOffset = 0.f;
	Fog->SetSecondFogData(Low);
	Atmosphere->SetMieScatteringScale(0.004f + 0.012f * Now[2] + 0.02f * Now[0]);
}

void AWYSky::DrawClouds(const sky::Look& Look, const FView& View, float Glow)
{
	if (CloudPaint)
	{
		CloudPaint->SetScalarParameterValue(TEXT("Gloom"), Look.air.gloom);
		CloudPaint->SetScalarParameterValue(TEXT("Glow"), Glow);
	}
	constexpr double Field = 26000.0;
	FRandomStream Random(4711);
	for (int32 i = 0; i < Clouds.Num(); i++)
	{
		const double U = Random.FRand(), V = Random.FRand();
		const float Height = Random.FRandRange(3000.f, 4600.f), Big = Random.FRandRange(0.85f, 1.35f), Turn = Random.FRandRange(-25.f, 25.f);
		// Fair weather has a few of them, a storm has all.
		float Size = Big * FMath::Clamp(Look.air.cover * Clouds.Num() * 0.9f + 0.6f - i, 0.f, 1.f);
		const double X = FMath::Frac(U + (Look.cloudDrift.x * 100.0 - View.Focus.X) / Field), Y = FMath::Frac(V + (Look.cloudDrift.y * 100.0 - View.Focus.Y) / Field);
		// They shrink away at the border of the field before they return on the other side.
		Size *= FMath::Clamp(float(FMath::Min(FMath::Min(X, 1 - X), FMath::Min(Y, 1 - Y))) * 12.f, 0.f, 1.f);
		const bool bShow = !bIndoors && CloudPaint && Size > 0.02f;
		if (Clouds[i]->IsVisible() != bShow) Clouds[i]->SetVisibility(bShow);
		if (bShow) Clouds[i]->SetWorldTransform(FTransform(FRotator(0, Turn, 0), FVector(View.Focus.X + (X - 0.5) * Field, View.Focus.Y + (Y - 0.5) * Field, Height), FVector(Size)));
	}
}

void AWYSky::MoveFall(int32 Index, float Amount, const FVector& Speed, const FView& View, float Glow, float DeltaTime)
{
	FWYFall& Fall = Falls[Index];
	if (!Fall.Mesh) return;
	const bool bShow = !bIndoors && Amount > 0.01f;
	if (Fall.Mesh->IsVisible() != bShow) Fall.Mesh->SetVisibility(bShow);
	if (!bShow) return;
	const FVector Step = Speed * DeltaTime / Fall.Size;
	for (int32 a = 0; a < 3; a++) Fall.Drift[a] = FMath::Frac(Fall.Drift[a] + Step[a]);
	const FVector Before = Fall.Drift - Step;
	// The lowest tenth of a box fades, so it reaches that far below the ground.
	const FVector Centre = Fall.bNearCamera ? View.Eye + View.Aim.Vector() * Fall.Size.X * 0.5 : FVector(View.Focus.X, View.Focus.Y, Fall.Size.Z * 0.4);
	UMaterialInstanceDynamic* M = Fall.Material;
	M->SetVectorParameterValue(TEXT("Centre"), FLinearColor(Centre.X, Centre.Y, Centre.Z));
	M->SetVectorParameterValue(TEXT("Drift"), FLinearColor(Fall.Drift.X, Fall.Drift.Y, Fall.Drift.Z));
	M->SetVectorParameterValue(TEXT("DriftBefore"), FLinearColor(Before.X, Before.Y, Before.Z));
	M->SetScalarParameterValue(TEXT("Amount"), Amount);
	M->SetScalarParameterValue(TEXT("Pixel"), View.Pixel);
	M->SetScalarParameterValue(TEXT("Glow"), Glow);
}

void AWYSky::DrawFalls(const sky::Look& Look, const FView& View, float Glow, float DeltaTime)
{
	const sky::Air& Air = Look.air;
	const FVector Wind = FVector(0.42, 0.91, 0) * Air.wind;
	const FVector Rain = Wind * 420.0 + FVector(0, 0, -1500), Snow = Wind * 260.0 + FVector(0, 0, -170);
	const FVector Fall = Rain.GetSafeNormal();
	for (int32 i : { int32(SkyLayer::Rain), int32(SkyLayer::RainNear) })
		if (Falls[i].Material) Falls[i].Material->SetVectorParameterValue(TEXT("Fall"), FLinearColor(Fall.X, Fall.Y, Fall.Z));
	MoveFall(SkyLayer::Rain, Air.rain, Rain, View, Glow, DeltaTime);
	MoveFall(SkyLayer::RainNear, Air.rain, Rain, View, Glow, DeltaTime);
	MoveFall(SkyLayer::Splash, Air.rain, FVector::ZeroVector, View, Glow, DeltaTime);
	MoveFall(SkyLayer::Snow, Air.snowfall, Snow, View, Glow, DeltaTime);
	MoveFall(SkyLayer::SnowNear, Air.snowfall, Snow, View, Glow, DeltaTime);
	MoveFall(SkyLayer::Hail, Air.hail, Wind * 200.0 + FVector(0, 0, -1900), View, Glow, DeltaTime);
	MoveFall(SkyLayer::Bounce, Air.hail, FVector::ZeroVector, View, Glow, DeltaTime);
	MoveFall(SkyLayer::Leaf, Look.leaves, Wind * 520.0 + FVector(20, 40, -110), View, Glow, DeltaTime);
	MoveFall(SkyLayer::Petal, Look.petals, Wind * 420.0 + FVector(15, 30, -70), View, Glow, DeltaTime);
	MoveFall(SkyLayer::Mote, FMath::Max(Look.motes, Look.fireflies), FVector(6, 12, 3), View, Glow, DeltaTime);
	if (Falls[SkyLayer::Mote].Material) Falls[SkyLayer::Mote].Material->SetScalarParameterValue(TEXT("Night"), Look.night);
}

void AWYSky::DrawLens(const sky::Look& Look, const FView& View, float Glow)
{
	FPostProcessSettings& S = Post->Settings;
	S.bOverride_AutoExposureMinBrightness = S.bOverride_AutoExposureMaxBrightness = S.bOverride_AutoExposureBias = true;
	S.AutoExposureMinBrightness = S.AutoExposureMaxBrightness = bIndoors ? -0.3f : Look.exposure;      // equal, so the eye never adapts by itself
	S.AutoExposureBias = 0.f;
	S.bOverride_WhiteTemp = true;
	S.WhiteTemp = bIndoors ? 6500.f : Look.kelvin;
	S.bOverride_ColorSaturation = S.bOverride_ColorContrast = S.bOverride_ColorGain = true;
	S.ColorSaturation = FVector4(1, 1, 1, bIndoors ? 1.12f : Look.saturation);
	S.ColorContrast = FVector4(1, 1, 1, Look.contrast);
	S.ColorGain = FVector4(Look.tint.x, Look.tint.y, Look.tint.z, 1);
	S.bOverride_BloomIntensity = S.bOverride_VignetteIntensity = true;
	S.BloomIntensity = 0.45f + 0.25f * Look.golden + 0.2f * Look.night;
	S.VignetteIntensity = 0.32f;
	S.bOverride_LocalExposureHighlightContrastScale = S.bOverride_LocalExposureShadowContrastScale = true;
	S.LocalExposureHighlightContrastScale = 0.85f;
	S.LocalExposureShadowContrastScale = 0.8f;
	if (!Lens) return;
	const FVector ToSun = SkyVector(Look.toSun);
	Lens->SetScalarParameterValue(TEXT("Focus"), View.Distance);
	Lens->SetScalarParameterValue(TEXT("Shimmer"), bIndoors ? 0.f : Look.shimmer);
	Lens->SetScalarParameterValue(TEXT("Rainbow"), bIndoors ? 0.f : Look.rainbow);
	Lens->SetScalarParameterValue(TEXT("Glow"), Glow);
	Lens->SetVectorParameterValue(TEXT("Sun"), FLinearColor(ToSun.X, ToSun.Y, ToSun.Z));
}

static FAutoConsoleCommandWithWorldAndArgs GSkyCommand(TEXT("wy.Sky"),
	TEXT("wy.Sky <weather> <hour>. Weather: 0 sunny, 1 cloudy, 2 rain, 3 storm, 4 frost, 5 heat, 6 snow. Without numbers, or with -1, the rules decide."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		if (AWYSky* Sky = AWYSky::Get(World))
			Sky->Force(Args.Num() > 0 ? FCString::Atoi(*Args[0]) : -1, Args.Num() > 1 ? FCString::Atof(*Args[1]) : -1.f);
	}));
