#include "VessStory.h"
#include "WardInteraction.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PawnMovementComponent.h"
#include "Materials/MaterialInterface.h"

void BuildWardHallCopy(UWorld& World, const FVector& Center, const FVector& Inward);

void AWardProp::BuildGate()
{
    // Interact with the two moving meshes themselves. No stationary hit box
    // across the threshold, including when a client joins with the gate open.
    HitBox->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    UStaticMeshComponent* Templates[2]={nullptr,nullptr};
    for (TActorIterator<AStaticMeshActor> Leaf(GetWorld()); Leaf; ++Leaf)
    {
        if (Leaf->ActorHasTag(TEXT("RotundeGateLeft"))) Templates[0]=Leaf->GetStaticMeshComponent();
        if (Leaf->ActorHasTag(TEXT("RotundeGateRight"))) Templates[1]=Leaf->GetStaticMeshComponent();
    }
    if (!Templates[0] || !Templates[1] || !Templates[0]->GetStaticMesh() || !Templates[1]->GetStaticMesh())
    {
        UE_LOG(LogTemp,Warning,TEXT("Rotunde: both tagged gate leaves are required."));
        SetActorTickEnabled(false);
        return;
    }
    for (int32 I=0; I<2; ++I)
    {
        auto* Source=Templates[I];
        auto* Leaf=I==0 ? Body.Get() : Fixture.Get();
        ClosedLeaves[I]=Source->GetComponentTransform();
        Source->SetCanEverAffectNavigation(false);
        Source->GetOwner()->SetActorEnableCollision(false);
        Source->GetOwner()->SetActorHiddenInGame(true);
        Leaf->SetWorldTransform(ClosedLeaves[I]);
        Leaf->SetStaticMesh(Source->GetStaticMesh());
        for (int32 Slot=0; Slot<Source->GetNumMaterials(); ++Slot)
            Leaf->SetMaterial(Slot,Source->GetMaterial(Slot));
        Leaf->SetCollisionProfileName(TEXT("BlockAllDynamic"));
        Leaf->SetGenerateOverlapEvents(false);
    }
    SetTickGroup(TG_PostPhysics);
    BuildWardHallCopy(*GetWorld(),GetActorLocation(),GetActorForwardVector());
    if (!HasAuthority() && GatePosition>0.f) TickGate(2.f);
}

void AWardProp::TickGate(float DeltaSeconds)
{
    TickHallLoop();
    // Only the server advances past a potentially occupied sweep. Clients
    // follow the confirmed position, including pauses and reversals.
    const float Target=HasAuthority() ? (bActive ? 1.f : 0.f) : GatePosition;
    const float Next=FMath::FInterpConstantTo(Fraction,Target,DeltaSeconds,HasAuthority() ? .85f : 1.3f);
    if (Next==Fraction) return;
    UStaticMeshComponent* Leaves[2]={Body.Get(),Fixture.Get()};
    FTransform Pose[2];
    // Subdivide long frames so the tip cannot skip a player.
    const int32 Steps=FMath::Max(1,FMath::CeilToInt(FMath::Abs(Next-Fraction)*32.f));
    for (int32 Step=1; Step<=Steps; ++Step)
    {
        const float T=FMath::Lerp(Fraction,Next,float(Step)/Steps);
        const float Angle=88.f*T*T*(3.f-2.f*T);
        for (int32 I=0; I<2; ++I)
        {
            const FTransform& Closed=ClosedLeaves[I];
            const FBoxSphereBounds Bounds=Leaves[I]->GetStaticMesh()->GetBounds();
            const double Side=I==0 ? 1. : -1.;
            const FVector Pivot=Closed.TransformPosition({7.,Side*Bounds.BoxExtent.Y,0.});
            const FQuat SwingRotation(Closed.GetUnitAxis(EAxis::Z),FMath::DegreesToRadians(-Side*Angle));
            Pose[I]=FTransform(SwingRotation*Closed.GetRotation(),
                Pivot+SwingRotation.RotateVector(Closed.GetLocation()-Pivot),Closed.GetScale3D());
            if (!HasAuthority()) continue;
            const FVector Extent=Bounds.BoxExtent*Closed.GetScale3D().GetAbs();
            if (GetWorld()->OverlapAnyTestByObjectType(Pose[I].TransformPosition(Bounds.Origin),
                Pose[I].GetRotation(),FCollisionObjectQueryParams(ECC_Pawn),FCollisionShape::MakeBox(Extent)))
            {
                // Reopen on closing. On opening, wait for the person outside to move.
                if (!bActive)
                {
                    bActive=true;
                    ForceNetUpdate();
                }
                return;
            }
        }
    }
    Fraction=Next;
    if (Fraction<=0.f) bCloseAfterPass=false;
    if (HasAuthority()) GatePosition=Next;
    for (int32 I=0; I<2; ++I) Leaves[I]->SetWorldTransform(Pose[I]);
}
// The same 180-degree mapping is used by the scenery and the player. Keep
// eye height, view pitch, lateral offset, momentum and the tracked head pose.
void AWardProp::TickHallLoop()
{
    if (!HasAuthority()) return;
    const FVector Origin=GetActorLocation();
    const FVector Inside=GetActorForwardVector();
    const FVector Side=GetActorRightVector();
    const FQuat HalfTurn(0.,0.,1.,0.);
    bool bHoldOpen=false;
    for (auto It=GetWorld()->GetPlayerControllerIterator();It;++It)
    {
        APlayerController* PC=It->Get();
        APawn* P=PC ? PC->GetPawn() : nullptr;
        if (!P || P->IsHidden() || !P->GetActorEnableCollision()) continue;
        const FVector Start=P->GetActorLocation();
        FVector Eye=Start;
        if (!P->IsA<ACharacter>())
            if (const auto* Camera=P->FindComponentByClass<UCameraComponent>()) Eye=Camera->GetComponentLocation();
        const FVector InGate=Eye-Origin;
        const double Depth=-FVector::DotProduct(Inside,InGate);
        if (FMath::Abs(FVector::DotProduct(Side,InGate))>480. ||
            Depth < -55. || Depth > 650. || InGate.Z < -50. || InGate.Z > 355.) continue;
        // A look through the doorway, or stepping only onto the sill, is reversible.
        if (Depth<158.) { bHoldOpen=true; continue; }

        if (AVessStory* Plot=AVessStory::Find(GetWorld()); Plot && Plot->AtExit())
        {
            // Same trail on either side of the threshold. Only translate, so
            // tracking, yaw, eye height and the forward view all match.
            auto* Locomotion=P->GetMovementComponent();
            const FVector Travel=Locomotion ? Locomotion->Velocity : FVector::ZeroVector;
            const FRotator Heading=PC->GetControlRotation();
            bool bOutside=false;
            for (double Lane : {0.,95.,-95.,190.,-190.})
            {
                const FVector Target=Start+Plot->ForestOffset()+Side*Lane;
                if (P->TeleportTo(Target,P->GetActorRotation(),false,false)) { bOutside=true; break; }
            }
            if (!bOutside) { bHoldOpen=true; continue; }
            if (Locomotion)
            {
                Locomotion->Velocity=Travel;
                Locomotion->UpdateComponentVelocity();
            }
            PC->SetControlRotation(Heading);
            if (!PC->IsLocalController()) PC->ClientSetLocation(P->GetActorLocation(),Heading);
            if (PC->PlayerCameraManager) PC->PlayerCameraManager->SetGameCameraCutThisFrame();
            P->ForceNetUpdate();
            Plot->Escape();
            for (TActorIterator<AWardPlayer> Player(GetWorld());Player;++Player)
                if (Player->GetOwner()==PC) Player->FinishAtGate((-Inside).Rotation());
            continue;
        }
        const FVector Destination=Origin+HalfTurn.RotateVector(Start-Origin);
        const FQuat Facing=HalfTurn*P->GetActorQuat();
        FRotator View=PC->GetControlRotation();
        View.Yaw=FRotator::NormalizeAxis(View.Yaw+180.);
        auto* Movement=P->GetMovementComponent();
        const FVector Velocity=Movement ? Movement->Velocity : FVector::ZeroVector;
        // Never put a second player inside a waiting teammate. If necessary
        // move to a free lane alongside them within the entrance vestibule.
        bool bPlaced=false;
        for (const double Offset : {0.,90.,-90.,180.,-180.})
        {
            const FVector Target=Destination+Side*Offset;
            if (FMath::Abs(FVector::DotProduct(Target-Origin,Side))>302.) continue;
            if (P->TeleportTo(Target,Facing.Rotator(),false,false)) { bPlaced=true; break; }
        }
        if (!bPlaced) { bHoldOpen=true; continue; }
        if (Movement)
        {
            Movement->Velocity=HalfTurn.RotateVector(Velocity);
            Movement->UpdateComponentVelocity();
        }
        PC->SetControlRotation(View);
        if (!PC->IsLocalController()) PC->ClientSetLocation(P->GetActorLocation(),View);
        if (PC->PlayerCameraManager) PC->PlayerCameraManager->SetGameCameraCutThisFrame();
        P->ForceNetUpdate();
        bCloseAfterPass=bActive || Fraction>0.f;
        UE_LOG(LogTemp,Display,TEXT("Rotunde loop: %s to %s"),*Start.ToString(),*P->GetActorLocation().ToString());
    }
    if (bCloseAfterPass && !bHoldOpen && bActive)
    {
        bActive=false;
        CooldownUntil=GetWorld()->GetTimeSeconds()+1.25;
        PlayUseSound(false);
        ForceNetUpdate();
    }
}
