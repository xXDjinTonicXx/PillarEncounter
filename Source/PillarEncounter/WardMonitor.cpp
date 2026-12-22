#include "WardInteraction.h"
#include "WardRadio.h"
#include "VessStory.h"
#include "Camera/CameraActor.h"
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
#include "UnrealClient.h"

// Only the joining PC owns this view. The camera and its IR illuminator
// never replicate back into the runner's dark ward.
void AWardPlayer::Observe(APlayerController* PC)
{
    if (HasAuthority())
    {
        if (APawn* Extra=PC->GetPawn())
        {
            UE_LOG(LogTemp,Display,TEXT("Ward monitor: releasing %s"),*Extra->GetName());
            PC->UnPossess();
            Extra->Destroy();
        }
        return;
    }
    if (!PC->IsLocalController()) return;
    if (!Monitor.IsValid())
    {
        Stations.Reset();
        for (TActorIterator<AActor> It(GetWorld());It;++It)
        {
            if (!It->ActorHasTag("WardMonitor")) continue;
            FStation& FeedPoint=Stations.AddDefaulted_GetRef();
            FeedPoint.Pose=It->GetActorTransform();
            for (const FName& Tag:It->Tags)
            {
                FString Name=Tag.ToString();
                if (Name.RemoveFromStart(TEXT("Index="))) FeedPoint.Index=FCString::Atoi(*Name);
                if (Name.RemoveFromStart(TEXT("Room="))) FeedPoint.Room=Name.ToUpper();
            }
        }
        if (Stations.IsEmpty()) return;
        Stations.Sort([](const FStation& A,const FStation& B){return A.Index<B.Index;});
        PC->bAutoManageActiveCameraTarget=false;
        Monitor=GetWorld()->SpawnActor<ACameraActor>();
        if (!Monitor.IsValid()) return;
        UCameraComponent* Lens=Monitor->GetCameraComponent();
        Lens->SetFieldOfView(90.f);
        Lens->bConstrainAspectRatio=false;
        FPostProcessSettings& Grade=Lens->PostProcessSettings;
        Grade.bOverride_ColorSaturation=Grade.bOverride_ColorGain=true;
        Grade.bOverride_VignetteIntensity=Grade.bOverride_FilmGrainIntensity=true;
        Grade.ColorSaturation=FVector4(.18,.18,.18,1.);
        Grade.ColorGain=FVector4(.73,1.15,.91,1.);
        Grade.VignetteIntensity=.57f;
        Grade.FilmGrainIntensity=.36f;
        auto* IR=NewObject<USpotLightComponent>(Monitor.Get());
        IR->SetupAttachment(Lens);
        IR->SetRelativeLocation(FVector(17,0,0));
        IR->SetLightColor(FLinearColor(.61f,1.f,.72f));
        IR->SetIntensityUnits(ELightUnits::Candelas);
        IR->SetIntensity(125.f);
        IR->SetAttenuationRadius(2360.f);
        IR->SetInnerConeAngle(28.f);
        IR->SetOuterConeAngle(56.f);
        IR->SetCastShadows(true);
        IR->RegisterComponent();
        SelectFeed(0);
        PC->SetInputMode(FInputModeGameOnly());
        PC->bShowMouseCursor=false;
        UE_LOG(LogTemp,Display,TEXT("Ward monitor: %d stations"),Stations.Num());
    }
    if (PC->GetViewTarget()!=Monitor.Get()) PC->SetViewTarget(Monitor.Get());
    if (auto* Plot=AVessStory::Find(GetWorld()); Plot && Plot->Stage()==EVessStage::Outside)
    {
        if (!bExteriorFeed)
        {
            bExteriorFeed=true;
            const FTransform Entrance=Plot->EntrancePose();
            const FVector Out=-Entrance.GetUnitAxis(EAxis::X);
            const FVector Tower=Entrance.GetLocation()+Out*1430.+FVector(0,0,350.);
            Monitor->SetActorLocationAndRotation(Tower,
                (Entrance.GetLocation()+FVector(0,0,461)-Tower).Rotation());
            Monitor->FindComponentByClass<USpotLightComponent>()->SetVisibility(false);
            Monitor->GetCameraComponent()->PostProcessBlendWeight=0.f;
            PC->PlayerCameraManager->SetGameCameraCutThisFrame();
            ChangedFeed=GetWorld()->GetTimeSeconds();
            Plot->PlayEpilogue();
        }
        else if (Plot->HasEndTitle() && !EndTitle) ShowEndTitle(PC);
        return;
    }
    if (PC->WasInputKeyJustPressed(EKeys::E) || PC->WasInputKeyJustPressed(EKeys::Right) ||
        PC->WasInputKeyJustPressed(EKeys::MouseScrollUp)) SelectFeed(Feed+1);
    else if (PC->WasInputKeyJustPressed(EKeys::Q) || PC->WasInputKeyJustPressed(EKeys::Left) ||
        PC->WasInputKeyJustPressed(EKeys::MouseScrollDown)) SelectFeed(Feed-1);
}

void AWardPlayer::SelectFeed(int32 Index)
{
    if (Stations.IsEmpty() || !Monitor.IsValid()) return;
    Feed=(Index+Stations.Num())%Stations.Num();
    const auto& Point=Stations[Feed];
    Monitor->SetActorLocationAndRotation(Point.Pose.GetLocation(),Point.Pose.GetRotation());
    ChangedFeed=GetWorld()->GetTimeSeconds();
    if (auto* PC=Cast<APlayerController>(GetOwner()); PC && PC->PlayerCameraManager)
        PC->PlayerCameraManager->SetGameCameraCutThisFrame();
}

void AWardPlayer::MonitorHUD(AHUD* HUD,float W,float H)
{
    if (!GEngine || W<1 || H<1 || EndTitle) return;
    const float S=FMath::Clamp(W/1360.f,.52f,1.65f);
    const float Pad=25.f*S;
    const FLinearColor Phosphor(.55f,1.f,.74f), Pale(.8f,.93f,.87f);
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
    const double Age=GetWorld()->GetTimeSeconds()-ChangedFeed;
    if (Age<.12) HUD->DrawRect(FLinearColor(.005f,.03f,.017f,1.f-float(Age/.12)),0,0,W,H);
    if (bExteriorFeed) return;
    for (float Y=0;Y<H;Y+=5.f) HUD->DrawRect(FLinearColor(0,0,0,.065f),0,Y,W,1.f);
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
    Text(FString::Printf(TEXT("[Q]    %02d / %02d    [E]      KAMERA WECHSELN"),Feed+1,Stations.Num()),
        Pad+13*S,H-Pad-28*S,Pale);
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
    if (Clock>(HasAuthority()?72.:34.)) { Finish(false);return; }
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
        if (Age>16. && CheckedFeed==1 && Gate->IsActive())
        {
            AVessStory::Find(GetWorld())->PreviewFinale();
            PC->SetControlRotation(FRotator(0,90,0));
            CheckedFeed=2;
        }
        if (CheckedFeed==2 && Age<20. && PC->GetPawn()) PC->GetPawn()->AddMovementInput(FVector::RightVector);
        if (Age>21. && CheckedFeed==2)
        {
            PC->SetControlRotation(FRotator(10,-90,0));
            CheckedFeed=3;
        }
        if (Age>29.) Finish(CheckedFeed==3 && EndTitle && AVessStory::Find(GetWorld())->HasEndTitle());
        return;
    }
    if (!bMonitor || !Monitor.IsValid() || Stations.Num()<2) return;
    if (CheckedFeed<0)
    {
        if (Age<6. || !Gate->IsActive()) return;
        APawn* Runner=nullptr;
        for (TActorIterator<APawn> It(GetWorld());It;++It)
            if (It->IsA<ACharacter>() && !It->IsHidden() && It->GetPlayerState()) Runner=*It;
        if (!Runner) return;
        UE_LOG(LogTemp,Display,TEXT("WardCoop monitor sees %s and open gate, own pawn=%d"),*Runner->GetName(),int(PC->GetPawn()!=nullptr));
        if (PC->GetPawn()!=nullptr || PC->GetViewTarget()!=Monitor.Get()) { Finish(false);return; }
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
    if (CheckedFeed==Stations.Num())
    {
        SelectFeed(-1);
        const bool Reverse=Feed==Stations.Num()-1;
        SelectFeed(Feed+1);
        if (!Reverse || Feed!=0 || PC->GetViewTarget()!=Monitor.Get()) Finish(false);
        ++CheckedFeed;
        return;
    }
    if (CheckedFeed!=Feed) { SelectFeed(CheckedFeed);return; }
    const auto& Point=Stations[Feed];
    if (FVector::Dist(PC->PlayerCameraManager->GetCameraLocation(),Point.Pose.GetLocation())>5.)
    {
        UE_LOG(LogTemp,Display,TEXT("WardCoop camera mismatch %s"),*PC->PlayerCameraManager->GetCameraLocation().ToString());
        Finish(false);return;
    }
    FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("Rotunde_Kamera%02d"),Point.Index),false,false);
    UE_LOG(LogTemp,Display,TEXT("WardCoop live %02d %s"),Point.Index,*Point.Room);
    ++CheckedFeed;
}
#endif
