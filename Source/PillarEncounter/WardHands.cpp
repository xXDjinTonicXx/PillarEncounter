#include "WardInteraction.h"

#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedPlayerInput.h"
#include "GameFramework/PlayerController.h"
#include "InputAction.h"
#include "Materials/MaterialInterface.h"
#include "MotionControllerComponent.h"

void AWardPlayer::ShowGripHand(bool bHolding)
{
    // BP_FlatCharacter copies its running pose onto a separate first-person
    // mesh. Hide that copy in this view only, leaving the world body, its
    // animation, and the camera-mounted torch and fist untouched.
    auto* PC=Cast<APlayerController>(GetOwner());
    if (!bHolding || bTrackedPawn)
    {
        if (PC && HiddenDesktopArms.IsValid())
            PC->HiddenPrimitiveComponents.RemoveSingleSwap(TWeakObjectPtr<UPrimitiveComponent>(HiddenDesktopArms.Get()));
        HiddenDesktopArms.Reset();
    }
    else if (PC && PC->IsLocalController() && CurrentPawn.IsValid() && !HiddenDesktopArms.IsValid())
    {
        TInlineComponentArray<USkeletalMeshComponent*> Meshes(CurrentPawn.Get());
        for (auto* Mesh:Meshes)
        {
            if (Mesh->FirstPersonPrimitiveType!=EFirstPersonPrimitiveType::FirstPerson &&
                Mesh->GetFName()!=TEXT("FirstPersonMesh")) continue;
            const TWeakObjectPtr<UPrimitiveComponent> Entry(Mesh);
            // Only undo visibility changes made by this grip.
            if (!PC->HiddenPrimitiveComponents.Contains(Entry))
            {
                PC->HiddenPrimitiveComponents.Add(Entry);
                HiddenDesktopArms=Mesh;
#if WITH_EDITOR
                if (FParse::Param(FCommandLine::Get(),TEXT("VessTest")))
                    UE_LOG(LogTemp,Display,TEXT("Ward torch: local arm animation hidden on %s"),*Mesh->GetName());
#endif
            }
            break;
        }
    }
    if (!bHolding || !bTrackedPawn)
    {
        if (HiddenRightHand.IsValid()) HiddenRightHand->SetHiddenInGame(false);
        HiddenRightHand.Reset();
        return;
    }
    if (HiddenRightHand.IsValid() || !CurrentPawn.IsValid()) return;
    TInlineComponentArray<USkeletalMeshComponent*> Meshes(CurrentPawn.Get());
    for (auto* Mesh:Meshes)
    {
        const auto* Asset=Mesh->GetSkeletalMeshAsset();
        if (!Asset || Mesh->bHiddenInGame) continue;
        if (Asset->GetName().EndsWith(TEXT("XR_right")) ||
            (TorchController.IsValid() && Mesh->IsAttachedTo(TorchController.Get()) &&
                Asset->GetSkeleton() && Asset->GetRefSkeleton().FindBoneIndex(TEXT("hand_r"))!=INDEX_NONE))
        {
            HiddenRightHand=Mesh;
            Mesh->SetHiddenInGame(true);
            break;
        }
    }
}

void AWardPlayer::PrepareHands(APawn* Pawn)
{
    ShowGripHand(false);
    TorchController.Reset();
    bLampTracked=false;
    bTrackedPawn = Pawn && Pawn->FindComponentByClass<UMotionControllerComponent>();
    for (const auto& Ray : Rays) Ray->SetVisibility(false);
    if (HandHint) HandHint->SetVisibility(false);
    if (!bTrackedPawn || HandHint) return;

    // OpenXR injects actions into Enhanced Input directly. The corresponding raw
    // FKeys may never receive events, even when controller tracking is valid.
    for (const TCHAR* Side : {TEXT("Left"),TEXT("Right")})
    {
        for (const TCHAR* Axis : {TEXT("Grasp"), TEXT("IndexCurl")})
        {
            const FString Name = FString::Printf(TEXT("IA_Hand_%s_%s"),Axis,Side);
            const FString Path = TEXT("/Game/XRFramework/Input/Actions/Hands/") + Name + TEXT(".") + Name;
            HandActions.Add(LoadObject<UInputAction>(nullptr,*Path));
        }
        auto* Beam = NewObject<UStaticMeshComponent>(this);
        Beam->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Beam->SetCastShadow(false);
        Beam->SetVisibility(false);
        Beam->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));
        Beam->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Horror/Ghosts/M_GhostEyes.M_GhostEyes")));
        Beam->RegisterComponent();
        Rays.Add(Beam);
    }
    HandHint = NewObject<UTextRenderComponent>(this);
    HandHint->SetHorizontalAlignment(EHTA_Center);
    HandHint->SetVerticalAlignment(EVRTA_TextCenter);
    HandHint->SetWorldSize(3.2f);
    HandHint->SetTextRenderColor(FColor(196,255,235));
    HandHint->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    HandHint->SetCastShadow(false);
    HandHint->SetVisibility(false);
    HandHint->RegisterComponent();
}

void AWardPlayer::UpdateHands(APlayerController* PC)
{
    APawn* Pawn = PC->GetPawn();
    UMotionControllerComponent* Grips[2] = {};
    UMotionControllerComponent* AimPoses[2] = {};
    TInlineComponentArray<UMotionControllerComponent*> Controllers(Pawn);
    // The handheld model stays on the right grip. Aim poses remain available
    // to both hands for interaction, even when the grip loses tracking.
    UMotionControllerComponent* Hold=nullptr;
    for (auto* C : Controllers)
    {
        const FName Source = C->MotionSource;
        if (Source==TEXT("RightGrip") || (Source==TEXT("Right") && (!Hold || Hold->MotionSource!=TEXT("RightGrip"))) ||
            (Source==TEXT("RightAim") && !Hold)) Hold=C;
        if (!C->IsTracked()) continue;
        if (Source == TEXT("LeftGrip") || Source == TEXT("Left")) Grips[0] = C;
        if (Source == TEXT("RightGrip") || Source == TEXT("Right")) Grips[1] = C;
        if (Source == TEXT("LeftAim")) AimPoses[0] = C;
        if (Source == TEXT("RightAim")) AimPoses[1] = C;
    }

    TorchController=Hold;
    bLampTracked=Hold && Hold->IsTracked();
    const auto* Input = Cast<UEnhancedPlayerInput>(PC->PlayerInput);
    const auto Axis = [&](int32 Index)
    {
        return Input && HandActions[Index] ? Input->GetActionValue(HandActions[Index]).GetMagnitude() : 0.f;
    };
    FWardHandPose Hands[2];
    const auto* Menu = FindFProperty<FObjectPropertyBase>(Pawn->GetClass(),TEXT("MenuReference"));
    const bool bMenuOpen = Menu && IsValid(Menu->GetObjectPropertyValue_InContainer(Pawn));
    for (int32 Side=0; Side<2; ++Side)
    {
        auto* Grip = Grips[Side];
        auto* Pointer = AimPoses[Side] ? AimPoses[Side] : Grip;
        if (!Pointer || (bMenuOpen && !Locker)) continue;
        FWardHandPose& Pose = Hands[Side];
        Pose.bTracked = true;
        Pose.Origin = Pointer->GetComponentLocation();
        Pose.Palm = Grip ? Grip->GetComponentLocation() : Pose.Origin;
        Pose.Forward = Pointer->GetForwardVector();
        Pose.Trigger = FMath::Max(Axis(2*Side+1),PC->GetInputAnalogKeyState(
            Side ? EKeys::OculusTouch_Right_Trigger_Axis : EKeys::OculusTouch_Left_Trigger_Axis));
        Pose.Grip = FMath::Max(Axis(2*Side),PC->GetInputAnalogKeyState(
            Side ? EKeys::OculusTouch_Right_Grip_Axis : EKeys::OculusTouch_Left_Grip_Axis));
    }
    ProcessHands(PC,Hands);
}

void AWardPlayer::ProcessHands(APlayerController* PC, const FWardHandPose (&Hands)[2])
{
    APawn* Pawn = PC->GetPawn();
    FVector Eye;
    FRotator Look;
    PC->GetPlayerViewPoint(Eye,Look);
    const double Now = GetWorld()->GetTimeSeconds();
    FString Hint;
    FVector LabelAt = FVector::ZeroVector;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(HandUse),false,Pawn);
    for (int32 Side=0; Side<2; ++Side)
    {
        const auto Hand = Side==0 ? EControllerHand::Left : EControllerHand::Right;
        if (RumbleUntil[Side] > 0 && Now > RumbleUntil[Side])
        {
            PC->SetHapticsByValue(0,0,Hand);
            RumbleUntil[Side] = 0;
        }
        auto* Beam = Rays.IsValidIndex(Side) ? Rays[Side].Get() : nullptr;
        if (Beam) Beam->SetVisibility(false);
        const FWardHandPose& Pose = Hands[Side];
        if (!Pose.bTracked)
        {
            Pressed[Side] = Touching[Side] = false;
            continue;
        }
        const float Pull = Pose.Trigger;
        const float Squeeze = Pose.Grip;
        const float Threshold = Pressed[Side] ? .32f : .68f;
        const bool bDown = Pull > Threshold || Squeeze > Threshold;
        const bool bNewPress = bDown && !Pressed[Side];
        Pressed[Side] = bDown;
        const FVector Origin = Pose.Origin;
        const FVector Palm = Pose.Palm;
        const FVector Tip = Origin + Pose.Forward*7.;
        if (Batteries.bFinite)
        {
            if (!Batteries.Target.IsValid()) Batteries.Target=FindBattery(Eye,Origin,Pose.Forward);
            if (Batteries.Target.IsValid())
            {
                Touching[Side]=false;
                if (bNewPress && Now-LastHandUse>.36)
                {
                    if (UseBattery(Squeeze>Pull))
                    {
                        PC->SetHapticsByValue(.35f,BatteryHaptics,Hand);
                        RumbleUntil[Side]=Now+.07;
                    }
                    LastHandUse=Now;
                }
                continue;
            }
        }
        AWardProp* Target = Locker;
        bool bTouch = false;
        bool bNear = false;
        FHitResult Hit;
        if (!Target)
        {
            double Best = 24.;
            for (TActorIterator<AWardProp> It(GetWorld()); It; ++It)
            {
                if (FVector::DistSquared(Palm,It->TargetPoint(Palm)) > 10000.) continue;
                const FVector Handle = It->GripPoint(Palm);
                const double Dist = FMath::Min(FVector::Distance(Handle,Palm),FVector::Distance(Handle,Tip));
                if (Dist >= Best) continue;
                if (GetWorld()->LineTraceSingleByChannel(Hit,Eye,Handle,ECC_Visibility,Query)
                    && Hit.GetActor() != *It) continue;
                Best = Dist;
                Target = *It;
                bNear = true;
                bTouch = It->Kind() == EWardProp::Switch && Dist < (Touching[Side]? 11. : 5.);
            }
            if (!Target && GetWorld()->LineTraceSingleByChannel(Hit,Origin,Origin+Pose.Forward*175.,
                                                                  ECC_Visibility,Query))
            {
                Target = Cast<AWardProp>(Hit.GetActor());
                if (Target && Beam)
                {
                    const FVector Delta = Hit.ImpactPoint-Origin;
                    Beam->SetWorldLocationAndRotation(Origin + Delta*.5, FRotationMatrix::MakeFromZ(Delta).Rotator());
                    Beam->SetWorldScale3D(FVector(.002,.002,Delta.Size()/100.));
                    Beam->SetVisibility(true);
                }
            }
        }
        const bool bPoke = bTouch && !Touching[Side];
        Touching[Side] = bTouch;
        if (bNewPress && Now-LastHandUse>.36 && StoryInput(PC,Origin,Pose.Forward,Target!=nullptr))
        {
            LastHandUse=Now;
            PC->SetHapticsByValue(.36f,.42f,Hand);
            RumbleUntil[Side]=Now+.07;
            continue;
        }
        if (!Target) continue;
        if (Hint.IsEmpty() || bNear)
        {
            Hint = Locker ? TEXT("Griff: Versteck verlassen") :
                FString(bNear ? TEXT("Griff: ") : TEXT("Trigger: ")) + Target->Prompt();
            LabelAt = Locker ? Eye + Look.Vector()*85. - FVector(0,0,16) :
                Target->GripPoint(Palm) + FVector(0,0,18) + (Eye-Target->TargetPoint(Eye)).GetSafeNormal()*12.;
        }
        if (Now - LastHandUse >= .36 && (bPoke || (bNewPress && (bNear || Locker || Pull > .68f))))
        {
            LastHandUse = Now;
            ServerUse(Target);
            if (bTrackedPawn)
            {
                PC->SetHapticsByValue(.45f,.34f,Hand);
                RumbleUntil[Side] = Now+.055;
            }
        }
    }
    if (!HandHint) return;
    HandHint->SetVisibility(!Hint.IsEmpty());
    if (!Hint.IsEmpty())
    {
        if (!HandHint->Text.EqualTo(FText::FromString(Hint))) HandHint->SetText(FText::FromString(Hint));
        HandHint->SetWorldLocationAndRotation(LabelAt,(Eye-LabelAt).Rotation());
    }
}
