#include "VessStory.h"
#include "WardInteraction.h"
#include "WardLift.h"
#include "WardRadio.h"
#include "WardCameraPawn.h"
#include "ClinicLoop.h"
#include "Components/SpotLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/TextRenderComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "GameFramework/PawnMovementComponent.h"

#include "Camera/PlayerCameraManager.h"
#include "Camera/CameraComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "EnhancedInputComponent.h"
#include "InputAction.h"
#include "Net/UnrealNetwork.h"

AWardPlayer::AWardPlayer()
{
    PrimaryActorTick.bCanEverTick = true;
    // The local view and tracked controllers have both settled by this tick group.
    PrimaryActorTick.TickGroup=TG_PostUpdateWork;
    bReplicates = true;
    bOnlyRelevantToOwner = true;
    Radio=CreateDefaultSubobject<UWardRadio>(TEXT("WardRadio"));
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void AWardPlayer::BeginPlay()
{
    Super::BeginPlay();
    bExploreOnly=UGameplayStatics::GetCurrentLevelName(this,true)==UWardSubsystem::RotundeMap;
    if (HasAuthority() && bExploreOnly && GetNetMode()==NM_ListenServer)
        if (auto* PC=Cast<APlayerController>(GetOwner()))
            bMonitor=!PC->IsLocalController() && FCString::Atoi(GetWorld()->URL.GetOption(TEXT("WardCCTV="),TEXT("0")))==1;
#if WITH_EDITOR
    // Local map review from Start-LAN.cmd without a second PC or a connection.
    if (bExploreOnly && GetNetMode()==NM_Standalone && FParse::Param(FCommandLine::Get(),TEXT("WardCameraPreview")))
        bMonitor=true;
#endif
    if (!bMonitor) InitBatteries();
    if (bExploreOnly && !bMonitor && GetNetMode()!=NM_DedicatedServer)
    {
        for (int32 Index=1; Index<=6; ++Index)
        {
            const FString Path=FString::Printf(TEXT("/Game/Horror/Rotunde/Audio/S_Step%02d.S_Step%02d"),Index,Index);
            StepSounds.Add(StepOverrides.IsValidIndex(Index-1) && StepOverrides[Index-1]
                ? StepOverrides[Index-1].Get() : LoadObject<USoundWave>(nullptr,*Path));
        }
    }
    AHUD::OnHUDPostRender.AddUObject(this, &AWardPlayer::DrawHint);
}

void AWardPlayer::EndPlay(const EEndPlayReason::Type Reason)
{
    if (HasAuthority() && Monitor.IsValid()) Monitor->Destroy();
    if (bLiftBlackout || LiftRevealStart>=0.) EndLiftBlackout();
    if (bEndLocked)
        if (auto* PC=Cast<APlayerController>(GetOwner()))
        {
            PC->SetIgnoreMoveInput(false);
            if (bEndLookLocked) PC->SetIgnoreLookInput(false);
            if (PC->PlayerCameraManager) PC->PlayerCameraManager->StopCameraFade();
        }
    ShowGripHand(false);
    AHUD::OnHUDPostRender.RemoveAll(this);
    if (HasAuthority() && Locker && CurrentPawn.IsValid() && Locker->IsOccupiedBy(CurrentPawn.Get()))
        Locker->Use(CurrentPawn.Get());
    Super::EndPlay(Reason);
}

void AWardPlayer::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AWardPlayer, Locker);
    DOREPLIFETIME_CONDITION(AWardPlayer,bMonitor,COND_InitialOnly);
}

AWardProp* AWardPlayer::Focus(APlayerController* PC) const
{
    if (!PC || !PC->GetPawn()) return nullptr;
    if (Locker) return Locker;
    FVector Eye;
    FRotator Rotation;
    PC->GetPlayerViewPoint(Eye,Rotation);
    const FVector Forward = Rotation.Vector();
    FCollisionQueryParams Query(SCENE_QUERY_STAT(WardFocus),false,PC->GetPawn());
    FHitResult Hit;
    GetWorld()->LineTraceSingleByChannel(Hit,Eye,Eye+Forward*245.,ECC_Visibility,Query);
    if (AWardProp* Direct = Cast<AWardProp>(Hit.GetActor())) return Direct;

    // Forgive a small aiming error on a switch, particularly with head tracking.
    double Best = .976;
    AWardProp* Candidate = nullptr;
    for (TActorIterator<AWardProp> It(GetWorld()); It; ++It)
    {
        const FVector Delta = It->TargetPoint(Eye) - Eye;
        if (Delta.SizeSquared() > 225.*225.) continue;
        const double Score = FVector::DotProduct(Delta.GetSafeNormal(),Forward);
        if (Score <= Best) continue;
        if (GetWorld()->LineTraceSingleByChannel(Hit,Eye,It->TargetPoint(Eye),ECC_Visibility,Query) && Hit.GetActor()==*It)
        {
            Candidate = *It;
            Best = Score;
        }
    }
    return Candidate;
}

void AWardPlayer::SetSpeed(bool bRun)
{
    if (APlayerController* PC = Cast<APlayerController>(GetOwner()))
        if (ACharacter* Character = Cast<ACharacter>(PC->GetPawn()))
            Character->GetCharacterMovement()->MaxWalkSpeed = bRun ? WardRunSpeed : WardWalkSpeed;
}

void AWardPlayer::ServerSprint_Implementation(bool bPressed)
{
    SetSpeed(bPressed && !Locker);
}

void AWardPlayer::ServerUse_Implementation(AWardProp* Target)
{
    APlayerController* PC = Cast<APlayerController>(GetOwner());
    APawn* Pawn = PC ? PC->GetPawn() : nullptr;
    const double Now = GetWorld()->GetTimeSeconds();
    if (bMonitor || !Pawn || !IsValid(Target) || Now < NextUse) return;
    if (Locker)
    {
        if (Target != Locker || !Locker->IsOccupiedBy(Pawn)) return;
    }
    else
    {
        // Validate reach and obstruction using server geometry even for remote XR cameras.
        FVector Eyes = Pawn->GetPawnViewLocation();
        if (Eyes.Z < Pawn->GetActorLocation().Z+20 && !Cast<ACharacter>(Pawn)) Eyes.Z += 145;
        const FVector Point=Target->TargetPoint(Eyes);
        if (FVector::DistSquared(Eyes,Point) > 315.*315.) return;
        FHitResult Hit;
        FCollisionQueryParams Query(SCENE_QUERY_STAT(WardUse),false,Pawn);
        if (GetWorld()->LineTraceSingleByChannel(Hit,Eyes,Point,ECC_Visibility,Query)
            && Hit.GetActor()!=Target) return;
    }
    if (!Target->Use(Pawn)) return;
    NextUse = Now + .22;
    if (Target->Kind() == EWardProp::Locker)
    {
        Locker = Locker ? nullptr : Target;
        OnRep_Locker();
        ForceNetUpdate();
    }
}

void AWardPlayer::OnRep_Locker()
{
    APlayerController* PC = Cast<APlayerController>(GetOwner());
    if (!PC || !PC->GetPawn() || bLocked == (Locker != nullptr)) return;
    bLocked = Locker != nullptr;
    PC->SetIgnoreMoveInput(bLocked);
    PC->SetIgnoreLookInput(bLocked);
    APawn* Pawn = PC->GetPawn();
    if (ACharacter* Char = Cast<ACharacter>(Pawn))
    {
        auto* Move = Char->GetCharacterMovement();
        if (bLocked)
        {
            Move->StopMovementImmediately();
            Move->DisableMovement();
        }
        else Move->SetMovementMode(MOVE_Walking);
    }
    if (PC->IsLocalController())
    {
        if (bLocked)
        {
            Pawn->DisableInput(PC);
            Locker->SetHeadsetView(bTrackedPawn);
        }
        else Pawn->EnableInput(PC);
        PC->SetViewTarget(bLocked ? static_cast<AActor*>(Locker.Get()) : Pawn);
        if (PC->PlayerCameraManager)
            PC->PlayerCameraManager->StartCameraFade(.92f,0.f,.38f,FLinearColor::Black,false);
    }
}

void AWardPlayer::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (bLiftBlackout || LiftRevealStart>=0.) UpdateLiftFade();
    APlayerController* PC = Cast<APlayerController>(GetOwner());
    if (!PC)
    {
        if (HasAuthority()) Destroy();
        return;
    }
    if (bMonitor) Observe(PC);
#if WITH_EDITOR
    if (bExploreOnly && PC->IsLocalController() && FParse::Param(FCommandLine::Get(),TEXT("WardCoopTest")))
        CheckCoop(PC);
#endif
    if (bMonitor) return;
    APawn* Pawn = PC->GetPawn();
    if (CurrentPawn.Get() != Pawn || CurrentPawn.IsStale())
    {
        if (HasAuthority() && Locker)
        {
            if (CurrentPawn.IsValid() && Locker->IsOccupiedBy(CurrentPawn.Get())) Locker->Use(CurrentPawn.Get());
            Locker = nullptr;
        }
        if (bLocked)
        {
            PC->SetIgnoreMoveInput(false);
            PC->SetIgnoreLookInput(false);
            bLocked = false;
        }
        CurrentPawn = Pawn;
        bHaveShoeLocation=false;
        if (PC->IsLocalController())
        {
            PrepareHands(Pawn);
            // Start looking at the inscription. Never rotate a tracked view.
            if (bExploreOnly && Pawn && !bTrackedPawn && Cast<ACharacter>(Pawn))
                if (AVessStory* Plot=AVessStory::Find(GetWorld()); Plot && Plot->Stage()==EVessStage::Doll)
                {
                    FRotator View=PC->GetControlRotation();
                    View.Pitch=-23.;
                    PC->SetControlRotation(View);
                }
        }
        SetSpeed(false);
        HelpUntil = GetWorld()->GetTimeSeconds() + 10;
        bRunning = false;
    }
    if (!PC->IsLocalController() || !Pawn)
    {
        ShowGripHand(false);
        if (Torch) Torch->SetVisibility(false,true);
        if (EmergencyLed) EmergencyLed->SetVisibility(false);
        if (NightBeam) NightBeam->SetVisibility(false);
        if (NightGrade) NightGrade->bEnabled=false;
        return;
    }
    // This level replaces BP_Flashlight with the finite hand-held torch.
    // The old Blueprint still calls the removed actor on F and L.
    if (bExploreOnly && !bTrackedPawn && Pawn->GetClass()->GetFName()=="BP_FlatCharacter_C")
    {
        if (auto* Input=Cast<UEnhancedInputComponent>(Pawn->InputComponent.Get()); Input && WardInput!=Input)
        {
            const auto& Events=Input->GetActionEventBindings();
            for (int32 I=Events.Num()-1;I>=0;--I)
            {
                const auto* Action=Events[I]->GetAction();
                if (Action && (Action->GetFName()=="IA_FlashlightToggle" || Action->GetFName()=="IA_FlashlightInteract"))
                    Input->RemoveActionEventBinding(I);
            }
            WardInput=Input;
        }
    }
    if (ExitStarted>=0.)
    {
        UpdateFootsteps(Pawn,DeltaSeconds);
        UpdateFinalView(PC,DeltaSeconds);
        return;
    }
    if (bExploreOnly) UpdateFootsteps(Pawn,DeltaSeconds);
    if (!bExploreOnly && !Story.IsValid()) Story=AClinicLoop::Find(GetWorld());
    if (Batteries.bFinite)
    {
        FVector Eye;
        FRotator View;
        PC->GetPlayerViewPoint(Eye,View);
        Batteries.Target=FindBattery(Eye,Eye,View.Vector());
    }
    if (bTrackedPawn) UpdateHands(PC);
    if (bExploreOnly || Story.IsValid()) UpdateTorch(PC,DeltaSeconds);
    if (Story.IsValid()) UpdateStoryText(PC);
    Aim = Focus(PC);
    static const FKey QuestA(TEXT("OculusTouch_Right_A_Click"));
    static const FKey PicoA(TEXT("PICO_Right_A_Click"));
    const bool bUse = PC->WasInputKeyJustPressed(EKeys::F) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom)
        || PC->WasInputKeyJustPressed(QuestA) || PC->WasInputKeyJustPressed(PicoA);
    static const FKey QuestX(TEXT("OculusTouch_Left_X_Click"));
    static const FKey PicoX(TEXT("PICO_Left_X_Click"));
    const bool bSwap=Batteries.bFinite && (PC->WasInputKeyJustPressed(EKeys::R) ||
        PC->WasInputKeyJustPressed(QuestX) || PC->WasInputKeyJustPressed(PicoX) ||
        PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Left));
    if ((bSwap || (bUse && Batteries.Target.IsValid())) && GetWorld()->GetTimeSeconds()-LastHandUse>.25)
        UseBattery(bSwap);
    else if (bUse && GetWorld()->GetTimeSeconds()-LastHandUse>.25)
    {
        FVector Eyes;
        FRotator View;
        PC->GetPlayerViewPoint(Eyes,View);
        if (!StoryInput(PC,Eyes,View.Vector(),Aim.IsValid()) && Aim.IsValid()) ServerUse(Aim.Get());
    }
    const bool bWantsSprint = !Locker && (PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::Gamepad_LeftThumbstick));
    if (bRunning != bWantsSprint)
    {
        bRunning = bWantsSprint;
        SetSpeed(bRunning);
        ServerSprint(bRunning);
    }
}

void AWardPlayer::UpdateFootsteps(APawn* Pawn,float DeltaSeconds)
{
    // One local listener per controller. Use horizontal travel, not the input
    // keys: a blocked player, a camera turn and the moving lift stay silent.
    const ACharacter* Walker=Cast<ACharacter>(Pawn);
    if (Locker || bLocked || bLiftBlackout || Pawn->IsHidden() || StepSounds.Num()!=6 ||
        (Walker && !Walker->GetCharacterMovement()->IsMovingOnGround()))
    {
        bHaveShoeLocation=false;
        return;
    }
    FVector At=Pawn->GetActorLocation();
    if (bTrackedPawn)
        if (const auto* Eye=Pawn->FindComponentByClass<UCameraComponent>()) At=Eye->GetComponentLocation();
    if (!bHaveShoeLocation)
    {
        LastShoeLocation=At;
        ShoeSampleTime=StepDistance=0.f;
        StillTime=1.f;
        bHaveShoeLocation=true;
        return;
    }
    ShoeSampleTime+=DeltaSeconds;
    if (ShoeSampleTime<.055f) return;
    const float Distance=FVector::Dist2D(At,LastShoeLocation);
    const float Speed=Distance/ShoeSampleTime;
    const bool Jump=ShoeSampleTime>.25f || Speed>FMath::Max(810.f,1.35f*FMath::Max(WardRunSpeed,WardWalkSpeed)) || FMath::Abs(At.Z-LastShoeLocation.Z)>65.;
    LastShoeLocation=At;
    StillTime=Speed<26.f ? StillTime+ShoeSampleTime : StillTime;
    ShoeSampleTime=0.f;
    if (Jump) { bHaveShoeLocation=false; return; }
    if (Speed<26.f) return;
    const float Stride=FMath::GetMappedRangeValueClamped(FVector2f(90.f,WardRunSpeed),FVector2f(ShortStride,LongStride),Speed);
    if (StillTime>.18f) StepDistance=Stride*.61f;
    StillTime=0.f;
    StepDistance+=Distance;
    if (StepDistance<Stride) return;
    StepDistance=FMath::Min(StepDistance-Stride,Stride*.42f);
    // Odd / even samples are the alternate feet of the same recording.
    const int32 Side=Footfalls%2;
    if (Side==0) LastPair=(LastPair+FMath::RandRange(1,2))%3;
    USoundWave* Wave=StepSounds[2*LastPair+Side];
    if (!Wave) return;
    const float Pace=FMath::Clamp((Speed-120.f)/FMath::Max(1.f,WardRunSpeed-120.f),0.f,1.f);
    const float Gain=FMath::Lerp(WalkGain,RunGain,Pace)*FMath::FRandRange(.93f,1.f);
    const float Pitch=FMath::FRandRange(.953f,1.017f)+Pace*.053f;
    UAudioComponent* Sound=UGameplayStatics::SpawnSound2D(this,Wave,Gain,Pitch);
    ++Footfalls;
    OnWardStep(Side!=0,Speed);
#if WITH_EDITOR
    if (FParse::Param(FCommandLine::Get(),TEXT("VessTest")))
        UE_LOG(LogTemp,Display,TEXT("Ward footfall %s speed=%.0f audio=%d"),*Wave->GetName(),Speed,int(Sound!=nullptr));
#else
    (void)Sound;
#endif
}

void AWardPlayer::DrawHint(AHUD* HUD, UCanvas* Canvas)
{
    if (!HUD || !GEngine || !GetOwner() || HUD->GetOwningPlayerController() != GetOwner()) return;
    if (ExitStarted>=0.) return;
    if (bMonitor)
    {
        if (Canvas) MonitorHUD(HUD,Canvas->SizeX,Canvas->SizeY);
        return;
    }
    if (!bTrackedPawn && Radio && Radio->HasPartner() && Canvas)
    {
        const TCHAR* Link=Radio->IsTransmitting()?TEXT("FUNK   SENDEN"):
            Radio->IsPartnerSpeaking()?TEXT("FUNK   LEITSTELLE"):TEXT("FUNK   [V]");
        HUD->DrawText(Link,FLinearColor(.57f,.86f,.77f),22,22,GEngine->GetMediumFont(),1.f);
    }
    if (bLiftBlackout)
    {
        if (Canvas) HUD->DrawRect(FLinearColor::Black,0,0,Canvas->SizeX,Canvas->SizeY);
        return;
    }
    if (bTrackedPawn || LiftRevealStart>=0.) return;
    int32 Width, Height;
    HUD->GetOwningPlayerController()->GetViewportSize(Width,Height);
    if (Width <= 0 || Height <= 0) return;
    const float X = Width*.5f, Y = Height*.5f;
    const float Scale = FMath::Clamp(Height/780.f,.9f,1.7f);
    const FLinearColor Mint(.68f,.95f,.84f);
    const FLinearColor Ink(.008f,.014f,.017f,.94f);
    auto Bar = [&](float Left, float Top, float Width, float Height, FLinearColor Color)
    {
        HUD->DrawRect(Color,Left,Top,Width,Height);
    };
    auto Caption = [&](const FString& Text, float Cy)
    {
        UFont* Font = GEngine->GetMediumFont();
        float W,H;
        HUD->GetTextSize(Text,W,H,Font);
        Bar(X-(W*.5f+16)*Scale,Cy-(H*.5f+8)*Scale,(W+32)*Scale,(H+16)*Scale,Ink);
        HUD->DrawText(Text,Mint,X-W*.5f*Scale,Cy-H*.5f*Scale,Font,Scale);
    };
    const double Now=GetWorld()->GetTimeSeconds();
    if (Story.IsValid())
    {
        const auto* Loop=Story.Get();
        if (!Loop->State().bFree)
        {
            const FString Meter=Loop->Chapter()+ (Loop->State().bPower ? TEXT("     NETZ AN") : TEXT("     STROM AUS"));
            float W,H;
            HUD->GetTextSize(Meter,W,H,GEngine->GetMediumFont());
            Bar(22,21,(W+35)*Scale,(H+20)*Scale,Ink);
            Bar(22,21,3,(H+20)*Scale,FLinearColor(.61f,.28f,.135f));
            HUD->DrawText(Meter,Mint,39,21+10*Scale,GEngine->GetMediumFont(),Scale);
            if (HUD->GetOwningPlayerController()->IsInputKeyDown(EKeys::Tab) || Now<HelpUntil || Loop->State().Evidence==7)
                Caption(Loop->Objective(),.24f*Y);
        }
        if (Now<MessageUntil)
        {
            TArray<FString> Lines;
            MessageBody.ParseIntoArrayLines(Lines);
            const float Start=1.84f*Y-Lines.Num()*21*Scale;
            const float Half=FMath::Min(390.f*Scale,X-22);
            Bar(X-Half,Start-42*Scale,2*Half,(59+21*Lines.Num())*Scale,Ink);
            Bar(X-Half,Start-42*Scale,3,(59+21*Lines.Num())*Scale,FLinearColor(.62f,.17f,.075f));
            HUD->DrawText(MessageTitle,FLinearColor(.94f,.655f,.38f),X-Half+21*Scale,Start-29*Scale,GEngine->GetMediumFont(),Scale*1.1f);
            for (int32 i=0;i<Lines.Num();++i)
                HUD->DrawText(Lines[i],FLinearColor(.92f,.9f,.81f),X-Half+21*Scale,Start+i*21*Scale,GEngine->GetMediumFont(),Scale);
        }
        if (Loop->State().bFree) return;
    }
    if (Locker)
    {
        Bar(0,0,2*X,.73f*Y,Ink);
        Bar(0,1.27f*Y,2*X,.73f*Y,Ink);
        Caption(TEXT("VERSTECKT     [ F / A ]   Schrank verlassen"),1.44f*Y);
        return;
    }
    if ((bExploreOnly || Story.IsValid()) && (Optics==EOptics::NightVision || bCameraCharging))
        DrawCamera(HUD,Width,Height,Scale);
    if (Batteries.bFinite) DrawBattery(HUD,Width,Scale);
    Bar(X-2,Y-2,4,4,Aim.IsValid()? Mint : FLinearColor(.8f,.8f,.8f,.6f));
    if (Batteries.Target.IsValid()) Caption(BatteryPrompt(),1.17f*Y);
    else if (Aim.IsValid()) Caption(FString(TEXT("[ F / A ]   ")) + Aim->Prompt(),(Aim->Kind()==EWardProp::Evidence ? 1.37f : 1.17f)*Y);
    if (Now<HelpUntil && Now>=MessageUntil)
        Caption(bExploreOnly?TEXT("L  Taschenlampe    ·    N  Nachtsicht    ·    F  Benutzen    ·    SHIFT  Rennen"):
            Story.IsValid()?TEXT("L  Taschenlampe    ·    N  Nachtsicht    ·    F  Benutzen    ·    TAB  Spuren    ·    SHIFT  Rennen"):
            TEXT("F  Interagieren     ·     SHIFT  Rennen     ·     Im Schrank verstecken"),1.8f*Y);
}

void AWardPlayer::ToggleOptics(EOptics Mode)
{
    if (Batteries.bFinite && Mode!=EOptics::Off)
    {
        const bool bCamera=Mode==EOptics::NightVision;
        Batteries.SelectedCamera=bCamera;
        if ((bCamera ? CameraRemaining : Batteries.LampRemaining)<=0.)
        {
            BatteryNotice(bCamera ? TEXT("KAMERA   LEER") : TEXT("LAMPE   LEER"));
            return;
        }
    }
    if (Mode==EOptics::NightVision && bCameraCharging) return;
    Optics=Optics==Mode ? EOptics::Off : Mode;
}

void AWardPlayer::UpdateTorch(APlayerController* PC, float DeltaSeconds)
{
    if (!BeamLight)
    {
        // Both cones share a lens and aim. The diffuse rim fades sooner and
        // casts shadows so it cannot light up the far side of a closed door.
        auto MakeCone=[this](USpotLightComponent* Parent,float Candela,float Inner,float Outer,float Radius)
        {
            auto* Cone=NewObject<USpotLightComponent>(this);
            if (Parent) Cone->SetupAttachment(Parent);
            Cone->SetMobility(EComponentMobility::Movable);
            Cone->SetIntensityUnits(ELightUnits::Candelas);
            Cone->SetIntensity(Candela);
            Cone->SetOuterConeAngle(Outer);
            Cone->SetInnerConeAngle(Inner);
            Cone->SetAttenuationRadius(Radius);
            Cone->SetLightColor(TorchColor);
            Cone->SetCastShadows(true);
            if (Parent) Cone->ShadowResolutionScale=.5f;
            Cone->RegisterComponent();
            return Cone;
        };
        BeamLight=MakeCone(nullptr,CoreCandela,11.f,TorchCone,bExploreOnly ? TorchRange : 1900.f);
        SpillLight=MakeCone(BeamLight,CoreCandela*SpillRatio,15.f,SpillCone,SpillRange);
        // Only this controller creates an IR illuminator. A broad, soft cone
        // covers the view and still respects walls in front of the camera.
        NightBeam=NewObject<USpotLightComponent>(this);
        NightBeam->SetMobility(EComponentMobility::Movable);
        NightBeam->SetVisibility(false);
        NightBeam->SetUseInverseSquaredFalloff(false);
        NightBeam->SetIntensityUnits(ELightUnits::Unitless);
        NightBeam->SetIntensity(NightBrightness);
        NightBeam->SetLightFalloffExponent(2.25f);
        NightBeam->SetOuterConeAngle(65.f);
        NightBeam->SetInnerConeAngle(41.f);
        NightBeam->SetAttenuationRadius(NightRange);
        NightBeam->SetLightColor(FLinearColor(.46f,1.f,.49f));
        NightBeam->SetCastShadows(true);
        NightBeam->RegisterComponent();
        NightGrade=NewObject<UPostProcessComponent>(this);
        NightGrade->bUnbound=true;
        NightGrade->Priority=80;
        NightGrade->bEnabled=false;
        FPostProcessSettings& Grade=NightGrade->Settings;
        Grade.bOverride_ColorSaturation=Grade.bOverride_ColorGain=true;
        Grade.ColorSaturation=FVector4(1.,1.,1.,0.);
        Grade.ColorGain=FVector4(NightTint.R,NightTint.G,NightTint.B,1.);
        Grade.bOverride_VignetteIntensity=true;
        Grade.VignetteIntensity=NightVignette;
        Grade.bOverride_FilmGrainIntensity=true;
        Grade.FilmGrainIntensity=NightGrain;
        NightGrade->RegisterComponent();
        Torch=NewObject<UStaticMeshComponent>(this);
        Torch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Torch->SetCastShadow(false);
        Torch->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,
            TEXT("/Game/SourceAssets/Props/TacticalFlashlight/SM_TacticalFlashlight.SM_TacticalFlashlight")));
        Torch->RegisterComponent();
        GripHand=NewObject<UStaticMeshComponent>(this);
        GripHand->SetupAttachment(Torch);
        GripHand->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        GripHand->SetCastShadow(false);
        GripHand->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Horror/SM_TorchGrip.SM_TorchGrip")));
        GripHand->RegisterComponent();
        BeamLight->AttachToComponent(Torch,FAttachmentTransformRules::SnapToTargetNotIncludingScale);
        BeamLight->SetRelativeLocation(FVector(8.55,0,0));
        // A faint reflection on the housing keeps the silhouette readable in the blackout.
        // Very short bounce light for the fabric and the front metal rim.
        // Both follow the grip and shut off along with the main beam.
        auto AddBounce=[this](FVector Position,float Candela,float Radius)
        {
            auto* Fill=NewObject<UPointLightComponent>(this);
            Fill->SetupAttachment(Torch);
            Fill->SetRelativeLocation(Position);
            Fill->SetCastShadows(false);
            Fill->SetIntensityUnits(ELightUnits::Candelas);
            Fill->SetIntensity(Candela);
            Fill->SetLightColor(FLinearColor(.86f,.91f,.98f));
            Fill->SetAttenuationRadius(Radius);
            Fill->RegisterComponent();
        };
        AddBounce(DesktopPose.UnrotateVector(FVector(-7,-9,10)),.014f,27.f);
        AddBounce(FVector(6.5,-5.5,5),.009f,10.f);
    }
    const EOptics Previous=Optics;
    static const FKey QuestB(TEXT("OculusTouch_Right_B_Click"));
    static const FKey QuestY(TEXT("OculusTouch_Left_Y_Click"));
    static const FKey PicoB(TEXT("PICO_Right_B_Click"));
    static const FKey PicoY(TEXT("PICO_Left_Y_Click"));
    if (PC->WasInputKeyJustPressed(EKeys::N) || PC->WasInputKeyJustPressed(QuestY) ||
        PC->WasInputKeyJustPressed(PicoY) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Top))
        ToggleOptics(EOptics::NightVision);
    else if (PC->WasInputKeyJustPressed(EKeys::L) || PC->WasInputKeyJustPressed(QuestB) ||
        PC->WasInputKeyJustPressed(PicoB) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Right))
        ToggleOptics(EOptics::Torch);
    FVector Eye;
    FRotator Rotation;
    PC->GetPlayerViewPoint(Eye,Rotation);
    const bool bEquipped=!Locker && (!Story.IsValid() || !Story->State().bFree);
    if (bEquipped && Previous!=Optics && (Previous==EOptics::Torch || Optics==EOptics::Torch))
        if (auto* Click=LoadObject<USoundWave>(nullptr,TEXT("/Game/Horror/Audio/S_TorchClick.S_TorchClick")))
            UGameplayStatics::PlaySound2D(this,Click,.39f);
    const bool bTrackedOptics=!bTrackedPawn || Optics!=EOptics::Torch || bLampTracked;
    AdvanceCamera(DeltaSeconds,bEquipped && bTrackedOptics && !bLiftBlackout);
    if (Batteries.bFinite) UpdateEmergencyLed(bEquipped && !bLiftBlackout,Eye,Rotation);
    UpdateHeadsetCamera(PC,bEquipped);
    const bool bNV=bEquipped && Optics==EOptics::NightVision;
    const bool bLamp=bEquipped && Optics==EOptics::Torch;
    NightGrade->bEnabled=bNV;
    NightBeam->SetVisibility(bNV);
    if (bNV) NightBeam->SetWorldLocationAndRotation(Eye+Rotation.Vector()*6.,Rotation);
    USceneComponent* Parent=bTrackedPawn ? TorchController.Get() :
        (PC->PlayerCameraManager ? PC->PlayerCameraManager->GetTransformComponent() : nullptr);
    if (Parent && Torch->GetAttachParent()!=Parent)
    {
        // Fix the barrel, the fist and the light to one parent. This also lets
        // OpenXR apply its render-thread late update to the whole assembly.
        Torch->AttachToComponent(Parent,FAttachmentTransformRules::SnapToTargetNotIncludingScale);
        if (bTrackedPawn)
        {
            Torch->SetRelativeLocationAndRotation(TrackedTorchOffset,TrackedTorchPose);
            BeamLight->SetRelativeRotation(FRotator::ZeroRotator);
        }
        else
        {
            Torch->SetRelativeLocationAndRotation(DesktopOffset,DesktopPose);
            const FVector Lens=DesktopOffset+DesktopPose.RotateVector(BeamLight->GetRelativeLocation());
            const FQuat LensDirection=(FVector(280,0,0)-Lens).Rotation().Quaternion();
            BeamLight->SetRelativeRotation(DesktopPose.Quaternion().Inverse()*LensDirection);
        }
    }
    const bool bHolding=bLamp && Parent && (!bTrackedPawn || bLampTracked);
    ShowGripHand(bHolding);
    if (Torch->IsVisible()!=bHolding) Torch->SetVisibility(bHolding,true);
    if (bHolding)
    {
        const FVector LightAt=BeamLight->GetComponentLocation();
        const FVector Forward=BeamLight->GetForwardVector();
        FHitResult Contact;
        const FCollisionQueryParams Query(SCENE_QUERY_STAT(BeamFocus),false,PC->GetPawn());
        // Keep the near field legible without sacrificing throw down the long halls.
        // In the rotunda the first visible steps are over ten metres past the doorway.
        // Extend just the core's distance compensation. Keep the wide spill at its original limit.
        const float Range=bExploreOnly ? 1120.f : 630.f;
        GetWorld()->LineTraceSingleByChannel(Contact,LightAt,LightAt+Forward*Range,ECC_Visibility,Query);
        const float Distance=Contact.bBlockingHit ? Contact.Distance : Range;
        const float Target=FMath::Max(.16f,CoreCandela*FMath::Square(Distance/630.f));
        const float Brightness=FMath::FInterpTo(BeamLight->Intensity,Target,DeltaSeconds,18.f);
        BeamLight->SetIntensity(Brightness);
        SpillLight->SetIntensity(FMath::Min(CoreCandela,Brightness)*SpillRatio);
    }
}

void AWardPlayer::UpdateStoryText(APlayerController* PC)
{
    if (!bTrackedPawn) { if (Reading) Reading->SetVisibility(false); return; }
    if (!Reading)
    {
        Reading=NewObject<UTextRenderComponent>(this);
        Reading->SetHorizontalAlignment(EHTA_Center);
        Reading->SetVerticalAlignment(EVRTA_TextCenter);
        Reading->SetWorldSize(2.85f);
        Reading->SetCastShadow(false);
        Reading->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Reading->SetTextRenderColor(FColor(245,231,195));
        Reading->RegisterComponent();
    }
    static const FKey QuestX(TEXT("OculusTouch_Left_X_Click"));
    const double Now=GetWorld()->GetTimeSeconds();
    const bool bNews=MessageUntil>Now;
    Reading->SetVisibility(bNews || Now<HelpUntil || PC->IsInputKeyDown(QuestX));
    if (!Reading->IsVisible()) return;
    FString Content=bNews ? MessageTitle+TEXT("\n")+MessageBody : Story->Chapter()+TEXT("\n")+Story->Objective()+TEXT("\nB  Lampe     Y  Nachtsicht     X  Spuren");
    Content.ReplaceInline(TEXT("\n"),TEXT("<br>"));
    if (!Reading->Text.EqualTo(FText::FromString(Content))) Reading->SetText(FText::FromString(Content));
    FVector Eye;
    FRotator Look;
    PC->GetPlayerViewPoint(Eye,Look);
    const FVector P=Eye+Look.RotateVector(FVector(139,0,-34));
    Reading->SetWorldLocationAndRotation(P,(Eye-P).Rotation());
}

void AWardPlayer::StoryMessage_Implementation(const FString& Heading,const FString& Text,float Seconds,bool bFade)
{
    MessageTitle=Heading;
    MessageBody=Text;
    MessageUntil=GetWorld()->GetTimeSeconds()+Seconds;
    auto* PC=Cast<APlayerController>(GetOwner());
    if (bFade && PC && PC->PlayerCameraManager)
    {
        PC->PlayerCameraManager->StartCameraFade(1.f,0.f,1.3f,FLinearColor::Black,true);
        HelpUntil=MessageUntil;
        Optics=EOptics::Torch;
    }
}

void AWardPlayer::ReturnToEntrance(bool bOutside,int32 Slot)
{
    auto* PC=Cast<APlayerController>(GetOwner());
    APawn* P=PC ? PC->GetPawn() : nullptr;
    if (!P) return;
    if (Locker)
    {
        if (Locker->IsOccupiedBy(P)) Locker->Use(P);
        Locker=nullptr;
        OnRep_Locker();
        ForceNetUpdate();
    }
    if (auto* Move=P->GetMovementComponent()) Move->StopMovementImmediately();
    const FRotator Facing(0,bOutside?0:90,0);
    const double Z=Cast<ACharacter>(P)?109.:9.;
    for (int32 i=0;i<12;i++)
    {
        const int32 Place=(Slot+i)%12;
        const double Offset=((Place+1)/2)*(Place%2 ? 110. : -110.);
        const FVector Loc=bOutside ? FVector(11100,900+Offset,Z) : FVector(Offset,-495,Z);
        if (!P->TeleportTo(Loc,Facing)) continue;
        PC->ClientSetLocation(P->GetActorLocation(),Facing);
        P->ForceNetUpdate();
        return;
    }
    UE_LOG(LogTemp,Warning,TEXT("Clinic could not place %s at the gate"),*P->GetName());
}

bool AWardPlayer::StoryInput(APlayerController* PC,FVector Origin,FVector AimDirection,bool bOtherTarget)
{
    if (!bExploreOnly || Locker || bLiftBlackout) return false;
    AVessStory* Plot=AVessStory::Find(GetWorld());
    if (!Plot || !Plot->TryAction(PC,Origin,AimDirection,bOtherTarget,false)) return false;
    ServerStoryUse(Origin,AimDirection,bOtherTarget);
    return true;
}

void AWardPlayer::ServerStoryUse_Implementation(FVector Origin,FVector Direction,bool bOtherTarget)
{
    if (bMonitor) return;
    if (Locker || GetWorld()->GetTimeSeconds()<NextUse) return;
    if (AVessStory* Plot=AVessStory::Find(GetWorld()))
        if (Plot->TryAction(Cast<APlayerController>(GetOwner()),Origin,Direction,bOtherTarget,true))
            NextUse=GetWorld()->GetTimeSeconds()+.22;
}
