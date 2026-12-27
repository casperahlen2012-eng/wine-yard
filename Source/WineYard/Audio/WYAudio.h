// Plays everything that can be heard. SoundModel.h decides what that is; this actor reads the game, follows the
// workers and tractors with their sounds, and listens to what the other parts announce. See Docs/AUDIO.md.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Audio/SoundModel.h"
#include "WYAudio.generated.h"

class UAudioComponent;
class USoundAttenuation;
class USoundWave;
class UWYGame;

USTRUCT()
struct FWYVariants
{
	GENERATED_BODY()
	UPROPERTY() TArray<TObjectPtr<USoundWave>> Waves;
	int32 Last = -1;
};

UCLASS()
class AWYAudio : public AActor
{
	GENERATED_BODY()
public:
	AWYAudio();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaTime) override;

	/**
	 * Any part of the game can ask for a sound by its file name, for example Cue(this, "winery_taste") or
	 * Cue(this, "music_sting_medal"). A place in centimetres makes it come from there. Unknown names are ignored.
	 */
	static void Cue(const UObject* Context, FName Name, const FVector* At = nullptr, float Volume = 1.f);

private:
	snd::Model Model;
	snd::Scene Scene;
	enum class EBus : uint8 { Music, Effects, Ambience };
	float Master = 1.f, Music = 0.7f, Effects = 0.9f, Ambience = 0.8f;
	float Volume(EBus Bus) const { return Master * (Bus == EBus::Music ? Music : Bus == EBus::Effects ? Effects : Ambience); }

	UPROPERTY() TObjectPtr<USceneComponent> Ear;
	UPROPERTY() TObjectPtr<USoundAttenuation> Fields;
	UPROPERTY() TMap<FName, FWYVariants> Library;
	UPROPERTY() TArray<TObjectPtr<UAudioComponent>> Layers;
	UPROPERTY() TArray<TObjectPtr<UAudioComponent>> Decks;      // music outside and in the winery
	UPROPERTY() TArray<TObjectPtr<UAudioComponent>> Engines;    // one for each tractor
	UPROPERTY() TObjectPtr<UAudioComponent> BeeLoop;
	UPROPERTY() TObjectPtr<UAudioComponent> Machine;
	int32 DeckSerials[2] = { 0, 0 };

	// What was true a moment ago, to hear what changed.
	TArray<uint8> Kinds;
	TArray<bool> Ripe;
	TArray<FVector2D> TractorAt;
	TArray<float> TractorSpeed;
	int32 Level = 1, LastJob = 0, TractorLevel = 0, HouseLevel = 0, Season = -1, Turn = 0;
	float Xp = 0.f, LookTime = 0.f, SinceClick = 9.f, SinceXp = 9.f, SinceRipe = 9.f, FakeHour = 9.f;
	FVector Focus = FVector::ZeroVector;
	FDelegateHandle StrikeHandle;

	USoundWave* Find(FName Name);
	UAudioComponent* AddPlayer(bool bPlaced);
	void Play(FName Name, EBus Bus, float Gain = 1.f, float Pitch = 1.f, const FVector* At = nullptr);
	/** Starts, moves and stops a loop so that it matches the wanted name and loudness. */
	void Hold(UAudioComponent* Player, FName Name, EBus Bus, float Gain, float Pitch = 1.f);
	void Listen();
	void ReadScene(UWYGame& Game);
	void PlayModel();
	void Machines(UWYGame& Game, float DeltaTime);
	void Notice(UWYGame& Game, float DeltaTime);
	void Remember();
	void TilesChanged();
	void InsideChanged();
	void SelectionChanged();
	void ToolChanged();
	void SetVolumes(float InMaster, float InMusic, float InEffects, float InAmbience);
	void HearCue(FName Name);
};
