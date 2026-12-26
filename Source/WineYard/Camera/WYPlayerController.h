// Mouse and keyboard: moving the view, selecting, and using the tool in hand.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "Core/Placement.h"
#include "WYPlayerController.generated.h"

class AWYCameraPawn;
class UInputAction;
class UInputMappingContext;
class UWYGame;
struct FInputActionValue;

/** What the mouse is doing in the world. AWYLand draws it and the interface can show the hint beside the cursor. */
struct FWYPointer
{
	bool bOnWorld = false;             // false while the cursor is over the interface or outside the window
	bool bOnGround = false;
	wy::Vec3 Ground;                   // metres
	wy::Pick Hover;
	bool bBrushing = false;            // dragging a job over several fields
	wy::Brush Brush;                   // fields the tool in hand will do on release
	bool bPlacing = false;             // a building in hand
	wy::Site Site;
	bool bAllowed = false;             // the job or building is possible here
	FString Hint;                      // for example "Planten: 5 velden, €200", or why it is not possible
};

UCLASS()
class AWYPlayerController : public APlayerController
{
	GENERATED_BODY()
public:
	AWYPlayerController();
	virtual void BeginPlay() override;
	virtual void SetupInputComponent() override;
	virtual void PlayerTick(float DeltaTime) override;

	const FWYPointer& GetPointer() const { return Pointer; }
	AWYCameraPawn* GetCameraPawn() const;
	/** The camera walks along with a worker until the player moves the view. */
	void Follow(int32 Worker) { Followed = Worker; }

	UPROPERTY(EditAnywhere, Category = "Wine Yard") bool bEdgeScroll = true;
	UPROPERTY(EditAnywhere, Category = "Wine Yard") float TurnSpeed = 0.22f;   // degrees per pixel

private:
	enum class EDrag : uint8 { None, Pressed, Pan, Brush };

	UPROPERTY() TObjectPtr<UInputMappingContext> Keys;
	UPROPERTY() TMap<FName, TObjectPtr<UInputAction>> Actions;

	FWYPointer Pointer;
	FVector2D Mouse = FVector2D::ZeroVector, PressedAt = FVector2D::ZeroVector, OrbitFrom = FVector2D::ZeroVector, OrbitAt = FVector2D::ZeroVector;
	FVector2D MoveInput = FVector2D::ZeroVector;
	wy::Vec3 GrabGround, BrushFrom;
	EDrag Left = EDrag::None;
	bool bMiddle = false, bRight = false, bTurned = false, bFast = false, bMouseInside = false;
	int32 Turn = 0, Followed = INDEX_NONE;
	double LastClick = -1.0;

	UWYGame* Game() const;
	bool HasTool() const;
	bool IsMouseOverWorld() const;
	bool KeysAreFree() const;
	void UpdateMouse();
	void UpdatePointer();
	void MoveView(float DeltaTime);
	void Click();
	void UseBrush();
	void SelectHovered();

	void OnMove(const FInputActionValue& Value);
	void OnZoom(const FInputActionValue& Value);
	void OnZoomKeys(const FInputActionValue& Value);
	void OnTurn(const FInputActionValue& Value);
	void OnFast(const FInputActionValue& Value);
	void OnLeftDown();
	void OnLeftUp();
	void OnMiddleDown();
	void OnMiddleUp();
	void OnRightDown();
	void OnRightUp();
	void OnRotateBuilding();
	void OnHome();
	void OnLookAtChosen();
};
