#if WITH_EDITOR

#include "WardInteraction.h"
#include "ClinicLoop.h"
#include "AsylumGhost.h"
#include "AssetCompilingManager.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "StaticMeshResources.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "NavigationSystem.h"
#include "TimerManager.h"
#include "UnrealClient.h"

// Run in a disposable standalone session on either Asylum map with -WardSmoke.
// Desktop actions use key events. XR steps inject world poses after OpenXR sampling.
void RunWardSmokeTest(UWorld& World)
{
    struct FRun
    {
        int32 Step = 0;
        int32 Failures = 0;
        FTimerHandle Timer;
        TWeakObjectPtr<AWardPlayer> Input;
        TWeakObjectPtr<AWardProp> Door, Switch, Locker;
        TWeakObjectPtr<AAsylumGhost> Ghost, Other;
        FVector Start, DoorCenter;
        bool bShots = FParse::Param(FCommandLine::Get(), TEXT("WardShots"));
    };
    TSharedRef<FRun> Run = MakeShared<FRun>();
    FTimerManagerTimerParameters Options;
    Options.bLoop = true;
    Options.bMaxOncePerFrame = true;
    Options.FirstDelay = 2.f;
    World.GetTimerManager().SetTimer(Run->Timer, [&World, Run]()
    {
        auto Check = [&](bool bOk, const TCHAR* Name)
        {
            Run->Failures += !bOk;
            UE_LOG(LogTemp, Display, TEXT("WardTest %s %s"), bOk ? TEXT("PASS") : TEXT("FAIL"), Name);
        };
        auto Finish = [&]()
        {
            UE_LOG(LogTemp, Display, TEXT("WardTest DONE failures=%d"), Run->Failures);
            World.GetTimerManager().ClearTimer(Run->Timer);
            FPlatformMisc::RequestExit(false);
        };
        APlayerController* PC = World.GetFirstPlayerController();
        ACharacter* Player = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
        if (!Player)
        {
            if (World.GetTimeSeconds() < 12.) return;
            Check(false, TEXT("no possessed flat character"));
            Finish();
            return;
        }

        const bool bClinic = World.GetMapName().EndsWith(TEXT("L_XR_Kirkbride"));
        const FVector Threshold = bClinic ? FVector(1025,-210,0) : FVector(-900,400,0);
        const FVector SwitchAt = bClinic ? FVector(924,198.5,130) : FVector(179,20,138);
        const FVector Normal = bClinic ? -FVector::RightVector : FVector::RightVector;
        const FVector Cabinet = bClinic ? FVector(340,755,0) : FVector(345,185,0);
        const FVector Face = bClinic ? FVector::RightVector : FVector::ForwardVector;
        const FVector HidingAt = Cabinet-Face*150;
        if (Run->Step == 0)
        {
            if (Run->bShots) FAssetCompilingManager::Get().FinishAllCompilation();
            if (auto* Loop=AClinicLoop::Find(&World))
                for (TActorIterator<AWardProp> It(&World); It; ++It)
                    if (It->Kind()==EWardProp::Generator) It->Use(Player);
            Run->Start = Player->GetActorLocation();
            UE_LOG(LogTemp, Display, TEXT("WardTest pawn=%s start=%s"), *Player->GetName(), *Run->Start.ToString());
            for (TActorIterator<AWardPlayer> It(&World); It; ++It)
                if (It->GetOwner() == PC) Run->Input = *It;
            for (TActorIterator<AWardProp> It(&World); It; ++It)
            {
                const FVector P = It->TargetPoint();
                if (It->Kind() == EWardProp::Door && FVector::Dist2D(P, Threshold) < 10)
                {
                    Run->Door = *It;
                    Run->DoorCenter = P;
                }
                if (It->Kind() == EWardProp::Switch && FVector::Dist2D(P, SwitchAt) < 15) Run->Switch = *It;
                if (It->Kind() == EWardProp::Locker && FVector::Dist2D(P, Cabinet) < 10) Run->Locker = *It;
            }
            int32 MeshCount = 0;
            for (TActorIterator<AAsylumGhost> It(&World); It; ++It)
            {
                It->SetPresent(true);
                auto* Mesh = It->FindComponentByClass<UStaticMeshComponent>();
                if (Mesh && Mesh->GetStaticMesh())
                {
                    ++MeshCount;
                    if (Run->bShots)
                    {
                        const auto& LOD = Mesh->GetStaticMesh()->GetRenderData()->LODResources[0];
                        for (const auto& Section : LOD.Sections)
                            UE_LOG(LogTemp,Display,TEXT("WardMesh %s %d triangles %s"),*Mesh->GetStaticMesh()->GetName(),
                                  Section.NumTriangles,*GetNameSafe(Mesh->GetMaterial(Section.MaterialIndex)));
                    }
                }
                // Isolate one pursuer while working through the fixture tests.
                if (Run->Ghost.IsValid()) { Run->Other = *It; It->SetActorTickEnabled(false); }
                else Run->Ghost = *It;
            }
            Check(MeshCount == 2, TEXT("two visible ghost meshes"));
        }
        if (!Run->Door.IsValid() || !Run->Switch.IsValid() || !Run->Locker.IsValid()
            || !Run->Input.IsValid() || !Run->Ghost.IsValid())
        {
            Check(false, TEXT("encounter fixtures or player input missing"));
            Finish();
            return;
        }
        auto Key = [&](FKey Button, EInputEvent Event)
        {
            PC->InputKey(FInputKeyEventArgs(nullptr, FInputDeviceId::CreateFromInternalId(0),
                Button, Event, FPlatformTime::Cycles64()));
        };
        auto Aim = [&](FVector Target)
        {
            PC->SetControlRotation((Target - Player->GetPawnViewLocation()).Rotation());
        };
        auto Stand = [&](double X, double Y)
        {
            Check(Player->TeleportTo(FVector(X,Y,118), FRotator::ZeroRotator), TEXT("test position clear"));
        };
        auto Use = [&](AWardProp* Prop)
        {
            Check(Run->Input->Focus(PC) == Prop, TEXT("correct interaction in crosshair"));
            Key(EKeys::F, IE_Pressed);
        };
        auto Blocked = [&]()
        {
            const FVector Offset(0,55,0);
            return World.SweepTestByChannel(Run->DoorCenter + Offset, Run->DoorCenter - Offset,
                FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(32,85),
                FCollisionQueryParams(SCENE_QUERY_STAT(WardDoorTest),false,Player));
        };
        auto LightIs = [&](bool bExpected)
        {
            auto* Light = Run->Switch->FindComponentByClass<UPointLightComponent>();
            return Light && Light->IsVisible() == bExpected && Run->Switch->IsActive() == bExpected;
        };
        auto Shot = [&](const TCHAR* Name)
        {
            if (Run->bShots) FScreenshotRequest::RequestScreenshot(FString(Name), false, false);
        };
        auto Hand = [&](int32 Side, FVector Palm, FVector Forward, float Trigger, float Grip)
        {
            FWardHandPose Hands[2];
            Hands[Side] = {true,Palm,Palm,Forward,Trigger,Grip};
            Run->Input->ProcessHands(PC,Hands);
        };
        auto Release = [&]()
        {
            FWardHandPose Hands[2];
            Run->Input->ProcessHands(PC,Hands);
        };
        switch (Run->Step++)
        {
        case 0:
            Stand(Threshold.X,Threshold.Y+110);
            Aim(Run->DoorCenter);
            Check(Blocked(), TEXT("closed door blocks capsule"));
            Key(EKeys::LeftShift, IE_Pressed);
            break;
        case 1:
            Check(Player->GetCharacterMovement()->MaxWalkSpeed > 500, TEXT("sprint"));
            Key(EKeys::LeftShift, IE_Released);
            Aim(Run->DoorCenter);
            break;
        case 2:
            Check(Player->GetCharacterMovement()->MaxWalkSpeed < 400, TEXT("walk"));
            Shot(TEXT("WardDoor"));
            Use(Run->Door.Get());
            break;
        case 3: Key(EKeys::F, IE_Released); break;
        case 5:
            Check(Run->Door->IsActive() && !Blocked(), TEXT("open door clears capsule"));
            Aim(Run->Door->TargetPoint());
            break;
        case 6: Use(Run->Door.Get()); break;
        case 7: Key(EKeys::F, IE_Released); break;
        case 9:
            Check(!Run->Door->IsActive() && Blocked(), TEXT("door closes and blocks again"));
            Stand(SwitchAt.X,SwitchAt.Y+Normal.Y*145);
            Aim(Run->Switch->TargetPoint());
            break;
        case 10: Aim(Run->Switch->TargetPoint()); break;
        case 11:
            Check(LightIs(true), TEXT("reception light on"));
            Shot(TEXT("WardLight"));
            Use(Run->Switch.Get());
            break;
        case 12:
            Key(EKeys::F, IE_Released);
            Check(LightIs(false), TEXT("reception light off"));
            break;
        case 13: Use(Run->Switch.Get()); break;
        case 14:
            Key(EKeys::F, IE_Released);
            Check(LightIs(true), TEXT("reception light back on"));
            Stand(HidingAt.X,HidingAt.Y);
            Aim(Run->Locker->TargetPoint());
            break;
        case 15: Aim(Run->Locker->TargetPoint()); break;
        case 16: Shot(TEXT("WardLocker")); Use(Run->Locker.Get()); break;
        case 17:
            Key(EKeys::F, IE_Released);
            Check(Player->ActorHasTag(TEXT("AsylumHidden")) && Run->Locker->IsOccupiedBy(Player)
                && PC->GetViewTarget() == Run->Locker.Get(), TEXT("inside locker"));
            break;
        case 20:
            Run->Ghost->SetActorLocationAndRotation(HidingAt-Face*150+FVector(0,0,11),Face.Rotation());
            break;
        case 21:
            Check(!Run->Ghost->IsHunting() && Player->ActorHasTag(TEXT("AsylumHidden")), TEXT("hidden player ignored after grace"));
            Run->Ghost->SetActorTickEnabled(false);
            Key(EKeys::F, IE_Pressed);
            break;
        case 22:
            Key(EKeys::F, IE_Released);
            Check(!Player->ActorHasTag(TEXT("AsylumHidden")) && Player->GetActorEnableCollision()
                && !Run->Locker->IsActive() && PC->GetViewTarget() == Player, TEXT("leave locker"));
            Run->Ghost->SetActorLocationAndRotation(HidingAt-Face*375+FVector(0,0,11),Face.Rotation());
            Run->Ghost->SetActorTickEnabled(true);
            Aim(HidingAt-Face*375+FVector(0,0,113));
            break;
        case 23:
            Check(Run->Ghost->IsHunting(), TEXT("ghost acquires exposed player"));
            Shot(TEXT("WardGhost"));
            break;
        case 27:
            Check(FVector::Dist2D(Player->GetActorLocation(),Run->Start) < 120, TEXT("catch returns to spawn"));
            Stand(HidingAt.X,HidingAt.Y);
            Run->Ghost->SetActorLocation(HidingAt-Face*50+FVector(0,0,11));
            break;
        case 29:
            Check(!Run->Ghost->IsHunting() && FVector::Dist2D(Player->GetActorLocation(), HidingAt) < 45,
                TEXT("post-catch grace"));
            Run->Ghost->SetActorTickEnabled(false);
            Stand(SwitchAt.X,SwitchAt.Y+Normal.Y*87);
            Aim(Run->Switch->TargetPoint());
            break;
        case 30:
            Hand(0,SwitchAt+Normal*12,-Normal,0,0);
            Check(LightIs(false),TEXT("XR left fingertip toggles switch"));
            break;
        case 32:
            Hand(0,SwitchAt+Normal*12,-Normal,0,0);
            Check(LightIs(false),TEXT("XR held contact does not toggle repeatedly"));
            Release();
            break;
        case 33:
            Hand(1,SwitchAt+Normal*72,-Normal,1,0);
            Check(LightIs(true),TEXT("XR right aim and trigger"));
            Release();
            Stand(HidingAt.X,HidingAt.Y);
            break;
        case 35:
            Hand(1,Cabinet-Face*42+FVector(0,0,110),Face,0,1);
            Check(Player->ActorHasTag(TEXT("AsylumHidden")),TEXT("XR right grip enters locker"));
            Release();
            break;
        case 37:
            Hand(0,Cabinet-Face*42+FVector(0,0,110),Face,0,1);
            Check(!Player->ActorHasTag(TEXT("AsylumHidden")),TEXT("XR left grip exits locker"));
            Release();
            Stand(Threshold.X,Threshold.Y+105);
            break;
        case 39:
            Hand(0,Run->Door->GripPoint(Player->GetActorLocation()),{0,-1,0},0,1);
            Release();
            break;
        case 42:
            Check(Run->Door->IsActive() && !Blocked(),TEXT("XR grip opens door at handle"));
            Stand(Threshold.X,Threshold.Y);
            break;
        case 44:
            Run->Door->Use(Player);
            break;
        case 48:
            Check(Run->Door->IsActive(),TEXT("closing door reopens for occupied passage"));
            if (!bClinic || !Run->Other.IsValid()) { Finish(); break; }
            for (float Side : {-1.f,1.f})
            {
                const auto Clear = [&](FVector A, FVector B)
                {
                    return !World.SweepTestByChannel(A,B,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(35,90),
                        FCollisionQueryParams(SCENE_QUERY_STAT(WardCorridor),false,Player));
                };
                Check(Clear({0,0,105},{Side*4700,0,105}),TEXT("reception to glass link"));
                Check(Clear({Side*4700,0,105},{Side*4700,900,105}),TEXT("link between wings"));
                Check(Clear({Side*4700,900,105},{Side*8350,900,105}),TEXT("outer ward to end window"));
                Check(!Clear({Side*8350,900,105},{Side*8750,900,105}),TEXT("end wall blocks player"));
                auto* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(&World);
                FNavLocation Floor;
                for (const FVector& Point : {FVector(Side*2350,0,50),FVector(Side*4700,450,50),FVector(Side*7550,900,50)})
                {
                    Check(Nav && Nav->ProjectPointToNavigation(Point,Floor,FVector(55,55,120))
                        && FMath::Abs(Floor.Location.Z-6.) < 25.,TEXT("VR teleport landing on ward floor"));
                }
            }
            Run->Ghost->SetActorLocationAndRotation(FVector(1750,0,11),FRotator(0,180,0));
            Run->Other->SetActorLocationAndRotation(FVector(-5510,900,11),FRotator::ZeroRotator);
            Stand(1260,0);
            Aim(FVector(1750,0,98));
            break;
        case 50: Shot(TEXT("ClinicVeil")); break;
        case 51:
            Stand(-5010,900);
            Aim(FVector(-5510,900,103));
            break;
        case 53: Shot(TEXT("ClinicMourner")); break;
        case 54:
            Stand(8180,900);
            Aim(FVector(5110,900,146));
            break;
        case 56: Shot(TEXT("ClinicGallery")); break;
        case 57:
            Stand(-558,-620);
            Aim(FVector(221,204,173));
            break;
        case 59: Shot(TEXT("ClinicHall")); break;
        case 60:
            Stand(4680,0);
            Aim(FVector(4630,1000,166));
            break;
        case 62: Shot(TEXT("ClinicLink")); break;
        case 63:
            Stand(2650,-30);
            Aim(FVector(2000,22,157));
            break;
        case 65: Shot(TEXT("ClinicPursuit")); break;
        case 66: Finish(); break;
        default: break;
        }
    }, .35f, Options);
}

#endif
