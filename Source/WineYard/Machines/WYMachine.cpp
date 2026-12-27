#include "Machines/WYMachine.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Game/WYGame.h"
#include "GameFramework/Actor.h"

namespace WYMachines
{
enum class EWYMotion : uint8 { None, Spin, Steer, Hinge, Slide, Shake };
struct FWYPoint { float X, Y, Z; FVector Vector() const { return FVector(X, Y, Z); } };
struct FWYPartDef { const TCHAR* Name; const TCHAR* Mesh; int32 Parent; FWYPoint At; EWYMotion Motion; FWYPoint Axis; float Min, Max, Radius; };
struct FWYSocketDef { const TCHAR* Name; int32 Part; FWYPoint At; };
struct FWYMachineDef { const TCHAR* Name; int32 FirstPart, NumParts, FirstSocket, NumSockets; };
#include "Machines/MachineRigs.inl"

static const FWYSocketDef* FindSocket(int32 Def, FName Socket)
{
	if (Def == INDEX_NONE) return nullptr;
	const FWYMachineDef& M = Machines[Def];
	for (int32 i = 0; i < M.NumSockets; ++i)
		if (Socket == FName(MachineSockets[M.FirstSocket + i].Name)) return &MachineSockets[M.FirstSocket + i];
	return nullptr;
}

/** Position of a socket in the resting pose, in metres from the origin of the model. */
static FVector RestingPlace(int32 Def, const FWYSocketDef& S)
{
	FVector P = S.At.Vector();
	for (int32 i = S.Part; i != INDEX_NONE; i = MachineParts[Machines[Def].FirstPart + i].Parent)
		P += MachineParts[Machines[Def].FirstPart + i].At.Vector();
	return P;
}
}
using namespace WYMachines;

UWYMachineComponent::UWYMachineComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;      // after the owner has moved
	SetMobility(EComponentMobility::Movable);
}

FName UWYMachineComponent::TractorForLevel(int32 Level)
{
	static const TCHAR* Names[] = {TEXT("TractorOldWreck"), TEXT("TractorOld"), TEXT("TractorModern"), TEXT("TractorRobot")};
	return FName(Names[FMath::Clamp(Level, 0, 3)]);
}

void UWYMachineComponent::Clear()
{
	for (int32 i = Parts.Num() - 1; i >= 0; --i)
		if (IsValid(Parts[i])) Parts[i]->DestroyComponent();
	Parts.Reset();
	Turn.Reset();
	Def = INDEX_NONE;
	Name = NAME_None;
}

void UWYMachineComponent::OnComponentDestroyed(bool bDestroyingHierarchy)
{
	Clear();
	Super::OnComponentDestroyed(bDestroyingHierarchy);
}

bool UWYMachineComponent::Build(FName Machine)
{
	Clear();
	if (Machine.IsNone()) return false;
	if (Machine == FName(TEXT("PloughOld")) || Machine == FName(TEXT("Cultivator"))) Machine = FName(TEXT("Plough"));
	if (Machine == FName(TEXT("MistSprayer"))) Machine = FName(TEXT("Sprayer"));
	for (int32 i = 0; i < UE_ARRAY_COUNT(Machines); ++i)
		if (Machine == FName(Machines[i].Name)) Def = i;
	if (Def == INDEX_NONE)
	{
		UE_LOG(LogTemp, Warning, TEXT("Wine Yard: there is no machine called %s"), *Machine.ToString());
		return false;
	}
	Name = Machine;
	const FWYMachineDef& M = Machines[Def];

	const FWYSocketDef* Rear = FindSocket(Def, TEXT("RearAxle"));
	const FWYSocketDef* Front = FindSocket(Def, TEXT("FrontAxle"));
	Offset = Rear ? RestingPlace(Def, *Rear) : FVector::ZeroVector;
	WheelBase = Rear && Front ? float(RestingPlace(Def, *Front).X - Offset.X) : 0.f;
	TrailLength = 0.f;

	for (int32 i = 0; i < M.NumParts; ++i)
	{
		const FWYPartDef& P = MachineParts[M.FirstPart + i];
		USceneComponent* Part = nullptr;
		if (P.Mesh)
		{
			UStaticMeshComponent* Mesh = NewObject<UStaticMeshComponent>(GetOwner());
			Mesh->SetStaticMesh(UWYGame::Mesh(P.Mesh));
			Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Part = Mesh;
		}
		else
		{
			Part = NewObject<USceneComponent>(GetOwner());
		}
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetupAttachment(P.Parent == INDEX_NONE ? this : Parts[P.Parent].Get());
		Part->SetRelativeLocation((P.At.Vector() - (P.Parent == INDEX_NONE ? Offset : FVector::ZeroVector)) * 100.0);
		Part->RegisterComponent();
		Parts.Add(Part);
		Turn.Add(0.f);
		if (FCString::Strcmp(P.Name, TEXT("WheelL")) == 0) TrailLength = FMath::Abs(P.At.X);
	}
	SetLoad(Load);
	ResetMovement();
	return true;
}

void UWYMachineComponent::ResetMovement()
{
	bMoved = false;
	Steer = 0.f;
	TrailYaw = 0.f;
	if (Implement)
	{
		Implement->ResetMovement();
		PlaceImplement();
	}
}

void UWYMachineComponent::Couple(UWYMachineComponent* NewImplement)
{
	if (IsValid(Implement) && Implement != NewImplement) Implement->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
	Implement = NewImplement;
	TrailYaw = 0.f;
	if (!Implement) return;
	Implement->AttachToComponent(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	Implement->SetWorking(bWorking);
	LastHitch = GetMachineSocket(TEXT("Hitch")).GetLocation();
	PlaceImplement();
}

void UWYMachineComponent::Drive(float Speed, float SteerDegrees)
{
	bDriven = true;
	if (FMath::Abs(Speed) > 0.01f) WantedSteer = SteerDegrees;       // standing still, the wheels stay as they were
}

void UWYMachineComponent::SetWorking(bool bNewWorking)
{
	bWorking = bNewWorking;
	if (Implement) Implement->SetWorking(bNewWorking);
}

void UWYMachineComponent::SetLoad(float NewLoad)
{
	Load = FMath::Clamp(NewLoad, 0.f, 1.f);
	if (Implement) Implement->SetLoad(NewLoad);
	if (Def == INDEX_NONE) return;
	for (int32 i = 0; i < Parts.Num(); ++i)
	{
		const FWYPartDef& P = MachineParts[Machines[Def].FirstPart + i];
		if (P.Motion != EWYMotion::Slide || !Parts[i]) continue;
		Parts[i]->SetVisibility(Load > 0.01f, true);
		Parts[i]->SetRelativeLocation((P.At.Vector() + P.Axis.Vector() * FMath::Lerp(P.Min, P.Max, Load)) * 100.0);
	}
}

bool UWYMachineComponent::HasSocket(FName Socket) const
{
	return FindSocket(Def, Socket) != nullptr;
}

FTransform UWYMachineComponent::GetMachineSocket(FName Socket) const
{
	const FWYSocketDef* S = FindSocket(Def, Socket);
	if (!S || !Parts.IsValidIndex(S->Part) || !Parts[S->Part]) return GetComponentTransform();
	const FTransform& T = Parts[S->Part]->GetComponentTransform();
	return FTransform(T.GetRotation(), T.TransformPosition(S->At.Vector() * 100.0), T.GetScale3D());
}

void UWYMachineComponent::PlaceImplement()
{
	if (!Implement || Implement->Def == INDEX_NONE) return;
	const FWYSocketDef* Mine = FindSocket(Def, TEXT("Hitch"));
	const FWYSocketDef* Theirs = FindSocket(Implement->Def, TEXT("Hitch"));
	if (!Mine || !Theirs) return;
	const FRotator Turned(0.0, TrailYaw, 0.0);
	FVector At = RestingPlace(Def, *Mine) - Offset - Turned.RotateVector(RestingPlace(Implement->Def, *Theirs) - Implement->Offset);
	if (Implement->TrailLength <= 0.f)        // a mounted tool follows the lift arms
		At.Z += GetComponentTransform().InverseTransformPosition(GetMachineSocket(TEXT("Hitch")).GetLocation()).Z / 100.0 - RestingPlace(Def, *Mine).Z;
	Implement->SetRelativeLocationAndRotation(At * 100.0, Turned);
}

void UWYMachineComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!IsValid(Implement)) Implement = nullptr;                    // somebody destroyed it without uncoupling
	if (Def == INDEX_NONE || DeltaTime <= 0.f) return;

	const FTransform& Here = GetComponentTransform();
	const float Scale = FMath::Max(0.01f, float(Here.GetScale3D().X));
	const float Yaw = float(Here.Rotator().Yaw);
	if (!bMoved)
	{
		LastLocation = Here.GetLocation();
		LastHitch = GetMachineSocket(TEXT("Hitch")).GetLocation();
		LastYaw = Yaw;
		bMoved = true;
	}

	// Metres rolled since the last frame, positive when driving forward. A jump of more than 5 m is a teleport.
	const FVector Step = (Here.GetLocation() - LastLocation) / (100.0 * Scale);
	const float Rolled = Step.SizeSquared() > 25.0 ? 0.f : float(Step | Here.GetUnitAxis(EAxis::X));
	const float Turned = FMath::FindDeltaAngleDegrees(LastYaw, Yaw);
	LastLocation = Here.GetLocation();
	LastYaw = Yaw;

	if (bDriven)
	{
		Steer = FMath::FInterpTo(Steer, FMath::Clamp(WantedSteer, -40.f, 40.f), DeltaTime, 8.f);
	}
	else if (WheelBase > 0.f && FMath::Abs(Rolled) > 0.0005f)
	{
		const float Wanted = FMath::RadiansToDegrees(FMath::Atan(WheelBase * FMath::DegreesToRadians(Turned) / Rolled));
		Steer = FMath::FInterpTo(Steer, FMath::Clamp(Wanted, -40.f, 40.f), DeltaTime, 8.f);
	}
	Power = FMath::FInterpTo(Power, bWorking ? 1.f : 0.f, DeltaTime, 2.5f);
	const bool bPulls = Implement && Implement->TrailLength > 0.f;      // a drawbar stays low
	const float Raised = Implement && Implement->WantedLift >= 0.f ? Implement->WantedLift : bWorking ? 0.f : 1.f;
	Lift = FMath::FInterpTo(Lift, bPulls ? 0.f : Raised, DeltaTime, 3.f);
	Tip = FMath::FInterpConstantTo(Tip, WantedTip, DeltaTime, 0.45f);
	Clock += DeltaTime;

	const FWYMachineDef& M = Machines[Def];
	for (int32 i = 0; i < M.NumParts; ++i)
	{
		const FWYPartDef& P = MachineParts[M.FirstPart + i];
		if (!Parts[i] || P.Motion == EWYMotion::None || P.Motion == EWYMotion::Slide) continue;
		const FString Part(P.Name);
		float& Angle = Turn[i];
		switch (P.Motion)
		{
		case EWYMotion::Spin:
			if (Part.StartsWith(TEXT("Wheel")) || Part == TEXT("Roller")) Angle += FMath::RadiansToDegrees(Rolled / FMath::Max(P.Radius, 0.05f));
			else if (Part == TEXT("Lidar")) Angle += 300.f * DeltaTime;
			else if (Part == TEXT("Head")) Angle += 220.f * Power * DeltaTime;
			else Angle += 1300.f * Power * DeltaTime;
			Angle = FMath::Fmod(Angle, 360.f);
			break;
		case EWYMotion::Steer:
			Angle = Part == TEXT("SteeringWheel") ? Steer * 5.f : FMath::Clamp(Steer, P.Min, P.Max);
			break;
		case EWYMotion::Hinge:
			if (Part == TEXT("Lift")) Angle = FMath::Lerp(bPulls ? 0.f : P.Min, P.Max, Lift);
			else if (Part == TEXT("Handle")) Angle = FMath::Lerp(0.f, FMath::Lerp(P.Min, P.Max, 0.5f + 0.5f * FMath::Sin(Clock * 5.f)), Power);
			else if (Part == TEXT("Tailgate")) Angle = P.Min * FMath::SmoothStep(0.15f, 0.7f, Tip);
			else Angle = P.Min * FMath::SmoothStep(0.f, 1.f, Tip);
			break;
		case EWYMotion::Shake:
			Angle = P.Max * Power * FMath::Sin(Clock * 38.f);
			break;
		default:
			break;
		}
		Parts[i]->SetRelativeRotation(FQuat(P.Axis.Vector().GetSafeNormal(), FMath::DegreesToRadians(Angle)));
	}

	if (Implement)
	{
		// A trailer turns toward the way its coupling is pulled.
		const FVector Hitch = GetMachineSocket(TEXT("Hitch")).GetLocation();
		if (Implement->TrailLength > 0.f)
		{
			const FVector Pull = (Hitch - LastHitch) / (100.0 * Scale);
			const float World = Yaw + TrailYaw;
			if (Pull.SizeSquared2D() < 25.0)
			{
				const float Side = float(Pull | FRotator(0.0, World, 0.0).RotateVector(FVector::RightVector));
				TrailYaw = FMath::Clamp(FMath::UnwindDegrees(TrailYaw - Turned + FMath::RadiansToDegrees(Side / Implement->TrailLength)), -75.f, 75.f);
			}
		}
		else
		{
			TrailYaw = 0.f;
		}
		LastHitch = Hitch;
		PlaceImplement();
	}
}
