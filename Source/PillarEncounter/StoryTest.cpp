#if WITH_EDITOR
#include "ClinicLoop.h"
#include "Camera/PlayerCameraManager.h"
#include "Sound/SoundWave.h"
#include "WardInteraction.h"
#include "AsylumGhost.h"
#include "AssetCompilingManager.h"
#include "Components/SpotLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/TextRenderComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/PointLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "NavigationSystem.h"
#include "NavigationPath.h"
#include "TimerManager.h"
#include "UnrealClient.h"

// Standalone game integration test. Every page is reached from the walkable side
// and read via the same range, visibility, RPC and hand checks used in the game.
void RunStoryTest(UWorld& World)
{
    struct FTest
    {
        FTimerHandle Steps,Walk;
        int32 Step=0,Errors=0,OpticsStep=0;
        FTransform LampOffset;
        int32 LampSamples=0;
        bool bLampStable=true;
        bool bShots=FParse::Param(FCommandLine::Get(),TEXT("WardShots"));
    };
    TSharedRef<FTest> R=MakeShared<FTest>();
    FTimerManagerTimerParameters Options;
    Options.bLoop=true;
    Options.bMaxOncePerFrame=true;
    Options.FirstDelay=2.;
    World.GetTimerManager().SetTimer(R->Steps,[&World,R]()
    {
        auto* PC=World.GetFirstPlayerController();
        auto* Hero=PC ? Cast<ACharacter>(PC->GetPawn()):nullptr;
        auto* S=AClinicLoop::Find(&World);
        AWardPlayer* Player=nullptr;
        for (TActorIterator<AWardPlayer> It(&World); It; ++It) if (It->GetOwner()==PC) Player=*It;
        auto Check=[&](bool Ok,const TCHAR* Desc)
        {
            if (!Ok) ++R->Errors;
            UE_LOG(LogTemp,Display,TEXT("StoryTest %s [%d] %s"),Ok?TEXT("PASS"):TEXT("FAIL"),R->Step-1,Desc);
        };
        auto Finish=[&]()
        {
            World.GetTimerManager().ClearTimer(R->Steps);
            World.GetTimerManager().ClearTimer(R->Walk);
            UE_LOG(LogTemp,Display,TEXT("StoryTest DONE failures=%d"),R->Errors);
            FPlatformMisc::RequestExit(false);
        };
        if (!S || !Hero || !Player)
        {
            if (World.GetTimeSeconds()<10) return;
            Check(false,TEXT("player and story available")); Finish(); return;
        }
        auto Find=[&](EWardProp Type,int32 Record=-1)->AWardProp*
        {
            for (TActorIterator<AWardProp> It(&World);It;++It)
                if (It->Kind()==Type && It->RecordIndex()==Record) return *It;
            return nullptr;
        };
        auto Stand=[&](FVector Pos,FVector Target)
        {
            Hero->GetCharacterMovement()->StopMovementImmediately();
            Check(Hero->TeleportTo(Pos,FRotator::ZeroRotator),TEXT("test position clear"));
            PC->SetControlRotation((Target-Hero->GetPawnViewLocation()).Rotation());
        };
        auto Shot=[&](const TCHAR* Name)
        {
            if (R->bShots) FScreenshotRequest::RequestScreenshot(FString(Name),false,false);
        };
        auto ViewPage=[&](int32 I)
        {
            const auto& Info=AClinicLoop::Page(I);
            const FVector Normal=FRotator(0,Info.Yaw,0).Vector();
            FVector From=Info.Point+Normal*(I==8?152:127);
            From.Z=Info.Point.Z>500 ? 710 : 110;
            Stand(From,Info.Point);
        };
        auto Read=[&](int32 I,bool bVR=false)
        {
            auto* P=Find(EWardProp::Evidence,I);
            Check(P && Player->Focus(PC)==P,TEXT("page visible at crosshair"));
            if (!P) return;
            if (bVR)
            {
                FWardHandPose Hands[2];
                const FVector At=P->TargetPoint()+P->GetActorForwardVector()*55;
                Hands[0]={true,At,At,-P->GetActorForwardVector(),1.,0.};
                Player->ProcessHands(PC,Hands);
                Hands[0].Trigger=0.f;
                Player->ProcessHands(PC,Hands);
            }
            else Player->ServerUse(P);
            Check((S->Run.Evidence&(1<<(I%3)))!=0,TEXT("clue recorded"));
        };
        auto Exit=[&](){Stand({8410,900,108},{8560,900,145});};
        auto Entry=[&](){return FVector::Dist2D(Hero->GetActorLocation(),FVector(0,-495,0))<80;};
        auto GridIs=[&](bool bOn)
        {
            int32 Seen=0;
            for (TActorIterator<APointLight> It(&World);It;++It)
                if (It->ActorHasTag(TEXT("WardGrid")))
                {
                    if (It->GetLightComponent()->IsVisible()!=bOn) return false;
                    ++Seen;
                }
            return Seen>25 && S->Run.bPower==bOn;
        };
        auto Path=[&](FVector A,FVector B)
        {
            auto* P=UNavigationSystemV1::FindPathToLocationSynchronously(&World,A,B);
            return P && P->IsValid() && !P->IsPartial();
        };
        switch (R->Step++)
        {
        case 0:
            if (R->bShots) FAssetCompilingManager::Get().FinishAllCompilation();
            Check(Entry() && GridIs(false),TEXT("entry and blackout"));
            Check(Player->BeamLight && Player->BeamLight->IsVisible() && Player->Torch && Player->Torch->GetStaticMesh(),TEXT("equipped flashlight"));
            Check(Player->GripHand && Player->GripHand->GetStaticMesh() &&
                Player->GripHand->GetAttachParent()==Player->Torch && Player->GripHand->IsVisible() &&
                Player->BeamLight->GetAttachParent()==Player->Torch &&
                Player->Torch->GetAttachParent()==PC->PlayerCameraManager->GetTransformComponent(),TEXT("fixed camera, grip and lens hierarchy"));
            R->LampOffset=Player->Torch->GetRelativeTransform();
            {
                // Supply the same transform and tracking flag as the right controller.
                auto* Grip=NewObject<USceneComponent>(Hero);
                Grip->RegisterComponent();
                Player->bTrackedPawn=true;
                Player->TorchController=Grip;
                Player->bLampTracked=true;
                Player->UpdateTorch(PC,0.f);
                Grip->SetWorldLocationAndRotation(Hero->GetPawnViewLocation()+FVector(38,18,-15),FRotator(-15,40,26));
                Check(Player->Torch->GetAttachParent()==Grip &&
                    Player->GripHand->GetComponentTransform().Equals(Grip->GetComponentTransform(),.001) &&
                    Player->BeamLight->GetForwardVector().Equals(Grip->GetForwardVector(),.001),
                    TEXT("XR flashlight follows simulated right grip translation and rotation"));
                Player->bLampTracked=false;
                Player->UpdateTorch(PC,0.f);
                Check(!Player->Torch->IsVisible() && !Player->GripHand->IsVisible() && !Player->BeamLight->IsVisible() &&
                    Player->Torch->GetAttachParent()==Grip,TEXT("lost tracking hides flashlight without switching hands"));
                Player->bLampTracked=true;
                Player->UpdateTorch(PC,0.f);
                Check(Player->GripHand->IsVisible() && Player->BeamLight->IsVisible() &&
                    Player->Torch->GetAttachParent()==Grip,TEXT("tracking recovery restores flashlight on same grip"));
                Player->PrepareHands(Hero);
                Player->UpdateTorch(PC,0.f);
                Grip->DestroyComponent();
            }
            for (const TCHAR* Name : {TEXT("Hinge"),TEXT("DoorClose"),TEXT("Locker"),TEXT("LockerClose"),
                TEXT("Switch"),TEXT("SwitchOff"),TEXT("TorchClick"),TEXT("Diesel"),TEXT("Breath"),
                TEXT("Whisper"),TEXT("Trace"),TEXT("Return"),TEXT("Release")})
            {
                const FString AudioPath=FString::Printf(TEXT("/Game/Horror/Audio/S_%s.S_%s"),Name,Name);
                auto* Take=LoadObject<USoundWave>(nullptr,*AudioPath);
                Check(Take && Take->GetDuration()>.05f,*AudioPath);
            }
            Check(Player->SpillLight && Player->SpillLight->IsVisible() &&
                Player->SpillLight->GetAttachParent()==Player->BeamLight &&
                Player->SpillLight->OuterConeAngle>Player->BeamLight->OuterConeAngle &&
                Player->SpillLight->AttenuationRadius<Player->BeamLight->AttenuationRadius &&
                Player->SpillLight->CastShadows,TEXT("wide shadowed spill follows lamp"));
            Check(!Find(EWardProp::Switch)->Use(Hero),TEXT("no light without power"));
            Check(S->Deadline==0 && S->NextAppearance>World.GetTimeSeconds(),TEXT("no ghost on arrival"));
            for (auto G:S->Spirits) Check(G.IsValid() && !G->IsPresent(),TEXT("dormant ghost"));
            S->bQuiet=true;
            S->NextAppearance=0;
            Stand({5150,900,110},{8150,900,164});
            S->UpdateEncounter(World.GetTimeSeconds());
            Check(S->Deadline==0,TEXT("quiet pass suppresses encounter even when due"));
            S->bQuiet=false;
            S->UpdateEncounter(World.GetTimeSeconds());
            Check(S->Deadline>0 && S->Spirits.IsValidIndex(S->LastSpawn) && S->Spirits[S->LastSpawn]->IsPresent(),
                TEXT("intermittent apparition in distant clear corridor"));
            S->UpdateEncounter(World.GetTimeSeconds()+35.);
            Check(S->Deadline==0 && S->NextAppearance>=World.GetTimeSeconds()+71.,TEXT("apparition disappears and leaves a long respite"));
            S->bQuiet=true;
            Player->HelpUntil=0;
            Stand({-84,-95,110},{0,-770,189});
            break;
        case 2:
        {
            using EOptics=AWardPlayer::EOptics;
            const int32 Stage=R->OpticsStep++;
            // Screenshot requests complete at the end of the frame. Do not
            // teleport or change the view until the following test step.
            switch (Stage)
            {
            case 0: Shot(TEXT("StoryGate")); break;
            case 1: Player->ToggleOptics(EOptics::Torch); break;
            case 2:
                Check(!Player->BeamLight->IsVisible() && !Player->SpillLight->IsVisible() && !Player->NightBeam->IsVisible() &&
                    !Player->NightGrade->bEnabled,TEXT("both optics off in blackout"));
                Shot(TEXT("StoryBlackout"));
                break;
            case 3:
                Player->ToggleOptics(EOptics::NightVision);
                Player->AdvanceCamera(47.,true);
                Check(Player->CameraTimecode()==TEXT("00:00:47") && Player->BatteryPercent()==74 &&
                    Player->RecordingLampOn(),TEXT("recording counter and battery drain"));
                break;
            case 4:
                Check(Player->NightBeam->IsVisible() && Player->NightGrade->bEnabled &&
                    !Player->BeamLight->IsVisible() && !Player->SpillLight->IsVisible() && !Player->Torch->IsVisible() && !Player->GripHand->IsVisible(),TEXT("night vision replaces torch"));
                Shot(TEXT("StoryNVGate"));
                break;
            case 5:
                Check(!Player->RecordingLampOn(),TEXT("record light blinks"));
                Stand({810,-28,108},{1860,101,168});
                break;
            case 6: Shot(TEXT("StoryNVHall")); break;
            case 7: Player->ToggleOptics(EOptics::Torch); break;
            case 8:
                Check(!Player->NightBeam->IsVisible() && !Player->NightGrade->bEnabled &&
                    Player->BeamLight->IsVisible(),TEXT("switch from camera to flashlight"));
                Check(Player->SpillLight->IsVisible() && Player->SpillLight->Intensity>0.f &&
                    Player->SpillLight->Intensity<Player->BeamLight->Intensity &&
                    Player->SpillLight->GetComponentTransform().Equals(Player->BeamLight->GetComponentTransform()),
                    TEXT("spill stays softer and aligned after camera switch"));
                Shot(TEXT("StoryTorchHall"));
                break;
            case 9: Stand({-105,-315,108},{-61,181,145}); break;
            case 10: Shot(TEXT("StoryTorchLobby")); break;
            case 11: Stand({1370,-28,108},{1110,198,170}); break;
            case 12: Shot(TEXT("StoryTorchA02")); break;
            case 13: Stand({-250,-255,108},{-400,-765,163}); break;
            case 14: Shot(TEXT("StoryWindow")); break;
            case 15:
            {
                const double Paused=Player->CameraTime;
                Player->AdvanceCamera(3.,true);
                Check(Player->CameraTime==Paused && Player->BatteryPercent()>74,TEXT("stowing camera pauses counter and recharges"));
                Player->ToggleOptics(EOptics::NightVision);
                Player->AdvanceCamera(3.,false);
                Check(Player->CameraTime==Paused,TEXT("no recording inside locker"));
                Player->AdvanceCamera(Player->CameraRemaining-9.,true);
                break;
            }
            case 16:
                Check(Player->BatteryPercent()<=5 && !Player->bCameraCharging,TEXT("low charge warning"));
                Shot(TEXT("StoryNVLow"));
                break;
            case 17:
                Player->bTrackedPawn=true;
                Player->UpdateHeadsetCamera(PC,true);
                Check(Player->CameraReadout && Player->CameraReadout->IsVisible() &&
                    Player->CameraIndicator && Player->CameraIndicator->IsVisible(),TEXT("headset camcorder text"));
                Player->bTrackedPawn=false;
                Player->UpdateHeadsetCamera(PC,true);
                Check(!Player->CameraReadout->IsVisible() && !Player->CameraIndicator->IsVisible(),TEXT("hide headset display on desktop"));
                Player->AdvanceCamera(20.,true);
                Player->ToggleOptics(EOptics::NightVision);
                Check(Player->Optics==EOptics::Torch && Player->BatteryPercent()==0 && Player->bCameraCharging,
                    TEXT("flat battery selects flashlight and blocks immediate restart"));
                break;
            case 18:
                Check(Player->BeamLight->IsVisible() && Player->SpillLight->IsVisible() && !Player->NightBeam->IsVisible() &&
                    !Player->NightGrade->bEnabled,TEXT("blackout fallback lights"));
                Shot(TEXT("StoryNVCharging"));
                break;
            case 19:
                Player->AdvanceCamera(5.,true);
                Player->ToggleOptics(EOptics::NightVision);
                Check(Player->Optics==EOptics::NightVision && !Player->bCameraCharging,TEXT("camera available after recovery"));
                Player->ToggleOptics(EOptics::Torch);
                Player->AdvanceCamera(90.,true);
                Check(Player->BatteryPercent()==100,TEXT("full battery capped at 100 percent"));
                break;
            }
            if (Stage<19) --R->Step;
            break;
        }
        case 3: Stand({475,-484,110},{688,-484,108}); break;
        case 4:
        {
            auto* P=Find(EWardProp::Generator);
            Check(P && Player->Focus(PC)==P,TEXT("generator reachable"));
            if (P) Player->ServerUse(P);
            Check(GridIs(true),TEXT("generator powers lights"));
            break;
        }
        case 5: Shot(TEXT("StoryPower")); break;
        case 6: ViewPage(0);break;
        case 7: Shot(TEXT("StoryPaper"));break;
        case 8: Read(0,true);break;
        case 9: Read(0); Check(S->Run.Evidence==1,TEXT("repeat does not double count"));break;
        case 10: Exit();break;
        case 11:
            Check(Entry() && S->Run.Pass==1 && S->Run.Phase==1 && !S->Run.Evidence && GridIs(false),TEXT("failed pass repeats same night"));
            Stand({0,735,110},{0,2050,730});
            World.GetTimerManager().SetTimer(R->Walk,[Hero,PC,Player,R]()
            {
                Hero->AddMovementInput(FVector::RightVector);
                const auto& View=PC->PlayerCameraManager->GetCameraCacheView();
                const FTransform Expected=R->LampOffset*FTransform(View.Rotation,View.Location);
                ++R->LampSamples;
                R->bLampStable &= Player->Torch->GetComponentTransform().Equals(Expected,.01) &&
                    Player->GripHand->GetComponentTransform().Equals(Expected,.01);
            },.018f,true);
            break;
        case 15:
            Check(Player->Torch->GetRelativeTransform().Equals(R->LampOffset) &&
                Player->GripHand->GetComponentTransform().Equals(Player->Torch->GetComponentTransform(),.001),
                TEXT("hand and flashlight stay fixed relative to moving camera on stairs"));
            Shot(TEXT("StoryStairs"));break;
        case 22:
            World.GetTimerManager().ClearTimer(R->Walk);
            Check(R->LampSamples>10 && R->bLampStable,TEXT("grip and barrel track the rendered camera throughout the climb"));
            UE_LOG(LogTemp,Display,TEXT("StoryTest upstairs %s"),*Hero->GetActorLocation().ToString());
            Check(Hero->GetActorLocation().Z>680 && Hero->GetActorLocation().Y>2060,TEXT("character climbs stairs"));
            Check(Path({0,2250,611},{2400,670,611}),TEXT("upper landing reaches operating theatre"));
            Check(Path({720,-350,611},{1640,-450,611}),TEXT("archive side entrance"));
            Check(Path({4700,900,12},{-4700,900,12}),TEXT("ground floor links connected"));
            Check(Path({4700,900,12},{0,3010,12}) && Path({-4700,900,12},{0,3010,12}),TEXT("both links reach rear arcade"));
            Stand({2400,816,713},{2400,-50,662});
            break;
        case 24: Player->HelpUntil=0; Player->MessageUntil=0; Shot(TEXT("StoryTheatre"));break;
        case 25: ViewPage(0);break;
        case 26: Read(0);break;
        case 27: ViewPage(1);break;
        case 28: Shot(TEXT("StoryBlood"));break;
        case 29: Read(1,true);break;
        case 30: ViewPage(2);break;
        case 31: Read(2);break;
        case 32: Exit();break;
        case 33:
            Check(Entry() && S->Run.Phase==2 && !Find(EWardProp::Evidence,0) && S->Alterations.Num()>0,TEXT("second night changes building and pages"));
            ViewPage(3);break;
        case 34: Read(3);break;
        case 35: ViewPage(4);break;
        case 36: Read(4);break;
        case 37: ViewPage(5);break;
        case 38: Read(5);break;
        case 39: Exit();break;
        case 40:
            Check(Entry() && S->Run.Phase==3 && S->Alterations.Num()>5,TEXT("third night returns to changed entrance"));
            ViewPage(8);break;
        case 41:
            Player->ServerUse(Find(EWardProp::Evidence,8));
            Check(S->Run.Evidence==0,TEXT("ritual needs both names"));
            break;
        case 42: ViewPage(6);break;
        case 43: Read(6);break;
        case 44: ViewPage(7);break;
        case 45: Read(7);break;
        case 46: ViewPage(8);break;
        case 47: Read(8,true);break;
        case 48: Check(S->Run.Evidence==7 && S->bQuiet,TEXT("souls released"));Exit();break;
        case 49: Check(S->Run.bFree && Hero->GetActorLocation().X>10500,TEXT("final exit reaches courtyard"));break;
        case 54: Shot(TEXT("StoryFreedom"));break;
        case 56:
            S->CrossThreshold();
            Check(S->Run.Pass==4 && S->Run.bFree && Hero->GetActorLocation().X>10500 && Hero->GetActorLocation().Z>90,TEXT("no return after escape"));
            Finish();break;
        default: break;
        }
    },.45f,Options);
}
#endif
