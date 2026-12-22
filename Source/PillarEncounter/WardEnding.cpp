#include "WardInteraction.h"
#include "VessStory.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PostProcessComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PawnMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"

// Each survivor gets the last view only after crossing the actual front door.
void AWardPlayer::FinishAtGate(FRotator Facing)
{
    if (!HasAuthority() || bExitSent) return;
    bExitSent=true;
    ClientFinishAtGate(Facing);
}

void AWardPlayer::ClientFinishAtGate_Implementation(FRotator Facing)
{
    if (ExitStarted>=0.) return;
    ExitStarted=GetWorld()->GetTimeSeconds();
    if (AVessStory* Storyline=AVessStory::Find(GetWorld())) Storyline->PlayEpilogue();
    ExitFacing=Facing;
    ExitFacing.Pitch=0.;
    Aim.Reset();
    ShowGripHand(false);
    if (NightGrade) NightGrade->bEnabled=false;
    for (USceneComponent* Part : TArray<USceneComponent*>{Torch.Get(),NightBeam.Get(),CameraIndicator.Get(),
        CameraReadout.Get(),EmergencyLed.Get(),HandHint.Get(),Reading.Get(),GripHand.Get()})
        if (Part) Part->SetVisibility(false,true);
    for (auto Ray:Rays) if (Ray) Ray->SetVisibility(false);
}

void AWardPlayer::UpdateFinalView(APlayerController* PC,float DeltaSeconds)
{
    if (EndTitle || !PC->GetPawn() || !PC->PlayerCameraManager) return;
    const double Age=GetWorld()->GetTimeSeconds()-ExitStarted;
    // Allow one more step to clear the jambs. Keep real head tracking live.
    if (!bEndLocked && Age>=.63)
    {
        bEndLocked=true;
        PC->SetIgnoreMoveInput(true);
        if (auto* Move=PC->GetPawn()->GetMovementComponent()) Move->StopMovementImmediately();
    }
    auto* Manager=PC->PlayerCameraManager.Get();
    // Never force a head turn. Give a backwards glance a full beat before
    // the title, even when it happens near the end of the music.
    FVector Eye;
    FRotator Look;
    PC->GetPlayerViewPoint(Eye,Look);
    if (bTrackedPawn)
        if (auto* Tracked=PC->GetPawn()->FindComponentByClass<UCameraComponent>())
            Look=Tracked->GetComponentRotation();
    if (VillaSeenAt<0. && Age>=.63 && FVector::DotProduct(Look.Vector(),ExitFacing.Vector())<-.79)
        VillaSeenAt=Age;
    const double FadeAt=VillaSeenAt<0. ? 14. : VillaSeenAt+2.7;
    if (Age<FadeAt) return;
    if (Age<FadeAt+.8)
    {
        Manager->SetManualCameraFade(FMath::SmoothStep(0.f,.8f,float(Age-FadeAt)),FLinearColor::Black,false);
        return;
    }
    if (!bTrackedPawn && !bEndLookLocked)
    {
        bEndLookLocked=true;
        PC->SetIgnoreLookInput(true);
    }
    USceneComponent* Camera=bTrackedPawn ? PC->GetPawn()->FindComponentByClass<UCameraComponent>() :
        Manager->GetTransformComponent();
    if (!Camera) Camera=Manager->GetTransformComponent();
    // Geometry works for both VR eyes even with mobile HDR turned off.
    auto Overlay=[&](const TCHAR* Path,FVector Location,double Size,UMaterialInterface* Material=nullptr)
    {
        auto* Mesh=NewObject<UStaticMeshComponent>(this);
        if (bTrackedPawn) Mesh->SetupAttachment(Camera);
        Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Mesh->SetCastShadow(false);
        Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Path));
        if (Material) Mesh->SetMaterial(0,Material);
        if (bTrackedPawn) Mesh->SetRelativeLocation(Location);
        else Mesh->SetWorldLocationAndRotation(Manager->GetCameraLocation()+
            Manager->GetCameraRotation().RotateVector(Location), Manager->GetCameraRotation());
        Mesh->SetRelativeScale3D(FVector(Size));
        Mesh->RegisterComponent();
        return Mesh;
    };
    BlackoutShell=Overlay(TEXT("/Engine/BasicShapes/Sphere.Sphere"),FVector::ZeroVector,2.38,
        LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Horror/Rotunde/M_LiftBlack.M_LiftBlack")));
    EndTitle=Overlay(TEXT("/Game/Horror/Rotunde/SM_Ende_Titel.SM_Ende_Titel"),FVector(92,0,0),.48);
    Manager->StopCameraFade();
    UE_LOG(LogTemp,Display,TEXT("Ward finale: THE END"));
}
