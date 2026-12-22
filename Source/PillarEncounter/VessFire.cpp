#include "VessStory.h"
#include "WardPlaceables.h"
#include "WardInteraction.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/PawnMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"

// A missed escape restarts at the ritual without replaying the story. Players
// already on the path continue to see the very same fire from outside.
bool AWardPlayer::RetryEscape(FVector Book)
{
    auto* PC=Cast<APlayerController>(GetOwner());
    APawn* P=PC ? PC->GetPawn() : nullptr;
    if (!HasAuthority() || !P || IsMonitoring() || P->ActorHasTag("WardObserver") || bExitSent) return false;
    if (Locker)
    {
        if (Locker->IsOccupiedBy(P)) Locker->Use(P);
        Locker=nullptr;
        OnRep_Locker();
        ForceNetUpdate();
    }
    const bool Desktop=P->IsA<ACharacter>();
    const FRotator Facing=Desktop ? FRotator(0,177,0) : P->GetActorRotation();
    for (double Lane:{0.,-110.,110.,-220.,220.,-330.,330.})
    {
        if (!P->TeleportTo(Book+FVector(Lane,0,Desktop?103.:3.),Facing)) continue;
        if (auto* Move=P->GetMovementComponent()) Move->StopMovementImmediately();
        PC->ClientSetLocation(P->GetActorLocation(),Facing);
        P->ForceNetUpdate();
        return true;
    }
    return false;
}

void AVessStory::RetryEscape()
{
    int32 Count=0;
    for (TActorIterator<AWardPlayer> It(GetWorld());It;++It)
    {
        if (It->HasEscaped() || It->IsMonitoring() ||
            !It->RetryEscape(Point("VessBook")->GetActorLocation()+RetryOffset)) continue;
        if (bRetryFade) It->StoryMessage(TEXT(""),TEXT(""),0.f,true);
        ++Count;
    }
    Deadline=(Count==0 && Phase==EVessStage::Outside) ? -1. : Now()+EscapeTime;
    if (Count>0) { ++RetryCount; OnRep_Retries(); }
    ForceNetUpdate();
    UE_LOG(LogTemp,Display,TEXT("Ward fire: retry at the book for %d"),Count);
}

void AVessStory::OnRep_Retries()
{
    if (!Ready || RetryCount<=0) return;
    OnEscapeRetried(RetryCount);
    if (!bEpilogue) PlayEffect(RetrySound);
}

void AVessStory::RegisterFire(AActor* Source)
{
    FBlaze& Item=Fires.AddDefaulted_GetRef();
    Item.Actor=Source;
    Item.Scale=Source->GetActorScale3D();
    Source->SetActorHiddenInGame(true);
    Source->SetActorEnableCollision(false);
    if (const auto* Patch=Cast<AWardBlaze>(Source))
    {
        Item.Exterior=Patch->bExterior;
        Item.Delay=SpreadTimeScale*FMath::Max(0.f,Patch->DelaySeconds);
        return;
    }
    Item.Exterior=Source->ActorHasTag("BurningHouse");
    for (const FName& Tag:Source->Tags)
    {
        FString Name=Tag.ToString();
        if (Name.RemoveFromStart(TEXT("Delay="))) Item.Delay=SpreadTimeScale*FMath::Max(0.,FCString::Atod(*Name));
    }
}

void AVessStory::EndPlay(const EEndPlayReason::Type Reason)
{
    if (BurningSound.IsValid()) BurningSound->Stop();
    Super::EndPlay(Reason);
}

void AVessStory::StartFireEffects()
{
    if (BlazeSound.Loaded && BlazeSound.Gain>0.f && !bEpilogue)
    {
        BurningSound=UGameplayStatics::CreateSound2D(this,BlazeSound.Loaded);
        if (BurningSound.IsValid()) BurningSound->FadeIn(float(RoarFade),1.f);
    }
    const int32 Lights=GetWorld()->GetFeatureLevel()>=ERHIFeatureLevel::SM5 ? 10 : 4;
    for (int32 I=0;I<Lights;++I)
    {
        auto* L=NewObject<UPointLightComponent>(this);
        L->SetMobility(EComponentMobility::Movable);
        L->SetCastShadows(false);
        L->SetVisibility(false);
        L->SetIntensityUnits(ELightUnits::Candelas);
        L->SetLightColor(FLinearColor(1.f,.22f,.035f));
        L->SetAttenuationRadius(505.f);
        L->SetSourceRadius(26.f);
        L->RegisterComponent();
        Reflections.Add(L);
    }
    auto Particles=[this](const TCHAR* Material,int32 Count)
    {
        auto* C=NewObject<UInstancedStaticMeshComponent>(this);
        C->SetMobility(EComponentMobility::Movable);
        C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane")));
        C->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,Material));
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetCanEverAffectNavigation(false);
        C->SetCastShadow(false);
        C->RegisterComponent();
        for (int32 I=0;I<Count;++I)
            C->AddInstance(FTransform(FQuat::Identity,FVector::ZeroVector,FVector::ZeroVector));
        return C;
    };
    Soot=Particles(TEXT("/Game/Horror/Rotunde/M_Brandrauch.M_Brandrauch"),48);
    Sparks=Particles(TEXT("/Game/Horror/Rotunde/M_Funken.M_Funken"),108);
    UE_LOG(LogTemp,Display,TEXT("Ward fire: %d patches, sound=%d"),Fires.Num(),int(BurningSound.IsValid()));
}

void AVessStory::AnimateFire(double Time,const FVector& Eye)
{
    if (!Soot) StartFireEffects();
    TArray<int32,TInlineAllocator<128>> Near;
    for (int32 I=0;I<Fires.Num();++I)
    {
        auto& F=Fires[I];
        AActor* A=F.Actor.Get();
        if (!A || Time<F.Delay) continue;
        const double DistSq=FVector::DistSquared(A->GetActorLocation(),Eye);
        if (!F.Lit)
        {
            F.Lit=true;
            if (auto* Mesh=A->FindComponentByClass<UStaticMeshComponent>())
                if (auto* Mat=Mesh->CreateDynamicMaterialInstance(0))
                    Mat->SetScalarParameterValue("Falloff",.94/FMath::Max(1.,27.*F.Scale.Z));
            A->SetActorHiddenInGame(false);
            if (auto* Patch=Cast<AWardBlaze>(A)) Patch->OnIgnited();
        }
        const double T=Time-F.Delay;
        if (T<=FMath::Max(2.,GrowthTime+.2) || DistSq<FMath::Square(2800.))
        {
            const double Growth=FMath::SmoothStep(0.,GrowthTime,T);
            const double Pulse=1.+.093*FMath::Sin(9.*Time+I)+.061*FMath::Sin(14.1*Time-3.23*I);
            A->SetActorScale3D(F.Scale*FVector(.26+.74*Growth,.3+.7*Growth,FMath::Max(.012,Growth*Pulse)));
        }
        if (T>.55 && DistSq<FMath::Square(2850.)) Near.Add(I);
    }
    const bool Outside=Eye.Y>Point("RotundeGatePivot")->GetActorLocation().Y;
    Near.Sort([&](int32 A,int32 B)
    {
        auto Cost=[&](int32 I)
        {
            const FVector Delta=Eye-Fires[I].Actor->GetActorLocation();
            return Delta.SizeSquared()+(Fires[I].Exterior!=Outside ? 2500000. : 0.);
        };
        return Cost(A)<Cost(B);
    });
    for (int32 I=0;I<Reflections.Num();++I)
    {
        UPointLightComponent* L=Reflections[I];
        L->SetVisibility(Near.IsValidIndex(I));
        if (!Near.IsValidIndex(I)) continue;
        const auto& F=Fires[Near[I]];
        L->SetWorldLocation(F.Actor->GetActorLocation()+FVector(0,F.Exterior ? 34.:0.,F.Scale.Z*12.));
        const double Pulse=1.+.19*FMath::Sin(12.*Time+Near[I])+.13*FMath::Sin(Time*23.+Near[I]*2.1);
        L->SetIntensity(FireLightScale*(F.Exterior?34.:22.)*Pulse*FMath::SmoothStep(.5,1.8,Time-F.Delay));
    }
    auto Drift=[&](UInstancedStaticMeshComponent* Emitter,bool Smoke,int32 PerPatch)
    {
        const int32 Count=Emitter->GetInstanceCount();
        for (int32 I=0;I<Count;++I)
        {
            FTransform Pose(FQuat::Identity,Eye,FVector::ZeroVector);
            if (Near.IsValidIndex(I/PerPatch))
            {
                const int32 Id=Near[I/PerPatch];
                const auto& F=Fires[Id];
                const double Seed=Id*9.41+(I%PerPatch)*43.18;
                const double Speed=(Smoke?.43:.87)+.12*FMath::Sin(Seed);
                const double T=FMath::Frac((Time-F.Delay)*Speed+Seed*.6);
                const double Size=FMath::Sin(UE_PI*T)*FMath::SmoothStep(.5,2.,Time-F.Delay);
                const double Z=(Smoke?F.Scale.Z*13.:18.)+(F.Exterior?485.:223.)*T;
                const FVector At=F.Actor->GetActorLocation()+F.Actor->GetActorForwardVector()*
                    (F.Scale.X*16.*FMath::Sin(Seed)+17.*FMath::Sin(6.*T+Seed))+FVector(34.*T*T,0,Z);
                const FQuat Facing=FRotationMatrix::MakeFromZX(Eye-At,FVector::UpVector).ToQuat();
                const FVector Scale=Smoke ? FVector(2.+1.8*T,1.78+1.6*T,1.) : FVector(.038,.011,1.);
                Pose=FTransform(Facing,At,Scale*Size*(Smoke?SmokeScale:1.));
            }
            Emitter->UpdateInstanceTransform(I,Pose,true,I==Count-1,true);
        }
    };
    Drift(Soot,true,4);
    Drift(Sparks,false,9);
}

void AVessStory::UpdateInferno()
{
    const double Clock=Now();
    if (HasAuthority() && Deadline>0. && Clock>=Deadline) RetryEscape();
    if (GetNetMode()==NM_DedicatedServer || Clock<NextEffects || (Listener.IsValid() && Listener->ShowingEndCard())) return;
    NextEffects=Clock+.033;
    auto* PC=GetWorld()->GetFirstPlayerController();
    if (!PC || !PC->IsLocalController() || !PC->PlayerCameraManager) return;
    if (!Listener.IsValid())
        for (TActorIterator<AWardPlayer> It(GetWorld());It;++It)
            if (It->GetOwner()==PC) Listener=*It;
    const double Age=FMath::Max(0.,Clock-IgnitedAt);
    const double Remaining=FMath::Max(0.,Deadline-Clock);
    if (Listener.IsValid() && !Listener->IsMonitoring() && PC->GetPawn() && !PC->GetPawn()->ActorHasTag("WardObserver"))
        Listener->EscapeSeconds=bEpilogue ? -1 : FMath::CeilToInt(Remaining);
    const FVector Eye=PC->PlayerCameraManager->GetCameraLocation();
    AnimateFire(Age,Eye);
    if (!bEpilogue && BurningSound.IsValid())
        BurningSound->SetVolumeMultiplier(BlazeSound.Gain*(.32f+.4f*FMath::SmoothStep(0.,HazeTime,Age)+
            .23f*(1.-FMath::SmoothStep(0.,22.,Remaining))));

    // Keep the fire warm through the lobby and let the night fog take over
    // outside. Only the local listener's progress changes their view.
    const FVector Gate=Point("RotundeGatePivot")->GetActorLocation();
    const float Fog=AtExit()?1.f-FMath::SmoothStep(700.f,1680.f,float(FVector::Dist(Eye,Gate))) : 0.f;
    const float Haze=float(SmokeScale)*FMath::SmoothStep(0.f,float(HazeTime),float(Age))*(1.f-Fog);
    const float Blend=Fog+Haze*.45f;
    if (FMath::Abs(Blend-LastMist)<.003f) return;
    LastMist=Blend;
    for (TActorIterator<AExponentialHeightFog> It(GetWorld());It;++It)
        if (auto* Mist=It->FindComponentByClass<UExponentialHeightFogComponent>())
        {
            Mist->SetFogDensity(.052f+.32f*Haze+.658f*Fog);
            Mist->SetStartDistance(450.f-312.f*FMath::Min(1.f,Haze)+830.f*Fog);
            Mist->SetFogHeightFalloff(.2f-.13f*Fog);
            const FLinearColor Clinic=FMath::Lerp(FLinearColor(.0025f,.004f,.008f),FLinearColor(.044f,.017f,.008f),FMath::Min(1.f,Haze));
            Mist->SetFogInscatteringColor(FMath::Lerp(Clinic,FLinearColor(.022f,.044f,.058f),Fog));
        }
}
