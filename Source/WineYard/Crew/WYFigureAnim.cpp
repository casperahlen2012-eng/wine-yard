#include "Crew/WYFigureAnim.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "AnimationRuntime.h"

namespace
{
constexpr float FadeSeconds = 0.25f;

struct FWYFigureProxy : public FAnimInstanceProxy
{
	explicit FWYFigureProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	// Runs on the game thread; Evaluate may run on another one and only uses these copies.
	virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override
	{
		FAnimInstanceProxy::PreUpdate(Instance, DeltaSeconds);
		UWYFigureAnim* Figure = CastChecked<UWYFigureAnim>(Instance);
		Figure->Advance(DeltaSeconds);
		Clip = Figure->Clip;
		Last = Figure->Last;
		Time = Figure->Time;
		LastTime = Figure->LastTime;
		Weight = Figure->Weight;
	}

	virtual bool Evaluate(FPoseContext& Output) override
	{
		if (!Clip) return false;
		if (!Last || Weight >= 1.f)
		{
			Sample(Clip, Time, Output);
			return true;
		}
		FPoseContext New(Output), Old(Output);
		Sample(Clip, Time, New);
		Sample(Last, LastTime, Old);
		const FAnimationPoseData NewPose(New), OldPose(Old);
		FAnimationPoseData Out(Output);
		FAnimationRuntime::BlendTwoPosesTogether(NewPose, OldPose, FMath::SmoothStep(0.f, 1.f, Weight), Out);
		return true;
	}

private:
	static void Sample(const UAnimSequence* From, float At, FPoseContext& Into)
	{
		FAnimationPoseData Pose(Into);
		From->GetAnimationPose(Pose, FAnimExtractContext(double(At), false, FDeltaTimeRecord(), true));
	}
	const UAnimSequence* Clip = nullptr;
	const UAnimSequence* Last = nullptr;
	float Time = 0.f, LastTime = 0.f, Weight = 1.f;
};

float Wrap(const UAnimSequence* Clip, float Time)
{
	const float Length = Clip ? Clip->GetPlayLength() : 0.f;
	return Length > 0.f ? FMath::Fmod(Time, Length) : 0.f;
}
}

FAnimInstanceProxy* UWYFigureAnim::CreateAnimInstanceProxy() { return new FWYFigureProxy(this); }

void UWYFigureAnim::Play(UAnimSequence* NewClip, float NewRate, float Offset)
{
	Rate = NewRate;
	if (Clip == NewClip) return;
	Last = Clip;
	LastTime = Time;
	LastRate = Rate;
	Clip = NewClip;
	Time = NewClip ? Offset * NewClip->GetPlayLength() : 0.f;
	Weight = Last ? 0.f : 1.f;
}

void UWYFigureAnim::Advance(float DeltaSeconds)
{
	Time = Wrap(Clip, Time + DeltaSeconds * Rate);
	if (Weight >= 1.f) return;
	LastTime = Wrap(Last, LastTime + DeltaSeconds * LastRate);
	Weight = FMath::Min(1.f, Weight + DeltaSeconds / FadeSeconds);
	if (Weight >= 1.f) Last = nullptr;
}
