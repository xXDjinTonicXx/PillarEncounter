#if WITH_EDITOR
#include "VessStory.h"
#include "ShaderCompiler.h"
#include "Materials/MaterialInterface.h"
#include "Components/MeshComponent.h"
#include "AsylumGhost.h"
#include "WardInteraction.h"
#include "WardLift.h"
#include "AssetCompilingManager.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"
#include "UnrealClient.h"

// Standalone functional test. Move to viewpoints, then exercise the normal
// interactions, gaze, doors, collision and time. Never force a story stage.
void RunVessTest(UWorld& World)
{
    struct FRun
    {
        int32 Step=0,Errors=0,StepsAtRest=0;
        FTimerHandle Timer,Walk,Transition;
        bool SawBlack=false,SawFade=false;
        TWeakObjectPtr<AAsylumGhost> Ghost;
        TWeakObjectPtr<AWardLift> Lift;
        TWeakObjectPtr<AWardProp> Generator,Gate,Office;
    };
    auto R=MakeShared<FRun>();
    FTimerManagerTimerParameters Options;
    Options.bLoop=true;
    Options.bMaxOncePerFrame=true;
    Options.FirstDelay=3.f;
    World.GetTimerManager().SetTimer(R->Timer,[&World,R]()
    {
        auto* PC=World.GetFirstPlayerController();
        auto* Hero=PC ? Cast<ACharacter>(PC->GetPawn()):nullptr;
        AVessStory* Plot=AVessStory::Find(&World);
        AWardPlayer* Player=nullptr;
        for (TActorIterator<AWardPlayer> It(&World);It;++It) if (It->GetOwner()==PC) Player=*It;
        auto Check=[&](bool Ok,const FString& Name)
        {
            if (!Ok) ++R->Errors;
            UE_LOG(LogTemp,Display,TEXT("VessTest %s %s"),Ok?TEXT("PASS"):TEXT("FAIL"),*Name);
        };
        auto Finish=[&]()
        {
            World.GetTimerManager().ClearTimer(R->Walk);
            World.GetTimerManager().ClearTimer(R->Transition);
            World.GetTimerManager().ClearTimer(R->Timer);
            UE_LOG(LogTemp,Display,TEXT("VessTest DONE failures=%d"),R->Errors);
            FPlatformMisc::RequestExit(false);
        };
        if (!Player || !Hero || !Plot)
        {
            if (World.GetTimeSeconds()<12.) return;
            Check(false,TEXT("actors")); Finish(); return;
        }
        auto Stand=[&](FVector At,FVector Look)
        {
            Hero->GetCharacterMovement()->StopMovementImmediately();
            Check(Hero->TeleportTo(At,FRotator::ZeroRotator),TEXT("clear ")+At.ToString());
            PC->SetControlRotation((Look-Hero->GetPawnViewLocation()).Rotation());
        };
        auto Shot=[&](const TCHAR* Name)
        {
            if (FParse::Param(FCommandLine::Get(),TEXT("WardShots")))
                FScreenshotRequest::RequestScreenshot(FString(TEXT("Rotunde_"))+Name,false,false);
        };
        auto Press=[&]()
        {
            FVector Eye; FRotator View;
            PC->GetPlayerViewPoint(Eye,View);
            return Player->StoryInput(PC,Eye,View.Vector(),Player->Focus(PC)!=nullptr);
        };
        auto Walk=[&](FVector Dir)
        {
            World.GetTimerManager().SetTimer(R->Walk,[Hero,Dir](){Hero->AddMovementInput(Dir);},.018f,true);
        };
        if (R->Step==1 && FParse::Param(FCommandLine::Get(),TEXT("GatePreview")))
        {
            Plot->PreviewFinale();
            R->Step=76;
        }
        switch (R->Step++)
        {
        case 0:
        {
            FAssetCompilingManager::Get().FinishAllCompilation();
            TSet<UMaterialInterface*> Warm;
            for (TActorIterator<AActor> It(&World);It;++It)
            {
                if (!It->IsA<AAsylumGhost>() && !It->ActorHasTag("AfterVess") &&
                    !It->ActorHasTag("BookFire") && !It->ActorHasTag("RagDoll")) continue;
                TInlineComponentArray<UMeshComponent*> Parts(*It);
                for (auto* Part:Parts)
                    for (auto* M:Part->GetMaterials()) if (M) Warm.Add(M);
            }
            for (auto* M:Warm) M->EnsureIsComplete();
            if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
            for (TActorIterator<AWardProp> It(&World);It;++It)
            {
                if (auto* L=Cast<AWardLift>(*It)) R->Lift=L;
                if (It->Kind()==EWardProp::Gate) R->Gate=*It;
                if (It->Kind()==EWardProp::Generator) R->Generator=*It;
                if (It->Kind()==EWardProp::Door && It->GetActorLocation().Equals(FVector(4620,-800,406),75.)) R->Office=*It;
            }
            Check(Player->TestBatteries(),TEXT("battery drain, swaps and pickup placement"));
            Check(R->Gate.IsValid() && R->Lift.IsValid() && R->Office.IsValid() && R->Generator.IsValid(),TEXT("shared actors"));
            if (R->Errors) {Finish();return;}
            Check(!R->Generator->Use(Hero) && !R->Lift->Use(Hero) && !R->Office->Use(Hero),TEXT("locked early"));
            if (!FParse::Param(FCommandLine::Get(),TEXT("GatePreview")))
            {
                Stand({6040,1290,110},{5510,638,138});
                R->Step=-7;
            }
            else Stand({3500,4160,110},{3500,3835,6});
            break;
        }
        case -7:
            Shot(TEXT("AufenthaltOffen"));break;
        case -6:
            Stand({5740,118,110},{5740,520,155});break;
        case -5:
            R->StepsAtRest=Player->TestFootfalls();
            Walk(FVector::RightVector);break;
        case -4:Shot(TEXT("Laufhand"));break;
        case -2:
            World.GetTimerManager().ClearTimer(R->Walk);
            Check(Hero->GetActorLocation().Y>388.,TEXT("walk through former north wall of lounge"));
            Check(Player->TestFootfalls()>=R->StepsAtRest+2,TEXT("walking triggers multiple footsteps"));
            Check(!Plot->ScoreWasPlayed("Lotte"),TEXT("unseen doll words silent"));
            Stand({3500,4160,110},{3500,3835,6});
            R->Step=1;break;
        case 1:Shot(TEXT("Hilferuf"));Walk(-FVector::RightVector);break;
        case 6:
            World.GetTimerManager().ClearTimer(R->Walk);
            Check(Hero->GetActorLocation().Y>3610,TEXT("stair grille blocks walking"));
            Check(Plot->ScoreWasPlayed("Hilferuf"),TEXT("music on entrance message"));
            R->StepsAtRest=Player->TestFootfalls();
            Stand({3500,4120,110},{3500,3760,137});break;
        case 7:
            R->Ghost=AAsylumGhost::PreviewRotunde(World,true);
            if (R->Ghost.IsValid())
            {
                TInlineComponentArray<UMeshComponent*> Parts(R->Ghost.Get());
                for (auto* Part:Parts)
                    for (auto* M:Part->GetMaterials())
                        if (M)
                        {
                            M->EnsureIsComplete();
                            UE_LOG(LogTemp,Display,TEXT("Ghost test material %s"),*M->GetName());
                        }
            }
            break;
        case 9:Shot(TEXT("GeistLauscht"));break;
        case 13:Shot(TEXT("GeistAngriff"));break;
        case 14:
            Check(R->Ghost.IsValid() && R->Ghost->IsPresent(),TEXT("ghost visible"));
            AAsylumGhost::PreviewRotunde(World,false);
            Stand({1783,3893,110},{2080,3964,209});break;
        case 15:Shot(TEXT("Puppenwunsch"));break;
        case 16:
            Check(Player->TestFootfalls()==R->StepsAtRest,TEXT("no footsteps at rest or during teleport"));
            Check(Plot->ScoreWasPlayed("Lotte"),TEXT("doll message music before pickup"));
            Stand({885,5480,110},{885,5652,119});break;
        case 17:Shot(TEXT("Lotte"));break;
        case 18:Check(Press(),TEXT("take rag doll")); Stand({1885,3633,110},{1885,3985,69});break;
        case 19:Shot(TEXT("Tragen"));break;
        case 20:Check(Press(),TEXT("throw through open door"));break;
        case 23:
            Check(Plot->Stage()==EVessStage::Tremor,TEXT("landed inside cell and tremor"));
            Stand({3500,4110,110},{3500,3190,228});break;
        case 27:
            Check(Plot->Stage()==EVessStage::Nurse,TEXT("upper ward opened"));
            Shot(TEXT("TreppeFrei"));
            break;
        case 28:
            Check(!R->Generator->Use(Hero),TEXT("no power before nurse writing"));
            Stand({-206,-1189,510},{-205,-1610,622});break;
        case 30:
            Check(Plot->Stage()==EVessStage::Nurse && Plot->ScoreWasPlayed("Nachtwache"),
                TEXT("horror while reading before power unlock"));
            Shot(TEXT("Schwesternruf"));break;
        case 32:
            Check(Plot->Stage()==EVessStage::Power,TEXT("read nurse writing"));
            Stand({1730,3570,-284},R->Generator->TargetPoint());break;
        case 33:
            Player->ServerUse(Player->Focus(PC));
            Check(Plot->Stage()==EVessStage::Letter && R->Generator->HasPower(),TEXT("started generator"));
            break;
        case 34:
            Check(Plot->Locked(R->Lift.Get()) && Plot->Locked(R->Office.Get()),TEXT("neither lift nor office before letter"));
            Stand({4613,1075,510},{4889,1170,621});break;
        case 35:Shot(TEXT("Liebesbrief"));break;
        case 36:
            Check(Plot->Stage()==EVessStage::Letter && Plot->ScoreWasPlayed("Brief"),
                TEXT("sad score while reading before elevator opens"));break;
        case 38:Check(Plot->Stage()==EVessStage::Lift,TEXT("read last words"));Stand({3100,-731,510},{3100,-960,551});break;
        case 41:
            Check(R->Lift->Phase()==ELiftStep::Boarding,TEXT("auto opening"));
            Stand({3100,-1140,510},{3100,-1310,570});break;
        case 54:
            Check(R->Lift->Phase()==ELiftStep::Street && Hero->GetActorLocation().X>20500,TEXT("street"));
            Check(!Plot->ScoreWasPlayed("Rueckkehr"),TEXT("no return cue on the sidewalk"));
            Shot(TEXT("Trugbild"));
            World.GetTimerManager().SetTimer(R->Transition,[R,PC]()
            {
                if (!PC->PlayerCameraManager) return;
                const float Alpha=PC->PlayerCameraManager->FadeAmount;
                const TCHAR* Capture=nullptr;
                if (!R->SawBlack && Alpha>.999f)
                {
                    R->SawBlack=true;
                    Capture=TEXT("RueckkehrSchwarz");
                }
                else if (R->SawBlack && !R->SawFade && Alpha>.38f && Alpha<.58f)
                {
                    R->SawFade=true;
                    Capture=TEXT("RueckkehrHalb");
                }
                if (Capture && FParse::Param(FCommandLine::Get(),TEXT("WardShots")))
                    FScreenshotRequest::RequestScreenshot(FString(TEXT("Rotunde_"))+Capture,false,false);
            },.032f,true);
            Walk(FVector::RightVector);break;
        case 56:World.GetTimerManager().ClearTimer(R->Walk);break;
        case 59:
            Check(Plot->Stage()==EVessStage::Office && Hero->GetActorLocation().X<3800 && Hero->GetActorLocation().Y>3900,TEXT("false escape and return"));
            Check(Plot->ScoreWasPlayed("Rueckkehr") && !Plot->ScoreWasPlayed("Vess"),
                  TEXT("passenger hears horror before reading the floor"));
            break;
        case 61:
            World.GetTimerManager().ClearTimer(R->Transition);
            Check(R->SawBlack && R->SawFade && PC->PlayerCameraManager->FadeAmount<.01f,
                TEXT("black, partial fade and full visibility"));
            Shot(TEXT("RueckkehrHell"));break;
        case 62:PC->SetControlRotation(FRotator(-27,-90,0));break;
        case 63:Shot(TEXT("Feuerzeichen"));break;
        case 64:
            Check(Plot->ScoreWasPlayed("Vess"),TEXT("horror on Vess floor message"));
            Stand({4620,-609,510},{4620,-805,519});break;
        case 65:Player->ServerUse(Player->Focus(PC));Check(R->Office->IsActive(),TEXT("office now usable"));break;
        case 68:Stand({6260,-1077,510},{6260,-1225,416});break;
        case 69:Shot(TEXT("Ritual"));Check(Press(),TEXT("ignite book"));break;
        case 73:Shot(TEXT("Buchbrand"));break;
        case 75:Stand({5720,-1170,510},{6390,-1185,555});break;
        case 76:
            if (!FParse::Param(FCommandLine::Get(),TEXT("GatePreview"))) Shot(TEXT("BrennendesBuero"));
            break;
        case 79:
            Check(Plot->Stage()==EVessStage::Released,TEXT("binding destroyed"));
            Check(Player->EscapeSeconds>0 && Player->EscapeSeconds<=55,TEXT("escape timer active"));
            Stand({3500,4120,110},{3500,3000,245});
            Plot->ExpireForTest();
            break;
        case 80:
            Check(FVector::Dist2D(Hero->GetActorLocation(),FVector(6260,-1077,0))<435. && Player->EscapeSeconds>50 &&
                Plot->Stage()==EVessStage::Released,TEXT("missed exit returns to book with the story intact"));
            break;
        case 84:Stand({5720,-1170,510},{6390,-1185,555});break;
        case 86:Shot(TEXT("FeuerArchiv"));break;
        case 87:Stand({3500,4120,110},{3500,3000,245});break;
        case 89:
        {
            int32 Lit=0;
            for (TActorIterator<AActor> It(&World);It;++It)
                if (It->ActorHasTag("WardInferno") && !It->IsHidden() && !It->GetActorEnableCollision()) ++Lit;
            Check(Lit>=25,FString::Printf(TEXT("non-blocking fire spreads, %d burning"),Lit));
            Shot(TEXT("Klinikbrand"));break;
        }
        case 90:
            Stand({3484,4210,110},{3484,5500,301});break;
        case 91:Player->ServerUse(Player->Focus(PC));break;
        case 95:Shot(TEXT("AusgangFrei"));Walk(FVector::RightVector);break;
        case 101:
            Check(Plot->Stage()==EVessStage::Outside && Hero->GetActorLocation().Y>4600 && Hero->GetActorLocation().Y<6100,TEXT("walk straight outside the same gate"));
            PC->SetControlRotation(FRotator(2,90,0));break;
        case 103:
            World.GetTimerManager().ClearTimer(R->Walk);
            Check(FMath::Abs(Hero->GetActorLocation().Z-100.)<30. && !Hero->GetCharacterMovement()->IsFalling(),
                TEXT("solid outside path ")+Hero->GetActorLocation().ToString());
            Check(!PC->IsLookInputIgnored() && PC->GetControlRotation().Vector().Y>.92,
                TEXT("forest ahead, look input remains active"));
            Shot(TEXT("Waldweg"));break;
        case 106:
            Check(!Player->ShowingEndCard(),TEXT("no early title before turn"));
            PC->SetControlRotation(FRotator(11,-90,0));break;
        case 108:
            Check(PC->GetControlRotation().Vector().Y<-.92,TEXT("look back at the house"));
            Shot(TEXT("HausRueckblick"));break;
        case 115:
            Check(Player->ShowingEndCard() && PC->IsMoveInputIgnored(),TEXT("THE END visible and movement stopped"));
            Shot(TEXT("TheEnd"));break;
        case 117:
            if (!FParse::Param(FCommandLine::Get(),TEXT("GatePreview")))
                for (const TCHAR* Cue : {TEXT("Jagd"),TEXT("Lotte"),TEXT("Nachtwache"),
                        TEXT("Brief"),TEXT("Fahrt"),TEXT("Vess")})
                    Check(Plot->ScoreWasPlayed(FName(Cue)),FString(TEXT("score "))+Cue);
            Check(Plot->ScoreWasPlayed("Heimweg"),TEXT("score Heimweg"));
            Finish();break;
        }
    },.45f,Options);
}
// Test a real encounter in the long north corridor. Only the initial waiting
// time is shortened. The spawn site, variant, perception and chase are live.
void RunWardHuntTest(UWorld& World)
{
    struct FHunt
    {
        FTimerHandle Timer;
        bool Placed=false,Approach=false,Seen=false;
        double Distance=0.;
    };
    auto Run=MakeShared<FHunt>();
    World.GetTimerManager().SetTimer(Run->Timer,[Run,&World]()
    {
        auto* PC=World.GetFirstPlayerController();
        auto* Player=PC?Cast<ACharacter>(PC->GetPawn()):nullptr;
        if (!Player) return;
        if (!Run->Placed)
        {
            Run->Placed=Player->TeleportTo(FVector(2710,209,111),FRotator::ZeroRotator);
            PC->SetControlRotation(FRotator::ZeroRotator);
        }
        for (TActorIterator<AAsylumGhost> It(&World);It;++It)
        {
            if (It->IsPresent())
            {
                const double D=FVector::Dist2D(Player->GetActorLocation(),It->GetActorLocation());
                if (!Run->Seen)
                {
                    Run->Seen=true; Run->Distance=D;
                    const FVector Eye=Player->GetPawnViewLocation();
                    const FVector Body=It->GetActorLocation()+FVector(0,0,124);
                    const bool Rear=PC->GetControlRotation().Vector().Dot((Body-Eye).GetSafeNormal2D())<-.5;
                    if (!Rear && !World.LineTraceTestByChannel(Eye,Body,ECC_Visibility,FCollisionQueryParams(NAME_None,true,Player)))
                    {
                        UE_LOG(LogTemp,Error,TEXT("WardHunt FAIL visible materialisation"));
                        FPlatformMisc::RequestExit(false);
                        return;
                    }
                    UE_LOG(LogTemp,Display,TEXT("WardHunt spawned %.0f cm"),D);
                }
                PC->SetControlRotation((It->GetActorLocation()+FVector(0,0,124)-Player->GetPawnViewLocation()).Rotation());
                if (!Run->Approach && It->IsHunting() && D<384. && D<Run->Distance-250.)
                {
                    Run->Approach=true;
                    UE_LOG(LogTemp,Display,TEXT("WardHunt pursuing %.0f cm"),D);
                    FScreenshotRequest::RequestScreenshot(TEXT("Rotunde_Jagd"),false,false);
                }
            }
            if (Run->Approach && !It->IsPresent() && FVector::Dist2D(Player->GetActorLocation(),FVector(3500,4120,0))<150.)
            {
                UE_LOG(LogTemp,Display,TEXT("WardHunt PASS caught, entrance restored, ghost gone"));
                World.GetTimerManager().ClearTimer(Run->Timer);
                FPlatformMisc::RequestExit(false);
                return;
            }
        }
        if (World.GetTimeSeconds()>52.)
        {
            UE_LOG(LogTemp,Error,TEXT("WardHunt FAIL timeout"));
            World.GetTimerManager().ClearTimer(Run->Timer);
            FPlatformMisc::RequestExit(false);
        }
    },.1f,true,3.f);
}
#endif
