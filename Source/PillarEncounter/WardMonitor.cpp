#include "WardInteraction.h"
#include "WardRadio.h"
#include "VessStory.h"
#include "WardCameraPawn.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SpotLightComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "InputKeyEventArgs.h"
#include "UnrealClient.h"

// Only the joining PC owns this view. The camera and its IR illuminator
// never replicate back into the runner's dark ward.
void AWardPlayer::Observe(APlayerController* PC)
{
    if (HasAuthority() && !Cast<AWardCameraPawn>(PC->GetPawn()))
    {
        // The existing controller Blueprint can finish its asynchronous spawn
        // after login. Replace only this role's extra walking pawn.
        APawn* Extra=PC->GetPawn();
        if (!Monitor.IsValid())
        {
            UClass* CameraClass=LoadClass<AWardCameraPawn>(nullptr,
                TEXT("/Game/Horror/Rotunde/Blueprints/BP_CameraPawn.BP_CameraPawn_C"));
            FActorSpawnParameters Params;
            Params.Owner=PC;
            Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            Monitor=GetWorld()->SpawnActor<AWardCameraPawn>(CameraClass ? CameraClass : AWardCameraPawn::StaticClass(),Params);
        }
        if (!Monitor.IsValid()) return;
        PC->Possess(Monitor.Get());
        if (PC->GetPawn()==Monitor.Get() && IsValid(Extra)) Extra->Destroy();
    }
    if (!PC->IsLocalController()) return;
    auto* Active=Cast<AWardCameraPawn>(PC->GetPawn());
    if (!Active) return;
    if (!bViewInitialized || Monitor.Get()!=Active)
    {
        bViewInitialized=true;
        Monitor=Active;
        PC->bAutoManageActiveCameraTarget=false;
        PC->SetInputMode(FInputModeGameOnly());
        PC->bShowMouseCursor=false;
        Active->RefreshCameras();
    }
    if (PC->GetViewTarget()!=Active) PC->SetViewTarget(Active);
    if (auto* Plot=AVessStory::Find(GetWorld()); Plot && Plot->Stage()==EVessStage::Outside)
    {
        if (!Active->bExteriorFeed)
        {
            Active->ShowExterior(Plot->EntrancePose());
            PC->PlayerCameraManager->SetGameCameraCutThisFrame();
            Plot->PlayEpilogue();
        }
        else if (Plot->HasEndTitle() && !EndTitle) ShowEndTitle(PC);
    }
    // Old levels without the Blueprint still have basic controls.
    if (Active->GetClass()==AWardCameraPawn::StaticClass())
    {
        if (PC->WasInputKeyJustPressed(EKeys::E)) Active->NextCamera();
        if (PC->WasInputKeyJustPressed(EKeys::Q)) Active->PreviousCamera();
    }
}

void AWardPlayer::MonitorHUD(AHUD* HUD,float W,float H)
{
    if (!GEngine || W<1 || H<1 || EndTitle) return;
    const float S=FMath::Clamp(W/1360.f,.52f,1.65f);
    const float Pad=25.f*S;
    if (!Monitor.IsValid()) return;
    const auto& Stations=Monitor->Stations;
    const int32 Feed=Monitor->Feed;
    const FLinearColor Phosphor=Monitor->Phosphor, Pale(.8f,.93f,.87f);
    const FLinearColor Black(.003f,.009f,.007f,.87f);
    auto Text=[&](const FString& T,float X,float Y,FLinearColor C,float Factor=1.f)
    {
        HUD->DrawText(T,C,X,Y,GEngine->GetMediumFont(),Factor*S);
    };
    if (!Stations.IsValidIndex(Feed))
    {
        Text(TEXT("KEIN SIGNAL"),Pad,Pad,Pale);
        return;
    }
    const double Age=GetWorld()->GetTimeSeconds()-Monitor->ChangedFeed;
    const double Fade=Monitor->FadeDuration;
    if (Age<Fade && Fade>0.) HUD->DrawRect(FLinearColor(.005f,.03f,.017f,1.f-float(Age/Fade)),0,0,W,H);
    if (Monitor->bExteriorFeed) return;
    if (Monitor->Scanlines>0.f)
        for (float Y=0;Y<H;Y+=5.f) HUD->DrawRect(FLinearColor(0,0,0,Monitor->Scanlines),0,Y,W,1.f);
    HUD->DrawRect(Black,Pad,Pad,332*S,45*S);
    HUD->DrawRect(Phosphor,Pad,Pad,3*S,45*S);
    const auto& Station=Stations[Feed];
    Text(FString::Printf(TEXT("CAM %02d"),Station.Index),Pad+15*S,Pad+12*S,Phosphor,1.16f);
    Text(Station.Room,Pad+114*S,Pad+12*S,Pale,1.16f);
    const int32 T=int32(GetWorld()->GetTimeSeconds());
    HUD->DrawRect(Black,W-Pad-178*S,Pad,178*S,45*S);
    HUD->DrawRect(FLinearColor(.92f,.057f,.032f),W-Pad-161*S,Pad+18*S,9*S,9*S);
    Text(FString::Printf(TEXT("REC   %02d:%02d:%02d"),T/3600,(T/60)%60,T%60),W-Pad-142*S,Pad+14*S,Pale);
    HUD->DrawRect(Black,Pad,H-Pad-40*S,335*S,40*S);
    Text(FString::Printf(TEXT("%02d / %02d      %s"),Feed+1,Stations.Num(),*Monitor->KeyHint),
        Pad+13*S,H-Pad-28*S,Pale);
    if (GetNetMode()==NM_Standalone)
    {
        Text(TEXT("VORSCHAU"),W-Pad-118*S,H-Pad-28*S,Pale);
        return;
    }
    const TCHAR* State=Radio->IsTransmitting()?TEXT("FUNK    SENDEN"):
        Radio->IsPartnerSpeaking()?TEXT("FUNK    EMPFANG"):TEXT("[V]    SPRECHEN");
    HUD->DrawRect(Black,W-Pad-178*S,H-Pad-40*S,178*S,40*S);
    Text(State,W-Pad-157*S,H-Pad-28*S,Phosphor);
}

#if WITH_EDITOR
// Two standalone processes on the same machine exercise the actual listen
// server and joining client. No simulated players or microphone input.
void AWardPlayer::CheckCoop(APlayerController* PC)
{
    const double Clock=GetWorld()->GetTimeSeconds();
    auto Finish=[&](bool Ok)
    {
        UE_LOG(LogTemp,Display,TEXT("WardCoop %s %s"),Ok?TEXT("PASS"):TEXT("FAIL"),HasAuthority()?TEXT("runner"):TEXT("monitor"));
        FPlatformMisc::RequestExit(false);
    };
    if (Clock>(HasAuthority()?85.:50.)) { Finish(false);return; }
    if (!Radio->HasPartner() && CoopStarted<0.) return;
    if (CoopStarted<0.) CoopStarted=Clock;
    const double Age=Clock-CoopStarted;
    AWardProp* Gate=nullptr;
    for (TActorIterator<AWardProp> It(GetWorld());It;++It)
        if (It->Kind()==EWardProp::Gate) Gate=*It;
    if (!Gate) return;
    if (HasAuthority())
    {
        if (CheckedFeed<0 && Age>3.5 && PC->GetPawn())
        {
            UE_LOG(LogTemp,Display,TEXT("WardCoop runner %s at %s"),*PC->GetPawn()->GetName(),*PC->GetPawn()->GetActorLocation().ToString());
            ServerUse(Gate);
            CheckedFeed=0;
        }
        if (Age>6. && CheckedFeed==0)
        {
            UE_LOG(LogTemp,Display,TEXT("WardCoop server gate open=%d"),int(Gate->IsActive()));
            CheckedFeed=1;
        }
        if (Age>24. && CheckedFeed==1 && Gate->IsActive())
        {
            AVessStory::Find(GetWorld())->PreviewFinale();
            PC->SetControlRotation(FRotator(0,90,0));
            CheckedFeed=2;
        }
        if (CheckedFeed==2 && Age<28. && PC->GetPawn()) PC->GetPawn()->AddMovementInput(FVector::RightVector);
        if (Age>29. && CheckedFeed==2)
        {
            PC->SetControlRotation(FRotator(10,-90,0));
            CheckedFeed=3;
        }
        if (Age>37.) Finish(CheckedFeed==3 && EndTitle && AVessStory::Find(GetWorld())->HasEndTitle());
        return;
    }
    if (!bMonitor || !Monitor.IsValid() || Monitor->Stations.Num()<2) return;
    const auto& Stations=Monitor->Stations;
    int32& Feed=Monitor->Feed;
    double& ChangedFeed=Monitor->ChangedFeed;
    const bool bExteriorFeed=Monitor->bExteriorFeed;
    if (CheckedFeed<0)
    {
        if (Age<6. || !Gate->IsActive()) return;
        APawn* Runner=nullptr;
        for (TActorIterator<APawn> It(GetWorld());It;++It)
            if (It->IsA<ACharacter>() && !It->IsHidden() && It->GetPlayerState()) Runner=*It;
        if (!Runner) return;
        UE_LOG(LogTemp,Display,TEXT("WardCoop monitor sees %s and open gate, own pawn=%d"),*Runner->GetName(),int(PC->GetPawn()!=nullptr));
        if (PC->GetPawn()!=Monitor.Get() || PC->GetViewTarget()!=Monitor.Get() || Monitor->GetClass()->GetFName()!="BP_CameraPawn_C") { Finish(false);return; }
        CheckedFeed=0;
        ChangedFeed=Clock;
    }
    if (Clock-ChangedFeed<.38) return;
    if (CheckedFeed>Stations.Num())
    {
        if (bExteriorFeed && CheckedFeed==Stations.Num()+1)
        {
            FScreenshotRequest::RequestScreenshot(TEXT("Rotunde_LeitstelleTor"),false,false);
            ++CheckedFeed;
        }
        if (EndTitle && CheckedFeed==Stations.Num()+2)
        {
            // Wait for the new mesh's render proxy before capturing the title.
            ++CheckedFeed;
            ChangedFeed=Clock;
        }
        if (CheckedFeed==Stations.Num()+3 && Clock-ChangedFeed>.53)
        {
            FScreenshotRequest::RequestScreenshot(TEXT("Rotunde_LeitstelleEnde"),false,false);
            ++CheckedFeed;
            ChangedFeed=Clock;
        }
        if (CheckedFeed==Stations.Num()+4 && Clock-ChangedFeed>.4) Finish(true);
        return;
    }
    // Send real player input through the pawn's Blueprint, including wraparound.
    auto Press=[&](FKey Key)
    {
        const auto Device=FInputDeviceId::CreateFromInternalId(0);
        PC->InputKey(FInputKeyEventArgs(nullptr,Device,Key,IE_Pressed,1.f,false,FPlatformTime::Cycles64()));
        PC->InputKey(FInputKeyEventArgs(nullptr,Device,Key,IE_Released,0.f,false,FPlatformTime::Cycles64()));
        // Input takes effect next frame. Leave this frame's image visible until then.
    };
    if (CheckedFeed==Stations.Num())
    {
        // Cross the boundary in both directions. Check each press on a later
        // frame so that a dropped or double binding cannot pass unnoticed.
        const FKey Keys[]={EKeys::E,EKeys::Q,EKeys::Right,EKeys::Left,EKeys::MouseScrollUp,EKeys::MouseScrollDown,EKeys::E};
        const int32 Expected=TestKeyStep%2==0 ? Stations.Num()-1 : 0;
        if (bExteriorFeed || Feed!=Expected || PC->GetViewTarget()!=Monitor.Get())
        {
            UE_LOG(LogTemp,Error,TEXT("WardCoop step %d expected %d got %d outside=%d age=%.2f"),TestKeyStep,Expected,Feed,int(bExteriorFeed),Age);
            Finish(false);
            return;
        }
        if (TestKeyStep<UE_ARRAY_COUNT(Keys)) { Press(Keys[TestKeyStep++]); return; }
        UE_LOG(LogTemp,Display,TEXT("WardCoop all six Blueprint inputs and wraparound OK"));
        ++CheckedFeed;
        return;
    }
    if (CheckedFeed!=Feed && CheckedFeed==0) { Monitor->SelectFeed(0); return; }
    if (CheckedFeed!=Feed || bExteriorFeed) { Finish(false);return; }
    const auto& Point=Stations[Feed];
    if (FVector::Dist(PC->PlayerCameraManager->GetCameraLocation(),Point.Pose.GetLocation())>5.)
    {
        UE_LOG(LogTemp,Display,TEXT("WardCoop camera mismatch %s"),*PC->PlayerCameraManager->GetCameraLocation().ToString());
        Finish(false);return;
    }
    FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("Rotunde_Kamera%02d"),Point.Index),false,false);
    UE_LOG(LogTemp,Display,TEXT("WardCoop live %02d %s"),Point.Index,*Point.Room);
    ++CheckedFeed;
    if (CheckedFeed<Stations.Num())
        Press(CheckedFeed%3==1 ? EKeys::E : CheckedFeed%3==2 ? EKeys::Right : EKeys::MouseScrollUp);
}
#endif
