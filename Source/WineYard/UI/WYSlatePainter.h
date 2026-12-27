// Draws the interface with Slate. Fonts, icons and pictures are loose files in Content/UI.
#pragma once
#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "Rendering/DrawElements.h"
#include "Styling/SlateBrush.h"
#include "UI/Screens/Painter.h"
#include "UObject/StrongObjectPtr.h"

class UTexture2D;

class FWYSlatePainter : public wy::ui::Painter
{
public:
	FWYSlatePainter();

	/** Call before a frame. Unit is the size of one interface unit in the local space of the geometry. */
	void Start(const FGeometry& InGeometry, FSlateWindowElementList& InOut, int32 InLayer, float InUnit);
	int32 GetLayer() const { return Layer; }

	virtual void box(wy::ui::Rect R, wy::ui::Color Fill, float Radius, wy::ui::Color Line, float LineWidth) override;
	virtual void gradient(wy::ui::Rect R, wy::ui::Color From, wy::ui::Color To, bool bVertical) override;
	virtual void quad(const wy::ui::Point P[4], wy::ui::Color Fill) override;
	virtual void line(const std::vector<wy::ui::Point>& P, float Width, wy::ui::Color C) override;
	virtual void text(float X, float Baseline, const std::string& S, wy::ui::Face F, float Size, wy::ui::Color C) override;
	virtual float measure(const std::string& S, wy::ui::Face F, float Size) override;
	virtual void icon(const char* Name, wy::ui::Rect R, wy::ui::Color C) override;
	virtual bool picture(const std::string& Name, wy::ui::Rect R, float A) override;
	virtual void pushClip(wy::ui::Rect R) override;
	virtual void popClip() override;

private:
	struct FPicture { TStrongObjectPtr<UTexture2D> Texture; FSlateBrush Brush; };

	const FPicture* Load(const TCHAR* Folder, const std::string& Name);
	FSlateFontInfo Font(wy::ui::Face F, float Size) const;
	FPaintGeometry Place(const wy::ui::Rect& R) const;
	void Verts(const wy::ui::Point P[4], const wy::ui::Color C[4]);

	TSharedPtr<const FCompositeFont> Fonts[4];
	TMap<FString, TUniquePtr<FPicture>> Images;      // null for a file that is not there
	const FGeometry* Geometry = nullptr;
	FSlateWindowElementList* Out = nullptr;
	int32 Layer = 0;
	float Unit = 1.f;
};
