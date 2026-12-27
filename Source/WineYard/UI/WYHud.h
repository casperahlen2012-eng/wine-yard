// The interface in Unreal. The screens themselves are plain C++ in UI/Screens; this puts them on the viewport.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "UI/Screens/Interface.h"
#include "WYHud.generated.h"

class FWYHost;
class SWYInterface;
class FWYKeys;

DECLARE_MULTICAST_DELEGATE_OneParam(FWYCueSignal, FName);
DECLARE_MULTICAST_DELEGATE_FourParams(FWYVolumeSignal, float /*Master*/, float /*Music*/, float /*Effects*/, float /*Ambience*/);

UCLASS()
class AWYHud : public AHUD
{
	GENERATED_BODY()
public:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** The screens of this world: letter, ask, notify, open. Null when there is no HUD yet. */
	static wy::ui::Interface* Interface(const UObject* Context);
	/** The mouse is over a panel, or a menu is open: leave clicks, drags and zoom alone. */
	static bool CapturesMouse(const UObject* Context);
	/** A menu, letter or question is open: leave the keyboard alone. */
	static bool CapturesKeys(const UObject* Context);
	/** What the player chose in the settings: camera speed, scrolling at the edge and so on. */
	static wy::ui::Settings GetSettings(const UObject* Context);
	/** Master, music, effects and ambience, 0 to 1. */
	static FVector4f Volumes(const UObject* Context);

	static FWYCueSignal OnCue;             // ui_hover, ui_click, ui_back, ui_open, ui_buy, ui_sell, ui_refuse, ui_letter, ui_note
	static FWYVolumeSignal OnVolumes;

private:
	static AWYHud* Find(const UObject* Context);
	// Shared pointers, because these types are only complete in the cpp.
	TSharedPtr<FWYHost> Host;
	TSharedPtr<wy::ui::Interface> Screens;
	TSharedPtr<SWYInterface> Widget;
	TSharedPtr<FWYKeys> Keys;
};
