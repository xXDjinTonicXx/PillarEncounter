#include "AsylumGhost.h"
#include "WardInteraction.h"
#include "Camera/CameraComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"

// A designer can place a single AsylumGhost in the level and edit its properties.
// Without a placed actor load the team blueprint, or use native defaults on older maps.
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
        UClass* DefaultSpirit=LoadClass<AAsylumGhost>(nullptr,
            TEXT("/Game/Horror/Rotunde/Blueprints/BP_Geist.BP_Geist_C"),nullptr,LOAD_NoWarn);
        Spirit=World.SpawnActorDeferred<AAsylumGhost>(DefaultSpirit ? DefaultSpirit : StaticClass(),Door,nullptr,nullptr,
            ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!Spirit) return;
        Spirit->bPresent=false;
        Spirit->FinishSpawning(Door);
    }
    Spirit->Entrance=Door;
    Spirit->Elevator=Lift;
    UE_LOG(LogTemp,Display,TEXT("Ward ghost class: %s"),*Spirit->GetClass()->GetName());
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
    // Hiding and temporarily safe explorers still have eyes in the ward.
    // The operator's remote monitor has no physical presence in the room.
    struct FObserver
    {
        APawn* Pawn;
        FVector Eye;
        FVector Forward;
        bool bAllowRear;
    };
    TArray<FObserver,TInlineAllocator<4>> Views;
    FCollisionQueryParams Path(SCENE_QUERY_STAT(WardApparitionFloor),false,this);
    for (auto It=GetWorld()->GetPlayerControllerIterator();It;++It)
    {
        APlayerController* PC=It->Get();
        if (!IsValid(PC)) continue;
        APawn* Pawn=PC->GetPawn();
        if (!IsValid(Pawn) || Pawn->ActorHasTag(TEXT("WardObserver"))) continue;
        FVector Eye;
        FRotator Look;
        PC->GetPlayerViewPoint(Eye,Look);
        // Use the tracked view locally. Remote XR tracking rotations are not
        // guaranteed to follow the pawn, so require physical cover in that case.
        const bool bTracked=IsValid(Pawn) && !Pawn->IsA<ACharacter>();
        if (bTracked && PC->GetViewTarget()==Pawn)
        {
            if (const auto* Camera=Pawn->FindComponentByClass<UCameraComponent>(); Camera && PC->IsLocalController())
            {
                Eye=Camera->GetComponentLocation();
                Look=Camera->GetComponentRotation();
            }
            if (Eye.Z<Pawn->GetActorLocation().Z+20.) Eye.Z=Pawn->GetActorLocation().Z+150.;
        }
        Views.Add({Pawn,Eye,Look.Vector().GetSafeNormal2D(),!bTracked || PC->IsLocalController()});
        if (IsValid(Pawn)) Path.AddIgnoredActor(Pawn);
    }
    FCollisionQueryParams Sight(Path);
    Sight.bTraceComplex=true;
    const APawn* Pending=StagedTarget.Get();
    const TOptional<FVector> PreviousTurn=StagedTurn;
    StagedTarget.Reset();
    StagedTurn.Reset();

    for (const FObserver& Target:Views)
    {
        APawn* P=Target.Pawn;
        if ((Pending && Pending!=P) || !IsValid(P) || P->ActorHasTag(TEXT("AsylumHidden")) || P->IsHidden()) continue;
        const FVector Here=P->GetActorLocation();
        const auto* Player=Players.Find(P);
        if (!Player || Player->SafeUntil>Now || !InWard(Here) ||
            FVector::DistSquared(Here,Entrance.GetLocation())<FMath::Square(710.)) continue;

        const double Floor=6.+400.*FMath::RoundToDouble((Here.Z-6.)/400.);
        const FVector Start(Here.X,Here.Y,Floor);
        auto Supported=[&](const FVector& Sample)
        {
            FHitResult Hit;
            return InWard(Sample) && GetWorld()->LineTraceSingleByChannel(Hit,Sample+FVector(0,0,20),
                Sample-FVector(0,0,18),ECC_Pawn,Path) && Hit.ImpactNormal.Z>.94 &&
                FMath::Abs(Hit.ImpactPoint.Z-Floor)<9.;
        };
        if (!Supported(Start)) continue;
        auto Clear=[&](const FVector& A,const FVector& B)
        {
            const FVector Body(0,0,99);
            return !GetWorld()->SweepTestByChannel(A+Body,B+Body,FQuat::Identity,ECC_Pawn,
                FCollisionShape::MakeCapsule(31.f,86.f),Path);
        };
        auto Walkable=[&](const FVector& A,const FVector& B)
        {
            const int32 Count=FMath::Max(1,FMath::CeilToInt32(FVector::Dist2D(A,B)/85.));
            for (int32 I=1;I<=Count;++I)
                if (!Supported(FMath::Lerp(A,B,double(I)/Count))) return false;
            return true;
        };
        auto Concealed=[&](const FVector& Site,bool bRequireCover)
        {
            for (const FObserver& View:Views)
            {
                const FVector Delta=Site-View.Eye;
                if (Delta.SizeSquared()<FMath::Square(675.) || (IsValid(View.Pawn) &&
                    FVector::DistSquared(Site,View.Pawn->GetActorLocation())<FMath::Square(675.))) return false;
                const FVector Dir=Delta.GetSafeNormal2D();
                // Only the rear arc counts as off screen. Keep a wide buffer
                // for head turns, wide FOVs and network delay.
                if ((!bRequireCover || View.Pawn!=P) && View.bAllowRear &&
                    FVector::DotProduct(View.Forward,Dir)<-.57) continue;
                // Check the whole silhouette, including the hem and shoulders.
                const FVector Across=FVector::CrossProduct(Dir,FVector::UpVector)*54.;
                for (double Z:{103.,185.,15.})
                    for (double Side:{0.,1.,-1.})
                        if (!GetWorld()->LineTraceTestByChannel(View.Eye,Site+Across*Side+FVector(0,0,Z),
                            ECC_Visibility,Sight)) return false;
            }
            return true;
        };
        auto Usable=[&](const FVector& Site,const TOptional<FVector>& Turn)
        {
            if (FMath::Abs(Site.Z-Floor)>1. || !InWard(Site) ||
                FVector::DistSquared2D(Site,Start)<FMath::Square(710.) ||
                FVector::DistSquared2D(Site,Start)>FMath::Square(1340.)) return false;
            // Cull blocked paths before spending traces on silhouettes and floor support.
            const FVector& First=Turn.IsSet()?Turn.GetValue():Site;
            return Clear(Start,First) && (!Turn.IsSet() || Clear(First,Site)) &&
                Concealed(Site,Turn.IsSet()) && Walkable(Start,First) &&
                (!Turn.IsSet() || Walkable(First,Site));
        };
        if (Pending)
        {
            // The clients have had time to receive the new root and patient
            // while hidden. A door may have closed or a player turned around.
            const FVector Site=GetActorLocation();
            if (!Stops.IsValidIndex(1) || !Usable(Site,PreviousTurn)) return false;
            Stops[1]=Start;
            SetPresent(true);
            if (PreviousTurn.IsSet()) Route.Add(PreviousTurn.GetValue());
            NextVariant=1-NextVariant;
            LastSeenAt=WakeAt=Now+WarningSeconds;
            Retreat=Now+FMath::Max(double(WarningSeconds)+1.,FMath::FRandRange(EncounterSeconds.X,EncounterSeconds.Y));
            UE_LOG(LogTemp,Display,TEXT("Ward ghost: manifested at %s (%s)"),*Site.ToString(),
                PreviousTurn.IsSet()?TEXT("behind cover"):TEXT("rear approach"));
            return true;
        }
        auto Stage=[&](const FVector& Site,TOptional<FVector> Turn)
        {
            if (!Usable(Site,Turn)) return false;
            const FVector Facing=(Turn.IsSet()?Turn.GetValue():Start)-Site;
            SetActorLocationAndRotation(Site,Facing.Rotation());
            InitializeGhost(NextVariant,{Site,Start});
            StagedTarget=P;
            StagedTurn=Turn;
            NextAppearance=Now+.24;
            return true;
        };

        // Approach from the far side of a real, open door. AWardProp's pivot
        // is the hinge, 51.5 cm from the middle of the opening (WardLayout).
        for (TActorIterator<AWardProp> It(GetWorld());It;++It)
        {
            if (It->Kind()!=EWardProp::Door || !It->IsActive()) continue;
            FVector Door=It->GetActorLocation()+It->GetActorRightVector()*51.5;
            if (FMath::Abs(Door.Z-Floor)>24. || FVector::DistSquared2D(Door,Start)>FMath::Square(1270.)) continue;
            Door.Z=Floor;
            FVector Out=It->GetActorForwardVector();
            if (FVector::DotProduct(Out,Start-Door)<0.) Out=-Out;
            if (Stage(Door-Out*158.,Door+Out*125.)) return true;
        }
        // Probe right-angle bends first, even when facing down a straight hall.
        const double Hand=FMath::RandBool()?1.:-1.;
        const double Axis=FMath::GridSnap(Target.Forward.Rotation().Yaw,90.);
        for (double A:{0.,90.,-90.,180.,45.,-45.,135.,-135.})
        {
            const FVector Dir=FRotator(0,Axis+A*Hand,0).Vector();
            const FVector Across=FVector::CrossProduct(Dir,FVector::UpVector)*Hand;
            for (double Range:{830.,1090.,680.})
            {
                const FVector Turn=Start+Dir*Range;
                for (double Side:{1.,-1.})
                    if (Stage(Turn+Across*Side*315.,Turn)) return true;
            }
        }
        if (!Target.bAllowRear) continue;
        for (double A:{180.,164.,-164.,142.,-142.,130.,-130.})
        {
            const FVector Dir=Target.Forward.RotateAngleAxis(A*Hand,FVector::UpVector);
            if (Stage(Start+Dir*FMath::FRandRange(780.,1170.),{})) return true;
        }
    }
    return false;
}

void AAsylumGhost::Dissipate(double Now)
{
    SetPresent(false);
    NextAppearance=Now+FMath::FRandRange(QuietSeconds.X,QuietSeconds.Y);
}
