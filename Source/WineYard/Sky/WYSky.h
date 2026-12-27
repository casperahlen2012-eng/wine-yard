// Draws the sky, the light and the weather. SkyModel.h decides how everything looks at a moment; this actor passes it
// on to lights, fog, clouds, falling things, the lens and the materials. See Docs/SKY.md.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Sky/SkyModel.h"
#include "WYSky.generated.h"

class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPostProcessComponent;
class USkyAtmosphereComponent;
class USkyLightComponent;
class UStaticMeshComponent;

/** Lightning: distance in metres, and the side it comes from in degrees (0 is away from the camera, 90 is right). */
DECLARE_MULTICAST_DELEGATE_TwoParams(FWYStrikeSignal, float, float);

/** One kind of thing that falls or floats. */
USTRUCT()
struct FWYFall
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Mesh;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Material;
	FVector Size = FVector::OneVector;     // box around the view that is filled, in cm
	FVector Drift = FVector::ZeroVector;   // distance moved, as a part of Size
	bool bNearCamera = false;              // around the camera instead of around the point it looks at
};

UCLASS()
class AWYSky : public AActor
{
	GENERATED_BODY()
public:
	AWYSky();
	static AWYSky* Get(const UObject* Context);

	/** Everything about this moment, for example the hour that is shown, rain, wind and night. */
	const sky::Look& GetLook() const { return Model.look(); }
	FWYStrikeSignal OnStrike;

	/** In the winery room there are no clouds, rain or fog. */
	void SetIndoors(bool bInside) { bIndoors = bInside; }
	/** Off for players who are sensitive to flashing light. Thunder still comes. */
	void SetFlashes(bool bOn) { Model.flashes = bOn; }
	/** For pictures: -1 follows the rules. */
	void Force(int32 Weather, float Hour) { Model.forcedWeather = Weather; Model.forcedHour = Hour; }

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	sky::Model Model;
	bool bIndoors = false;
	float FogSet[4] = { -1, -1, -1, -1 };

	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Moon;
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Flash;
	UPROPERTY() TObjectPtr<USkyAtmosphereComponent> Atmosphere;
	UPROPERTY() TObjectPtr<USkyLightComponent> SkyLight;
	UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY() TObjectPtr<UPostProcessComponent> Post;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Shadows;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Lens;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> CloudPaint;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> BoltPaint;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Clouds;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Bolt;
	UPROPERTY() TArray<FWYFall> Falls;

	/** Where the player looks from, and at. */
	struct FView { FVector Eye = FVector(-9000, 0, 6000), Focus = FVector::ZeroVector; FRotator Aim = FRotator::ZeroRotator; float Distance = 10000, Pixel = 0.0006f; };
	FView FindView() const;

	int32 AddFall(const TCHAR* MeshName, const TCHAR* MaterialName, int32 Count, const FVector& Size, bool bNearCamera = false);
	void MoveFall(int32 Index, float Amount, const FVector& Speed, const FView& View, float Glow, float DeltaTime);
	void DrawLight(const sky::Look& Look);
	void DrawFog(const sky::Look& Look);
	void DrawClouds(const sky::Look& Look, const FView& View, float Glow);
	void DrawFalls(const sky::Look& Look, const FView& View, float Glow, float DeltaTime);
	void DrawLens(const sky::Look& Look, const FView& View, float Glow);
};
