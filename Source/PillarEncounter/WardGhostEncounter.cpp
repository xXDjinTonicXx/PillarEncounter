#include "AsylumGhost.h"
#include "WardInteraction.h"
#include "Camera/CameraComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"

// A designer can place a single AsylumGhost in the level and edit its properties.
// Otherwise spawn the same native class with defaults, as in older Rotunde maps.
void AAsylumGhost::StartRotunde(UWorld& World)
{
    if (World.GetNetMode()==NM_Client) return;
    AAsylumGhost* Spirit=nullptr;
    FTransform Door=FTransform(FRotator(0,-90,0),FVector(3500,4400,6));
    FTransform Lift=FTransform(FVector(3100,-960,406));
    for (TActorIterator<AActor> It(&World); It; ++It)
    {
        if (It->ActorHasTag(TEXT("RotundeGatePivot"))) Door=FTransform(It->GetActorRotation(),It->GetActorLocation());
        if (It->ActorHasTag(TEXT("LiftDeparture"))) Lift=FTransform(It->GetActorRotation(),It->GetActorLocation());
        if (auto* Placed=Cast<AAsylumGhost>(*It))
        {
            Placed->SetPresent(false);
            if (!Spirit) Spirit=Placed;
        }
    }
    if (!Spirit)
    {
        Spirit=World.SpawnActorDeferred<AAsylumGhost>(StaticClass(),Door,nullptr,nullptr,
            ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!Spirit) return;
        Spirit->bPresent=false;
        Spirit->FinishSpawning(Door);
    }
    Spirit->Entrance=Door;
    Spirit->Elevator=Lift;
    Spirit->NextAppearance=World.GetTimeSeconds()+FMath::FRandRange(Spirit->FirstSeconds.X,Spirit->FirstSeconds.Y);
    Spirit->NextVariant=FMath::RandRange(0,1);
    Spirit->bAutoSpawn=true;
#if WITH_EDITOR
    if (FParse::Param(FCommandLine::Get(),TEXT("WardHuntTest"))) Spirit->NextAppearance=World.GetTimeSeconds()+10.;
    if (FParse::Param(FCommandLine::Get(),TEXT("RotundeTest")) || FParse::Param(FCommandLine::Get(),TEXT("VessTest")))
        Spirit->bAutoSpawn=false;
#endif
    UE_LOG(LogTemp,Display,TEXT("Ward ghost: %s, earliest encounter at %.1f"),
        Spirit->bAutoSpawn?TEXT("scheduled"):TEXT("manual test"),Spirit->NextAppearance);
}

void AAsylumGhost::StopRotunde(UWorld& World)
{
    if (World.GetNetMode()==NM_Client) return;
    for (TActorIterator<AAsylumGhost> It(&World);It;++It)
    {
        It->bPreview=It->bAutoSpawn=false;
        It->SetPresent(false);
    }
}

#if WITH_EDITOR
AAsylumGhost* AAsylumGhost::PreviewRotunde(UWorld& World,bool bShow)
{
    for (TActorIterator<AAsylumGhost> It(&World);It;++It)
    {
        It->bPreview=bShow;
        if (bShow)
        {
            It->SetActorLocationAndRotation(FVector(3500,3760,6),FRotator(0,90,0));
            It->InitializeGhost(0,{It->GetActorLocation()});
        }
        It->SetPresent(bShow);
        return *It;
    }
    return nullptr;
}
#endif

void AAsylumGhost::InitPatients()
{
    bRotunde=UGameplayStatics::GetCurrentLevelName(this,true)==UWardSubsystem::RotundeMap;
    if (!bRotunde || GetNetMode()==NM_DedicatedServer) return;
    // Load both once at level start to avoid stalls at the first encounter.
    Variants.SetNum(2);
    if (!Variants[0]) Variants[0]=LoadObject<USkeletalMesh>(nullptr,
        TEXT("/Game/Horror/Ghosts/Patient/SK_Wraith.SK_Wraith"));
    if (!Variants[1]) Variants[1]=LoadObject<USkeletalMesh>(nullptr,
        TEXT("/Game/Horror/Ghosts/Patient/SK_Mourner.SK_Mourner"));
}

bool AAsylumGhost::InWard(const FVector& Point) const
{
    // Do not chase someone into the two cabin copies or through the loop gate.
    const FVector P=Entrance.InverseTransformPosition(Point);
    const FVector C=Elevator.InverseTransformPosition(Point);
    return FMath::Abs(P.Y)<8000. && P.X>0. && P.X<7900. &&
        !(FMath::Abs(C.X)<250. && C.Y<100. && C.Y> -550. && C.Z> -30.);
}

bool AAsylumGhost::TryManifest(double Now)
{
    for (auto It=GetWorld()->GetPlayerControllerIterator();It;++It)
    {
        APlayerController* PC=It->Get();
        APawn* P=PC?PC->GetPawn():nullptr;
        if (!IsValid(P) || P->ActorHasTag(TEXT("AsylumHidden")) || P->IsHidden()) continue;
        const FVector Here=P->GetActorLocation();
        const auto* Player=Players.Find(P);
        if (!Player || Player->SafeUntil>Now || !InWard(Here) ||
            FVector::DistSquared(Here,Entrance.GetLocation())<FMath::Square(710.)) continue;
        const auto* Eye=P->FindComponentByClass<UCameraComponent>();
        const FVector Forward=(Eye?Eye->GetForwardVector():PC->GetControlRotation().Vector()).GetSafeNormal2D();
        if (Forward.IsNearlyZero()) continue;

        // Only a level landing or corridor can host an apparition. Reject stairs,
        // upper galleries over empty space and blocked pairs of sight lines.
        FCollisionQueryParams Query(SCENE_QUERY_STAT(WardApparitionFloor),false,P);
        Query.AddIgnoredActor(this);
        const double Floor=6.+400.*FMath::RoundToDouble((Here.Z-6.)/400.);
        const FVector Start(Here.X,Here.Y,Floor);
        auto Supported=[&](const FVector& Sample)
        {
            FHitResult Hit;
            return GetWorld()->LineTraceSingleByChannel(Hit,Sample+FVector(0,0,20),
                Sample-FVector(0,0,18),ECC_Pawn,Query) && Hit.ImpactNormal.Z>.94 &&
                FMath::Abs(Hit.ImpactPoint.Z-Floor)<9.;
        };
        if (!Supported(Start)) continue;
        const int32 Hand=FMath::RandBool()?1:-1;
        for (const double A : {0.,28.,-28.,72.,-72.,114.,-114.,174.})
        {
            const FVector Dir=Forward.RotateAngleAxis(A*Hand,FVector::UpVector);
            const FVector Candidate=Start+Dir*FMath::FRandRange(780.,1170.);
            if (!InWard(Candidate) || !Supported(Candidate) || !Supported(Start*.5+Candidate*.5)) continue;
            bool bTooNear=false;
            for (auto Other=GetWorld()->GetPlayerControllerIterator();Other;++Other)
            {
                if (Other->Get() && Other->Get()->GetPawn() &&
                    FVector::DistSquared(Candidate,Other->Get()->GetPawn()->GetActorLocation())<FMath::Square(675.))
                    bTooNear=true;
            }
            if (bTooNear) continue;
            const FVector Body(0,0,99),Head(0,0,146);
            if (GetWorld()->SweepTestByChannel(Start+Body,Candidate+Body,FQuat::Identity,ECC_Pawn,
                FCollisionShape::MakeCapsule(35,82),Query) ||
                GetWorld()->LineTraceTestByChannel(Start+Head,Candidate+Head,ECC_Visibility,Query)) continue;
            SetActorLocationAndRotation(Candidate,(-Dir).Rotation());
            InitializeGhost(NextVariant,{Candidate,Start});
            NextVariant=1-NextVariant;
            SetPresent(true);
            LastSeenAt=WakeAt=Now+WarningSeconds;
            Retreat=Now+FMath::FRandRange(18.,26.);
            UE_LOG(LogTemp,Display,TEXT("Ward ghost: manifested at %s"),*Candidate.ToString());
            return true;
        }
    }
    return false;
}

void AAsylumGhost::Dissipate(double Now)
{
    SetPresent(false);
    NextAppearance=Now+FMath::FRandRange(QuietSeconds.X,QuietSeconds.Y);
}
