#include "WardInteraction.h"
#include "ClinicLoop.h"
#include "Components/SpotLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/TextRenderComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/PawnMovementComponent.h"

#include "Camera/PlayerCameraManager.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Net/UnrealNetwork.h"

AWardPlayer::AWardPlayer()
{
    PrimaryActorTick.bCanEverTick = true;
    bReplicates = true;
    bOnlyRelevantToOwner = true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void AWardPlayer::BeginPlay()
{
    Super::BeginPlay();
    AHUD::OnHUDPostRender.AddUObject(this, &AWardPlayer::DrawHint);
}

void AWardPlayer::EndPlay(const EEndPlayReason::Type Reason)
{
    AHUD::OnHUDPostRender.RemoveAll(this);
    if (HasAuthority() && Locker && CurrentPawn.IsValid() && Locker->IsOccupiedBy(CurrentPawn.Get()))
        Locker->Use(CurrentPawn.Get());
    Super::EndPlay(Reason);
}

void AWardPlayer::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AWardPlayer, Locker);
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
        const FVector Delta = It->TargetPoint() - Eye;
        if (Delta.SizeSquared() > 225.*225.) continue;
        const double Score = FVector::DotProduct(Delta.GetSafeNormal(),Forward);
        if (Score <= Best) continue;
        if (GetWorld()->LineTraceSingleByChannel(Hit,Eye,It->TargetPoint(),ECC_Visibility,Query) && Hit.GetActor()==*It)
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
            Character->GetCharacterMovement()->MaxWalkSpeed = bRun ? 580.f : 330.f;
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
    if (!Pawn || !IsValid(Target) || Now < NextUse) return;
    if (Locker)
    {
        if (Target != Locker || !Locker->IsOccupiedBy(Pawn)) return;
    }
    else
    {
        // Validate reach and obstruction using server geometry even for remote XR cameras.
        FVector Eyes = Pawn->GetPawnViewLocation();
        if (Eyes.Z < Pawn->GetActorLocation().Z+20 && !Cast<ACharacter>(Pawn)) Eyes.Z += 145;
        if (FVector::DistSquared(Eyes,Target->TargetPoint()) > 315.*315.) return;
        FHitResult Hit;
        FCollisionQueryParams Query(SCENE_QUERY_STAT(WardUse),false,Pawn);
        if (GetWorld()->LineTraceSingleByChannel(Hit,Eyes,Target->TargetPoint(),ECC_Visibility,Query)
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
    APlayerController* PC = Cast<APlayerController>(GetOwner());
    if (!PC)
    {
        if (HasAuthority()) Destroy();
        return;
    }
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
        if (PC->IsLocalController()) PrepareHands(Pawn);
        SetSpeed(false);
        HelpUntil = GetWorld()->GetTimeSeconds() + 10;
        bRunning = false;
    }
    if (!PC->IsLocalController() || !Pawn) return;
    if (!Story.IsValid()) Story=AClinicLoop::Find(GetWorld());
    bHasPointer=false;
    if (bTrackedPawn) UpdateHands(PC);
    if (Story.IsValid()) { UpdateTorch(PC,DeltaSeconds); UpdateStoryText(PC); }
    Aim = Focus(PC);
    static const FKey QuestA(TEXT("OculusTouch_Right_A_Click"));
    static const FKey PicoA(TEXT("PICO_Right_A_Click"));
    const bool bUse = PC->WasInputKeyJustPressed(EKeys::F) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom)
        || PC->WasInputKeyJustPressed(QuestA) || PC->WasInputKeyJustPressed(PicoA);
    if (Aim.IsValid() && bUse && GetWorld()->GetTimeSeconds() - LastHandUse > .25) ServerUse(Aim.Get());
    const bool bWantsSprint = !Locker && (PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::Gamepad_LeftThumbstick));
    if (bRunning != bWantsSprint)
    {
        bRunning = bWantsSprint;
        SetSpeed(bRunning);
        ServerSprint(bRunning);
    }
}

void AWardPlayer::DrawHint(AHUD* HUD, UCanvas* Canvas)
{
    if (bTrackedPawn || !HUD || !GEngine || !GetOwner() || HUD->GetOwningPlayerController() != GetOwner()) return;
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
    if (Story.IsValid() && (Optics==EOptics::NightVision || bCameraCharging))
        DrawCamera(HUD,Width,Height,Scale);
    Bar(X-2,Y-2,4,4,Aim.IsValid()? Mint : FLinearColor(.8f,.8f,.8f,.6f));
    if (Aim.IsValid()) Caption(FString(TEXT("[ F / A ]   ")) + Aim->Prompt(),(Aim->Kind()==EWardProp::Evidence ? 1.37f : 1.17f)*Y);
    if (Now<HelpUntil && Now>=MessageUntil)
        Caption(Story.IsValid()?TEXT("L  Taschenlampe    ·    N  Nachtsicht    ·    F  Benutzen    ·    TAB  Spuren    ·    SHIFT  Rennen"):
            TEXT("F  Interagieren     ·     SHIFT  Rennen     ·     Im Schrank verstecken"),1.8f*Y);
}

void AWardPlayer::ToggleOptics(EOptics Mode)
{
    if (Mode==EOptics::NightVision && bCameraCharging) return;
    Optics=Optics==Mode ? EOptics::Off : Mode;
}

void AWardPlayer::UpdateTorch(APlayerController* PC, float DeltaSeconds)
{
    constexpr float CoreCandela=19.f;
    constexpr float SpillRatio=.115f;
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
            Cone->SetLightColor(FLinearColor(1.f,.92f,.77f));
            Cone->SetCastShadows(true);
            if (Parent) Cone->ShadowResolutionScale=.5f;
            Cone->RegisterComponent();
            return Cone;
        };
        BeamLight=MakeCone(nullptr,CoreCandela,11.f,28.f,1900.f);
        SpillLight=MakeCone(BeamLight,CoreCandela*SpillRatio,15.f,57.f,1150.f);
        // Only this controller creates an IR illuminator. A broad, soft cone
        // covers the view and still respects walls in front of the camera.
        NightBeam=NewObject<USpotLightComponent>(this);
        NightBeam->SetMobility(EComponentMobility::Movable);
        NightBeam->SetVisibility(false);
        NightBeam->SetUseInverseSquaredFalloff(false);
        NightBeam->SetIntensityUnits(ELightUnits::Unitless);
        NightBeam->SetIntensity(1.12f);
        NightBeam->SetLightFalloffExponent(2.25f);
        NightBeam->SetOuterConeAngle(65.f);
        NightBeam->SetInnerConeAngle(41.f);
        NightBeam->SetAttenuationRadius(1900.f);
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
        Grade.ColorGain=FVector4(.43,1.,.49,1.);
        Grade.bOverride_VignetteIntensity=true;
        Grade.VignetteIntensity=.76f;
        Grade.bOverride_FilmGrainIntensity=true;
        Grade.FilmGrainIntensity=.26f;
        NightGrade->RegisterComponent();
        Torch=NewObject<UStaticMeshComponent>(this);
        Torch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Torch->SetCastShadow(false);
        Torch->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,
            TEXT("/Game/SourceAssets/Props/TacticalFlashlight/SM_TacticalFlashlight.SM_TacticalFlashlight")));
        Torch->RegisterComponent();
        // A faint reflection on the housing keeps the silhouette readable in the blackout.
        auto* Fill=NewObject<UPointLightComponent>(this);
        Fill->SetupAttachment(Torch);
        Fill->SetRelativeLocation(FVector(-6,-8,11));
        Fill->SetCastShadows(false);
        Fill->SetIntensityUnits(ELightUnits::Candelas);
        Fill->SetIntensity(.009f);
        Fill->SetLightColor(FLinearColor(.62f,.77f,.85f));
        Fill->SetAttenuationRadius(21.f);
        Fill->RegisterComponent();
    }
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
    const bool bEquipped=!Locker && !Story->State().bFree;
    AdvanceCamera(DeltaSeconds,bEquipped);
    UpdateHeadsetCamera(PC,bEquipped);
    const bool bNV=bEquipped && Optics==EOptics::NightVision;
    const bool bLamp=bEquipped && Optics==EOptics::Torch;
    NightGrade->bEnabled=bNV;
    NightBeam->SetVisibility(bNV);
    if (bNV) NightBeam->SetWorldLocationAndRotation(Eye+Rotation.Vector()*6.,Rotation);
    BeamLight->SetVisibility(bLamp);
    SpillLight->SetVisibility(bLamp);
    Torch->SetVisibility(bLamp && (!bTrackedPawn || bHasPointer),true);
    const FRotator AimRotation=bHasPointer ? PointerPose.Rotator() : Rotation;
    const FVector Origin=bHasPointer ? PointerPose.GetLocation() : Eye+Rotation.RotateVector(FVector(31,15,-14));
    const FRotator Housing=bHasPointer ? AimRotation : (Eye+Rotation.Vector()*158-Origin).Rotation();
    Torch->SetWorldLocationAndRotation(Origin,Housing);
    const FVector LightAt=bHasPointer ? Origin+AimRotation.Vector()*9. : Eye+Rotation.Vector()*8.;
    BeamLight->SetWorldLocationAndRotation(LightAt,AimRotation);
    if (BeamLight->IsVisible())
    {
        FHitResult Contact;
        const FCollisionQueryParams Query(SCENE_QUERY_STAT(BeamFocus),false,PC->GetPawn());
        // Keep the near field legible without sacrificing throw down the long halls.
        GetWorld()->LineTraceSingleByChannel(Contact,LightAt,LightAt+AimRotation.Vector()*630.,ECC_Visibility,Query);
        const float Target=Contact.bBlockingHit ? FMath::Max(.16f,CoreCandela*FMath::Square(Contact.Time)) : CoreCandela;
        const float Brightness=FMath::FInterpTo(BeamLight->Intensity,Target,DeltaSeconds,18.f);
        BeamLight->SetIntensity(Brightness);
        SpillLight->SetIntensity(Brightness*SpillRatio);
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
