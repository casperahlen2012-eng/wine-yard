// The one place where the Unreal side meets the rules. Every part of the game talks to this subsystem.
#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Core/WineSim.h"
#include "WYGame.generated.h"

class UStaticMesh;
class UMaterialInterface;

/** What the player has clicked. INDEX_NONE when nothing is selected. */
struct FWYSelection
{
	int32 Tile = INDEX_NONE;           // index in Sim.tiles
	int32 Worker = INDEX_NONE;         // index in Sim.crew.people
	bool operator==(const FWYSelection& O) const { return Tile == O.Tile && Worker == O.Worker; }
};

/** The tool in hand. The interface sets it, the controller uses it on the tile that is clicked. */
struct FWYTool
{
	enum class EKind : uint8 { None, Task, Place, Move };
	EKind Kind = EKind::None;
	wy::Task Task = wy::Task::Clear;
	wy::Variety Variety = wy::Variety::Merlot;     // for planting
	bool bCutting = false;
	wy::Kind Tile = wy::Kind::Field;               // for placing
	int32 From = INDEX_NONE;                       // for moving
	int32 Turn = 0;                                // 0..5
};

DECLARE_MULTICAST_DELEGATE(FWYSignal);
DECLARE_MULTICAST_DELEGATE_OneParam(FWYNoteSignal, const wy::Note&);
DECLARE_MULTICAST_DELEGATE_OneParam(FWYTextSignal, const FString&);

UCLASS()
class UWYGame : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	static UWYGame* Get(const UObject* Context);

	wy::Sim& GetSim() { return *Sim; }
	const wy::Sim& GetSim() const { return *Sim; }

	/** 0 is paused; the buttons use 1, 2, 4 and 8. */
	float Speed = 1.f;

	FWYNoteSignal OnNote;              // news, letters and results of the rules
	FWYSignal OnTilesChanged;          // a tile or upgrade looks different now
	FWYSignal OnNewDay;
	FWYSignal OnAdvanced;              // right after the rules moved on; not sent while paused
	FWYSignal OnLoaded;                // a new or saved game has replaced the state
	FWYSignal OnSelectionChanged;
	FWYSignal OnToolChanged;
	FWYSignal OnInsideChanged;         // the player walked into or out of the winery
	FWYTextSignal OnRefused;           // an action was not possible; the text says why

	/** Passes the answer of a Sim action on: false and OnRefused when there was a reason not to do it. */
	bool Try(const std::string& Reason);

	const FWYSelection& GetSelection() const { return Selection; }
	void Select(const FWYSelection& NewSelection);
	const FWYTool& GetTool() const { return Tool; }
	void SetTool(const FWYTool& NewTool);
	/** Uses the tool in hand on a tile. */
	bool UseTool(int32 Tile);

	/** The winery room lies far below the world, so that both exist at once. */
	bool IsInside() const { return bInside; }
	void SetInside(bool bNewInside);
	static FVector RoomOrigin() { return FVector(0, 0, -20000); }

	void NewGame();
	bool SaveGame(const FString& Slot = TEXT("domaine"));
	bool LoadGame(const FString& Slot = TEXT("domaine"));
	bool HasSave(const FString& Slot = TEXT("domaine")) const;

	/**
	 * Lets a part of the game keep its own text in the save file. Call it in BeginPlay.
	 * Read gets an empty string for a new game, and for a save that has nothing under this name.
	 * It runs before OnLoaded.
	 */
	void RegisterSaved(const FString& Name, TFunction<std::string()> Write, TFunction<void(const std::string&)> Read);

	/** Metres in the rules to centimetres in the world. The land is flat at height 0. */
	static FVector ToWorld(float X, float Y, float Height = 0.f);
	static FVector2D ToMetres(const FVector& World) { return FVector2D(World.X, World.Y) / 100.0; }
	static FString Text(const std::string& S) { return FString(UTF8_TO_TCHAR(S.c_str())); }
	static FString Text(const char* S) { return FString(UTF8_TO_TCHAR(S)); }

	/** Assets made by Tools/import_assets.py, by name. Missing ones are logged once and give a null. */
	static UStaticMesh* Mesh(const FString& Name);             // SM_...
	static UMaterialInterface* Material(const FString& Name);  // the slot name, for example "Limestone"
	/** Sets a scalar in MPC_World, which all materials read. */
	void SetWorldScalar(FName Name, float Value) const;

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override;

private:
	TUniquePtr<wy::Sim> Sim;
	FWYSelection Selection;
	FWYTool Tool;
	bool bInside = false;
	uint32 SeenRevision = 0;
	int32 SeenDay = -1;
	struct FSaved { TFunction<std::string()> Write; TFunction<void(const std::string&)> Read; };
	TMap<FString, FSaved> Saved;
	static FString SavePath(const FString& Slot);
};
