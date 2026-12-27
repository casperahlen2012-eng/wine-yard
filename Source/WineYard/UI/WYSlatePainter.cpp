#include "UI/WYSlatePainter.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/Texture2D.h"
#include "Fonts/CompositeFont.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/FileManager.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "Misc/Paths.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "TextureResource.h"

namespace
{
	FColor Packed(const wy::ui::Color& C)
	{
		auto Byte = [](float V) { return (uint8)FMath::Clamp(FMath::RoundToInt(V * 255.f), 0, 255); };
		return FColor(Byte(C.r), Byte(C.g), Byte(C.b), Byte(C.a));
	}
	/** The screens use sRGB colours; Slate wants linear ones. */
	FLinearColor Linear(const wy::ui::Color& C)
	{
		FLinearColor L = FLinearColor(Packed(C));
		L.A = C.a;
		return L;
	}

	/** A texture with its own mip levels, so that a large picture stays clean when it is drawn small. */
	UTexture2D* MakeTexture(const FString& File)
	{
		FImage Image;
		if (!FImageUtils::LoadImage(*File, Image)) return nullptr;
		Image.ChangeFormat(ERawImageFormat::BGRA8, EGammaSpace::sRGB);
		int32 W = Image.SizeX, H = Image.SizeY;
		UTexture2D* Texture = UTexture2D::CreateTransient(W, H, PF_B8G8R8A8);
		if (!Texture) return nullptr;
		TArray<FColor> Level(reinterpret_cast<const FColor*>(Image.RawData.GetData()), W * H);
		FTexturePlatformData* Data = Texture->GetPlatformData();
		for (int32 Mip = 0;; Mip++)
		{
			if (Mip > 0) Data->Mips.Add(new FTexture2DMipMap(W, H, 1));
			FByteBulkData& Bulk = Data->Mips[Mip].BulkData;
			Bulk.Lock(LOCK_READ_WRITE);
			FMemory::Memcpy(Bulk.Realloc(Level.Num() * sizeof(FColor)), Level.GetData(), Level.Num() * sizeof(FColor));
			Bulk.Unlock();
			if (W < 8 || H < 8 || W % 2 || H % 2) break;
			TArray<FColor> Next;
			Next.SetNumUninitialized(W / 2 * (H / 2));
			for (int32 Y = 0; Y < H / 2; Y++) for (int32 X = 0; X < W / 2; X++)
			{
				// Weigh with the alpha, otherwise a dark edge appears around the picture.
				int32 R = 0, G = 0, B = 0, A = 0;
				for (int32 K = 0; K < 4; K++)
				{
					const FColor& C = Level[(Y * 2 + K / 2) * W + X * 2 + K % 2];
					R += C.R * C.A; G += C.G * C.A; B += C.B * C.A; A += C.A;
				}
				Next[Y * (W / 2) + X] = A ? FColor(R / A, G / A, B / A, A / 4) : FColor(0, 0, 0, 0);
			}
			Level = MoveTemp(Next);
			W /= 2; H /= 2;
		}
		Texture->SRGB = true;
		Texture->Filter = TF_Trilinear;
		Texture->AddressX = Texture->AddressY = TA_Clamp;
		Texture->LODGroup = TEXTUREGROUP_UI;
		Texture->NeverStream = true;
		Texture->UpdateResource();
		return Texture;
	}
}

FWYSlatePainter::FWYSlatePainter()
{
	static const TCHAR* Files[] = { TEXT("Title"), TEXT("Body"), TEXT("Bold"), TEXT("Letter") };
	for (int32 I = 0; I < 4; I++)
		Fonts[I] = MakeShared<FStandaloneCompositeFont>(NAME_None, FPaths::ConvertRelativePathToFull(FPaths::ProjectContentDir() / TEXT("UI/Fonts") / Files[I] + TEXT(".ttf")), EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
}

void FWYSlatePainter::Start(const FGeometry& InGeometry, FSlateWindowElementList& InOut, int32 InLayer, float InUnit)
{
	Geometry = &InGeometry;
	Out = &InOut;
	Layer = InLayer;
	Unit = InUnit;
}

FPaintGeometry FWYSlatePainter::Place(const wy::ui::Rect& R) const
{
	return Geometry->ToPaintGeometry(FVector2f(R.w * Unit, R.h * Unit), FSlateLayoutTransform(FVector2f(R.x * Unit, R.y * Unit)));
}

void FWYSlatePainter::box(wy::ui::Rect R, wy::ui::Color Fill, float Radius, wy::ui::Color Line, float LineWidth)
{
	FLinearColor Tint = Linear(Fill);
	if (LineWidth <= 0.f && Radius <= 0.f)
	{
		FSlateDrawElement::MakeBox(*Out, ++Layer, Place(R), FCoreStyle::Get().GetBrush("WhiteBrush"), ESlateDrawEffect::None, Tint);
		return;
	}
	// Slate skips an element without any colour of its own, even when it has an outline.
	if (LineWidth > 0.f) Tint.A = FMath::Max(Tint.A, 0.004f);
	const FSlateRoundedBoxBrush Brush(Tint, Radius * Unit, LineWidth > 0.f ? Linear(Line) : FLinearColor::Transparent, LineWidth > 0.f ? LineWidth * Unit : 0.f);
	FSlateDrawElement::MakeBox(*Out, ++Layer, Place(R), &Brush, ESlateDrawEffect::None, Tint);
}

void FWYSlatePainter::Verts(const wy::ui::Point P[4], const wy::ui::Color C[4])
{
	const FSlateRenderTransform Transform = Geometry->ToPaintGeometry().GetAccumulatedRenderTransform();
	TArray<FSlateVertex> V;
	V.Reserve(4);
	for (int32 I = 0; I < 4; I++)
		V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Transform, FVector2f(P[I].x * Unit, P[I].y * Unit), FVector2f(0.5f, 0.5f), Packed(C[I])));
	const TArray<SlateIndex> Order = { 0, 1, 2, 0, 2, 3 };
	const FSlateResourceHandle Handle = FSlateApplication::Get().GetRenderer()->GetResourceHandle(*FCoreStyle::Get().GetBrush("WhiteBrush"));
	FSlateDrawElement::MakeCustomVerts(*Out, ++Layer, Handle, V, Order, nullptr, 0, 0);
}
void FWYSlatePainter::gradient(wy::ui::Rect R, wy::ui::Color From, wy::ui::Color To, bool bVertical)
{
	const wy::ui::Point P[4] = { { R.x, R.y }, { R.right(), R.y }, { R.right(), R.bottom() }, { R.x, R.bottom() } };
	const wy::ui::Color C[4] = { From, bVertical ? From : To, To, bVertical ? To : From };
	Verts(P, C);
}
void FWYSlatePainter::quad(const wy::ui::Point P[4], wy::ui::Color Fill)
{
	const wy::ui::Color C[4] = { Fill, Fill, Fill, Fill };
	Verts(P, C);
}

void FWYSlatePainter::line(const std::vector<wy::ui::Point>& P, float Width, wy::ui::Color C)
{
	TArray<FVector2f> Points;
	Points.Reserve((int32)P.size());
	for (const wy::ui::Point& Q : P) Points.Add(FVector2f(Q.x * Unit, Q.y * Unit));
	FSlateDrawElement::MakeLines(*Out, ++Layer, Geometry->ToPaintGeometry(), MoveTemp(Points), ESlateDrawEffect::None, Linear(C), true, Width * Unit);
}

FSlateFontInfo FWYSlatePainter::Font(wy::ui::Face F, float Size) const
{
	// Font sizes in Slate are points at 96 dpi.
	return FSlateFontInfo(Fonts[(int32)F], Size * Unit * 0.75f);
}
void FWYSlatePainter::text(float X, float Baseline, const std::string& S, wy::ui::Face F, float Size, wy::ui::Color C)
{
	if (S.empty()) return;
	const FSlateFontInfo Info = Font(F, Size);
	const TSharedRef<FSlateFontMeasure> Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	const float Scale = Geometry->Scale;
	const float Ascent = (Measure->GetMaxCharacterHeight(Info, Scale) + Measure->GetBaseline(Info, Scale)) / Scale;
	const FVector2f At(X * Unit, Baseline * Unit - Ascent);
	FSlateDrawElement::MakeText(*Out, ++Layer, Geometry->ToPaintGeometry(FVector2f(4096.f, Size * Unit * 2.f), FSlateLayoutTransform(At)), FString(UTF8_TO_TCHAR(S.c_str())), Info, ESlateDrawEffect::None, Linear(C));
}
float FWYSlatePainter::measure(const std::string& S, wy::ui::Face F, float Size)
{
	if (S.empty()) return 0.f;
	const float Scale = Geometry->Scale;
	return (float)FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(FString(UTF8_TO_TCHAR(S.c_str())), Font(F, Size), Scale).X / (Scale * Unit);
}

const FWYSlatePainter::FPicture* FWYSlatePainter::Load(const TCHAR* Folder, const std::string& Name)
{
	const FString Path = FString(Folder) / UTF8_TO_TCHAR(Name.c_str());
	if (const TUniquePtr<FPicture>* Found = Images.Find(Path)) return Found->Get();
	TUniquePtr<FPicture>& Slot = Images.Add(Path);
	const FString File = FPaths::ProjectContentDir() / TEXT("UI") / Path + TEXT(".png");
	if (!IFileManager::Get().FileExists(*File)) return nullptr;
	if (UTexture2D* Texture = MakeTexture(File))
	{
		Slot = MakeUnique<FPicture>();
		Slot->Texture.Reset(Texture);
		Slot->Brush.SetResourceObject(Texture);
		Slot->Brush.ImageSize = FVector2f(Texture->GetSizeX(), Texture->GetSizeY());
		Slot->Brush.DrawAs = ESlateBrushDrawType::Image;
	}
	return Slot.Get();
}
void FWYSlatePainter::icon(const char* Name, wy::ui::Rect R, wy::ui::Color C)
{
	if (const FPicture* I = Load(TEXT("Icons"), Name)) FSlateDrawElement::MakeBox(*Out, ++Layer, Place(R), &I->Brush, ESlateDrawEffect::None, Linear(C));
}
bool FWYSlatePainter::picture(const std::string& Name, wy::ui::Rect R, float A)
{
	const FPicture* I = Load(TEXT("Pictures"), Name);
	if (I) FSlateDrawElement::MakeBox(*Out, ++Layer, Place(R), &I->Brush, ESlateDrawEffect::None, FLinearColor(1.f, 1.f, 1.f, A));
	return I != nullptr;
}

void FWYSlatePainter::pushClip(wy::ui::Rect R) { Out->PushClip(FSlateClippingZone(Place(R))); }
void FWYSlatePainter::popClip() { Out->PopClip(); }
