#include "Audio/WYAudio.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/WYGame.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"
// These parts are written in other branches. Without them the game sounds the same, only less exact.
#if __has_include("Sky/WYSky.h")
#include "Sky/WYSky.h"
#define WY_WITH_SKY 1
#else
#define WY_WITH_SKY 0
#endif
#if __has_include("UI/WYHud.h")
#include "UI/WYHud.h"
#define WY_WITH_HUD 1
#else
#define WY_WITH_HUD 0
#endif

AWYAudio::AWYAudio()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Ear = CreateDefaultSubobject<USceneComponent>(TEXT("Ear"));
	Ear->SetupAttachment(RootComponent);
}

void AWYAudio::BeginPlay()
{
	Super::BeginPlay();
	Fields = NewObject<USoundAttenuation>(this);
	FSoundAttenuationSettings& Range = Fields->Attenuation;
	Range.bAttenuate = true;
	Range.bSpatialize = true;
	Range.AttenuationShape = EAttenuationShape::Sphere;
	Range.AttenuationShapeExtents = FVector(1200.f, 0.f, 0.f);
	Range.FalloffDistance = 9000.f;
	Range.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	Range.dBAttenuationAtMax = -42.f;

	for (int32 i = 0; i < int32(snd::Layer::Count); i++) Layers.Add(AddPlayer(false));
	Decks = { AddPlayer(false), AddPlayer(false) };
	BeeLoop = AddPlayer(true);
	Machine = AddPlayer(false);
	Model.length = [this](const std::string& Name) { USoundWave* Wave = Find(FName(UTF8_TO_TCHAR(Name.c_str()))); return Wave ? Wave->GetDuration() : 0.f; };

	if (UWYGame* Game = UWYGame::Get(this))
	{
		Game->OnTilesChanged.AddUObject(this, &AWYAudio::TilesChanged);
		Game->OnInsideChanged.AddUObject(this, &AWYAudio::InsideChanged);
		Game->OnSelectionChanged.AddUObject(this, &AWYAudio::SelectionChanged);
		Game->OnToolChanged.AddUObject(this, &AWYAudio::ToolChanged);
		Game->OnLoaded.AddUObject(this, &AWYAudio::Remember);
		Remember();
	}
#if WY_WITH_HUD
	AWYHud::OnCue.AddUObject(this, &AWYAudio::HearCue);
	AWYHud::OnVolumes.AddUObject(this, &AWYAudio::SetVolumes);
	const FVector4f Set = AWYHud::Volumes(this);
	SetVolumes(Set.X, Set.Y, Set.Z, Set.W);
#endif
}

void AWYAudio::EndPlay(const EEndPlayReason::Type Reason)
{
#if WY_WITH_HUD
	AWYHud::OnCue.RemoveAll(this);
	AWYHud::OnVolumes.RemoveAll(this);
#endif
	Super::EndPlay(Reason);
}

void AWYAudio::SetVolumes(float InMaster, float InMusic, float InEffects, float InAmbience)
{
	Master = InMaster; Music = InMusic; Effects = InEffects; Ambience = InAmbience;
}

void AWYAudio::HearCue(FName Name) { Play(Name, EBus::Effects); }

void AWYAudio::Cue(const UObject* Context, FName Name, const FVector* At, float Volume)
{
	UWorld* World = Context ? Context->GetWorld() : nullptr;
	if (!World) return;
	for (TActorIterator<AWYAudio> It(World); It; ++It)
	{
		if (Name.ToString().StartsWith(TEXT("music_"))) It->Model.sting(TCHAR_TO_UTF8(*Name.ToString()), Volume);
		else It->Play(Name, EBus::Effects, Volume, 1.f, At);
		return;
	}
}

// ------------------------------------------------------------------ sounds

USoundWave* AWYAudio::Find(FName Name)
{
	FWYVariants* Set = Library.Find(Name);
	if (!Set)
	{
		// One file, or several takes with a number behind the name.
		Set = &Library.Add(Name);
		auto Load = [](const FString& File)
		{
			return LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("/Game/Generated/Audio/%s.%s"), *File, *File), nullptr, LOAD_NoWarn | LOAD_Quiet);
		};
		if (USoundWave* Wave = Load(Name.ToString())) Set->Waves.Add(Wave);
		else for (int32 i = 1; USoundWave* Take = Load(FString::Printf(TEXT("%s_%d"), *Name.ToString(), i)); i++) Set->Waves.Add(Take);
		// Keep the place in a piece when the volume is at zero for a moment.
		const FString File = Name.ToString();
		if (File.StartsWith(TEXT("amb_")) || File.StartsWith(TEXT("music_")))
			for (USoundWave* Wave : Set->Waves) Wave->VirtualizationMode = EVirtualizationMode::PlayWhenSilent;
		if (Set->Waves.IsEmpty()) UE_LOG(LogTemp, Warning, TEXT("Missing sound %s. Run Tools/setup.bat."), *Name.ToString());
	}
	const int32 Count = Set->Waves.Num();
	if (Count == 0) return nullptr;
	// Never the same take twice in a row.
	Set->Last = Count == 1 ? 0 : (Set->Last + 1 + FMath::RandHelper(Count - 1)) % Count;
	return Set->Waves[Set->Last];
}

UAudioComponent* AWYAudio::AddPlayer(bool bPlaced)
{
	UAudioComponent* Player = NewObject<UAudioComponent>(this);
	Player->bAutoActivate = false;
	Player->bAutoDestroy = false;
	Player->bAllowSpatialization = bPlaced;
	if (bPlaced) Player->AttenuationSettings = Fields;
	Player->SetupAttachment(RootComponent);
	Player->RegisterComponent();
	return Player;
}

void AWYAudio::Play(FName Name, EBus Bus, float Gain, float Pitch, const FVector* At)
{
	const float Loudness = Gain * Volume(Bus);
	USoundWave* Wave = Loudness > 0.001f ? Find(Name) : nullptr;
	if (!Wave) return;
	if (At) UGameplayStatics::PlaySoundAtLocation(this, Wave, *At, FRotator::ZeroRotator, Loudness, Pitch, 0.f, Fields);
	else UGameplayStatics::PlaySound2D(this, Wave, Loudness, Pitch);
}

void AWYAudio::Hold(UAudioComponent* Player, FName Name, EBus Bus, float Gain, float Pitch)
{
	const float Loudness = Gain * Volume(Bus);
	if (Loudness < 0.002f)
	{
		if (Player->IsPlaying()) Player->Stop();
		return;
	}
	USoundWave* Wave = Player->Sound && Player->Sound->GetFName() == Name ? Cast<USoundWave>(Player->Sound) : Find(Name);
	if (!Wave) return;
	if (Player->Sound != Wave) { Player->Stop(); Player->SetSound(Wave); }
	Player->SetVolumeMultiplier(Loudness);
	Player->SetPitchMultiplier(Pitch);
	if (!Player->IsPlaying()) Player->Play(FMath::FRand() * Wave->GetDuration() * 0.9f);   // nobody hears the same beginning every time
}

// ------------------------------------------------------------------ every frame

void AWYAudio::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	UWYGame* Game = UWYGame::Get(this);
	if (!Game) return;
	const float Seconds = FMath::Min(DeltaTime, 0.1f);
	Listen();
	ReadScene(*Game);
	Notice(*Game, Seconds);
	Model.advance(Scene, Seconds);
	PlayModel();
	Machines(*Game, Seconds);
}

/** The ear hangs above the place the player looks at, not at the camera, so that zooming out does not make the world silent. */
void AWYAudio::Listen()
{
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (!Player) return;
	FVector Eye; FRotator Aim;
	Player->GetPlayerViewPoint(Eye, Aim);
	const FVector Ahead = Aim.Vector();
	if (Scene.inside || Ahead.Z > -0.1) Ear->SetWorldLocationAndRotation(Eye, Aim);
	else
	{
		const double Away = FMath::Min(Eye.Z / -Ahead.Z, 60000.0);
		Focus = Eye + Ahead * Away;
		Ear->SetWorldLocationAndRotation(Focus + FVector(0, 0, Away * 0.22), FRotator(0, Aim.Yaw, 0));
		Scene.height = (float)FMath::GetMappedRangeValueClamped(FVector2D(3000, 22000), FVector2D(0, 1), Away);
	}
	Player->SetAudioListenerOverride(Ear, FVector::ZeroVector, FRotator::ZeroRotator);
}

void AWYAudio::ReadScene(UWYGame& Game)
{
	const wy::Sim& Sim = Game.GetSim();
	Scene.inside = Game.IsInside();
	Scene.paused = Game.Speed <= 0.f;
	Scene.month = Sim.yearTime() / wy::MonthDays;

	bool bSky = false;
#if WY_WITH_SKY
	if (AWYSky* Sky = AWYSky::Get(this))
	{
		bSky = true;
		const sky::Look& Look = Sky->GetLook();
		Scene.hour = Look.hour; Scene.night = Look.night; Scene.temperature = Look.temperature;
		Scene.rain = Look.air.rain; Scene.hail = Look.air.hail; Scene.snowfall = Look.air.snowfall; Scene.wind = Look.air.wind;
		if (!StrikeHandle.IsValid()) StrikeHandle = Sky->OnStrike.AddWeakLambda(this, [this](float Metres, float) { Model.thunder(Metres); });
		Scene.ownThunder = false;
	}
#endif
	if (!bSky)
	{
		// A calm clock of four minutes for a day, because a day of the rules takes only seconds.
		if (!Scene.paused) FakeHour = FMath::Fmod(FakeHour + GetWorld()->GetDeltaSeconds() * 0.1f, 24.f);
		const wy::Weather Now = Sim.forecast.empty() ? wy::Weather::Sunny : Sim.forecast[0];
		Scene.hour = FakeHour;
		Scene.night = FMath::Clamp(FMath::Abs(FakeHour - 13.f) - 7.f, 0.f, 1.f);
		Scene.temperature = Sim.temperature;
		Scene.rain = Now == wy::Weather::Rain ? 0.6f : Now == wy::Weather::Storm ? 1.f : 0.f;
		Scene.hail = Now == wy::Weather::Storm ? 0.6f : 0.f;
		Scene.snowfall = Now == wy::Weather::Snow ? 0.7f : 0.f;
		Scene.wind = Now == wy::Weather::Storm ? 0.9f : Now == wy::Weather::Cloudy ? 0.4f : 0.25f;
	}

	Scene.fermenting = 0;
	for (const wy::WineLot& Wine : Sim.wines) Scene.fermenting += Wine.stage == wy::Stage::Fermenting;
	Scene.people.clear();
	for (const wy::Hired& Person : Sim.crew.people)
	{
		const wy::Work* Work = Person.job >= 0 && Person.working && !Person.riding ? Sim.crew.find(Person.job) : nullptr;
		if (Work) Scene.people.push_back({ Person.id, Work->act, true, Person.x, Person.y });
	}
}

void AWYAudio::PlayModel()
{
	for (int32 i = 0; i < Layers.Num(); i++) Hold(Layers[i], FName(UTF8_TO_TCHAR(snd::name(snd::Layer(i)))), EBus::Ambience, Model.gain(snd::Layer(i)));

	for (const snd::Shot& Shot : Model.shots)
	{
		const FString Name(UTF8_TO_TCHAR(Shot.name.c_str()));
		const EBus Bus = Name.StartsWith(TEXT("music_")) ? EBus::Music : Name.StartsWith(TEXT("far_")) || Name.StartsWith(TEXT("animal_")) ? EBus::Ambience : EBus::Effects;
		const FVector At = UWYGame::ToWorld(Shot.x, Shot.y, 1.f);
		Play(FName(*Name), Bus, Shot.gain, Shot.pitch, Shot.placed ? &At : nullptr);
	}
	Model.shots.clear();

	const snd::Deck* Source[] = { &Model.outdoors, &Model.indoors };
	for (int32 i = 0; i < 2; i++)
	{
		const snd::Deck& Deck = *Source[i];
		UAudioComponent* Player = Decks[i];
		if (DeckSerials[i] != Deck.serial)
		{
			DeckSerials[i] = Deck.serial;
			Player->Stop();
			Player->SetPaused(false);
			Player->SetSound(Find(FName(UTF8_TO_TCHAR(Deck.track.c_str()))));
			Player->SetVolumeMultiplier(FMath::Max(Volume(EBus::Music) * Model.duck, 0.001f));
			Player->Play();
		}
		// The waves of the music play on when silent, so the volume slider at zero does not end a piece.
		Player->SetVolumeMultiplier(FMath::Max(Deck.gain * Model.duck * Volume(EBus::Music), 0.0001f));
		Player->SetPaused(Deck.gain <= 0.f);
	}
}

void AWYAudio::Machines(UWYGame& Game, float DeltaTime)
{
	const wy::Sim& Sim = Game.GetSim();
	const std::vector<wy::Vehicle>& Tractors = Sim.crew.vehicles;
	while (Engines.Num() < int32(Tractors.size())) Engines.Add(AddPlayer(true));
	TractorAt.SetNum(Engines.Num());
	TractorSpeed.SetNumZeroed(Engines.Num());
	const float Moved = DeltaTime * FMath::Max(Game.Speed, 1.f);
	for (int32 i = 0; i < Engines.Num(); i++)
	{
		if (i >= int32(Tractors.size())) { Hold(Engines[i], NAME_None, EBus::Effects, 0.f); continue; }
		const wy::Vehicle& Tractor = Tractors[i];
		const FVector2D At(Tractor.x, Tractor.y);
		const float Speed = Moved > 0.f ? float(FVector2D::Distance(At, TractorAt[i])) / Moved : 0.f;
		TractorAt[i] = At;
		TractorSpeed[i] = FMath::FInterpTo(TractorSpeed[i], FMath::Min(Speed, 12.f), DeltaTime, 4.f);
		// Only a tractor with somebody on it runs. Vehicle.taken is already true while the driver walks to it.
		bool bRuns = false;
		for (const wy::Hired& Person : Sim.crew.people) bRuns |= Person.riding && Person.vehicle == i;
		bRuns |= Sim.crew.robot.job >= 0 && Sim.crew.robot.vehicle == i;
		const bool bDrives = TractorSpeed[i] > 0.4f;
		const int32 Kind = Tractor.driverless ? 3 : Sim.level(wy::Upgrade::Tractor);
		const TCHAR* Name = Kind >= 3 ? TEXT("tractor_electric") : Kind == 2 ? (bDrives ? TEXT("tractor_new_drive") : TEXT("tractor_new_idle")) : bDrives ? TEXT("tractor_old_drive") : TEXT("tractor_old_idle");
		Engines[i]->SetWorldLocation(UWYGame::ToWorld(Tractor.x, Tractor.y, 1.2f));
		Hold(Engines[i], FName(Name), EBus::Effects, bRuns && !Scene.inside && !Scene.paused ? 0.9f : 0.f, bDrives ? FMath::Clamp(0.86f + TractorSpeed[i] * 0.035f, 0.86f, 1.15f) : 1.f);
	}

	// The later presses and the bottling line run by themselves.
	bool bMachine = false;
	for (const wy::Work& Work : Sim.crew.jobs) bMachine |= Work.machine && Work.worker == wy::Crew::Alone;
	Hold(Machine, TEXT("winery_machine"), EBus::Effects, bMachine && Scene.inside && !Scene.paused ? 1.f : 0.f);
}

/** Looks a few times a second at what changed in the rules. */
void AWYAudio::Notice(UWYGame& Game, float DeltaTime)
{
	const wy::Sim& Sim = Game.GetSim();
	SinceClick += DeltaTime; SinceXp += DeltaTime; SinceRipe += DeltaTime;
	if (const APlayerController* Player = GetWorld()->GetFirstPlayerController())
		if (Player->WasInputKeyJustPressed(EKeys::LeftMouseButton) || Player->WasInputKeyJustReleased(EKeys::LeftMouseButton)) SinceClick = 0.f;

	// An order that follows a click gets the tap of that click. Orders of the foreman are silent.
	int32 Newest = LastJob;
	for (const wy::Job& Job : Sim.jobs) Newest = FMath::Max(Newest, int32(Job.id));
	if (Newest != LastJob)
	{
		LastJob = Newest;
		if (SinceClick < 0.3f && !Scene.inside) Play(TEXT("tile_click"), EBus::Effects);
	}

	if (Sim.level() > Level) Model.sting("music_sting_level");
	else if (Sim.xp > Xp + 0.5f && SinceXp > 0.35f && Game.Speed < 5.f) { SinceXp = 0.f; Play(TEXT("xp_gain"), EBus::Effects, 0.8f); }
	Level = Sim.level();
	Xp = Sim.xp;

	if (Sim.season() != Season)
	{
		static const char* Names[] = { "music_season_spring", "music_season_summer", "music_season_autumn", "music_season_winter" };
		Season = Sim.season();
		Model.sting(Names[Season], 0.8f);
	}

	if ((LookTime -= DeltaTime) > 0.f) return;
	LookTime = 0.25f;
	int32 Q = 0, R = 0;
	const int32 Middle = wy::Sim::tileAt(float(Focus.X / 100.0), float(Focus.Y / 100.0));
	if (Middle >= 0) { Q = wy::Sim::qOf(Middle); R = wy::Sim::rOf(Middle); }
	int32 Near = 0, Wet = 0;
	float BeeDistance = 6000.f;
	Scene.sheep.clear(); Scene.yards.clear();
	Ripe.SetNumZeroed(int32(Sim.tiles.size()));
	for (int32 i = 0; i < int32(Sim.tiles.size()); i++)
	{
		if (!wy::Sim::valid(i)) continue;
		const wy::Tile& Tile = Sim.tiles[i];
		const int32 Dq = wy::Sim::qOf(i) - Q, Dr = wy::Sim::rOf(i) - R;
		if ((FMath::Abs(Dq) + FMath::Abs(Dr) + FMath::Abs(Dq + Dr)) / 2 <= 2) { Near++; Wet += Tile.ground == wy::Ground::Water; }
		if (!Tile.owned) { Ripe[i] = false; continue; }
		float X, Y;
		wy::Sim::centre(i, X, Y);
		if (Tile.kind == wy::Kind::Sheep) Scene.sheep.push_back({ X, Y });
		if (Tile.kind == wy::Kind::House) Scene.yards.push_back({ X - 7.f, Y + 5.f });
		if (Tile.kind == wy::Kind::Bees)
		{
			const FVector At = UWYGame::ToWorld(X, Y, 1.f);
			const float Away = float(FVector::Dist2D(At, Focus));
			if (Away < BeeDistance) { BeeDistance = Away; BeeLoop->SetWorldLocation(At); }
		}
		const bool bRipe = Tile.planted() && !Tile.harvested && Tile.ripeness >= 1.f && Tile.maturity > 0.12f;
		if (bRipe && !Ripe[i] && SinceRipe > 1.5f) { SinceRipe = 0.f; Play(TEXT("tile_ready"), EBus::Effects); }
		Ripe[i] = bRipe;
	}
	Scene.water = Near ? float(Wet) / Near : 0.f;
	const bool bBuzz = BeeDistance < 6000.f && !Scene.inside && Scene.night < 0.4f && Scene.rain < 0.2f && Scene.month > 2.5f && Scene.month < 9.8f;
	Hold(BeeLoop, TEXT("animal_bees"), EBus::Ambience, bBuzz ? 0.9f : 0.f);
}

// ------------------------------------------------------------------ announcements

/** Takes the state as it is, without a sound: at the start and after loading. */
void AWYAudio::Remember()
{
	const wy::Sim& Sim = UWYGame::Get(this)->GetSim();
	const int32 Count = int32(Sim.tiles.size());
	Kinds.SetNumUninitialized(Count);
	Ripe.SetNumUninitialized(Count);
	for (int32 i = 0; i < Count; i++)
	{
		const wy::Tile& Tile = Sim.tiles[i];
		Kinds[i] = Tile.owned ? uint8(Tile.kind) : 0;
		Ripe[i] = Tile.planted() && !Tile.harvested && Tile.ripeness >= 1.f;
	}
	Level = Sim.level(); Xp = Sim.xp; Season = Sim.season();
	TractorLevel = Sim.level(wy::Upgrade::Tractor);
	HouseLevel = Sim.level(wy::Upgrade::House);
	LastJob = 0;
	for (const wy::Job& Job : Sim.jobs) LastJob = FMath::Max(LastJob, int32(Job.id));
	Model.reset();
}

void AWYAudio::TilesChanged()
{
	const wy::Sim& Sim = UWYGame::Get(this)->GetSim();
	if (Kinds.Num() != int32(Sim.tiles.size())) return;
	for (int32 i = 0; i < Kinds.Num(); i++)
	{
		const wy::Tile& Tile = Sim.tiles[i];
		const uint8 Now = Tile.owned ? uint8(Tile.kind) : 0;
		if (Now != 0 && Now != Kinds[i])
		{
			float X, Y;
			wy::Sim::centre(i, X, Y);
			const FVector At = UWYGame::ToWorld(X, Y);
			Play(TEXT("tile_place"), EBus::Effects);
			if (Tile.kind != wy::Kind::Field) Play(TEXT("tile_build"), EBus::Effects, 0.8f, 1.f, &At);
		}
		Kinds[i] = Now;
	}
	const FVector Home = UWYGame::ToWorld(0, 0, 2);
	if (Sim.level(wy::Upgrade::House) > HouseLevel) Play(TEXT("tile_build"), EBus::Effects, 1.f, 1.f, &Home);
	if (Sim.level(wy::Upgrade::Tractor) > TractorLevel) { Play(TEXT("tractor_start"), EBus::Effects); Play(TEXT("tractor_horn"), EBus::Effects, 0.5f); }
	HouseLevel = Sim.level(wy::Upgrade::House);
	TractorLevel = Sim.level(wy::Upgrade::Tractor);
}

void AWYAudio::InsideChanged() { Play(UWYGame::Get(this)->IsInside() ? TEXT("winery_enter") : TEXT("winery_leave"), EBus::Effects); }

void AWYAudio::SelectionChanged()
{
	const FWYSelection& Now = UWYGame::Get(this)->GetSelection();
	if (Now.Tile != INDEX_NONE || Now.Worker != INDEX_NONE) Play(TEXT("tile_click"), EBus::Effects);
}

void AWYAudio::ToolChanged()
{
	const FWYTool& Tool = UWYGame::Get(this)->GetTool();
	const bool bTiles = Tool.Kind == FWYTool::EKind::Place || Tool.Kind == FWYTool::EKind::Move;
	if (bTiles && Tool.Turn != Turn) Play(TEXT("tile_rotate"), EBus::Effects);
	Turn = Tool.Turn;
}
