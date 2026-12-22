#include "AsylumGhost.h"

#include "CollisionQueryParams.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PawnMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Net/UnrealNetwork.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"

namespace AsylumGhost
{
    const FName HiddenTag(TEXT("AsylumHidden"));
    constexpr double GracePeriod = 8.0;

    // Ghosts fly past other pawns and loose physics props, but respect the same
    // walls, door leaves and invisible passage blockers as the player capsule.
    const FCollisionResponseParams& BodyResponses()
    {
        static const FCollisionResponseParams Responses = []()
        {
            FCollisionResponseParams Result;
            Result.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
            Result.CollisionResponse.SetResponse(ECC_PhysicsBody, ECR_Ignore);
            return Result;
        }();
        return Responses;
    }
}

AAsylumGhost::AAsylumGhost()
{
    Variants.SetNum(2);
    PrimaryActorTick.bCanEverTick = true;
    bReplicates = true;
    SetReplicateMovement(true);
    SetNetUpdateFrequency(30.f);
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Feet")));

    Apparition = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Apparition"));
    Apparition->SetupAttachment(GetRootComponent());
    Apparition->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Apparition->SetGenerateOverlapEvents(false);
    Apparition->SetCastShadow(false);
    Apparition->SetCanEverAffectNavigation(false);

    Patient = CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("Patient"));
    Patient->SetupAttachment(Apparition);
    Patient->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Patient->SetGenerateOverlapEvents(false);
    Patient->SetCastShadow(false);
    Patient->SetCanEverAffectNavigation(false);
    Patient->SetBoundsScale(1.7f);

    Aura = CreateDefaultSubobject<UPointLightComponent>(TEXT("Aura"));
    Aura->SetupAttachment(Apparition);
    Aura->SetRelativeLocation(FVector(61, 0, 110));
    Aura->SetCastShadows(false);
    Aura->SetAttenuationRadius(132.f);
    Aura->SetIntensityUnits(ELightUnits::Candelas);

    Whisper = CreateDefaultSubobject<UAudioComponent>(TEXT("Whisper"));
    Whisper->SetupAttachment(Apparition);
    Whisper->SetRelativeLocation(FVector(0, 0, 160));
    Whisper->SetAutoActivate(false);
    FSoundAttenuationSettings Falloff;
    Falloff.bAttenuate = true;
    Falloff.bSpatialize = true;
    Falloff.AttenuationShapeExtents = FVector(170, 0, 0);
    Falloff.FalloffDistance = 1530.f;
    Whisper->AdjustAttenuation(Falloff);
}

void AAsylumGhost::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AAsylumGhost, GhostType);
    DOREPLIFETIME(AAsylumGhost, bHunting);
    DOREPLIFETIME(AAsylumGhost, bPresent);
}

void AAsylumGhost::SetPresent(bool bShow)
{
    if (!HasAuthority()) return;
    StagedTarget.Reset();
    StagedTurn.Reset();
    const bool bPresenceChanged=bPresent!=bShow;
    bPresent = bShow;
    bHunting = false;
    PursuedPlayer.Reset();
    NextSense = 0;
    SearchUntil = 0;
    PickStop(GetWorld()->GetTimeSeconds());
    OnRep_Present();
    ForceNetUpdate();
    if (HasActorBegunPlay())
    {
        ReportHunt();
        if (bPresenceChanged) OnGhostPresenceChanged(bPresent,GhostType);
    }
}

void AAsylumGhost::ReportHunt()
{
    // SensePlayers tests several pawns and can end an encounter in the same pass.
    // Report only the final transition, once, on the authoritative instance.
    if (bReportedHunt==bHunting) return;
    bReportedHunt=bHunting;
    OnGhostHuntChanged(bHunting);
}

void AAsylumGhost::OnRep_Present()
{
    // The presence, variant and replicated transform notifications can arrive in
    // any order. Keep the rig hidden until the first local pose is evaluated.
    bPendingPose=bPresent && bRotunde && GetNetMode()!=NM_DedicatedServer;
    Apparition->SetVisibility(bPresent && !bPendingPose,true);
    if (!bPresent && Whisper->IsPlaying()) Whisper->FadeOut(.42f,0.f);
    else if (bRotunde)
    {
        PoseAge=AttackWeight=TravelWeight=0.f;
        LastPosition=GetActorLocation();

    }
    bWasHunting = false;
}

void AAsylumGhost::BeginPlay()
{
    Super::BeginPlay();
    InitPatients();
    if (GetNetMode() != NM_DedicatedServer)
    {
        ApproachSounds.RemoveAll([](const TObjectPtr<USoundWave>& Sound){ return !Sound; });
        if (bRotunde && ApproachSounds.IsEmpty())
        {
            for (const TCHAR* Name : {TEXT("S_Naehe01"),TEXT("S_Naehe02")})
            {
                const FString Path=FString::Printf(TEXT("/Game/Horror/Rotunde/Audio/%s.%s"),Name,Name);
                if (auto* Wave=LoadObject<USoundWave>(nullptr,*Path)) ApproachSounds.Add(Wave);
            }
        }
        else if (!bRotunde) Whisper->SetSound(LoadObject<USoundWave>(nullptr,TEXT("/Game/Horror/Audio/S_Whisper.S_Whisper")));
    }
    UpdateAppearance();
    OnRep_Present();
}

void AAsylumGhost::InitializeGhost(int32 Variant, const TArray<FVector>& PatrolPoints)
{
    if (!HasAuthority()) return;

    GhostType = Variant == 0 ? 0 : 1;
    Stops = PatrolPoints;
    for (FVector& Stop : Stops) Stop.Z = GetActorLocation().Z;
    UpdateAppearance();
    PickStop(GetWorld()->GetTimeSeconds());
    ForceNetUpdate();
}

void AAsylumGhost::UpdateAppearance()
{
    if (GetNetMode() == NM_DedicatedServer) return;

    if (bRotunde && BindPatient())
    {
        Apparition->SetStaticMesh(nullptr);
        Aura->SetLightColor(AuraTint);
        return;
    }
    const TCHAR* Path = GhostType == 0
        ? TEXT("/Game/Horror/Ghosts/SM_Wraith.SM_Wraith")
        : TEXT("/Game/Horror/Ghosts/SM_Mourner.SM_Mourner");
    Apparition->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Path));
    Aura->SetLightColor(FLinearColor(.83f,.88f,.95f));
}

void AAsylumGhost::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    const double Now = GetWorld()->GetTimeSeconds();
    if (bRotunde && HasAuthority() && !bPreview && bAutoSpawn)
    {
        if (!bPresent && Now>=NextAppearance && !TryManifest(Now)) NextAppearance=Now+2.5;
        if (bPresent && (Now>=Retreat || (Now>WakeAt+8. && Now-LastSeenAt>5.))) Dissipate(Now);
    }
    if (!bPresent)
    {
        // Capture each player's real starting point before a delayed manifestation.
        if (HasAuthority() && Now >= NextSense)
        {
            for (auto It=GetWorld()->GetPlayerControllerIterator(); It; ++It)
                if (auto* PC = It->Get())
                    if (APawn* Pawn = PC->GetPawn(); IsValid(Pawn) && !Pawn->ActorHasTag(TEXT("WardObserver")) && !Players.Contains(Pawn))
                        Players.Add(Pawn,FPlayerMemory{Pawn->GetActorTransform(), Now + AsylumGhost::GracePeriod});
            NextSense = Now + .45;
        }
        return;
    }
    if (bPreview) bHunting=PoseAge>=1.4f;
    else if (HasAuthority() && (!bRotunde || Now>=WakeAt))
    {
        if (Now >= NextSense)
        {
            SensePlayers(Now);
            ReportHunt();
            NextSense = Now + 0.10;
        }
        if (!bPresent) return;
        if (bRotunde && bHunting) LastSeenAt=Now;
        MoveGhost(DeltaSeconds, Now);
    }
    else if (HasAuthority() && bAutoSpawn)
    {
        // Walk out from cover during the warning. No sensing or catches yet.
        MoveGhost(DeltaSeconds, Now);
    }

    if (GetNetMode() != NM_DedicatedServer)
    {
        if (bPendingPose)
        {
            LastPosition=GetActorLocation();
            if (!BindPose.IsEmpty())
            {
                PosePatient(0.f);
                Patient->RefreshBoneTransforms();
            }
            Apparition->SetVisibility(true,true);
            bPendingPose=false;
            // Keep the original direction and natural tail when pursuit begins.
            if (ApproachVolume>0.f && !ApproachSounds.IsEmpty())
            {
                Whisper->SetSound(ApproachSounds[GhostType%ApproachSounds.Num()]);
                Whisper->SetPitchMultiplier(FMath::FRandRange(.92f,1.02f));
                Whisper->FadeIn(.32f,ApproachVolume);
                UE_LOG(LogTemp,Display,TEXT("Ward ghost: approach %s"),*ApproachSounds[GhostType%ApproachSounds.Num()]->GetName());
            }
        }
        if (!bRotunde && bHunting && !bWasHunting && Now >= NextWhisper)
        {
            Whisper->Play();
            NextWhisper = Now + 7.;
        }
        bWasHunting = bHunting;
        if (bRotunde && !BindPose.IsEmpty())
        {
            PosePatient(DeltaSeconds);
            return;
        }
        const float Phase = Now * (GhostType == 0 ? 2.4 : 1.65) + GhostType;
        Apparition->SetRelativeLocation(FVector(0, 0, 2.5 + 2.1 * FMath::Sin(Phase)));
        Apparition->SetRelativeRotation(FRotator(bHunting ? -4. : -1., 0, 1.15 * FMath::Sin(Phase * .76)));
        Aura->SetIntensity((bHunting ? .095f : .06f) + .015f * FMath::Sin(Phase));
    }
}

void AAsylumGhost::SensePlayers(double Now)
{
    const FVector Here = GetActorLocation();
    const FVector Eyes = Here + FVector(0, 0, 151);
    const FCollisionQueryParams Query(SCENE_QUERY_STAT(AsylumGhostSight), false, this);
    double Closest = TNumericLimits<double>::Max();
    bHunting = false;

    for (auto It = Players.CreateIterator(); It; ++It)
    {
        if (!It.Key().IsValid()) It.RemoveCurrent();
    }
    for (auto It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
    {
        APlayerController* PC = It->Get();
        APawn* Player = PC ? PC->GetPawn() : nullptr;
        if (!IsValid(Player) || Player->ActorHasTag(TEXT("WardObserver"))) continue;
        FPlayerMemory* Info = Players.Find(Player);
        if (!Info)
        {
            Players.Add(Player, FPlayerMemory{Player->GetActorTransform(), Now + AsylumGhost::GracePeriod});
            continue;
        }
        if (Now < Info->SafeUntil || Player->ActorHasTag(AsylumGhost::HiddenTag)) continue;

        if (bRotunde && !InWard(Player->GetActorLocation())) continue;
        FVector View = Player->GetPawnViewLocation();
        // Tracking-origin VR pawns can report their feet instead of their camera.
        if (View.Z < Here.Z + 30 && View.Z >= Here.Z - 30) View.Z = Eyes.Z;
        if (FMath::Abs(View.Z - Eyes.Z) > 160) continue;
        const double Distance = FVector::Dist2D(Here, View);
        const bool bSprinting = Player->GetVelocity().SizeSquared2D() > FMath::Square(405.);
        const double SightRange = ((GhostType == 0 ? 1350. : 1550.) + (bSprinting ? 450. : 0.))*DetectionScale;
        if (Distance >= Closest || Distance > SightRange) continue;
        if (!bSprinting && Distance > 420. && Now >= SearchUntil
            && FVector::DotProduct(GetActorForwardVector(), (View - Here).GetSafeNormal2D()) < -0.15) continue;

        FCollisionQueryParams Sight(Query);
        Sight.AddIgnoredActor(Player);
        if (GetWorld()->LineTraceTestByChannel(Eyes, View, ECC_Visibility, Sight, AsylumGhost::BodyResponses())
            || GetWorld()->LineTraceTestByChannel(Eyes, View, ECC_Pawn, Sight, AsylumGhost::BodyResponses())) continue;

        if (Distance < CatchDistance && CanMove(Here, FVector(View.X, View.Y, Here.Z)))
        {
            CatchPlayer(*PC, *Player, Now);
            return;
        }
        Closest = Distance;
        bHunting = true;
        PursuedPlayer = Player;
        Goal = FVector(View.X, View.Y, Here.Z);
        SearchUntil = Now + (GhostType == 0 ? 4.5 : 6.);
    }

    // On sight loss keep the last known position; never follow a hidden pawn.
    if (!bHunting && Now >= SearchUntil && (SearchUntil > 0 || Now >= NextStop || FVector::Dist2D(Here, Goal) < 40))
    {
        PickStop(Now);
    }
}

void AAsylumGhost::CatchPlayer(APlayerController& Controller, APawn& Player, double Now)
{
    FTransform Start = Players.FindChecked(&Player).Start;
    if (bRotunde)
    {
        Start.SetRotation(Entrance.GetRotation());
        Start.SetLocation(Entrance.TransformPosition(FVector(280,0,Player.IsA<ACharacter>()?103.:3.)));
    }
    if (UPawnMovementComponent* Move = Player.GetMovementComponent()) Move->StopMovementImmediately();
    bool bReturned = Player.TeleportTo(Start.GetLocation(), Start.Rotator());
    // Another co-op player may be standing on the original spawn point.
    for (int32 Side = 0; !bReturned && Side < 4; ++Side)
    {
        const FVector Nearby = Start.GetLocation() + FRotator(0, Side * 90., 0).Vector() * 100.;
        FHitResult Floor;
        const FCollisionQueryParams Query(SCENE_QUERY_STAT(AsylumGhostReturn), false, &Player);
        if (GetWorld()->LineTraceSingleByChannel(Floor, Nearby + FVector(0, 0, 25), Nearby - FVector(0, 0, 150),
            ECC_Pawn, Query, AsylumGhost::BodyResponses()) && Floor.ImpactNormal.Z > 0.7)
        {
            bReturned = Player.TeleportTo(Nearby, Start.Rotator());
        }
    }
    if (bReturned)
    {
        Controller.ClientSetLocation(Player.GetActorLocation(), Start.Rotator());
        Player.ForceNetUpdate();
    }
    Controller.ClientSetCameraFade(true, FColor(48, 0, 3), FVector2D(1, 0), 1.65f, true);
    OnGhostCaught(&Player);
    if (bRotunde) Dissipate(Now);
    else Controller.ClientMessage(TEXT("Erwischt! Du hast 8 Sekunden Vorsprung."), NAME_None, 3.f);
    for (TActorIterator<AAsylumGhost> It(GetWorld()); It; ++It)
    {
        if (FPlayerMemory* Info = It->Players.Find(&Player)) Info->SafeUntil = Now + AsylumGhost::GracePeriod;
        if (*It == this || It->PursuedPlayer.Get() == &Player)
        {
            It->bHunting = false;
            It->PickStop(Now);
        }
    }
}

void AAsylumGhost::PickStop(double Now)
{
    PursuedPlayer.Reset();
    SearchUntil = 0;
    NextStop = Now + 12.;
    Route.Reset();
    NextPlan = 0;
    if (Stops.IsEmpty())
    {
        Goal = GetActorLocation() + FRotator(0, FMath::FRandRange(-180.f, 180.f), 0).Vector() * 450.;
        return;
    }
    StopIndex = (StopIndex + 1) % Stops.Num();
    if (Stops.Num() > 1 && FVector::DistSquared2D(Stops[StopIndex], GetActorLocation()) < 1600.)
    {
        StopIndex = (StopIndex + 1) % Stops.Num();
    }
    Goal = Stops[StopIndex];
    NextStop += FVector::Distance(GetActorLocation(), Goal) / (bRotunde ? ApproachSpeed : 138.f);
}

bool AAsylumGhost::CanMove(const FVector& From, const FVector& To) const
{
    const FVector Offset(0, 0, 100);
    const FCollisionQueryParams Query(SCENE_QUERY_STAT(AsylumGhostBody), false, this);
    return !GetWorld()->SweepTestByChannel(From + Offset, To + Offset, FQuat::Identity, ECC_Pawn,
        FCollisionShape::MakeCapsule(21.f, 75.f), Query, AsylumGhost::BodyResponses());
}

void AAsylumGhost::PlanDetour(const FVector& Start)
{
    // Bounded local best-first search for the flat asylum floor. The frontier
    // advances towards the goal, but can turn away from it to get around a corner.
    constexpr double Step = 44.;
    struct FNode { FIntPoint Cell; int32 Parent; double Cost; };
    struct FVisit { int32 Index; double Score; };
    TArray<FNode> Nodes;
    TArray<FVisit> Open;
    TSet<FIntPoint> Visited;
    auto Position = [&Start](FIntPoint Cell) { return Start + FVector(Cell.X * Step, Cell.Y * Step, 0); };
    auto Compare = [](const FVisit& A, const FVisit& B) { return A.Score < B.Score; };
    Nodes.Add({FIntPoint::ZeroValue, INDEX_NONE, 0});
    Open.Add({0, 0});
    Visited.Add(FIntPoint::ZeroValue);
    double Best = FVector::DistSquared2D(Start, Goal);
    int32 End = 0;
    const FIntPoint Neighbors[] = { {1, 0}, {-1, 0}, {0, 1}, {0, -1} };
    for (int32 Budget = 96; Budget > 0 && !Open.IsEmpty(); --Budget)
    {
        FVisit Visit;
        Open.HeapPop(Visit, Compare, EAllowShrinking::No);
        const FNode Current = Nodes[Visit.Index];
        const FVector Point = Position(Current.Cell);
        const double Distance = FVector::DistSquared2D(Point, Goal);
        if (Distance < Best)
        {
            Best = Distance;
            End = Visit.Index;
        }
        if (Visit.Index > 0 && CanMove(Point, Goal))
        {
            End = Visit.Index;
            break;
        }
        for (const FIntPoint& Offset : Neighbors)
        {
            const FIntPoint Cell = Current.Cell + Offset;
            if (Visited.Contains(Cell)) continue;
            const FVector Next = Position(Cell);
            if (!CanMove(Point, Next)) continue;
            Visited.Add(Cell);
            const double Cost = Current.Cost + Step;
            const int32 Index = Nodes.Add({Cell, Visit.Index, Cost});
            Open.HeapPush(FVisit{Index, Cost + 1.3 * FVector::Dist2D(Next, Goal)}, Compare);
        }
    }
    Route.Reset();
    while (End > 0)
    {
        Route.Add(Position(Nodes[End].Cell));
        End = Nodes[End].Parent;
    }
}

void AAsylumGhost::MoveGhost(float DeltaSeconds, double Now)
{
    const FVector Here = GetActorLocation();
    if (FVector::DistSquared2D(Here, Goal) < 100.)
    {
        if (Now < SearchUntil) AddActorWorldRotation(FRotator(0, 60.f * DeltaSeconds, 0));
        return;
    }
    // Follow the checked bend until we emerge, even if a diagonal shortcut
    // through the jamb would already fit the narrow chase capsule.
    if (bAutoSpawn && Now<WakeAt && !Route.IsEmpty())
    {
        if (FVector::DistSquared2D(Here, Route.Last()) < 25.) Route.Pop(EAllowShrinking::No);
    }
    else if (CanMove(Here, Goal))
    {
        Route.Reset();
    }
    else
    {
        while (!Route.IsEmpty() && FVector::DistSquared2D(Here, Route.Last()) < 25.) Route.Pop(EAllowShrinking::No);
        if (Route.IsEmpty() && Now >= NextPlan)
        {
            PlanDetour(Here);
            NextPlan = Now + 0.65;
        }
        if (Route.IsEmpty()) return;
    }

    const FVector Waypoint = Route.IsEmpty() ? Goal : Route.Last();
    float Speed;
    if (bRotunde && bHunting)
    {
        // Keep the lunge, but sustain pursuit between pulses after the warning.
        const double Age=Now-WakeAt;
        const double Pulse=FMath::Square(.5+.5*FMath::Sin(4.4*Age+1.));
        const float Peak=GhostType==0 ? WraithSpeed : MournerSpeed;
        Speed=Peak*float((.82+.18*Pulse)*FMath::Clamp(Age/.39,.1,1.));
    }
    else if (bHunting) Speed=GhostType==0 ? 430.f : 391.f;
    else if (Now<SearchUntil) Speed=bRotunde ? 290.f : 230.f;
    else Speed=bRotunde ? ApproachSpeed : 138.f;
    const FVector Next = FMath::VInterpConstantTo(Here, Waypoint, DeltaSeconds, Speed);
    if (bRotunde)
    {
        const FCollisionQueryParams FloorCheck(SCENE_QUERY_STAT(GhostSupport),false,this);
        if (!InWard(Next) || !GetWorld()->LineTraceTestByChannel(Next+FVector(0,0,15),
            Next-FVector(0,0,21),ECC_Pawn,FloorCheck,AsylumGhost::BodyResponses()))
        {
            Route.Reset();
            return;
        }
    }
    if (!CanMove(Here, Next))
    {
        Route.Reset();
        return;
    }
    const FRotator Facing = FMath::RInterpTo(GetActorRotation(), (Waypoint - Here).Rotation(), DeltaSeconds, 9.f);
    SetActorLocationAndRotation(Next, Facing);
}
