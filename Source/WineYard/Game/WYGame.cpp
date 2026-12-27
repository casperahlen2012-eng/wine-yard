#include "Game/WYGame.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include <cstdlib>
#include <string>

DEFINE_LOG_CATEGORY_STATIC(LogWineYard, Log, All);

UWYGame* UWYGame::Get(const UObject* Context)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UWYGame>() : nullptr;
}

void UWYGame::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Sim = MakeUnique<wy::Sim>(FPlatformTime::Cycles() | 1u);
}

bool UWYGame::DoesSupportWorldType(const EWorldType::Type Type) const { return Type == EWorldType::Game || Type == EWorldType::PIE; }
TStatId UWYGame::GetStatId() const { RETURN_QUICK_DECLARE_CYCLE_STAT(UWYGame, STATGROUP_Tickables); }

void UWYGame::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	// A hitch must not make the estate jump ahead.
	if (Speed > 0.f)
	{
		Sim->advance(FMath::Min(DeltaTime, 0.1f) * Speed);
		OnAdvanced.Broadcast();
	}

	if (!Sim->notes.empty())
	{
		const std::vector<wy::Note> Notes = MoveTemp(Sim->notes);
		Sim->notes.clear();
		for (const wy::Note& Note : Notes) OnNote.Broadcast(Note);
	}
	if (SeenRevision != Sim->revision)
	{
		SeenRevision = Sim->revision;
		OnTilesChanged.Broadcast();
	}
	if (SeenDay != Sim->day)
	{
		SeenDay = Sim->day;
		OnNewDay.Broadcast();
	}
}

bool UWYGame::Try(const std::string& Reason)
{
	if (Reason.empty()) return true;
	OnRefused.Broadcast(Text(Reason));
	return false;
}

void UWYGame::Select(const FWYSelection& NewSelection)
{
	if (Selection == NewSelection) return;
	Selection = NewSelection;
	OnSelectionChanged.Broadcast();
}

void UWYGame::SetTool(const FWYTool& NewTool)
{
	Tool = NewTool;
	OnToolChanged.Broadcast();
}

bool UWYGame::UseTool(int32 Tile)
{
	bool bDone = false;
	switch (Tool.Kind)
	{
	case FWYTool::EKind::Task: return Try(Sim->order(Tool.Task, Tile, Tool.Variety, Tool.bCutting));
	case FWYTool::EKind::Place: return Try(Sim->place(Tool.Tile, Tile, Tool.Turn));
	case FWYTool::EKind::Move: bDone = Try(Sim->move(Tool.From, Tile, Tool.Turn)); break;
	default: break;
	}
	if (bDone) SetTool(FWYTool());
	return bDone;
}

void UWYGame::SetInside(bool bNewInside)
{
	if (bInside == bNewInside) return;
	bInside = bNewInside;
	OnInsideChanged.Broadcast();
}

void UWYGame::NewGame()
{
	*Sim = wy::Sim(FPlatformTime::Cycles() | 1u);
	Selection = FWYSelection();
	SetInside(false);
	SeenRevision = Sim->revision - 1;
	SeenDay = -1;
	for (const TPair<FString, FSaved>& Part : Saved) Part.Value.Read(std::string());
	OnLoaded.Broadcast();
}

void UWYGame::RegisterSaved(const FString& Name, TFunction<std::string()> Write, TFunction<void(const std::string&)> Read)
{
	Saved.Add(Name, { MoveTemp(Write), MoveTemp(Read) });
}

FString UWYGame::SavePath(const FString& Slot) { return FPaths::ProjectSavedDir() / TEXT("SaveGames") / (Slot + TEXT(".wijn")); }
bool UWYGame::HasSave(const FString& Slot) const { return IFileManager::Get().FileExists(*SavePath(Slot)); }

// The file is a list of sections: name, length in bytes, content.
bool UWYGame::SaveGame(const FString& Slot)
{
	std::string Out;
	auto Section = [&Out](const std::string& Name, const std::string& Body) { Out += Name + "\n" + std::to_string(Body.size()) + "\n" + Body + "\n"; };
	Section("rules", Sim->save());
	for (const TPair<FString, FSaved>& Part : Saved) Section(TCHAR_TO_UTF8(*Part.Key), Part.Value.Write());
	return FFileHelper::SaveArrayToFile(TArrayView<const uint8>(reinterpret_cast<const uint8*>(Out.data()), Out.size()), *SavePath(Slot));
}

bool UWYGame::LoadGame(const FString& Slot)
{
	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *SavePath(Slot))) return false;
	const std::string In(reinterpret_cast<const char*>(Bytes.GetData()), Bytes.Num());
	TMap<FString, std::string> Sections;
	for (size_t At = 0; At < In.size();)
	{
		const size_t NameEnd = In.find('\n', At);
		const size_t SizeEnd = NameEnd == std::string::npos ? NameEnd : In.find('\n', NameEnd + 1);
		if (SizeEnd == std::string::npos) break;
		const size_t Size = std::strtoull(In.c_str() + NameEnd + 1, nullptr, 10);
		if (Size > In.size() - SizeEnd - 1) break;
		Sections.Add(Text(In.substr(At, NameEnd - At)), In.substr(SizeEnd + 1, Size));
		At = SizeEnd + 1 + Size + 1;
	}
	const std::string* Rules = Sections.Find(TEXT("rules"));
	if (!Rules || !Sim->load(*Rules))
	{
		OnRefused.Broadcast(TEXT("Dit opgeslagen spel is beschadigd."));
		return false;
	}
	for (const TPair<FString, FSaved>& Part : Saved)
	{
		const std::string* Body = Sections.Find(Part.Key);
		Part.Value.Read(Body ? *Body : std::string());
	}
	Selection = FWYSelection();
	SetInside(false);
	OnLoaded.Broadcast();
	return true;
}

FVector UWYGame::ToWorld(float X, float Y, float Height)
{
	return FVector(X * 100.0, Y * 100.0, Height * 100.0);
}

template <class T> static T* LoadNamed(const TCHAR* Folder, const FString& Name)
{
	static TSet<FString> Missing;
	const FString Path = FString::Printf(TEXT("/Game/Generated/%s/%s.%s"), Folder, *Name, *Name);
	if (Missing.Contains(Path)) return nullptr;
	T* Asset = LoadObject<T>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Asset)
	{
		Missing.Add(Path);
		UE_LOG(LogWineYard, Warning, TEXT("Missing asset %s. Run Tools/setup.bat."), *Path);
	}
	return Asset;
}
UStaticMesh* UWYGame::Mesh(const FString& Name) { return LoadNamed<UStaticMesh>(TEXT("Meshes"), Name); }
UMaterialInterface* UWYGame::Material(const FString& Name) { return LoadNamed<UMaterialInterface>(TEXT("Materials"), TEXT("MI_") + Name); }

void UWYGame::SetWorldScalar(FName Name, float Value) const
{
	static TWeakObjectPtr<UMaterialParameterCollection> Collection;
	if (!Collection.IsValid()) Collection = LoadNamed<UMaterialParameterCollection>(TEXT("Materials"), TEXT("MPC_World"));
	if (Collection.IsValid()) UKismetMaterialLibrary::SetScalarParameterValue(GetWorld(), Collection.Get(), Name, Value);
}
