#if WITH_EDITOR
#include "WardInteraction.h"
#include "WardLift.h"
#include "Camera/PlayerCameraManager.h"
#include "ClinicLoop.h"
#include "AssetCompilingManager.h"
#include "Components/SpotLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Materials/MaterialInterface.h"
#include "Components/CapsuleComponent.h"
#include "CollisionQueryParams.h"
#include "NavMesh/RecastNavMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "NavigationSystem.h"
#include "NavigationPath.h"
#include "TimerManager.h"
#include "UnrealClient.h"

// Standalone only. Exercise all three levels of the imported map.
void RunRotundeTest(UWorld& World)
{
    struct FRun
    {
        int32 Step=0,Errors=0,Waypoint=0,StairWait=0;
        TArray<FVector> WalkTargets;
        bool Crossed=false,Faded=false;
        TWeakObjectPtr<AWardLift> Lift;
        TWeakObjectPtr<AActor> Pedestrian;
        FVector PedAt;
        bool Sill=false;
        double DarkAt=-1.,DarkFor=-1.,ExitY=-1.;
        TWeakObjectPtr<AWardProp> Gate,Switch,Generator;
        FTimerHandle Timer,Walk;
        bool bShots=FParse::Param(FCommandLine::Get(),TEXT("WardShots"));
    };
    auto R=MakeShared<FRun>();
    FTimerManagerTimerParameters Options;
    Options.bLoop=true;
    Options.bMaxOncePerFrame=true;
    Options.FirstDelay=3.f;
    World.GetTimerManager().SetTimer(R->Timer,[&World,R]()
    {
        auto Check=[&](bool Ok,const FString& Description)
        {
            if (!Ok) ++R->Errors;
            UE_LOG(LogTemp,Display,TEXT("RotundeTest %s %s"),Ok?TEXT("PASS"):TEXT("FAIL"),*Description);
        };
        auto Finish=[&]()
        {
            World.GetTimerManager().ClearTimer(R->Timer);
            World.GetTimerManager().ClearTimer(R->Walk);
            UE_LOG(LogTemp,Display,TEXT("RotundeTest DONE failures=%d"),R->Errors);
            FPlatformMisc::RequestExit(false);
        };
        auto* PC=World.GetFirstPlayerController();
        auto* Hero=PC ? Cast<ACharacter>(PC->GetPawn()):nullptr;
        AWardPlayer* Player=nullptr;
        for (TActorIterator<AWardPlayer> It(&World); It; ++It)
            if (It->GetOwner()==PC) Player=*It;
        if (!Player || !Hero)
        {
            if (World.GetTimeSeconds()<12.) return;
            Check(false,TEXT("player available")); Finish(); return;
        }
        // Wait for dynamic Recast tiles on a cold editor start, with a bounded timeout.
        if (R->Step==0)
        {
            if (R->bShots) FAssetCompilingManager::Get().FinishAllCompilation();
            if (UNavigationSystemV1::IsNavigationBeingBuiltOrLocked(&World))
            {
                if (World.GetTimeSeconds()<17.) return;
                Check(false,TEXT("initial navigation build timed out")); Finish(); return;
            }
        }
        auto Stand=[&](FVector At,FVector Look)
        {
            Hero->GetCharacterMovement()->StopMovementImmediately();
            Check(Hero->TeleportTo(At,FRotator::ZeroRotator),TEXT("clear at ")+At.ToString());
            PC->SetControlRotation((Look-Hero->GetPawnViewLocation()).Rotation());
        };
        auto Shot=[&](const TCHAR* Name)
        {
            if (R->bShots) FScreenshotRequest::RequestScreenshot(FString(Name),false,false);
        };
        auto Route=[&](FVector Target)
        {
            auto* P=UNavigationSystemV1::FindPathToLocationSynchronously(&World,FVector(3500,3980,15),Target);
            Check(P && P->IsValid() && !P->IsPartial(),TEXT("route to ")+Target.ToString());
        };
        auto CheckPower=[&](bool Powered,int32 ExpectedRooms)
        {
            int32 Lamps=0,Wrong=0,LitRooms=0;
            for (TActorIterator<AActor> It(&World);It;++It)
            {
                if (It->ActorHasTag(TEXT("RotundeGrid")))
                {
                    if (auto* L=It->FindComponentByClass<UPointLightComponent>())
                    {
                        ++Lamps;
                        if (L->IsVisible()!=Powered) ++Wrong;
                    }
                }
                if (auto* Prop=Cast<AWardProp>(*It); Prop && Prop->Kind()==EWardProp::Switch)
                {
                    auto* L=Prop->FindComponentByClass<UPointLightComponent>();
                    if (Prop->HasPower()!=Powered || !L || L->IsVisible()!=(Powered && Prop->IsActive())) ++Wrong;
                    if (L && L->IsVisible()) ++LitRooms;
                }
            }
            Check(R->Generator.IsValid() && R->Generator->HasPower()==Powered &&
                Lamps>0 && Wrong==0 && LitRooms==ExpectedRooms,
                FString::Printf(TEXT("power %d, grid fixtures %d, incorrect %d, rooms lit %d"),Powered,Lamps,Wrong,LitRooms));
        };
        auto UseGenerator=[&]()
        {
            AWardProp* Focus=Player->Focus(PC);
            Check(Focus && Focus==R->Generator.Get(),TEXT("focus diesel controls from the basement floor"));
            if (Focus && Focus==R->Generator.Get()) Player->ServerUse(Focus);
        };
        if (R->Step==0 && FParse::Param(FCommandLine::Get(),TEXT("LiftTest"))) R->Step=116;
        switch (R->Step++)
        {
        case 0:
        {
            Check(FVector::Dist2D(Hero->GetActorLocation(),FVector(3500,4120,0))<220,TEXT("spawn at main entrance"));
            Check(!AClinicLoop::Find(&World) && Player->bExploreOnly && Player->BeamLight &&
                Player->BeamLight->IsVisible(),TEXT("exploration and flashlight without campaign"));
            Player->HelpUntil=0;
            for (TActorIterator<ARecastNavMesh> It(&World); It; ++It)
                UE_LOG(LogTemp,Display,TEXT("Rotunde grid %.1f, capsule %.1f"),
                    It->GetCellSize(ENavigationDataResolution::Default),Hero->GetCapsuleComponent()->GetScaledCapsuleRadius());
            int32 Grilles=0,Cells=0,Tubs=0,Frames=0,Doors=0,Switches=0,Lockers=0,ActiveLights=0,Glowing=0,Gates=0;
            int32 Generators=0,Lifts=0,UpperCells=0;
            for (TActorIterator<AActor> It(&World);It;++It)
                if (auto* L=It->FindComponentByClass<UPointLightComponent>(); L && L->IsVisible() && !L->IsA<USpotLightComponent>()) ++ActiveLights;
            for (TActorIterator<AStaticMeshActor> It(&World);It;++It)
            {
                UStaticMesh* Mesh=It->GetStaticMeshComponent()->GetStaticMesh();
                for (auto* M:It->GetStaticMeshComponent()->GetMaterials())
                    if (M && M->GetFName()==TEXT("M_Light")) ++Glowing;
                if (Mesh && Mesh->GetFName()==TEXT("SM_Badewanne")) ++Tubs;
                if (It->ActorHasTag(TEXT("LiftDeparture"))) ++Lifts;
                if (Mesh && Mesh->GetFName()==TEXT("SM_EG_Gitter"))
                {
                    const FVector Mid=It->GetActorLocation()+FVector(0,0,110);
                    const FVector D=It->GetActorRightVector()*99.;
                    FHitResult Hit;
                    World.SweepSingleByChannel(Hit,Mid-D,Mid+D,FQuat::Identity,ECC_Pawn,Hero->GetCapsuleComponent()->GetCollisionShape(),
                        FCollisionQueryParams(SCENE_QUERY_STAT(CourtLock),false,Hero));
                    Check(Hit.GetActor()==*It,TEXT("barred courtyard entry ")+Mid.ToString());
                    ++Grilles;
                }
                if (It->ActorHasTag(TEXT("WardRoom")))
                {
                    if (It->ActorHasTag(TEXT("RotundeCell")))
                    {
                        ++Cells;
                        if (It->GetActorLocation().Z>380.) ++UpperCells;
                    }
                    ++Frames;
                    Route(It->GetActorLocation()-It->GetActorRightVector()*148.+FVector(0,0,9));
                }
            }
            for (TActorIterator<AWardProp> It(&World);It;++It)
            {
                if (It->Kind()==EWardProp::Gate) { R->Gate=*It; ++Gates; }
                if (It->Kind()==EWardProp::Generator) { R->Generator=*It; ++Generators; }
                if (It->Kind()==EWardProp::Switch) R->Switch=*It;
                Doors+=It->Kind()==EWardProp::Door;
                Switches+=It->Kind()==EWardProp::Switch;
                Lockers+=It->Kind()==EWardProp::Locker;
                if (It->Kind()==EWardProp::Door && !It->IsActive()) It->Use(Hero);
            }
            Check(UpperCells==3,TEXT("three additional cells in upper ward"));
            Check(Cells==28 && Frames==37 && Doors==Frames && Switches==Frames && Lockers>=4,
                FString::Printf(TEXT("%d cells, %d rooms, %d doors, %d switches, %d lockers"),Cells,Frames,Doors,Switches,Lockers));
            Check(Generators==1 && R->Generator->GetActorLocation().Equals(FVector(1780,3370,-394),1.),
                TEXT("one basement generator"));
            CheckPower(false,0);
            FHitResult LiftHit;
            Check(Lifts==1 && World.SweepSingleByChannel(LiftHit,{3100,-785,510},{3100,-1100,510},
                FQuat::Identity,ECC_Pawn,Hero->GetCapsuleComponent()->GetCollisionShape(),
                FCollisionQueryParams(SCENE_QUERY_STAT(SealedLift),false,Hero)),
                TEXT("upper lift doors initially closed"));
            Check(Gates==1 && !R->Gate->IsActive(),TEXT("one closed gate at spawn"));
            Check(ActiveLights==0 && Glowing==0,FString::Printf(TEXT("electric lights at start %d, emissive lamps %d"),ActiveLights,Glowing));
            Check(Grilles==5,TEXT("all five courtyard gates locked"));
            Check(Tubs==3,TEXT("three independent tubs"));
            Stand({3500,4160,110},{3500,2950,320});
            break;
        }
        case 2: Shot(TEXT("Rotunde_Eingang")); break;
        case 3: Stand({6320,2650,110},{6620,2035,85}); break;
        case 4: Shot(TEXT("Rotunde_Bad")); break;
        case 5: Stand({2380,1410,110},{3610,2005,132}); break;
        case 6: Shot(TEXT("Rotunde_Hof")); break;
        case 7: Stand({5510,1255,110},{5540,565,125}); break;
        case 8: Shot(TEXT("Rotunde_Salon")); break;
        case 9: Stand({1660,1320,110},{4600,1300,155}); break;
        case 10: Shot(TEXT("Rotunde_Flur")); break;
        case 11: Stand({525,866,110},{505,214,119}); break;
        case 12: Shot(TEXT("Rotunde_Wache")); break;
        case 13: Stand({822,2730,110},{1300,1970,100}); break;
        case 14: Shot(TEXT("Rotunde_Therapie"));break;
        case 15: Stand({865,4520,110},{810,5520,141});break;
        case 16: Shot(TEXT("Rotunde_Werkstatt"));break;
        case 17:
            Player->ToggleOptics(AWardPlayer::EOptics::NightVision);
            Stand({5200,3530,110},{6810,3410,154});break;
        case 18:
            Check(Player->NightBeam && Player->NightBeam->IsVisible() && !Player->BeamLight->IsVisible(),TEXT("night vision"));
            Shot(TEXT("Rotunde_Nachtsicht"));break;
        case 19:
        {
            Player->ToggleOptics(AWardPlayer::EOptics::Torch);
            for (FVector Target : {FVector(580,620,16),FVector(840,4900,16),FVector(1240,2600,16),
                  FVector(6330,2180,16),FVector(5760,2050,16),FVector(5550,960,16),FVector(3190,195,16),
                  FVector(7830,1330,16),FVector(3500,2730,417),FVector(3500,1800,417),
                  FVector(130,1250,417),FVector(465,2385,16),FVector(130,2385,16),
                  FVector(130,3480,-384),FVector(1730,3570,-384)}) Route(Target);
            auto* Basement=UNavigationSystemV1::FindPathToLocationSynchronously(
                &World,FVector(465,2385,16),FVector(1730,3570,-384));
            bool ViaUpper=false;
            if (Basement && Basement->IsValid() && !Basement->IsPartial())
                for (const FVector& Point : Basement->PathPoints)
                    ViaUpper |= Point.Z>370. && Point.Y<1600.;
            Check(ViaUpper,TEXT("path from west corridor to generator must climb to upper floor"));
            const auto Barrier=[&](FVector Start,FVector End)
            {
                FHitResult Hit;
                return World.SweepSingleByChannel(Hit,Start,End,FQuat::Identity,ECC_Pawn,
                    Hero->GetCapsuleComponent()->GetCollisionShape(),
                    FCollisionQueryParams(SCENE_QUERY_STAT(SealedWestStair),false,Hero))
                    && Hit.GetActor() && Hit.GetActor()->ActorHasTag(TEXT("WestStairWall"));
            };
            bool Closed=true;
            for (int32 Y=1560;Y<3240;Y+=45)
                Closed &= Barrier(FVector(465,Y,105),FVector(130,Y,105));
            Check(Closed,TEXT("west stairs sealed along entire EG corridor"));
            Check(Barrier({130,1360,105},{130,1650,105}) && Barrier({130,3430,105},{130,3170,105}),
                TEXT("both ends of west stair closed on ground floor"));
            auto* Court=UNavigationSystemV1::FindPathToLocationSynchronously(&World,FVector(3500,3980,15),FVector(5100,2050,16));
            Check(!Court || !Court->IsValid() || Court->IsPartial(),TEXT("no open route into the courtyard"));
            for (TActorIterator<AStaticMeshActor> It(&World);It;++It)
                if (It->ActorHasTag(TEXT("WardRoom")))
                {
                    const FVector In=It->GetActorRightVector();
                    Route(It->GetActorLocation()+In*158.+FVector(0,0,9));
                    auto* Capsule=Hero->GetCapsuleComponent();
                    FVector Mid=It->GetActorLocation()+FVector(0,0,Capsule->GetScaledCapsuleHalfHeight()+2.f);
                    FHitResult Hit;
                    FCollisionQueryParams Params(SCENE_QUERY_STAT(RotundeDoor),false,Hero);
                    const bool Blocked=World.SweepSingleByChannel(Hit,Mid-In*110.,Mid+In*110.,
                        FQuat::Identity,ECC_Pawn,Capsule->GetCollisionShape(),Params);
                    Check(!Blocked,TEXT("capsule at ")+Mid.ToString()+TEXT(" blocker ")+GetNameSafe(Hit.GetActor()));
                }
            Stand({3500,3835,110},{3500,2600,560});
            World.GetTimerManager().SetTimer(R->Walk,[Hero](){Hero->AddMovementInput(-FVector::RightVector);},.018f,true);
            break;
        }
        case 28:
            World.GetTimerManager().ClearTimer(R->Walk);
            Check(Hero->GetActorLocation().Z>475,TEXT("climbed stair ")+Hero->GetActorLocation().ToString());
            PC->SetControlRotation(FRotator(-14,90,0)); break;
        case 29: Shot(TEXT("Rotunde_Podest"));break;
        case 30: case 44:
            Stand({3484,4210,110},{3484,5500,301});
            break;
        case 31: case 45:
        {
            AWardProp* Focus=Player->Focus(PC);
            Check(Focus && Focus==R->Gate.Get(),TEXT("focus entrance gate from the hall"));
            if (Focus) Player->ServerUse(Focus);
            Check(R->Gate.IsValid() && R->Gate->IsActive(),TEXT("opened entrance gate"));
            break;
        }
        case 35: case 49:
        {
            // Trace through the actual opening onto the duplicate steps, before moving.
            FHitResult Hit;
            World.LineTraceSingleByChannel(Hit,{3500,4220,170},{3500,5700,133},ECC_Visibility,
                FCollisionQueryParams(SCENE_QUERY_STAT(LoopSteps),true,Hero));
            Check(Hit.GetActor() && Hit.GetActor()->ActorHasTag(TEXT("WardHallCopy")) &&
                Hit.Location.Y>5180 && Hit.Location.Y<5700,TEXT("stair in sight through open gate ")+Hit.Location.ToString());
            Shot(TEXT("Rotunde_Durchblick"));
            R->Crossed=R->Faded=false;
            World.GetTimerManager().SetTimer(R->Walk,[Hero,PC,R]()
            {
                R->Crossed |= Hero->GetActorLocation().Y>4460;
                R->Faded |= PC->PlayerCameraManager && PC->PlayerCameraManager->FadeAmount>.001f;
                Hero->AddMovementInput(FRotator(0,PC->GetControlRotation().Yaw,0).Vector());
            },.018f,true);
            break;
        }
        case 37: Shot(TEXT("Rotunde_Schwelle"));break;
        case 38: Shot(TEXT("Rotunde_WiederDa"));break;
        case 40: case 54:
        {
            World.GetTimerManager().ClearTimer(R->Walk);
            const FVector P=Hero->GetActorLocation();
            Check(R->Crossed && P.Y<4140 && P.Y>3590 && FMath::Abs(P.X-3516)<16 && P.Z>70,
                TEXT("walked through to original hall ")+P.ToString());
            Check(!R->Faded && PC->GetControlRotation().Vector().Y<-.95,TEXT("continuous view without fade"));
            PC->SetControlRotation(FRotator(5,90,0));
            break;
        }
        case 42: case 56:
        {
            FHitResult Hit;
            World.LineTraceSingleByChannel(Hit,{3484,4210,159},{3484,4500,159},ECC_Visibility,
                FCollisionQueryParams(SCENE_QUERY_STAT(LoopClosed),true,Hero));
            Check(R->Gate.IsValid() && !R->Gate->IsActive() && Hit.GetActor()==R->Gate.Get(),
                TEXT("gate shut behind player"));
            Shot(TEXT("Rotunde_Geschlossen"));
            break;
        }
        case 57:
            Check(R->Switch.IsValid() && !R->Switch->IsActive() && !R->Switch->Use(Hero) &&
                !R->Switch->IsActive(),TEXT("room switch cannot bypass blackout"));
            Stand({2740,2620,110},{3900,2170,681});
            break;
        case 58: Shot(TEXT("Rotunde_Mond"));break;
        case 59:
            Player->ToggleOptics(AWardPlayer::EOptics::Torch);
            Stand({1660,1320,110},{4600,1300,155});break;
        case 60: Shot(TEXT("Rotunde_Dunkel"));break;
        case 61:
            Stand({2740,2620,110},{4010,2210,672});
            break;
        case 62: Shot(TEXT("Rotunde_Gitter"));break;
        case 63:
            Player->ToggleOptics(AWardPlayer::EOptics::Torch);
            Stand({1570,3670,-284},{1780,3370,-310});
            break;
        case 64: Shot(TEXT("Rotunde_Generator"));break;
        case 65:
            if (R->Generator.IsValid()) Stand({1730,3570,-284},R->Generator->TargetPoint());
            break;
        case 66: UseGenerator();break;
        case 67:
            CheckPower(true,0);
            Check(R->Switch.IsValid() && R->Switch->Use(Hero) && R->Switch->IsActive(),
                TEXT("switch enables powered room lamp"));
            CheckPower(true,1);
            break;
        case 68:
            Check(R->Switch.IsValid() && R->Switch->Use(Hero) && !R->Switch->IsActive(),
                TEXT("switch disables powered room lamp"));
            CheckPower(true,0);
            UseGenerator();
            break;
        case 69:
            CheckPower(false,0);
            Check(Player->BeamLight && Player->BeamLight->IsVisible(),TEXT("flashlight independent of mains"));
            Stand({1700,4270,-284},{1930,4180,-388});
            break;
        case 70: Shot(TEXT("Rotunde_Gebeine"));break;
        case 71: Stand({130,2540,110},{130,1710,382});break;
        case 72: Shot(TEXT("Rotunde_Westtreppe"));break;
        case 73: Stand({4664,-1006,510},{4620,-1260,503});break;
        case 74: Shot(TEXT("Rotunde_Buero"));break;
        case 75: Stand({5830,-1060,510},{6260,-1225,420});break;
        case 76: Shot(TEXT("Rotunde_Ritual"));break;
        case 77: Stand({6070,716,510},{6530,537,535});break;
        case 78: Shot(TEXT("Rotunde_Apotheke"));break;
        case 79: Stand({1280,-125,510},{735,-837,519});break;
        case 80: Shot(TEXT("Rotunde_Leichenhalle"));break;
        case 81: Stand({3200,-360,510},{3100,-960,573});break;
        case 82: Shot(TEXT("Rotunde_Aufzug"));break;
        case 83: Stand({3493,2620,510},{3500,1580,537});break;
        case 84: Shot(TEXT("Rotunde_Bruecke"));break;
        case 85: Stand({-92,-660,510},{-580,-1050,535});break;
        case 86: Shot(TEXT("Rotunde_Spinde"));break;
        case 87: Stand({1291,686,510},{939,1125,516});break;
        case 88: Shot(TEXT("Rotunde_Vorrat"));break;
        case 89: Stand({5106,-1380,510},{5095,-1510,504});break;
        case 90: Shot(TEXT("Rotunde_Mikroskop"));break;
        case 91:
            // The closed intermediate landing is on the way to KG, never an EG exit.
            Stand({130,1080,510},{130,2240,180});
            R->WalkTargets={
                {130,2385,104},{130,3540,-296},{1730,3570,-296},
                {130,3540,-296},{130,2385,104},{130,1080,504}};
            World.GetTimerManager().SetTimer(R->Walk,[Hero,PC,R]()
            {
                if (!R->WalkTargets.IsValidIndex(R->Waypoint)) return;
                const FVector Delta=R->WalkTargets[R->Waypoint]-Hero->GetActorLocation();
                if (Delta.Size2D()<20. && FMath::Abs(Delta.Z)<18.)
                {
                    Hero->GetCharacterMovement()->StopMovementImmediately();
                    UE_LOG(LogTemp,Display,TEXT("West stair waypoint %d at %s"),
                        R->Waypoint,*Hero->GetActorLocation().ToString());
                    ++R->Waypoint;
                    return;
                }
                PC->SetControlRotation(Delta.GetSafeNormal2D().Rotation());
                Hero->AddMovementInput(Delta.GetSafeNormal2D());
            },.018f,true);
            break;
        case 92:
            if (R->Waypoint<R->WalkTargets.Num() && ++R->StairWait<100)
            {
                --R->Step;
                break;
            }
            World.GetTimerManager().ClearTimer(R->Walk);
            Check(R->Waypoint>=3,TEXT("walk OG to generator without access from EG"));
            Check(R->Waypoint==R->WalkTargets.Num(),FString::Printf(
                TEXT("walk KG to OG, reached %d/6 at %s"),R->Waypoint,*Hero->GetActorLocation().ToString()));
            if (!R->bShots) { Finish();return; }
            Stand({1730,3570,-284},R->Generator.IsValid() ? R->Generator->TargetPoint() : FVector(1780,3370,-310));
            break;
        case 93: UseGenerator();break;
        case 94: Stand({1050,3840,-284},{1810,3360,-306});break;
        case 95: Shot(TEXT("Rotunde_Notstrom"));break;
        case 96: Stand({3440,919,510},{2910,-565,547});break;
        case 97: Shot(TEXT("Rotunde_Station"));break;
        case 98: Stand({460,3210,110},{320,1780,158});break;
        case 99: Shot(TEXT("Rotunde_Treppenhaus"));break;
        case 100: Stand({1660,1320,110},{4600,1300,155});break;
        case 101: Shot(TEXT("Rotunde_FlurLicht"));break;
        case 102: Stand({4530,-1118,510},{4592,-1261,494});break;
        case 103: Shot(TEXT("Rotunde_Wecker"));break;
        case 104: Stand({4370,283,510},{4690,850,577});break;
        case 105: Shot(TEXT("Rotunde_ZellenOG"));break;
        case 106: Stand({130,2280,110},{130,2945,-58});break;
        case 107: Shot(TEXT("Rotunde_ZumKG"));break;
        case 108: Stand({4620,738,510},{4755,1340,505});break;
        case 109: Shot(TEXT("Rotunde_Zelle27"));break;
        case 110: Stand({195,3600,-284},{1540,4220,-247});break;
        case 111: Shot(TEXT("Rotunde_Keller"));break;
        case 112: Stand({125,956,510},{130,1500,558});break;
        case 113: Shot(TEXT("Rotunde_KellerzugangOG"));break;
        case 114: Stand({4000,557,510},{5340,865,563});break;
        case 115: Shot(TEXT("Rotunde_Zellengang"));break;
        case 116:
        {
            for (TActorIterator<AWardLift> It(&World);It;++It) R->Lift=*It;
            Check(R->Lift.IsValid(),TEXT("lift actor bound"));
            if (!R->Lift.IsValid()) { Finish();return; }
            Player->HelpUntil=0;
            Stand({3100,-731,510},{3100,-960,551});
            break;
        }
        case 117:
            Shot(TEXT("Rotunde_LiftRuf"));
            Check(Player->Focus(PC)==R->Lift.Get(),TEXT("focus lift door"));
            Player->ServerUse(Player->Focus(PC));
            Check(R->Lift->Phase()==ELiftStep::Opening,TEXT("lift immediately available in test mode"));
            break;
        case 120:
            Shot(TEXT("Rotunde_LiftOffen"));
            Check(R->Lift->Phase()==ELiftStep::Boarding,TEXT("lift doors open for boarding"));
            PC->SetControlRotation(FRotator(2,-90,0));
            World.GetTimerManager().SetTimer(R->Walk,[Hero](){
                if (Hero->GetActorLocation().Y> -1130.) Hero->AddMovementInput(-FVector::RightVector);
                else Hero->GetCharacterMovement()->StopMovementImmediately();
            },.018f,true);
            break;
        case 124:
            World.GetTimerManager().ClearTimer(R->Walk);
            Check(Hero->GetActorLocation().Y< -1070.,TEXT("walked into cab ")+Hero->GetActorLocation().ToString());
            Shot(TEXT("Rotunde_LiftInnen"));break;
        case 129:
            Check(R->Lift->Phase()==ELiftStep::Rush,TEXT("fast ride in progress"));
            Shot(TEXT("Rotunde_LiftFahrt"));break;
        case 134: Shot(TEXT("Rotunde_LiftAnkunft"));break;
        case 135:
            Check(R->Lift->Phase()==ELiftStep::Street && Hero->GetActorLocation().X>21000.,
                TEXT("street revealed through rear doors ")+Hero->GetActorLocation().ToString());
            Shot(TEXT("Rotunde_Stadt"));
            for (TActorIterator<AStaticMeshActor> It(&World);It;++It)
                if (It->ActorHasTag(TEXT("WardCrowd")))
                {
                    R->Pedestrian=*It;
                    R->PedAt=It->GetActorLocation();
                    break;
                }
            break;
        case 137:
            Check(R->Pedestrian.IsValid() && FVector::Dist2D(R->PedAt,R->Pedestrian->GetActorLocation())>60.,
                TEXT("pedestrians in motion"));
            Check(!Player->bLiftBlackout && Hero->GetActorLocation().X>21000.,
                TEXT("can watch the street before stepping out"));
            PC->SetControlRotation(FRotator(-1,90,0));
            World.GetTimerManager().SetTimer(R->Walk,[PC,Hero,Player,R](){
                const double Time=Hero->GetWorld()->GetTimeSeconds();
                if (Player->bLiftBlackout)
                {
                    if (R->DarkAt<0.)
                    {
                        R->DarkAt=Time;
                        R->ExitY=Hero->GetActorLocation().Y;
                        if (R->bShots) FScreenshotRequest::RequestScreenshot(TEXT("Rotunde_AufzugSchwarz"),false,false);
                    }
                    R->Faded|=PC->PlayerCameraManager && PC->PlayerCameraManager->FadeAmount>.99f;
                }
                else if (R->DarkAt>=0.)
                {
                    if (R->DarkFor<0.) R->DarkFor=Time-R->DarkAt;
                }
                else
                {
                    if (!R->Sill && Hero->GetActorLocation().Y> -64.)
                    {
                        R->Sill=true;
                        if (R->bShots) FScreenshotRequest::RequestScreenshot(TEXT("Rotunde_StadtSchwelle"),false,false);
                    }
                    Hero->AddMovementInput(FVector::RightVector);
                }
            },.018f,true);
            break;
        case 142:
        {
            World.GetTimerManager().ClearTimer(R->Walk);
            Check(R->ExitY>=47. && R->ExitY<95.,FString::Printf(TEXT("crossed city threshold at %.1f cm"),R->ExitY));
            Check(R->Faded && R->DarkFor>0. && FMath::Abs(Player->LastBlackSeconds-.5)<.034 && !Player->bLiftBlackout,FString::Printf(TEXT("black for %.3f seconds"),Player->LastBlackSeconds));
            const FVector At=Hero->GetActorLocation();
            Check(FVector::Dist2D(At,FVector(3500,4120,0))<30. && FMath::Abs(At.Z-104)<13. &&
                    PC->GetControlRotation().Vector().Y<-.90 && !PC->IsMoveInputIgnored(),
                TEXT("lift exit returns to entrance facing stairs ")+At.ToString());
            Shot(TEXT("Rotunde_AufzugUebergang"));
            break;
        }
        case 147:
            Check(PC->PlayerCameraManager->FadeAmount<.01f,TEXT("return fade completed"));
            Shot(TEXT("Rotunde_AufzugRueckkehr"));
            Check(R->Lift->Phase()==ELiftStep::Idle,TEXT("lift resets for another trip"));
            Finish();break;
        }
    },.45f,Options);
}
#endif
