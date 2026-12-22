#include "WardLift.h"
#include "VessStory.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/PointLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextRenderActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PawnMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "Sound/SoundWave.h"
#include "TimerManager.h"

#include "WardCrowd.h"

namespace
{
constexpr float Depth=360.f;
constexpr float ClearDoor=85.f;
float Smooth(float Value)
{
    const float T=FMath::Clamp(Value,0.f,1.f);
    return T*T*(3.f-2.f*T);
}

FVector ViewCenter(APawn* P)
{
    if (!P->IsA<ACharacter>())
        if (auto* Cam=P->FindComponentByClass<UCameraComponent>()) return Cam->GetComponentLocation();
    return P->GetActorLocation();
}

void SetRideView(APawn* P,FRotator View)
{
    if (auto* Move=P->GetMovementComponent()) Move->StopMovementImmediately();
    if (auto* PC=Cast<APlayerController>(P->GetController()))
    {
        PC->SetControlRotation(View);
        if (!PC->IsLocalController()) PC->ClientSetLocation(P->GetActorLocation(),View);
        if (PC->PlayerCameraManager) PC->PlayerCameraManager->SetGameCameraCutThisFrame();
    }
    P->ForceNetUpdate();
}

USoundWave* RideSound(const TCHAR* Name)
{
    const FString Path=FString::Printf(TEXT("/Game/Horror/Rotunde/Audio/%s.%s"),Name,Name);
    return LoadObject<USoundWave>(nullptr,*Path);
}
}

AWardLift::AWardLift()
{
    Configure(EWardProp::Lift,FVector::ZeroVector,216.f,false);
    HitBox->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    HitBox->SetCollisionResponseToAllChannels(ECR_Ignore);
    HitBox->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
    HitBox->SetRelativeLocation(FVector(0,36,128));
    HitBox->SetBoxExtent(FVector(149,6,122));
}

void AWardLift::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AWardLift,Step);
    DOREPLIFETIME(AWardLift,Since);
    DOREPLIFETIME(AWardLift,OpenFrom);
}

void AWardLift::BeginPlay()
{
    Super::BeginPlay();
    Depart=GetActorTransform();
    bool bCity=false,bExit=false;
    for (TActorIterator<AActor> It(GetWorld());It;++It)
    {
        AActor* A=*It;
        if (A->ActorHasTag(TEXT("LiftDestination")))
        {
            Arrive=FTransform(A->GetActorRotation(),A->GetActorLocation());
            bCity=true;
        }
        if (A->ActorHasTag(TEXT("RotundeGatePivot")))
        {
            EntryFacing=A->GetActorRotation();
            Entrance=A->GetActorLocation()+A->GetActorForwardVector()*280.;
            bExit=true;
        }
        if (A->ActorHasTag(TEXT("LiftDisplay")))
        {
            if (auto* Display=Cast<ATextRenderActor>(A)) Displays.Add(Display);
            if (A->ActorHasTag(TEXT("LiftDial")) && A->ActorHasTag(TEXT("LiftStreet")))
            {
                const double Sign=A->ActorHasTag(TEXT("LiftLeft"))?-1.:1.;
                Dials.Add({A,A->GetActorLocation(),A->GetActorRightVector()*(-111.*Sign),true});
            }
        }
        if (auto* LightActor=Cast<APointLight>(A))
        {
            if (A->ActorHasTag(TEXT("LiftCabLight"))) CabinLights.Add(LightActor);
            if (A->ActorHasTag(TEXT("LiftCityLight"))) CityLights.Add(LightActor);
        }
        if (A->ActorHasTag(TEXT("LiftDoor")) || A->ActorHasTag(TEXT("LiftBand")))
        {
            A->GetRootComponent()->SetMobility(EComponentMobility::Movable);
            const bool AtStreet=A->ActorHasTag(TEXT("LiftStreet"));
            if (A->ActorHasTag(TEXT("LiftDoor")))
            {
                const double Sign=A->ActorHasTag(TEXT("LiftLeft")) ? -1. : 1.;
                Doors.Add({A,A->GetActorLocation(),A->GetActorForwardVector()*111.*Sign,AtStreet});
            }
            else
                Bands.Add({A,A->GetActorLocation(),FVector::UpVector,AtStreet});
        }
    }
    bReady=bCity && bExit && Doors.Num()==4;
    if (!bReady)
    {
        UE_LOG(LogTemp,Error,TEXT("Lift: expected 4 sliding doors and both destination markers"));
        SetActorTickEnabled(false);
        return;
    }
    HitBox->SetCollisionEnabled(Step==ELiftStep::Idle?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
    Animate(FMath::Max(0.,Clock()-Since));
    UE_LOG(LogTemp,Display,TEXT("Lift: %d doors, %d indicators, %d city lights, entrance %s"),
        Doors.Num(),Displays.Num(),CityLights.Num(),*Entrance.ToString());
}

double AWardLift::Clock() const
{
    const auto* GS=GetWorld()->GetGameState();
    return GS ? GS->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
}

FString AWardLift::Prompt() const
{
    if (AVessStory* Plot=AVessStory::Find(GetWorld()); Plot && Plot->Locked(this)) return TEXT("Gesperrt");
    return Step==ELiftStep::Idle ? TEXT("Aufzug rufen") : TEXT("Aufzug unterwegs");
}

FVector AWardLift::TargetPoint(const FVector& From) const
{
    if (Step!=ELiftStep::Idle || !bReady) return GetActorLocation()+FVector(0,0,5000);
    const double X=Depart.InverseTransformPosition(From).X;
    return Depart.TransformPosition(FVector(X>96. ? 136. : 0.,36.,127.));
}

FVector AWardLift::GripPoint(const FVector& Hand) const
{
    return TargetPoint(Hand);
}

void AWardLift::CallForStory()
{
    if (!HasAuthority() || !bReady || Step!=ELiftStep::Idle) return;
    OpenFrom=0.f;
    SetStep(ELiftStep::Opening);
}

bool AWardLift::Use(APawn* User)
{
    if (AVessStory* Plot=AVessStory::Find(GetWorld()); Plot && Plot->Locked(this)) return false;
    if (!HasAuthority() || !User || User->ActorHasTag(TEXT("WardObserver")) || !bReady || Step!=ELiftStep::Idle) return false;
    const FVector P=Depart.InverseTransformPosition(ViewCenter(User));
    if (P.Y<0. || P.Y>320. || FMath::Abs(P.X)>380. || P.Z< -10. || P.Z>300.) return false;
    OpenFrom=0.f;
    SetStep(ELiftStep::Opening);
    return true;
}

void AWardLift::SetStep(ELiftStep Next)
{
    Step=Next;
    Since=Clock();
    BoardedAt=-1.;
    ForceNetUpdate();
}

void AWardLift::StepSounds()
{
    if (GetNetMode()==NM_DedicatedServer) return;
    auto* PC=GetWorld()->GetFirstPlayerController();
    APawn* Listener=PC ? PC->GetPawn() : nullptr;
    if (!Listener || Listener->ActorHasTag(TEXT("WardObserver"))) return;
    const FVector Ear=ViewCenter(Listener);
    const bool InCity=FVector::DistSquared(Ear,Arrive.GetLocation())<1800.*1800.;
    const bool NearCab=FVector::DistSquared(Ear,Depart.GetLocation())<1100.*1100.;
    if (Step==ELiftStep::Reset || Step==ELiftStep::Idle)
    {
        if (StreetSound.IsValid()) StreetSound->FadeOut(.12f,0.f);
        StreetSound.Reset();
    }
    if (!InCity && !NearCab) return;
    auto Play=[this](USoundWave* Replacement,const TCHAR* Name,float Volume)
    {
        if (auto* Sound=Replacement ? Replacement : RideSound(Name)) UGameplayStatics::PlaySound2D(this,Sound,Volume);
    };
    if (Step==ELiftStep::Opening || Step==ELiftStep::Closing || Step==ELiftStep::Arrival)
        Play(DoorAudio.Get(),TEXT("S_LiftDoor"),.55f);
    if (Step==ELiftStep::Rush) Play(RideAudio.Get(),TEXT("S_LiftRide"),.76f);
    if (Step==ELiftStep::Arrival && InCity)
    {
        Play(DingAudio.Get(),TEXT("S_LiftDing"),.47f);
        if (auto* Sound=CityAudio ? CityAudio.Get() : RideSound(TEXT("S_City")))
        {
            StreetSound=UGameplayStatics::SpawnSound2D(this,Sound,1.f);
            if (StreetSound.IsValid()) StreetSound->FadeIn(.77f,.56f);
        }
    }
}

void AWardLift::Animate(float Age)
{
    const float Door=Smooth(Age/DoorTime);
    const float Front=Step==ELiftStep::Opening?FMath::Lerp(OpenFrom,1.f,Door):
        Step==ELiftStep::Boarding?1.f:Step==ELiftStep::Closing?1.f-Door:0.f;
    const float Back=Step==ELiftStep::Arrival?Door:Step==ELiftStep::Street?1.f:
        Step==ELiftStep::Reset?1.f-Door:0.f;
    for (auto& D : Doors)
        if (D.Actor.IsValid())
            D.Actor->SetActorLocation(D.Closed+D.Travel*(D.bStreet?Back:Front));
    for (auto& D:Dials)
        if (D.Actor.IsValid()) D.Actor->SetActorLocation(D.Closed+D.Travel*Back);
    const bool Riding=Step==ELiftStep::Rush;
    const float Progress=Riding?Smooth(Age/RideTime):
        (Step==ELiftStep::Arrival || Step==ELiftStep::Street || Step==ELiftStep::Reset ? 1.f:0.f);
    const int32 Floor=1+FMath::FloorToInt(Progress*(DestinationFloor-1));
    if (LastNumber!=Floor)
    {
        LastNumber=Floor;
        const FText Number=FText::FromString(FString::Printf(TEXT("%02d"),Floor));
        for (auto& Display:Displays)
            if (Display.IsValid()) Display->GetTextRender()->SetText(Number);
    }
    for (auto& B:Bands)
        if (B.Actor.IsValid())
            B.Actor->SetActorLocation(B.Closed-B.Travel*FMath::Fmod(Progress*3600.f,360.f));
    if (Step==ELiftStep::Arrival || Step==ELiftStep::Street)
        TickWardCrowd(*GetWorld(),Age+(Step==ELiftStep::Street ? DoorTime:0.f));
}

bool AWardLift::RideToCity(APawn* P)
{
    // Match position, eye offset and viewing direction in the two identical
    // closed cabins. The second car opens through its opposite end.
    const FQuat Turn=Arrive.GetRotation()*Depart.GetRotation().Inverse();
    const FVector Local=Depart.InverseTransformPosition(P->GetActorLocation());
    const FRotator Facing=(Turn*P->GetActorQuat()).Rotator();
    FRotator View=P->GetControlRotation();
    View.Yaw=FRotator::NormalizeAxis(View.Yaw+Turn.Rotator().Yaw);
    for (double DX : {0.,90.,-90.})
    {
        const FVector Target=Arrive.TransformPosition(Local+FVector(DX,0,P->IsA<ACharacter>()?1.:0.));
        if (!P->TeleportTo(Target,Facing)) continue;
        SetRideView(P,View);
        return true;
    }
    return false;
}

bool AWardLift::Restore(APawn* P)
{
    const FRotator View(0,EntryFacing.Yaw,0);
    const bool Tracked=!P->IsA<ACharacter>();
    const FVector Offset=ViewCenter(P)-P->GetActorLocation();
    const FVector Height(0,0,Tracked?3.:103.);
    const FRotator Facing(0,View.Yaw-(Tracked?P->GetViewRotation().Yaw-P->GetActorRotation().Yaw:0.),0);
    const FVector RoomOffset=(Facing.Quaternion()*P->GetActorQuat().Inverse()).RotateVector(FVector(Offset.X,Offset.Y,0));
    for (double Lane : {0.,110.,-110.,220.,-220.,330.,-330.})
    {
        const FVector Target=Entrance+Height+View.RotateVector(FVector(0,Lane,0))-RoomOffset;
        if (!P->TeleportTo(Target,Facing)) continue;
        SetRideView(P,Tracked?Facing:View);
        if (AVessStory* Plot=AVessStory::Find(GetWorld())) Plot->BackFromLift();
        for (TActorIterator<AWardPlayer> It(GetWorld());It;++It)
            if (It->GetOwner()==P->GetController()) { It->LiftReturned(); break; }
        UE_LOG(LogTemp,Display,TEXT("Lift: returned to main entrance %s"),*P->GetActorLocation().ToString());
        OnPassengerReturned(P);
        return true;
    }
    return false;
}

void AWardLift::Blackout(APawn* P)
{
    Returning.Add(P,Clock()+BlackSeconds*.42);
    for (TActorIterator<AWardPlayer> It(GetWorld());It;++It)
        if (It->GetOwner()==P->GetController())
        {
            It->LiftBlackout();
            break;
        }
}

void AWardLift::Drive(double Now,float Age)
{
    if (Step==ELiftStep::Opening)
    {
        if (Age>=DoorTime) SetStep(ELiftStep::Boarding);
        return;
    }
    if (Step==ELiftStep::Reset)
    {
        if (Age>=DoorTime) SetStep(ELiftStep::Idle);
        return;
    }
    if (Step==ELiftStep::Rush && Age<RideTime) return;

    const bool AtCity=Step==ELiftStep::Street || Step==ELiftStep::Arrival;
    TArray<APawn*,TInlineAllocator<4>> Inside;
    bool InDoor=false;
    for (auto It=GetWorld()->GetPlayerControllerIterator();It;++It)
    {
        APlayerController* PC=It->Get();
        APawn* P=PC?PC->GetPawn():nullptr;
        if (!P || P->ActorHasTag(TEXT("WardObserver")) || P->IsHidden()) continue;
        const FVector Local=(AtCity?Arrive:Depart).InverseTransformPosition(ViewCenter(P));
        if (AtCity)
        {
            if (FMath::Abs(Local.X)>5000. || Local.Y>Depth) continue;
            Inside.Add(P);
            // Viewing the street, or just leaning to the sill, is reversible.
            if (Local.Y<=-Depth-StepOut && !Returning.Contains(P))
                Blackout(P);
        }
        else
        {
            if (FMath::Abs(Local.X)>169. || Local.Z< -15. || Local.Z>295. || Local.Y< -Depth-10.) continue;
            if (Local.Y< -ClearDoor) Inside.Add(P);
            else if (Local.Y<72. && FMath::Abs(Local.X)<151.) InDoor=true;
        }
    }
    switch (Step)
    {
    case ELiftStep::Boarding:
        if (InDoor || Inside.IsEmpty()) BoardedAt=-1.;
        else if (BoardedAt<0.) BoardedAt=Now;
        if ((BoardedAt>=0. && Now-BoardedAt>=BoardingDelay) || (Age>9.f && !AVessStory::Find(GetWorld()) && Inside.IsEmpty() && !InDoor))
            SetStep(ELiftStep::Closing);
        break;
    case ELiftStep::Closing:
        if (InDoor)
        {
            OpenFrom=1.f-Smooth(Age/DoorTime);
            SetStep(ELiftStep::Opening);
        }
        else if (Age>=DoorTime)
            SetStep(Inside.IsEmpty()?ELiftStep::Idle:ELiftStep::Rush);
        break;
    case ELiftStep::Rush:
    {
        int32 Riders=0;
        for (auto* P:Inside)
            if (RideToCity(P)) ++Riders;
        UE_LOG(LogTemp,Display,TEXT("Lift: %d passenger(s), ride %.3f s"),Riders,Age);
        if (Riders>0) SetStep(ELiftStep::Arrival);
        else { OpenFrom=0; SetStep(ELiftStep::Opening); }
        break;
    }
    case ELiftStep::Arrival:
    case ELiftStep::Street:
        for (auto It=Returning.CreateIterator();It;++It)
        {
            APawn* P=It.Key().Get();
            if (!P || P->ActorHasTag(TEXT("WardObserver")) || !P->GetController() || (Now>=It.Value() && Restore(P))) It.RemoveCurrent();
        }
        if (Step==ELiftStep::Arrival && Age>=DoorTime) SetStep(ELiftStep::Street);
        else if (Step==ELiftStep::Street && Inside.IsEmpty() && Returning.IsEmpty())
            SetStep(ELiftStep::Reset);
        break;
    default:break;
    }
}

void AWardLift::Tick(float Seconds)
{
    Super::Tick(Seconds);
    if (!bReady || (Step==ELiftStep::Idle && Shown==Step)) return;
    const double Now=Clock();
    if (HasAuthority() && Step!=ELiftStep::Idle)
        Drive(Now,FMath::Max(0.,Now-Since));
    if (Step!=Shown)
    {
        const ELiftStep PreviousPhase=Shown;
        Shown=Step;
        HitBox->SetCollisionEnabled(Step==ELiftStep::Idle?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
        for (auto& Lamp:CabinLights)
            if (Lamp.IsValid()) Lamp->GetLightComponent()->SetVisibility(Step!=ELiftStep::Idle);
        for (auto& Lamp:CityLights)
            if (Lamp.IsValid()) Lamp->GetLightComponent()->SetVisibility(
                Step==ELiftStep::Rush || Step==ELiftStep::Arrival || Step==ELiftStep::Street);
        StepSounds();
        OnLiftPhaseChanged(PreviousPhase,Step);
    }
    if (StreetSound.IsValid())
        if (auto* PC=GetWorld()->GetFirstPlayerController())
            if (APawn* P=PC->GetPawn();P && FVector::DistSquared(ViewCenter(P),Arrive.GetLocation())>4500.*4500.)
            {
                StreetSound->FadeOut(.1f,0.f);
                StreetSound.Reset();
            }
    Animate(FMath::Max(0.,Now-Since));
}

void AWardPlayer::LiftBlackout_Implementation()
{
    auto* PC=Cast<APlayerController>(GetOwner());
    if (!PC || bLiftBlackout) return;
    bLiftBlackout=true;
    LiftRevealStart=-1.;
    LiftBlackStart=GetWorld()->GetTimeSeconds();
    PC->SetIgnoreMoveInput(true);
    if (auto* M=PC->PlayerCameraManager.Get()) M->SetManualCameraFade(1.f,FLinearColor::Black,false);
    // Mobile XR can run without post-processing. Cover both eye frusta with
    // an unlit two-sided shell, strictly local to the exiting passenger.
    if (bTrackedPawn && PC->GetPawn())
        if (auto* Eye=PC->GetPawn()->FindComponentByClass<UCameraComponent>())
        {
            BlackoutShell=NewObject<UStaticMeshComponent>(this);
            BlackoutShell->SetupAttachment(Eye);
            BlackoutShell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            BlackoutShell->SetCastShadow(false);
            BlackoutShell->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));
            auto* Master=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Horror/Rotunde/M_LiftFade.M_LiftFade"));
            LiftVeil=UMaterialInstanceDynamic::Create(Master,this);
            BlackoutShell->SetMaterial(0,LiftVeil);
            BlackoutShell->SetTranslucentSortPriority(1000);
            BlackoutShell->SetRelativeScale3D(FVector(.43));
            BlackoutShell->RegisterComponent();
        }
}

void AWardPlayer::LiftReturned_Implementation()
{
    if (!bLiftBlackout || LiftRevealStart>=0.) return;
    const double Now=GetWorld()->GetTimeSeconds();
    LiftRevealStart=FMath::Max(LiftBlackStart+AWardLift::BlackSeconds,Now);
    if (auto* Plot=AVessStory::Find(GetWorld())) Plot->PlayLiftReturn();
}

void AWardPlayer::UpdateLiftFade()
{
    const double Now=GetWorld()->GetTimeSeconds();
    // Never reveal the street on a slow client before Restore has succeeded.
    if (LiftRevealStart<0.)
    {
        if (Now-LiftBlackStart>5.) EndLiftBlackout();
        return;
    }
    const double Elapsed=Now-LiftRevealStart;
    if (Elapsed<-.00001) return;
    auto* PC=Cast<APlayerController>(GetOwner());
    if (bLiftBlackout)
    {
        bLiftBlackout=false;
        if (PC) PC->SetIgnoreMoveInput(false);
#if WITH_EDITOR
        LastBlackSeconds=Now-LiftBlackStart;
#endif
    }
    if (Elapsed>=AWardLift::RevealSeconds) { EndLiftBlackout(); return; }
    const float Opacity=1.f-Smooth(float(Elapsed/AWardLift::RevealSeconds));
    if (LiftVeil) LiftVeil->SetScalarParameterValue(TEXT("Dunkelheit"),Opacity);
    if (PC && PC->PlayerCameraManager)
    {
        if (LiftVeil) PC->PlayerCameraManager->StopCameraFade();
        else PC->PlayerCameraManager->SetManualCameraFade(Opacity,FLinearColor::Black,false);
    }
}

void AWardPlayer::EndLiftBlackout()
{
    if (auto* PC=Cast<APlayerController>(GetOwner()))
    {
        if (bLiftBlackout) PC->SetIgnoreMoveInput(false);
        if (auto* M=PC->PlayerCameraManager.Get()) M->StopCameraFade();
    }
    bLiftBlackout=false;
    LiftRevealStart=-1.;
    LiftVeil=nullptr;
    if (BlackoutShell) { BlackoutShell->DestroyComponent(); BlackoutShell=nullptr; }
}
