#include "VessStory.h"
#include "WardInteraction.h"
#include "AsylumGhost.h"
#include "ClinicLoop.h"
#include "Components/TextRenderComponent.h"
#include "EngineUtils.h"

#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "Sound/SoundWave.h"

AWardProp::AWardProp()
{
    bReplicates = true;
    bAlwaysRelevant = true;
    PrimaryActorTick.bCanEverTick = true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Anchor")));
    Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Model"));
    Body->SetupAttachment(GetRootComponent());
    Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    HitBox = CreateDefaultSubobject<UBoxComponent>(TEXT("Interaction"));
    HitBox->SetupAttachment(Body);
    HitBox->SetCollisionProfileName(TEXT("BlockAllDynamic"));
    HitBox->SetGenerateOverlapEvents(false);
    Fixture = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Fixture"));
    Fixture->SetupAttachment(GetRootComponent());
    Fixture->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("RoomLight"));
    Light->SetupAttachment(Fixture);
    Light->SetRelativeLocation(FVector(0,0,-28));
    Light->SetVisibility(false);
    Light->SetIntensityUnits(ELightUnits::Candelas);
    Light->SetIntensity(18.f);
    Light->SetAttenuationRadius(425);
    Light->SetLightColor(FLinearColor(.81f,1.f,.9f));
    Light->SetCastShadows(true);
    Slit = CreateDefaultSubobject<UCameraComponent>(TEXT("LockerView"));
    Slit->SetupAttachment(GetRootComponent());
    Slit->SetRelativeLocation(FVector(43,0,158));
    Slit->SetFieldOfView(84);
}

void AWardProp::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(AWardProp, Type, COND_InitialOnly);
    DOREPLIFETIME_CONDITION(AWardProp, LampLocation, COND_InitialOnly);
    DOREPLIFETIME_CONDITION(AWardProp, LeafWidth, COND_InitialOnly);
    DOREPLIFETIME(AWardProp, Swing);
    DOREPLIFETIME(AWardProp, bActive);
    DOREPLIFETIME_CONDITION(AWardProp, Record, COND_InitialOnly);
    DOREPLIFETIME(AWardProp, bPower);
    DOREPLIFETIME(AWardProp, GatePosition);
}

void AWardProp::Configure(EWardProp InType, const FVector& Lamp, float Width, bool bOn)
{
    Type = InType;
    LampLocation = Lamp;
    LeafWidth = Width;
    bActive = bOn;
    bInitial = bOn;
}

void AWardProp::BeginPlay()
{
    Super::BeginPlay();
    if (Type==EWardProp::Lift) return;
    bBasementCircuit=(Type==EWardProp::Generator || Type==EWardProp::Switch) &&
        UGameplayStatics::GetCurrentLevelName(this,true)==UWardSubsystem::RotundeMap;
    // On a joining client bPower already contains the server's current state.
    if (bBasementCircuit && HasAuthority()) bPower=false;
    if (Type==EWardProp::Gate)
    {
        BuildGate();
        return;
    }
    if (Type==EWardProp::Evidence || Type==EWardProp::Generator || Type==EWardProp::Exit)
    {
        BuildStoryProp();
        if (bBasementCircuit) BuildBasementGenerator();
        SetActorTickEnabled(false);
        return;
    }
    const TCHAR* Model = TEXT("/Game/Horror/SM_WardDoor.SM_WardDoor");
    UStaticMesh* OverrideMesh=DoorMesh.Get();
    if (Type == EWardProp::Door)
    {
        Body->SetRelativeScale3D(FVector(1,LeafWidth / 100.f,1.025));
        HitBox->SetRelativeLocation(FVector(0,50,105));
        HitBox->SetBoxExtent(FVector(3,50,105));
    }
    else if (Type == EWardProp::Switch)
    {
        Model = TEXT("/Game/Horror/SM_Switch.SM_Switch");
        OverrideMesh=SwitchMesh.Get();
        HitBox->SetRelativeLocation(FVector(3,0,0));
        HitBox->SetBoxExtent(FVector(3,10,13));
        HitBox->SetCollisionResponseToAllChannels(ECR_Ignore);
        HitBox->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
        HitBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Fixture->SetWorldLocation(LampLocation);
        Fixture->SetStaticMesh(LampMesh ? LampMesh.Get() : LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Horror/SM_Fixture.SM_Fixture")));
        Light->SetIntensity(RoomCandelas);
        Light->SetAttenuationRadius(RoomRadius);
        Light->SetLightColor(RoomTint);
    }
    else
    {
        Model = TEXT("/Game/Horror/SM_Locker.SM_Locker");
        OverrideMesh=LockerMesh.Get();
        Slit->SetFieldOfView(LockerFOV);
        HitBox->SetRelativeLocation(FVector(0,0,105));
        HitBox->SetBoxExtent(FVector(38,47,105));
    }
    Body->SetStaticMesh(OverrideMesh ? OverrideMesh : LoadObject<UStaticMesh>(nullptr, Model));
    UpdateState();
    SetActorTickEnabled(Type == EWardProp::Door || (Type == EWardProp::Locker && HasAuthority()));
}

void AWardProp::UpdateState()
{
    if (bBasementCircuit && Type==EWardProp::Generator)
    {
        ApplyBasementPower();
        return;
    }
    if (Type != EWardProp::Switch || !Body->GetStaticMesh()) return;
    Light->SetVisibility(bPower && bActive);
    for (UStaticMeshComponent* Part : { Body.Get(), Fixture.Get() })
    {
        const int32 Slot = Part->GetMaterialIndex(TEXT("M_Indicator"));
        if (Slot == INDEX_NONE) continue;
        UMaterialInstanceDynamic* Mat = Cast<UMaterialInstanceDynamic>(Part->GetMaterial(Slot));
        if (!Mat) Mat = Part->CreateDynamicMaterialInstance(Slot);
        if (Mat)
        {
            FLinearColor Color = bActive ? FLinearColor(1.8f,3.8f,2.4f) : FLinearColor(.65f,.095f,.018f);
            if (Part == Fixture) Color = bActive ? FLinearColor(5.4f,7.f,5.9f) : FLinearColor::Black;
            if (!bPower) Color = FLinearColor::Black;
            Mat->SetVectorParameterValue(TEXT("Glow"), Color);
        }
    }
}

void AWardProp::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (Type==EWardProp::Lift) return;
    if (Type==EWardProp::Gate)
    {
        TickGate(DeltaSeconds);
        return;
    }
    if (Type == EWardProp::Locker)
    {
        if (bActive && !Occupant.IsValid())
        {
            bActive = false;
            ForceNetUpdate();
        }
        return;
    }
    const float Previous = Fraction;
    Fraction = FMath::FInterpConstantTo(Fraction, bActive ? 1.f : 0.f, DeltaSeconds, 1.f/DoorSeconds);
    if (Previous == Fraction) return;
    const float Smoothed = Fraction * Fraction * (3.f - 2.f * Fraction);
    const FRotator Next(0, Swing * DoorDegrees * Smoothed, 0);
    if (HasAuthority() && !bActive)
    {
        // A swinging door must not pin a pawn or a non-colliding apparition in its frame.
        const FQuat Rotation = GetActorQuat() * Next.Quaternion();
        const FVector Hinge = GetActorLocation();
        const FVector Edge = Hinge + Rotation.RotateVector(FVector(0,LeafWidth,0));
        const FVector Center = (Hinge + Edge)*.5 + FVector(0,0,105);
        bool Obstructed = GetWorld()->OverlapAnyTestByObjectType(Center,Rotation,
            FCollisionObjectQueryParams(ECC_Pawn),FCollisionShape::MakeBox(FVector(4,LeafWidth*.5f,102)));
        for (TActorIterator<AAsylumGhost> It(GetWorld()); It && !Obstructed; ++It)
            Obstructed = It->IsPresent() && FMath::PointDistToSegment(It->GetActorLocation(),Hinge,Edge) < 26.;
        if (Obstructed)
        {
            bActive = true;
            Fraction = Previous;
            ForceNetUpdate();
            return;
        }
    }
    Body->SetRelativeRotation(Next);
}

FVector AWardProp::TargetPoint(const FVector& From) const
{
    if (Type==EWardProp::Gate) return GripPoint(From);
    return HitBox->GetComponentLocation();
}

FVector AWardProp::GripPoint(const FVector& Hand) const
{
    const FTransform T = Body->GetComponentTransform();
    if (Type==EWardProp::Gate)
    {
        // The two brass grips sit 16 cm either side of the centre seam.
        auto Handle=[&Hand](const FTransform& Leaf,double Side)
        {
            const double X=Leaf.InverseTransformPosition(Hand).X>=0 ? 20. : -23.6;
            return Leaf.TransformPosition({X,-Side*89.25,145.});
        };
        const FVector L=Handle(T,1.), R=Handle(Fixture->GetComponentTransform(),-1.);
        return FVector::DistSquared(Hand,L)<FVector::DistSquared(Hand,R) ? L : R;
    }
    if (Type == EWardProp::Switch) return T.TransformPosition({5,0,0});
    if (Type == EWardProp::Locker) return T.TransformPosition({39,0,105});
    if (Type == EWardProp::Generator) return T.TransformPosition({60,53,100});
    if (Type == EWardProp::Exit) return T.TransformPosition({33,0,122});
    if (Type == EWardProp::Evidence) return T.TransformPosition({3,0,0});
    return T.TransformPosition({T.InverseTransformPosition(Hand).X > 0 ? 8. : -8.,83,98});
}

void AWardProp::SetHeadsetView(bool bRoomScale)
{
    // The XR camera already includes the player's physical height.
    Slit->SetRelativeLocation(FVector(45,0,bRoomScale ? 0 : 158));
    Slit->bLockToHmd = bRoomScale;
}

FString AWardProp::Prompt() const
{
    if (AVessStory* Plot=AVessStory::Find(GetWorld()); Plot && Plot->Locked(this))
        return Type==EWardProp::Generator ? (bPower?TEXT("Notstrom aktiv"):TEXT("Kein Kontakt")):TEXT("Verschlossen");
    if (Type==EWardProp::Gate) return bActive ? TEXT("Eingangstor schließen") : TEXT("Ausgang · Tor öffnen");
    if (Type==EWardProp::Generator) return bPower ? TEXT("Generator abstellen") : TEXT("Generator starten");
    if (Type==EWardProp::Exit) return TEXT("Zum Ausgang");
    if (Type==EWardProp::Evidence)
    {
        if (auto* S=AClinicLoop::Find(GetWorld()); S && Record>=0 && (S->State().Evidence & (1<<(Record%3))))
            return TEXT("Erneut lesen");
        return Record==8 ? TEXT("Namen vorlesen") : TEXT("Spur untersuchen");
    }
    if (Type==EWardProp::Switch && !bPower)
        return bBasementCircuit ? TEXT("Kein Strom") : TEXT("Kein Strom  /  Generator am Eingang");
    if (Type == EWardProp::Door) return bActive ? TEXT("Tür schließen") : TEXT("Tür öffnen");
    if (Type == EWardProp::Switch) return bActive ? TEXT("Licht ausschalten") : TEXT("Licht einschalten");
    return bActive ? TEXT("Schrank belegt") : TEXT("Im Schrank verstecken");
}

bool AWardProp::Use(APawn* User)
{
    if (!HasAuthority() || !User || User->ActorHasTag(TEXT("WardObserver"))) return false;
    AVessStory* Plot=AVessStory::Find(GetWorld());
    if (Plot && Plot->Locked(this)) return false;
    if (Type==EWardProp::Generator && bBasementCircuit)
    {
        const double Now=GetWorld()->GetTimeSeconds();
        if (Now<CooldownUntil) return false;
        CooldownUntil=Now+GeneratorDelay;
        SetPower(!bPower);
        if (bPower && Plot) Plot->Powered();
        PlayUseSound(bPower);
        OnWardUse(Type,User,bPower);
        return true;
    }
    if (Type==EWardProp::Generator || Type==EWardProp::Exit || Type==EWardProp::Evidence)
    {
        auto* S=AClinicLoop::Find(GetWorld());
        return S && S->Interact(this,User);
    }
    if (Type==EWardProp::Switch && !bPower) return false;
    const double Now = GetWorld()->GetTimeSeconds();
    if (Type == EWardProp::Locker)
    {
        if (bActive && !IsOccupiedBy(User)) return false;
        Occupant = bActive ? nullptr : User;
        if (!bActive) User->Tags.AddUnique(TEXT("AsylumHidden"));
        else User->Tags.Remove(TEXT("AsylumHidden"));
        User->SetActorHiddenInGame(!bActive);
        User->SetActorEnableCollision(bActive);
        User->ForceNetUpdate();
    }
    else
    {
        if (Now < CooldownUntil) return false;
        CooldownUntil = Now + (Type==EWardProp::Gate ? FMath::Max(1.25,1./GateRate) :
            Type==EWardProp::Door ? FMath::Max(.65,double(DoorSeconds)) : .2);
        if (Type == EWardProp::Door && !bActive)
        {
            // Opening away from the player keeps the capsule clear of the moving leaf.
            Swing = FVector::DotProduct(User->GetActorLocation() - GetActorLocation(), GetActorForwardVector()) >= 0 ? 1 : -1;
        }
    }
    bActive = !bActive;
    UpdateState();
    PlayUseSound(bActive);
    ForceNetUpdate();
    OnWardUse(Type,User,bActive);
    return true;
}

void AWardProp::PlayUseSound_Implementation(bool bOpening)
{
    if (GetNetMode() == NM_DedicatedServer) return;
    if (Type==EWardProp::Generator && StartSound.IsValid()) StartSound->FadeOut(.12f,0.f);
    const TCHAR* Take=(Type==EWardProp::Door || Type==EWardProp::Gate) ? (bOpening ? TEXT("S_Hinge") : TEXT("S_DoorClose")) :
        Type==EWardProp::Generator ? (bOpening ? TEXT("S_Diesel") : TEXT("S_SwitchOff")) :
        Type==EWardProp::Locker ? (bOpening ? TEXT("S_Locker") : TEXT("S_LockerClose")) :
        (bOpening ? TEXT("S_Switch") : TEXT("S_SwitchOff"));
    const FString Path=FString::Printf(TEXT("/Game/Horror/Audio/%s.%s"),Take,Take);
    USoundWave* Sound=(bOpening ? ActiveSounds : InactiveSounds).FindRef(Type).Get();
    if (!Sound) Sound=LoadObject<USoundWave>(nullptr,*Path);
    if (Sound)
    {
        const FVector View = UGameplayStatics::GetPlayerCameraManager(this,0)
            ? UGameplayStatics::GetPlayerCameraManager(this,0)->GetCameraLocation() : TargetPoint();
        const FVector At=TargetPoint(View);
        const float Volume = PropVolume*FMath::Clamp(1.f - float(FVector::Distance(View, At)) / 1150.f, 0.f, 1.f);
        if (Volume<=0) return;
        if (Type==EWardProp::Generator && bOpening)
            StartSound=UGameplayStatics::SpawnSoundAtLocation(this,Sound,At,FRotator::ZeroRotator,Volume);
        else UGameplayStatics::PlaySoundAtLocation(this, Sound, At, Volume);
    }
}

void AWardProp::SetPower(bool bOn)
{
    if (bPower == bOn) return;
    bPower=bOn;
    UpdateState();
    ForceNetUpdate();
    if (HasAuthority()) OnWardPower(Type,bPower);
}

void AWardProp::ResetFixture()
{
    if (Type!=EWardProp::Switch && Type!=EWardProp::Door) return;
    bActive=bInitial;
    Swing=1;
    CooldownUntil=0;
    UpdateState();
    ForceNetUpdate();
}

void AWardProp::BuildStoryProp()
{
    auto Label = [&](const FString& Text, FVector At, float Size, FColor Color)
    {
        auto* Ink=NewObject<UTextRenderComponent>(this);
        Ink->SetupAttachment(Body);
        Ink->SetRelativeLocation(At);
        Ink->SetHorizontalAlignment(EHTA_Center);
        Ink->SetVerticalAlignment(EVRTA_TextCenter);
        Ink->SetWorldSize(Size);
        Ink->SetTextRenderColor(Color);
        Ink->SetText(FText::FromString(Text));
        Ink->RegisterComponent();
    };
    const FColor Ivory(255,235,185);
    FString Name;
    if (Type==EWardProp::Generator)
    {
        Name=TEXT("Diesel");
        HitBox->SetRelativeLocation({4,0,66});
        HitBox->SetBoxExtent({47,80,66});
        Label(TEXT("NOTSTROM"),{40,-37,119},7.5f,Ivory);
        Label(TEXT("G E N E R A T O R"),{0,0,159},13,Ivory);
    }
    else if (Type==EWardProp::Exit)
    {
        Name=TEXT("ExitGate");
        HitBox->SetRelativeLocation({12,0,143});
        HitBox->SetBoxExtent({24,157,143});
        Label(TEXT("A U S G A N G"),{46,0,294},29,Ivory);
    }
    else
    {
        const auto& File=AClinicLoop::Page(Record);
        HitBox->SetCollisionResponseToAllChannels(ECR_Ignore);
        HitBox->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
        HitBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        if (File.Writing>=0)
        {
            Name=FString::Printf(TEXT("Script%d"),File.Writing);
            // From the observer facing the wall, local -Y reads left to right.
            Body->SetRelativeScale3D(FVector(1,-1,1));
            HitBox->SetBoxExtent({3,70,23});
        }
        else
        {
            Name=TEXT("CaseFile");
            HitBox->SetBoxExtent({2,20,26});
            Label(File.Title,{1.54,0,16.5},3.1f,FColor(57,9,6));
            TArray<FString> Lines;
            FString(File.Short).ParseIntoArrayLines(Lines);
            for (int32 i=0;i<Lines.Num();++i)
                Label(Lines[i],{1.54,0,10.4-3.9*i},2.43f,FColor(6,5,4));
            Label(TEXT("Dr. H. Voss    /    1957"),{1.54,0,-20},2.01f,FColor(61,14,9));
        }
    }
    const FString Model=FString::Printf(TEXT("/Game/Horror/Kirkbride/SM_%s.SM_%s"),*Name,*Name);
    Body->SetStaticMesh(Type==EWardProp::Generator && GeneratorMesh ? GeneratorMesh.Get() : LoadObject<UStaticMesh>(nullptr,*Model));
    // Pages, the generator and the exit are visible by reflected light only.
    Light->SetVisibility(false);
}
