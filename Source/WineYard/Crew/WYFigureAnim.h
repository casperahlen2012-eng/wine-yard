// Plays one clip at a time and fades between them. Enough for people and animals seen from above, without a blueprint.
#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "WYFigureAnim.generated.h"

class UAnimSequence;

UCLASS(Transient, NotBlueprintable)
class UWYFigureAnim : public UAnimInstance
{
	GENERATED_BODY()
public:
	/** Does nothing but change the speed when this clip already plays. Offset (0..1) is where a new clip starts. */
	void Play(UAnimSequence* NewClip, float NewRate, float Offset);
	void Advance(float DeltaSeconds);

	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Clip;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Last;
	float Time = 0.f, LastTime = 0.f;
	float Rate = 1.f, LastRate = 1.f;
	float Weight = 1.f;                // of Clip; the rest is Last

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
};
