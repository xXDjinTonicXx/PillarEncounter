#include "VessStory.h"
#include "AsylumGhost.h"
#include "WardInteraction.h"
#include "WardLift.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/PointLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "MotionControllerComponent.h"
#include "Sound/SoundWave.h"

namespace
{
constexpr double ShakeTime=2.4;
constexpr double FireTime=4.;
void Visible(AActor* Item,bool Show,bool Solid=false)
{
    if (!Item) return;
    Item->SetActorHiddenInGame(!Show);
    Item->SetActorEnableCollision(Show && Solid);
    if (auto* L=Cast<APointLight>(Item)) L->GetLightComponent()->SetVisibility(Show);
}
void StorySound(UWorld* W,const TCHAR* Cue,float Volume=.7f)
{
    if (W->GetNetMode()==NM_DedicatedServer) return;
    const FString Path=FString::Printf(TEXT("/Game/Horror/%s"),Cue);
    if (USoundWave* Audio=LoadObject<USoundWave>(nullptr,*Path))
        UGameplayStatics::PlaySound2D(W,Audio,Volume);
}
bool ClearRay(UWorld* World,AActor* Ignore,FVector Start,FVector End)
{
    return !World->LineTraceTestByChannel(Start,End,ECC_Visibility,
        FCollisionQueryParams(SCENE_QUERY_STAT(StoryReach),false,Ignore));
}
}

bool UVessTremor::ModifyCamera(float DeltaTime,FMinimalViewInfo& InOutPOV)
{
    const double T=GetWorld()->GetTimeSeconds()-Started;
    if (T>=ShakeTime || T<0.) return false;
    const double Amp=FMath::Square(1.-T/ShakeTime);
    InOutPOV.Location.Z+=Amp*(3.4*FMath::Sin(48.*T)+1.2*FMath::Sin(83.*T));
    InOutPOV.Rotation.Roll+=Amp*1.6*FMath::Sin(27.*T);
    InOutPOV.Rotation.Pitch+=Amp*.72*FMath::Sin(51.*T);
    return false;
}

AVessStory::AVessStory()
{
    bReplicates=true;
    bAlwaysRelevant=true;
    PrimaryActorTick.bCanEverTick=true;
    PrimaryActorTick.TickGroup=TG_PostUpdateWork;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("StoryOrigin")));
}

AVessStory* AVessStory::Find(UWorld* World)
{
    for (TActorIterator<AVessStory> It(World);It;++It) return *It;
    return nullptr;
}

void AVessStory::Start(UWorld& World)
{
#if WITH_EDITOR
    // Keep the existing independent architecture + elevator QA available.
    if (FParse::Param(FCommandLine::Get(),TEXT("RotundeTest")))
    {
        for (TActorIterator<AActor> It(&World);It;++It)
            if (It->ActorHasTag("AfterVess") || It->ActorHasTag("WardBarrier") ||
                It->ActorHasTag("BookFire") || It->ActorHasTag("BookWords") || It->ActorHasTag("BookAsh"))
                Visible(*It,false);
        return;
    }
#endif
    World.SpawnActor<AVessStory>();
}

void AVessStory::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AVessStory,Phase);
    DOREPLIFETIME(AVessStory,Since);
    DOREPLIFETIME(AVessStory,Holder);
    DOREPLIFETIME(AVessStory,ToyAt);
    DOREPLIFETIME(AVessStory,bAirborne);
}

AActor* AVessStory::Point(FName Key) const
{
    return Points.FindRef(Key).Get();
}

double AVessStory::Now() const
{
    const auto* GS=GetWorld()->GetGameState();
    return GS ? GS->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
}

void AVessStory::BeginPlay()
{
    Super::BeginPlay();
    static const FName Keys[]={"RagDoll","DollRoom","WardBarrier","NurseWords","LastWords","OfficeLock",
        "VessBook","RotundeGatePivot","DawnArrival","BookAsh","BookWords","HelpUs","DollWords","LetterSign","FireGlow"};
    for (TActorIterator<AActor> It(GetWorld());It;++It)
    {
        if (auto* Cab=Cast<AWardLift>(*It)) Lift=Cab;
        if (It->ActorHasTag("BookFire")) Flames.Add(*It);
        if (It->ActorHasTag("AfterVess")) Exterior.Add(*It);
        if (!It->Tags.IsEmpty())
            for (FName K:Keys) if (It->ActorHasTag(K)) Points.Add(K,*It);
    }
    for (FName K:Keys)
        if (!Point(K)) { UE_LOG(LogTemp,Error,TEXT("Vess: missing %s"),*K.ToString()); return; }
    LoadScore();
    Ready=true;
    Barrier=Point("WardBarrier")->GetActorTransform();
    BookScale=Point("VessBook")->GetActorScale3D();
    Home=Point("RagDoll")->GetActorLocation();
    if (HasAuthority()) { ToyAt=Home; Since=Now(); }
    Reveal(FMath::Max(0.,Now()-Since));
    UE_LOG(LogTemp,Display,TEXT("Vess: %d anchors, %d scenery parts, %d flames"),Points.Num(),Exterior.Num(),Flames.Num());
}

bool AVessStory::Locked(const AWardProp* Item) const
{
    if (!Ready) return true;
    if (Item->Kind()==EWardProp::Generator) return Phase!=EVessStage::Power;
    if (Item->Kind()==EWardProp::Lift) return Phase!=EVessStage::Lift;
    return Phase<EVessStage::Office && Item->Kind()==EWardProp::Door &&
        FVector::Dist(Item->GetActorLocation(),Point("OfficeLock")->GetActorLocation())<70.;
}

void AVessStory::Advance(EVessStage Next)
{
    if (!HasAuthority() || int(Next)!=int(Phase)+1) return;
    Phase=Next;
    Since=Now();
    Reading.Empty();
    ForceNetUpdate();
    Reveal(0.f);
    UE_LOG(LogTemp,Display,TEXT("Vess: %s"),*UEnum::GetValueAsString(Phase));
    if (Phase==EVessStage::Released) AAsylumGhost::StopRotunde(*GetWorld());
}

void AVessStory::Powered() { Advance(EVessStage::Letter); }
void AVessStory::BackFromLift() { Advance(EVessStage::Office); }
FVector AVessStory::ForestOffset() const
{
    return Point("DawnArrival")->GetActorLocation()-Point("RotundeGatePivot")->GetActorLocation();
}

void AVessStory::Escape() { Advance(EVessStage::Outside); }

void AVessStory::Reveal(float Age)
{
    const bool Free=AtExit();
    Visible(Point("HelpUs"),Phase<EVessStage::Office);
    Visible(Point("BookWords"),Phase==EVessStage::Office);
    Visible(Point("DollWords"),Phase==EVessStage::Doll);
    Visible(Point("NurseWords"),Phase<EVessStage::Letter);
    Visible(Point("LastWords"),Phase>=EVessStage::Letter && !Free);
    Visible(Point("LetterSign"),Phase==EVessStage::Letter);
    Visible(Point("WardBarrier"),Phase<=EVessStage::Tremor,Phase==EVessStage::Doll);
    Visible(Point("VessBook"),!Free);
    Visible(Point("BookAsh"),Free);
    const bool Burning=Phase==EVessStage::Fire;
    if (Burning)
        Point("VessBook")->GetRootComponent()->SetMobility(EComponentMobility::Movable);
    for (auto Flame:Flames) Visible(Flame.Get(),Burning);
    Visible(Point("FireGlow"),Burning);
    if (Free || Shown==static_cast<EVessStage>(255))
        for (auto Weak:Exterior)
            if (AActor* A=Weak.Get())
                Visible(A,Free,A->ActorHasTag("DawnGround") || A->ActorHasTag("DawnArrival"));
    for (TActorIterator<AActor> It(GetWorld());It;++It)
    {
        if (!It->ActorHasTag("WardHallCopy")) continue;
        Visible(*It,!Free,true);
        TInlineComponentArray<UStaticMeshComponent*> Mirror(*It);
        for (auto* C:Mirror)
        {
            if (C->ComponentHasTag("HelpUs")) C->SetVisibility(Phase<EVessStage::Office);
            if (C->ComponentHasTag("BookWords")) C->SetVisibility(Phase==EVessStage::Office);
            if (C->ComponentHasTag("WardBarrier")) C->SetVisibility(Phase==EVessStage::Doll);
        }
    }
    Shown=Phase;
    // Do not play old effects when joining a running session.
    if (Age>.95f) return;
    switch (Phase)
    {
        case EVessStage::Tremor: FadeScore(1.05f); break;
        case EVessStage::Fire: FadeScore(2.4f); break;
        default: break;
    }
    if (Phase==EVessStage::Tremor)
    {
        StorySound(GetWorld(),TEXT("Rotunde/Audio/S_Quake.S_Quake"),.58f);
        if (auto* PC=GetWorld()->GetFirstPlayerController(); PC && PC->IsLocalController())
        {
            if (PC->PlayerCameraManager && Cast<ACharacter>(PC->GetPawn()))
            {
                auto* Mod=Cast<UVessTremor>(PC->PlayerCameraManager->AddNewCameraModifier(UVessTremor::StaticClass()));
                if (Mod) Mod->Started=GetWorld()->GetTimeSeconds();
            }
            else PC->PlayDynamicForceFeedback(.56f,1.3f,true,true,true,true,EDynamicForceFeedbackAction::Start);
        }
    }
    if (Phase==EVessStage::Fire) StorySound(GetWorld(),TEXT("Rotunde/Audio/S_Burn.S_Burn"),.90f);
    if (Phase==EVessStage::Power) StorySound(GetWorld(),TEXT("Audio/S_Whisper.S_Whisper"),.47f);
    if (Phase==EVessStage::Lift) StorySound(GetWorld(),TEXT("Rotunde/Audio/S_LiftDing.S_LiftDing"));
    if (Phase==EVessStage::Released) StorySound(GetWorld(),TEXT("Audio/S_Release.S_Release"));

}

bool AVessStory::LookingAtWords(APlayerController* PC,const AActor* Words) const
{
    if (!PC || !PC->GetPawn() || PC->GetPawn()->IsHidden() || !Words || Words->IsHidden()) return false;
    FVector Eyes;
    FRotator Look;
    PC->GetPlayerViewPoint(Eyes,Look);
    const FVector Ink=Words->GetActorLocation();
    const FVector Delta=Ink-Eyes;
    return Delta.SizeSquared()<=FMath::Square(475.) && Delta.GetSafeNormal().Dot(Look.Vector())>=.897 &&
        ClearRay(GetWorld(),PC->GetPawn(),Eyes,Ink);
}

void AVessStory::CheckReading()
{
    const AActor* Words=Point(Phase==EVessStage::Nurse ? "NurseWords":"LastWords");
    for (auto It=GetWorld()->GetPlayerControllerIterator();It;++It)
    {
        APlayerController* PC=It->Get();
        if (!LookingAtWords(PC,Words))
        {
            Reading.Remove(PC);
            continue;
        }
        const double StartTime=Reading.FindOrAdd(PC,Now());
        if (Now()-StartTime>1.05)
        {
            Advance(Phase==EVessStage::Nurse ? EVessStage::Power : EVessStage::Lift);
            return;
        }
    }
}

bool AVessStory::TryAction(APlayerController* PC,FVector Origin,FVector Aim,bool bOtherTarget,bool bExecute)
{
    if (!Ready || !PC || !PC->GetPawn() || PC->GetPawn()->IsHidden()) return false;
    APawn* P=PC->GetPawn();
    FVector Eyes;
    FRotator Look;
    PC->GetPlayerViewPoint(Eyes,Look);
    if (!Cast<ACharacter>(P) && Eyes.Z<P->GetActorLocation().Z+20.) Eyes.Z+=145.;
    if (Origin.ContainsNaN() || Aim.ContainsNaN() || FVector::Dist(Eyes,Origin)>124. ||
        !ClearRay(GetWorld(),P,Eyes,Origin)) return false;
    Aim=Aim.GetSafeNormal();
    auto Reach=[&](FVector At)
    {
        const FVector Delta=At-Origin;
        return Delta.Size()<=226. && FVector::Dist(At,Eyes)<301. &&
            (Delta.Size()<39. || Delta.GetSafeNormal().Dot(Aim)>.966) &&
            ClearRay(GetWorld(),P,Origin,At);
    };
    if (Phase==EVessStage::Office && Reach(Point("VessBook")->GetActorLocation()+FVector(0,0,9)))
    {
        if (bExecute) Advance(EVessStage::Fire);
        return true;
    }
    if (Phase!=EVessStage::Doll || bAirborne) return false;
    if (!Holder && Reach(ToyAt+FVector(0,0,19)))
    {
        if (bExecute) { Holder=P; ForceNetUpdate(); }
        return true;
    }
    if (Holder!=P || bOtherTarget || Aim.IsNearlyZero()) return false;
    if (bExecute)
    {
        Holder=nullptr;
        ToyAt=Origin;
        ThrowVelocity=Aim*482.+FVector(0,0,86);
        bAirborne=true;
        ThrownAt=Now();
        UpdateDoll(.074f); // clear the near clip plane with collision enabled
        ForceNetUpdate();
    }
    return true;
}

void AVessStory::UpdateDoll(float DeltaSeconds)
{
    AActor* Toy=Point("RagDoll");
    if (Holder && Holder->IsPlayerControlled())
    {
        if (auto* PC=Cast<APlayerController>(Holder->GetController()))
        {
            FVector Eye;
            FRotator View;
            PC->GetPlayerViewPoint(Eye,View);
            if (!Cast<ACharacter>(Holder))
            {
                TInlineComponentArray<UMotionControllerComponent*> Hands(Holder.Get());
                for (auto* Hand:Hands)
                    if ((Hand->MotionSource=="LeftGrip" || Hand->MotionSource=="Left") && Hand->IsTracked())
                    {
                        Toy->SetActorLocationAndRotation(Hand->GetComponentLocation()+FVector(0,0,-12),
                            FRotator(0,View.Yaw-88,9));
                        Toy->SetActorScale3D(FVector(.76));
                        return;
                    }
            }
            const FVector Offset=View.RotateVector(FVector(53,-26,-35));
            Toy->SetActorLocationAndRotation(Eye+Offset,FRotator(View.Pitch,View.Yaw-73,12));
            Toy->SetActorScale3D(FVector(.69));
            return;
        }
    }
    if (HasAuthority() && bAirborne)
    {
        // Sweep every step. The doll cannot score through closed doors, floors or bars.
        for (float Left=FMath::Min(.15f,DeltaSeconds);Left>0.f && bAirborne;)
        {
            const float Dt=FMath::Min(Left,.016f);
            Left-=Dt;
            ThrowVelocity.Z-=980.*Dt;
            const FVector End=ToyAt+ThrowVelocity*Dt;
            FHitResult Hit;
            FCollisionQueryParams Query(SCENE_QUERY_STAT(ThrowToy),false,Toy);
            FCollisionResponseParams Responses;
            Responses.CollisionResponse.SetResponse(ECC_Pawn,ECR_Ignore);
            if (GetWorld()->SweepSingleByChannel(Hit,ToyAt,End,FQuat::Identity,ECC_WorldStatic,
                FCollisionShape::MakeSphere(10.f),Query,Responses))
            {
                ToyAt=Hit.Location+Hit.Normal*1.5;
                if (Hit.bStartPenetrating) { ToyAt=Home; bAirborne=false; break; }
                if (Hit.Normal.Z>.62)
                {
                    bAirborne=false;
                    AActor* Room=Point("DollRoom");
                    const FVector InRoom=Room->GetActorTransform().InverseTransformPosition(ToyAt);
                    if (FMath::Abs(InRoom.X)<196. && FMath::Abs(InRoom.Y)<216. &&
                        InRoom.Z>0. && InRoom.Z<153.)
                        Advance(EVessStage::Tremor);
                    ForceNetUpdate();
                }
                else ThrowVelocity=ThrowVelocity.MirrorByVector(Hit.Normal)*.39;
            }
            else ToyAt=End;
        }
        // A missed throw into inaccessible scenery must not end the run.
        if (Now()-ThrownAt>3.5 || ToyAt.Z< -65.) { ToyAt=Home; bAirborne=false; }
    }
    if (HasAuthority() && !Holder && !bAirborne && !ToyAt.Equals(Home) &&
        Phase==EVessStage::Doll && Now()-ThrownAt>24.) ToyAt=Home;
    Toy->SetActorLocationAndRotation(ToyAt,FRotator(0,-4,bAirborne ? 19.*FMath::Sin(11.*Now()):0.));
    Toy->SetActorScale3D(FVector(ToyAt.Equals(Home,1.)?1.24:.84));
}

void AVessStory::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (!Ready) return;
    if (Shown!=Phase) Reveal(Now()-Since);
    Listen();
    if (Phase<=EVessStage::Tremor) UpdateDoll(DeltaSeconds);
    if (AtExit() && GetNetMode()!=NM_DedicatedServer)
    {
        if (auto* PC=GetWorld()->GetFirstPlayerController(); PC && PC->GetPawn())
        {
            const FVector Here=PC->GetPawn()->GetActorLocation();
            const double Distance=FMath::Min(FVector::Dist(Here,Point("RotundeGatePivot")->GetActorLocation()),
                FVector::Dist(Here,Point("DawnArrival")->GetActorLocation()));
            const float Fog=1.f-FMath::SmoothStep(1100.f,2190.f,float(Distance));
            if (FMath::Abs(Fog-LastMist)>.003f)
            {
                LastMist=Fog;
                for (TActorIterator<AExponentialHeightFog> It(GetWorld());It;++It)
                    if (auto* Mist=It->FindComponentByClass<UExponentialHeightFogComponent>())
                    {
                        Mist->SetFogDensity(FMath::Lerp(.052f,.71f,Fog));
                        Mist->SetStartDistance(FMath::Lerp(450.f,1280.f,Fog));
                        Mist->SetFogHeightFalloff(FMath::Lerp(.2f,.07f,Fog));
                        Mist->SetFogInscatteringColor(FMath::Lerp(FLinearColor(.0025f,.004f,.008f),FLinearColor(.022f,.044f,.058f),Fog));
                    }
            }
        }
    }
    const double Age=Now()-Since;
    if (Phase==EVessStage::Tremor)
    {
        const double A=FMath::Clamp(Age/ShakeTime,0.,1.);
        const FVector Offset(5.*FMath::Sin(Age*55.)*(1.-A),0.,357.*A*A);
        Point("WardBarrier")->SetActorLocation(Barrier.GetLocation()+Offset);
        if (HasAuthority() && Age>=ShakeTime) Advance(EVessStage::Nurse);
    }
    if (Phase==EVessStage::Fire)
    {
        const double Amplitude=FMath::Clamp(FMath::Min(Age*2.7,(FireTime-Age)*1.25),.01,1.);
        const double Char=FMath::SmoothStep(.85,FireTime-.21,Age);
        if (Char>0.) Visible(Point("BookAsh"),true);
        Point("VessBook")->SetActorScale3D(BookScale*FVector(1.-.96*Char,1.-.85*Char,1.-.94*Char));
        for (int32 I=0;I<Flames.Num();++I)
            if (AActor* A=Flames[I].Get())
                A->SetActorScale3D(FVector(.82,.94,2.1+.63*FMath::Sin(Age*12.+I*1.78)+.28*FMath::Sin(Age*18.+I))*Amplitude);
        if (auto* L=Cast<APointLight>(Point("FireGlow")))
            L->GetLightComponent()->SetIntensity(Amplitude*(8.4+3.1*FMath::Sin(Age*22.)));
        if (HasAuthority() && Age>=FireTime) Advance(EVessStage::Released);
    }
    if (!HasAuthority()) return;
    if (Phase==EVessStage::Nurse || Phase==EVessStage::Letter) CheckReading();
    if (Phase==EVessStage::Lift && Lift.IsValid()) Lift->CallForStory();
    if (Phase==EVessStage::Doll)
    {
        // Dynamic collision blocks walking. Also contain point teleportation
        // onto a disconnected Recast island while the stair grille is down.
        for (auto It=GetWorld()->GetPlayerControllerIterator();It;++It)
        {
            APawn* P=It->IsValid() ? It->Get()->GetPawn():nullptr;
            if (!P || P->IsHidden()) continue;
            const bool Standing=Cast<ACharacter>(P)!=nullptr;
            const double Height=P->GetActorLocation().Z-(Standing?96.:0.);
            if (Height>218. || Height< -140.)
            {
                AActor* Gate=Point("RotundeGatePivot");
                P->TeleportTo(Gate->GetActorLocation()+Gate->GetActorForwardVector()*280.+
                    FVector(0,0,Standing?103.:3.),Gate->GetActorRotation());
            }
        }
    }
}
