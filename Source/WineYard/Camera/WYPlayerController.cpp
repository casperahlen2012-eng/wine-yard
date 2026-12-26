#include "Camera/WYPlayerController.h"
#include "Camera/WYCameraPawn.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/WYGame.h"
#include "InputAction.h"
#include "InputCoreTypes.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Widgets/SViewport.h"
// The interface is a part of its own; without it the world gets every key and click.
#if __has_include("UI/WYHud.h")
#include "UI/WYHud.h"
#define WY_WITH_HUD 1
#else
#define WY_WITH_HUD 0
#endif

static constexpr double DragPixels = 6.0;

AWYPlayerController::AWYPlayerController()
{
	bShowMouseCursor = true;
	DefaultMouseCursor = EMouseCursor::Default;
}

UWYGame* AWYPlayerController::Game() const { return UWYGame::Get(this); }
AWYCameraPawn* AWYPlayerController::GetCameraPawn() const { return Cast<AWYCameraPawn>(GetPawn()); }
bool AWYPlayerController::HasTool() const { const UWYGame* G = Game(); return G && G->GetTool().Kind != FWYTool::EKind::None; }

void AWYPlayerController::BeginPlay()
{
	Super::BeginPlay();
	FInputModeGameAndUI Mode;
	Mode.SetHideCursorDuringCapture(false);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	SetInputMode(Mode);
	if (UWYGame* G = Game())
	{
		// Another tool starts fresh: no half-finished drag and the building in its usual direction.
		G->OnToolChanged.AddWeakLambda(this, [this] { Turn = 0; if (Left == EDrag::Brush) Left = EDrag::None; });
		G->OnLoaded.AddWeakLambda(this, [this] { Followed = INDEX_NONE; Left = EDrag::None; });
	}
}

// ---------------------------------------------------------------- keys

void AWYPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();
	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(InputComponent);
	const ULocalPlayer* Local = GetLocalPlayer();
	if (!Input || !Local) return;

	Keys = NewObject<UInputMappingContext>(this, TEXT("WineYardKeys"));
	auto Action = [this](const TCHAR* Name, EInputActionValueType Type)
	{
		UInputAction* A = NewObject<UInputAction>(this, Name);
		A->ValueType = Type;
		Actions.Add(Name, A);
		return A;
	};
	// Puts a key on one direction of an action.
	auto Map = [this](UInputAction* A, FKey Key, bool bNegative = false, bool bOnY = false)
	{
		FEnhancedActionKeyMapping& Mapping = Keys->MapKey(A, Key);
		if (bNegative) Mapping.Modifiers.Add(NewObject<UInputModifierNegate>(Keys));
		if (bOnY) Mapping.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(Keys));
	};

	UInputAction* Move = Action(TEXT("Move"), EInputActionValueType::Axis2D);
	for (const FKey& Key : {EKeys::W, EKeys::Up}) Map(Move, Key, false, true);
	for (const FKey& Key : {EKeys::S, EKeys::Down}) Map(Move, Key, true, true);
	for (const FKey& Key : {EKeys::D, EKeys::Right}) Map(Move, Key);
	for (const FKey& Key : {EKeys::A, EKeys::Left}) Map(Move, Key, true);
	Input->BindAction(Move, ETriggerEvent::Triggered, this, &AWYPlayerController::OnMove);
	Input->BindAction(Move, ETriggerEvent::Completed, this, &AWYPlayerController::OnMove);

	UInputAction* Zoom = Action(TEXT("Zoom"), EInputActionValueType::Axis1D);
	Map(Zoom, EKeys::MouseWheelAxis);
	Input->BindAction(Zoom, ETriggerEvent::Triggered, this, &AWYPlayerController::OnZoom);
	UInputAction* ZoomKeys = Action(TEXT("ZoomKeys"), EInputActionValueType::Axis1D);
	Map(ZoomKeys, EKeys::PageUp);
	Map(ZoomKeys, EKeys::PageDown, true);
	Input->BindAction(ZoomKeys, ETriggerEvent::Triggered, this, &AWYPlayerController::OnZoomKeys);

	UInputAction* TurnView = Action(TEXT("TurnView"), EInputActionValueType::Axis1D);
	Map(TurnView, EKeys::Q);
	Map(TurnView, EKeys::E, true);
	Input->BindAction(TurnView, ETriggerEvent::Started, this, &AWYPlayerController::OnTurn);

	UInputAction* Fast = Action(TEXT("Fast"), EInputActionValueType::Boolean);
	Map(Fast, EKeys::LeftShift);
	Map(Fast, EKeys::RightShift);
	Input->BindAction(Fast, ETriggerEvent::Started, this, &AWYPlayerController::OnFast);
	Input->BindAction(Fast, ETriggerEvent::Completed, this, &AWYPlayerController::OnFast);

	auto Button = [&](const TCHAR* Name, FKey Key, void (AWYPlayerController::*Down)(), void (AWYPlayerController::*Up)() = nullptr)
	{
		UInputAction* A = Action(Name, EInputActionValueType::Boolean);
		Map(A, Key);
		Input->BindAction(A, ETriggerEvent::Started, this, Down);
		if (Up) Input->BindAction(A, ETriggerEvent::Completed, this, Up);
	};
	Button(TEXT("Use"), EKeys::LeftMouseButton, &AWYPlayerController::OnLeftDown, &AWYPlayerController::OnLeftUp);
	Button(TEXT("Grab"), EKeys::MiddleMouseButton, &AWYPlayerController::OnMiddleDown, &AWYPlayerController::OnMiddleUp);
	Button(TEXT("Orbit"), EKeys::RightMouseButton, &AWYPlayerController::OnRightDown, &AWYPlayerController::OnRightUp);
	Button(TEXT("RotateBuilding"), EKeys::R, &AWYPlayerController::OnRotateBuilding);
	Button(TEXT("Home"), EKeys::Home, &AWYPlayerController::OnHome);
	Button(TEXT("LookAtChosen"), EKeys::F, &AWYPlayerController::OnLookAtChosen);

	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = Local->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>())
		Subsystem->AddMappingContext(Keys, 0);
}

void AWYPlayerController::OnMove(const FInputActionValue& Value) { MoveInput = Value.Get<FVector2D>(); }
void AWYPlayerController::OnFast(const FInputActionValue& Value) { bFast = Value.Get<bool>(); }

void AWYPlayerController::OnZoom(const FInputActionValue& Value)
{
	AWYCameraPawn* View = GetCameraPawn();
	if (!View || !Pointer.bOnWorld) return;
	if (Pointer.bOnGround && Followed == INDEX_NONE) View->Rig.zoom(Value.Get<float>(), Pointer.Ground.x, Pointer.Ground.y);
	else View->Rig.zoom(Value.Get<float>());
}
void AWYPlayerController::OnZoomKeys(const FInputActionValue& Value)
{
	if (AWYCameraPawn* View = GetCameraPawn(); View && KeysAreFree()) View->Rig.zoom(Value.Get<float>() * 7.f * GetWorld()->GetDeltaSeconds());
}
void AWYPlayerController::OnTurn(const FInputActionValue& Value)
{
	if (AWYCameraPawn* View = GetCameraPawn(); View && KeysAreFree()) View->Rig.turnStep(Value.Get<float>() > 0.f ? 1 : -1);
}
void AWYPlayerController::OnHome()
{
	if (!KeysAreFree()) return;
	Followed = INDEX_NONE;
	if (AWYCameraPawn* View = GetCameraPawn()) View->GlideTo(FVector2D(44.0, 0.0), 92.f);
}
void AWYPlayerController::OnRotateBuilding() { if (KeysAreFree()) Turn = (Turn + 1) % 4; }

void AWYPlayerController::OnLookAtChosen()
{
	const UWYGame* G = Game();
	AWYCameraPawn* View = GetCameraPawn();
	if (!G || !View || !KeysAreFree()) return;
	const FWYSelection& Chosen = G->GetSelection();
	const wy::Sim& Sim = G->GetSim();
	float X = 0.f, Y = 0.f;
	if (Chosen.Worker >= 0 && Chosen.Worker < int32(Sim.workers.size())) { Followed = Chosen.Worker; View->GlideTo(FVector2D(Sim.workers[Followed].x, Sim.workers[Followed].y), 24.f); return; }
	Followed = INDEX_NONE;
	if (Chosen.Plot != INDEX_NONE) { wy::Sim::plotCentre(Chosen.Plot, X, Y); View->GlideTo(FVector2D(X, Y), 38.f); }
	else if (Chosen.TileX != INDEX_NONE) { wy::tileCentre(Chosen.TileY * wy::GridTiles + Chosen.TileX, X, Y); View->GlideTo(FVector2D(X, Y), 165.f); }
	else if (Chosen.Building != INDEX_NONE)
	{
		const wy::Footprint F = Chosen.Building == FWYSelection::HouseId ? wy::Sim::houseFootprint() : Chosen.Building == FWYSelection::BarnId ? wy::Sim::barnFootprint() : Sim.footprint(wy::Building(Chosen.Building));
		View->GlideTo(FVector2D(F.x, F.y), 55.f);
	}
}

// ---------------------------------------------------------------- mouse

bool AWYPlayerController::KeysAreFree() const
{
#if WY_WITH_HUD
	return !AWYHud::CapturesKeys(this);
#else
	return true;
#endif
}

bool AWYPlayerController::IsMouseOverWorld() const
{
#if WY_WITH_HUD
	if (AWYHud::CapturesMouse(this)) return false;
#endif
	const UGameViewportClient* Client = GetWorld()->GetGameViewport();
	const TSharedPtr<SViewport> Widget = Client ? Client->GetGameViewportWidget() : nullptr;
	return Widget.IsValid() && Widget->IsDirectlyHovered();
}

void AWYPlayerController::UpdateMouse()
{
	double X = 0.0, Y = 0.0;
	bMouseInside = GetMousePosition(X, Y);
	if (bMouseInside) Mouse = FVector2D(X, Y);
	// During a drag the world keeps the mouse, also when it passes over a panel.
	const bool bDragging = Left != EDrag::None || bMiddle || bRight;
	Pointer.bOnWorld = bMouseInside && (bDragging || IsMouseOverWorld());
	Pointer.bOnGround = false;
	Pointer.Hover = wy::Pick();
	const UWYGame* G = Game();
	FVector From, Dir;
	if (!G || !Pointer.bOnWorld || !DeprojectMousePositionToWorld(From, Dir)) return;
	const wy::Ray Ray{{float(From.X / 100.0), float(From.Y / 100.0), float(From.Z / 100.0)}, {float(Dir.X), float(Dir.Y), float(Dir.Z)}};
	Pointer.bOnGround = wy::hitTerrain(Ray, Pointer.Ground);
	const AWYCameraPawn* View = GetCameraPawn();
	Pointer.Hover = wy::pick(G->GetSim(), Ray, View ? FMath::Clamp(View->Rig.distance() * 0.006f, 0.2f, 1.2f) : 0.4f);
}

void AWYPlayerController::OnLeftDown()
{
	UpdateMouse();
	if (!Pointer.bOnWorld || !Pointer.bOnGround) return;
	PressedAt = Mouse;
	GrabGround = BrushFrom = Pointer.Ground;
	const UWYGame* G = Game();
	const FWYTool::EKind Kind = G ? G->GetTool().Kind : FWYTool::EKind::None;
	Left = Kind == FWYTool::EKind::Task || Kind == FWYTool::EKind::Drip ? EDrag::Brush : EDrag::Pressed;
}
void AWYPlayerController::OnLeftUp()
{
	const EDrag Was = Left;
	if (Was == EDrag::None) return;
	UpdateMouse();
	if (Was == EDrag::Brush) UseBrush();
	else if (Was == EDrag::Pressed) Click();
	Left = EDrag::None;
}
void AWYPlayerController::OnMiddleDown()
{
	UpdateMouse();
	if (!Pointer.bOnWorld || !Pointer.bOnGround) return;
	bMiddle = true;
	GrabGround = Pointer.Ground;
}
void AWYPlayerController::OnMiddleUp() { bMiddle = false; }

void AWYPlayerController::OnRightDown()
{
	UpdateMouse();
	if (!Pointer.bOnWorld) return;
	bRight = true;
	bTurned = false;
	OrbitFrom = OrbitAt = Mouse;
}
void AWYPlayerController::OnRightUp()
{
	if (!bRight) return;
	bRight = false;
	if (bTurned) return;
	// A plain right click puts the tool away, or lets go of the selection.
	UWYGame* G = Game();
	if (!G) return;
	if (Left == EDrag::Brush) Left = EDrag::None;
	else if (HasTool()) G->SetTool(FWYTool());
	else G->Select(FWYSelection());
}

void AWYPlayerController::Click()
{
	UWYGame* G = Game();
	if (!G || !Pointer.bOnWorld) return;
	const FWYTool Tool = G->GetTool();
	if (Tool.Kind == FWYTool::EKind::Build)
	{
		UpdatePointer();
		if (G->Try(G->GetSim().buildAt(Tool.Building, Pointer.Site.x, Pointer.Site.y, Pointer.Site.turn)))
		{
			G->SetTool(FWYTool());
			FWYSelection New;
			New.Building = int32(Tool.Building);
			G->Select(New);
		}
		return;
	}
	if (Tool.Kind == FWYTool::EKind::BuyLand)
	{
		if (Pointer.bOnGround) G->UseTool(wy::Sim::plotAt(Pointer.Ground.x, Pointer.Ground.y));
		return;
	}
	const double Now = FPlatformTime::Seconds();
	const bool bDouble = Now - LastClick < 0.35;
	LastClick = Now;
	SelectHovered();
	AWYCameraPawn* View = GetCameraPawn();
	if (!bDouble || !View) return;
	LastClick = -1.0;
	if (Pointer.Hover.kind == wy::PickKind::Worker) { Followed = Pointer.Hover.index; View->GlideTo(FVector2D(Pointer.Hover.at.x, Pointer.Hover.at.y), 24.f); }
	else if (Pointer.bOnGround) View->GlideTo(FVector2D(Pointer.Hover.at.x, Pointer.Hover.at.y), FMath::Min(View->Rig.distance(), 45.f));
}

void AWYPlayerController::SelectHovered()
{
	FWYSelection New;
	const wy::Pick& Hover = Pointer.Hover;
	switch (Hover.kind)
	{
	case wy::PickKind::Plot:
		// The yard itself has nothing to choose.
		if (Game()->GetSim().plots[Hover.index].state != wy::PlotState::Blocked) New.Plot = Hover.index;
		break;
	case wy::PickKind::Building: New.Building = Hover.index; break;
	case wy::PickKind::House: New.Building = FWYSelection::HouseId; break;
	case wy::PickKind::Barn: New.Building = FWYSelection::BarnId; break;
	case wy::PickKind::Worker: New.Worker = Hover.index; break;
	case wy::PickKind::TileForSale: New.TileX = Hover.index % wy::GridTiles; New.TileY = Hover.index / wy::GridTiles; break;
	default: break;
	}
	Game()->Select(New);
}

void AWYPlayerController::UseBrush()
{
	UWYGame* G = Game();
	if (!G) return;
	UpdatePointer();
	if (!Pointer.bOnGround) return;
	const FWYTool Tool = G->GetTool();
	const std::vector<int> Plots = wy::plotsBetween(BrushFrom.x, BrushFrom.y, Pointer.Ground.x, Pointer.Ground.y);
	const wy::Brush Done = Tool.Kind == FWYTool::EKind::Drip ? wy::applyDrip(G->GetSim(), Plots) : wy::applyOrder(G->GetSim(), Tool.Task, Plots, Tool.Variety, Tool.bCutting);
	G->Try(Done.why);
}

/** What the tool in hand would do at the cursor. */
void AWYPlayerController::UpdatePointer()
{
	Pointer.bBrushing = Left == EDrag::Brush;
	Pointer.Brush = wy::Brush();
	Pointer.bPlacing = Pointer.bAllowed = false;
	Pointer.Hint.Reset();
	const UWYGame* G = Game();
	if (!G || !Pointer.bOnWorld || !Pointer.bOnGround) return;
	const wy::Sim& Sim = G->GetSim();
	const FWYTool& Tool = G->GetTool();
	const auto Euro = [](float Amount) { return FString::Printf(TEXT("€%s"), *FString::FormatAsNumber(FMath::RoundToInt(Amount)).Replace(TEXT(","), TEXT("."))); };
	std::string Why;

	switch (Tool.Kind)
	{
	case FWYTool::EKind::Task:
	case FWYTool::EKind::Drip:
	{
		const wy::Vec3 From = Pointer.bBrushing ? BrushFrom : Pointer.Ground;
		const std::vector<int> Plots = wy::plotsBetween(From.x, From.y, Pointer.Ground.x, Pointer.Ground.y);
		const bool bDrip = Tool.Kind == FWYTool::EKind::Drip;
		Pointer.Brush = bDrip ? wy::previewDrip(Sim, Plots) : wy::previewOrder(Sim, Tool.Task, Plots, Tool.Variety, Tool.bCutting);
		Why = Pointer.Brush.why;
		const int32 Count = int32(Pointer.Brush.doable.size());
		FString Name = bDrip ? FString(TEXT("Druppelslangen")) : UWYGame::Text(wy::info(Tool.Task).name);
		if (!bDrip && Tool.Task == wy::Task::Plant) Name += TEXT(" ") + UWYGame::Text(wy::info(Tool.Variety).name);
		Pointer.Hint = FString::Printf(TEXT("%s: %d %s"), *Name, Count, Count == 1 ? TEXT("veld") : TEXT("velden"));
		if (Pointer.Brush.cost > 0.f) Pointer.Hint += TEXT(", ") + Euro(Pointer.Brush.cost);
		break;
	}
	case FWYTool::EKind::Build:
		Pointer.bPlacing = true;
		Pointer.Site = wy::snapSite(Tool.Building, Pointer.Ground.x, Pointer.Ground.y, Turn);
		Why = Sim.canBuildAt(Tool.Building, Pointer.Site.x, Pointer.Site.y, Pointer.Site.turn);
		Pointer.Hint = FString::Printf(TEXT("%s, %s (R draait)"), *UWYGame::Text(wy::info(Tool.Building).name), *Euro(wy::info(Tool.Building).cost));
		break;
	case FWYTool::EKind::BuyLand:
	{
		const int Tile = wy::tileAt(Pointer.Ground.x, Pointer.Ground.y);
		if (Tile < 0 || !Sim.canBuyTile(Tile % wy::GridTiles, Tile / wy::GridTiles)) Why = "Kies grond die aan je domein grenst.";
		else if (Sim.money < Sim.tilePrice()) Why = "Je hebt niet genoeg geld voor deze grond.";
		Pointer.Hint = TEXT("Grond kopen, ") + Euro(Sim.tilePrice());
		break;
	}
	default:
		if (Pointer.Hover.kind == wy::PickKind::TileForSale) Pointer.Hint = TEXT("Te koop: ") + Euro(Sim.tilePrice());
		return;
	}
	Pointer.bAllowed = Why.empty();
	if (!Pointer.bAllowed) Pointer.Hint = UWYGame::Text(Why);
}

// ---------------------------------------------------------------- every frame

void AWYPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	// A release outside the window never arrives.
	if (Left != EDrag::None && !IsInputKeyDown(EKeys::LeftMouseButton)) Left = EDrag::None;
	if (bMiddle && !IsInputKeyDown(EKeys::MiddleMouseButton)) bMiddle = false;
	if (bRight && !IsInputKeyDown(EKeys::RightMouseButton)) bRight = false;
	UpdateMouse();
	MoveView(FMath::Min(DeltaTime, 0.05f));
	UpdatePointer();
}

void AWYPlayerController::MoveView(float DeltaTime)
{
	AWYCameraPawn* View = GetCameraPawn();
	const UWYGame* G = Game();
	if (!View || !G) return;
	wy::ViewRig& Rig = View->Rig;
	Rig.setLimits(wy::estateLimits(G->GetSim()));

	// Dragging with the left button and no tool moves the land, like the middle button.
	if (Left == EDrag::Pressed && !HasTool() && FVector2D::Distance(Mouse, PressedAt) > DragPixels) Left = EDrag::Pan;
	const bool bGrab = Left == EDrag::Pan || bMiddle;
	if (bGrab && Pointer.bOnGround)
	{
		Followed = INDEX_NONE;
		Rig.drag(GrabGround.x, GrabGround.y, Pointer.Ground.x, Pointer.Ground.y);
	}

	if (bRight)
	{
		if (bTurned || FVector2D::Distance(Mouse, OrbitFrom) > DragPixels)
		{
			bTurned = true;
			const FVector2D Moved = Mouse - OrbitAt;
			Rig.orbit(Moved.X * TurnSpeed, Moved.Y * TurnSpeed * 0.6f);
		}
		OrbitAt = Mouse;
	}

	FVector2D Move = KeysAreFree() ? MoveInput : FVector2D::ZeroVector;
	if (bEdgeScroll && bMouseInside && KeysAreFree() && !bGrab && !bRight && FSlateApplication::Get().IsActive())
	{
		int32 Width = 0, Height = 0;
		GetViewportSize(Width, Height);
		constexpr double Edge = 4.0;
		if (Mouse.X <= Edge) Move.X -= 1.0; else if (Mouse.X >= Width - 1 - Edge) Move.X += 1.0;
		if (Mouse.Y <= Edge) Move.Y += 1.0; else if (Mouse.Y >= Height - 1 - Edge) Move.Y -= 1.0;
	}
	if (!Move.IsNearlyZero()) Followed = INDEX_NONE;

	const std::vector<wy::Worker>& Crew = G->GetSim().workers;
	if (Followed >= 0 && Followed < int32(Crew.size())) Rig.goTo(Crew[Followed].x, Crew[Followed].y);
	else Rig.drive(Move.X, Move.Y, DeltaTime, bFast);
}
