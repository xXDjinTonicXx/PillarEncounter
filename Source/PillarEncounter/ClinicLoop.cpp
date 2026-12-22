#include "ClinicLoop.h"
#include "AsylumGhost.h"
#include "WardInteraction.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/PointLight.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "Net/UnrealNetwork.h"
#include "Sound/SoundWave.h"

namespace Clinic
{
    constexpr uint8 All = 7;
    // Index also identifies the networked clue. Each triple is a separate night.
    const FClinicPage Pages[] = {
        {{-61,181,141},-90,-1,TEXT("Aufnahme"),TEXT("AKTE  17"),TEXT("Anna Weber, A 02\n01.14 Uhr\n\nKeine Besuche.\nDen Brief an ihre\nSchwester abfangen."),
            TEXT("Anna Weber, Zimmer A 02. Dr. Voss hat ihre Briefe abgefangen.\nUnter dem letzten Blatt steht in Bleistift\n„Ich bin hier, Lotte. Er hat mich nie entlassen.“")},
        {{1160,198,181},-90,0,TEXT("A 02"),TEXT("ER LOG"),TEXT(""),
            TEXT("Das ist Annas Schrift. Unter der Farbe ist eine zweite Zeile.\n„Jeden Abend schaltet er den Strom ein.\nEmil hat die Liste in B 06 versteckt.“")},
        {{6260,1098,143},-90,-1,TEXT("B 06"),TEXT("NACHTDIENST"),TEXT("B 06     E. Dorn\n\n02.17 Uhr\nSchockversuch 14\nKeine Narkose.\nEntlassung eintragen."),
            TEXT("Die Entlassenen stehen noch auf dem Versuchsplan.\nHinter jedem Namen steht dieselbe Uhrzeit. 02.17 Uhr.\nDie Unterschrift gehört Dr. Heinrich Voss.")},
        {{-885,198,145},-90,-1,TEXT("C 02"),TEXT("PROTOKOLL"),TEXT("Station C 02\n\nTod um 02.17 Uhr\nPuls nicht messbar.\nPatient ruft weiter\nnach seiner Mutter."),
            TEXT("„Emil starb auf dem Tisch. Ich schloss ihm die Augen.\nAls ich den Saal verließ, bat er mich, das Licht anzulassen.“\nAus dem Dienstbuch der Schwester Lotte Weber.")},
        {{-5985,1098,184},-90,1,TEXT("D 06"),TEXT("ES BRENNT"),TEXT(""),
            TEXT("Kein Feuer. Nur die Wand ist warm.\nIm Putz stecken fünf verkohlte Nägel. Ein Flüstern kommt von oben.\n„Der Doktor hat uns in den Stern genäht.“")},
        {{2400,-1024,765},90,-1,TEXT("Saal I / Rückwand"),TEXT("VERSUCH  31"),TEXT("Bindung gelungen.\n\nDer Tod trennt sie\nnicht vom Schmerz.\nDas Zeichen hält.\nH. Voss"),
            TEXT("Dr. Voss hat die Seelen durch schwarze Magie an das Pentagramm gebunden.\nSie erleben die letzte Minute auf dem Tisch immer wieder.\nAuf der Rückseite stehen zwei Zimmernummern. B 10. D 10.")},
        {{7160,1098,145},-90,-1,TEXT("B 10"),TEXT("BRIEF AN LOTTE"),TEXT("Wenn du mich hörst,\nnenn meinen Namen.\nNicht die Nummer.\n\nDeine Anna\nAnna Weber"),
            TEXT("„Lotte, er hat uns die Namen genommen. Seine Zahlen halten uns hier.\nSag meinen Namen am Tisch. Und vergiss Emil nicht.“\nDer Brief ist mit Anna Weber unterschrieben.")},
        {{-6880,1098,181},-90,2,TEXT("D 10"),TEXT("SAG UNSERE NAMEN"),TEXT(""),
            TEXT("Im getrockneten Blut sind zwei Worte eingeritzt. Emil Dorn.\nDas Flüstern spricht sie mit dir.\nAuf dem OP-Tisch wartet das letzte Blatt.")},
        {{2400,36,755},90,-1,TEXT("Saal I / OP-Tisch"),TEXT("LETZTE SEITE"),TEXT("17   Anna Weber\n23   Emil Dorn\n\nNamen laut lesen.\nDen Kreis verlassen.\nNicht umdrehen."),
            TEXT("„Anna Weber. Emil Dorn. Ihr seid frei.“\nDie Kerzen gehen aus. Zum ersten Mal seit 1957 ist es still.\nDer Ausgang am Ende von Station B führt jetzt ins Freie.")}
    };

    UMaterialInterface* Surface(const TCHAR* Name)
    {
        return LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Horror/%s"),Name));
    }

    void Play(UWorld* World,const TCHAR* Cue,float Volume)
    {
        const FString Path=FString::Printf(TEXT("/Game/Horror/Audio/%s.%s"),Cue,Cue);
        if (auto* S=LoadObject<USoundWave>(nullptr,*Path))
            UGameplayStatics::PlaySound2D(World,S,Volume);
    }
}

AClinicLoop::AClinicLoop()
{
    PrimaryActorTick.bCanEverTick=true;
    bReplicates=true;
    bAlwaysRelevant=true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Clinic")));
    Echo=CreateDefaultSubobject<UPointLightComponent>(TEXT("Memory"));
    Echo->SetupAttachment(GetRootComponent());
    Echo->SetVisibility(false);
    Echo->SetCastShadows(false);
    Echo->SetIntensityUnits(ELightUnits::Candelas);
    Echo->SetAttenuationRadius(530.f);
}

AClinicLoop* AClinicLoop::Find(const UWorld* World)
{
    for (TActorIterator<AClinicLoop> It(World); It; ++It) return *It;
    return nullptr;
}

const FClinicPage& AClinicLoop::Page(int32 Index)
{
    return Clinic::Pages[FMath::Clamp(Index,0,8)];
}

void AClinicLoop::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AClinicLoop,Run);
}

FString AClinicLoop::Chapter() const
{
    if (Run.bFree) return TEXT("ENTKOMMEN");
    const TCHAR* Chapters[]={TEXT("I    DIE AKTEN"),TEXT("II    DIE BINDUNG"),TEXT("III    DIE NAMEN")};
    const int32 Count=FMath::CountBits64(uint64(Run.Evidence));
    return FString::Printf(TEXT("%s      %d / 3"),Chapters[Run.Phase-1],Count);
}

FString AClinicLoop::Objective() const
{
    if (Run.bFree) return TEXT("Anna Weber und Emil Dorn sind frei.");
    if (Run.Evidence==Clinic::All) return TEXT("Zum Ausgang am Ende von Station B");
    FString List;
    for (int32 i=0;i<3;++i)
        if (!(Run.Evidence & (1<<i)))
        {
            if (!List.IsEmpty()) List+=TEXT("   /   ");
            List+=Page((Run.Phase-1)*3+i).Place;
        }
    return List;
}

void AClinicLoop::BeginPlay()
{
    Super::BeginPlay();
    if (HasAuthority())
    {
        SpawnPages();
        SetUpEncounter();
    }
    OnRep_Run();
}

void AClinicLoop::SpawnPages()
{
    for (TActorIterator<AWardProp> It(GetWorld()); It; ++It)
        if (It->Kind()==EWardProp::Evidence) It->Destroy();
    if (Run.bFree) return;
    for (int32 i=0; i<3; ++i)
    {
        const int32 Index=3*(Run.Phase-1)+i;
        const auto& Data=Page(Index);
        const FTransform T(FRotator(0,Data.Yaw,0),Data.Point);
        auto* Prop=GetWorld()->SpawnActorDeferred<AWardProp>(AWardProp::StaticClass(),T,nullptr,nullptr,
            ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        Prop->Configure(EWardProp::Evidence,FVector::ZeroVector,0,false);
        Prop->SetRecord(Index);
        Prop->FinishSpawning(T);
    }
}

void AClinicLoop::SetLighting(bool bPowered)
{
    bLastGrid=bPowered;
    for (TActorIterator<APointLight> It(GetWorld());It;++It)
        if (It->ActorHasTag(TEXT("WardGrid"))) It->GetLightComponent()->SetVisibility(bPowered);
    auto* Bulb=Clinic::Surface(bPowered ? TEXT("Kirkbride/M_Light.M_Light") : TEXT("Ghosts/M_Iron.M_Iron"));
    for (TActorIterator<AStaticMeshActor> It(GetWorld());It;++It)
    {
        auto* C=It->GetStaticMeshComponent();
        if (!It->ActorHasTag(TEXT("WardBulb")) &&
            (!C->GetStaticMesh() || C->GetStaticMesh()->GetFName()!=TEXT("SM_Theatre"))) continue;
        const int32 Slot=C->GetMaterialIndex(TEXT("M_Light"));
        if (Slot!=INDEX_NONE && Bulb) C->SetMaterial(Slot,Bulb);
    }
}

void AClinicLoop::ApplyGrid()
{
    SetLighting(Run.bPower);
    if (HasAuthority())
        for (TActorIterator<AWardProp> It(GetWorld());It;++It)
            if (It->Kind()==EWardProp::Switch || It->Kind()==EWardProp::Generator)
                It->SetPower(Run.bPower);
}

void AClinicLoop::OnRep_Run()
{
    if (!HasActorBegunPlay() && !IsActorBeginningPlay()) return;
    if (BuiltPass!=Run.Pass || (Run.Phase==3 && Run.Evidence==Clinic::All))
    {
        BuiltPass=Run.Pass;
        BuildChanges();
    }
    ApplyGrid();
}

bool AClinicLoop::Interact(AWardProp* Prop,APawn* Pawn)
{
    if (!HasAuthority() || Run.bFree || !IsValid(Prop) || !IsValid(Pawn)) return false;
    const double Now=GetWorld()->GetTimeSeconds();
    if (Prop->Kind()==EWardProp::Exit) { CrossThreshold(); return true; }
    if (Now<NextRead) return false;
    NextRead=Now+.28;
    if (Prop->Kind()==EWardProp::Generator)
    {
        Run.bPower=!Run.bPower;
        ApplyGrid();
        ForceNetUpdate();
        Cue(Run.bPower ? 10 : 11,Prop->TargetPoint());
        return true;
    }
    if (Prop->Kind()!=EWardProp::Evidence) return false;
    const int32 Index=Prop->RecordIndex();
    if (Index<0 || Index>8 || Index/3!=Run.Phase-1) return false;
    if (Index==8 && (Run.Evidence&3)!=3)
    {
        for (TActorIterator<AWardPlayer> It(GetWorld());It;++It)
            if (It->GetOwner()==Pawn->GetController())
                It->StoryMessage(TEXT("DAS SIEGEL HÄLT"),TEXT("Suche die Namen in B 10 und D 10."),4,false);
        return false;
    }
    const auto& Data=Page(Index);
    const uint8 Bit=1<<(Index%3);
    const bool bNew=(Run.Evidence & Bit)==0;
    Run.Evidence|=Bit;
    for (TActorIterator<AWardPlayer> It(GetWorld());It;++It)
        if (bNew || It->GetOwner()==Pawn->GetController()) It->StoryMessage(Data.Title,Data.Reading,10,false);
    if (bNew)
    {
        if (Index==8) { EndEncounter(); bQuiet=true; OnRep_Run(); }
        ForceNetUpdate();
        Cue(Index,Prop->TargetPoint());
    }
    return true;
}

void AClinicLoop::CrossThreshold()
{
    const double Now=GetWorld()->GetTimeSeconds();
    if (!HasAuthority() || Run.bFree || Now<ExitReady) return;
    ExitReady=Now+2.;
    const bool bSolved=Run.Evidence==Clinic::All;
    if (bSolved && Run.Phase==3) Run.bFree=true;
    else if (bSolved) ++Run.Phase;
    ++Run.Pass;
    Run.bPower=false;
    Run.Evidence=0;
    EndEncounter();
    SetUpEncounter();
    int32 Slot=0;
    for (TActorIterator<AWardPlayer> It(GetWorld());It;++It)
    {
        It->ReturnToEntrance(Run.bFree,Slot++);
        const FString Heading=Run.bFree ? TEXT("05.43 UHR     /     FREI") : bSolved ? Chapter() : TEXT("02.17 UHR     /     WIEDER AM EINGANG");
        const FString Message=Run.bFree ? TEXT("Hinter dir fällt das Tor ins Schloss.\nAnna und Emil müssen diese Nacht nie wieder erleben.") :
            bSolved ? (Run.Phase==2 ? TEXT("Der Gang ist zugemauert. Aus dem Obergeschoss dringen Stimmen.\nSuche die Akten in C und D und die Rückwand im Versuchssaal.") :
            TEXT("Das Haus hat sich wieder verändert.\nFinde die beiden Namen und sprich sie am OP-Tisch aus.")) :
            TEXT("Es fehlen Spuren. Dieselbe Nacht beginnt von vorn.");
        It->StoryMessage(Heading,Message,8,true);
    }
    for (TActorIterator<AWardProp> It(GetWorld());It;++It) It->ResetFixture();
    SpawnPages();
    OnRep_Run();
    ForceNetUpdate();
    Cue(Run.bFree?13:12,FVector(0,0,160));
    UE_LOG(LogTemp,Display,TEXT("Clinic pass=%d phase=%d escaped=%d"),Run.Pass,Run.Phase,Run.bFree);
}

void AClinicLoop::BuildChanges()
{
    for (USceneComponent* C:Alterations) if (C) C->DestroyComponent();
    Alterations.Reset();
    auto Add=[&](const TCHAR* Name,FVector P,float Yaw,FVector Scale,bool bSolid)
    {
        auto* Part=NewObject<UStaticMeshComponent>(this);
        Part->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Horror/Kirkbride/SM_%s.SM_%s"),Name,Name)));
        Part->SetWorldTransform(FTransform(FRotator(0,Yaw,0),P,Scale));
        Part->SetCollisionProfileName(bSolid ? TEXT("BlockAll") : TEXT("NoCollision"));
        Part->SetGenerateOverlapEvents(false);
        Part->RegisterComponent();
        Alterations.Add(Part);
        return Part;
    };
    const bool bBroken=Run.bFree || (Run.Phase==3 && Run.Evidence==Clinic::All);
    for (TActorIterator<AStaticMeshActor> It(GetWorld());It;++It)
    {
        UStaticMesh* Mesh=It->GetStaticMeshComponent()->GetStaticMesh();
        if (Mesh && Mesh->GetFName()==TEXT("SM_Binding")) It->SetActorHiddenInGame(bBroken);
    }
    if (!bBroken && GetNetMode()!=NM_DedicatedServer)
    {
        for (int32 i=0;i<5;i++)
        {
            const double A=2.*PI*i/5.;
            auto* Flame=NewObject<UPointLightComponent>(this);
            Flame->SetWorldLocation({2400.+383.*FMath::Sin(A),-50.+383.*FMath::Cos(A),667});
            Flame->SetCastShadows(false);
            Flame->SetIntensityUnits(ELightUnits::Candelas);
            Flame->SetLightColor(FLinearColor(1.f,.243f,.054f));
            Flame->SetIntensity(1.7f);
            Flame->SetAttenuationRadius(384.f);
            Flame->RegisterComponent();
            Alterations.Add(Flame);
        }
    }
    if (Run.bFree)
    {
        auto* Dome=NewObject<UStaticMeshComponent>(this);
        Dome->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));
        Dome->SetWorldLocation({11700,900,20});
        Dome->SetWorldScale3D(FVector(42));
        Dome->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Dome->SetCastShadow(false);
        if (auto* Mat=UMaterialInstanceDynamic::Create(Clinic::Surface(TEXT("M_Ward.M_Ward")),Dome))
        {
            Mat->SetVectorParameterValue(TEXT("Glow"),FLinearColor(1.3f,.94f,.7f));
            Dome->SetMaterial(0,Mat);
        }
        Dome->RegisterComponent();
        Alterations.Add(Dome);
        return;
    }
    if (Run.Phase>=2)
    {
        // Alter both the silhouette of the lobby and the passable route.
        for (int32 Side:{-1,1})
        {
            Add(TEXT("Rib"),{Side*384.,0,6},90,{1.27,1.,1.32},true);
            Add(TEXT("Spine"),{Side*1500.,Side*122.,6},90,{.38,1.,1.},true);
        }
        Add(TEXT("Script0"),{0,-740,236},90,{1.92,-1.92,1.92},false);
    }
    if (Run.Phase==3 && !bBroken)
    {
        Add(TEXT("Binding"),{0,-259,7},0,FVector(.49),false);
        for (int32 Side:{-1,1})
        {
            Add(TEXT("Spine"),{Side*3280.,Side*-127.,6},90,{.36,1.,1.},true);
            Add(TEXT("Script1"),{Side*3269.,Side*-127.,189},Side>0?180:0,{1.3,-1.3,1.3},false);
        }
    }
}

void AClinicLoop::Cue_Implementation(int32 Event,FVector Origin)
{
    if (GetNetMode()==NM_DedicatedServer) return;
    if (Event==14) { Clinic::Play(GetWorld(),TEXT("S_Breath"),.51f); return; }
    if (Event<9)
    {
        const auto& Data=Page(Event);
        Echo->SetWorldLocation(Origin+FRotator(0,Data.Yaw,0).Vector()*109.+FVector(0,0,49));
        Echo->SetLightColor(Event==8 ? FLinearColor(.57f,.73f,1.f) : FLinearColor(1.f,.055f,.018f));
        EchoUntil=GetWorld()->GetTimeSeconds()+2.65;
        Clinic::Play(GetWorld(),Event==8 ? TEXT("S_Release") : Data.Writing>=0 ? TEXT("S_Breath") : TEXT("S_Trace"),.71f);
        // Optional licensed cue supplied by the team. Only start one copy at a time.
        const FString Path=TEXT("/Game/Horror/Audio/S_Story");
        if (!IsValid(Music) && FPackageName::DoesPackageExist(Path))
            if (auto* Song=LoadObject<USoundBase>(nullptr,*(Path+TEXT(".S_Story"))))
                Music=UGameplayStatics::SpawnSound2D(this,Song,.52f);
        if (IsValid(Music)) MusicUntil=GetWorld()->GetTimeSeconds()+19;
        return;
    }
    if (Event>=12)
    {
        EchoUntil=0;
        if (IsValid(Music)) Music->FadeOut(1.3f,0.f);
    }
    Clinic::Play(GetWorld(),Event==10 ? TEXT("S_Diesel") : Event==11 ? TEXT("S_SwitchOff") :
        Event==12 ? TEXT("S_Return") : TEXT("S_Release"),.75f);
}

void AClinicLoop::SetUpEncounter()
{
    Spirits.Reset();
    for (TActorIterator<AAsylumGhost> It(GetWorld());It;++It)
    {
        It->SetPresent(false);
        Spirits.Add(*It);
    }
    bQuiet=Run.bFree || FMath::FRand()<.31f;
    NextAppearance=GetWorld()->GetTimeSeconds()+FMath::FRandRange(35.,83.);
    Deadline=Depart=0;
}

void AClinicLoop::EndEncounter()
{
    for (auto Spirit:Spirits) if (Spirit.IsValid()) Spirit->SetPresent(false);
    NextAppearance=GetWorld()->GetTimeSeconds()+FMath::FRandRange(72.,136.);
    Deadline=Depart=0;
}

void AClinicLoop::SpawnEncounter(APawn* Target)
{
    const FVector P=Target->GetActorLocation();
    const double Z=P.Z>510 ? 611 : 11;
    FVector Forward=Target->GetController()->GetControlRotation().Vector().GetSafeNormal2D();
    if (Forward.IsNearlyZero()) Forward=FVector::ForwardVector;
    for (double Angle: {0., 26., -26., 70., -70., 165.})
    {
        const FVector Dir=Forward.RotateAngleAxis(Angle,FVector::UpVector);
        const FVector Start(P.X,P.Y,Z);
        const FVector Candidate=Start + Dir * FMath::FRandRange(890.,1280.);
        bool bClose=false;
        for (auto It=GetWorld()->GetPlayerControllerIterator();It;++It)
            if (It->Get() && It->Get()->GetPawn() && FVector::Dist(It->Get()->GetPawn()->GetActorLocation(),Candidate)<745) bClose=true;
        if (bClose) continue;
        FCollisionQueryParams Q(SCENE_QUERY_STAT(Encounter),false,Target);
        const FVector Offset(0,0,104);
        if (GetWorld()->SweepTestByChannel(Start+Offset,Candidate+Offset,FQuat::Identity,ECC_Pawn,
            FCollisionShape::MakeCapsule(31,83),Q)) continue;
        if (!GetWorld()->LineTraceTestByChannel(Candidate+FVector(0,0,17),Candidate-FVector(0,0,20),ECC_Pawn,Q)) continue;
        if (Spirits.IsEmpty()) return;
        LastSpawn=(LastSpawn<0 ? FMath::RandRange(0,Spirits.Num()-1) : (LastSpawn+1)%Spirits.Num());
        auto* Ghost=Spirits[LastSpawn].Get();
        if (!Ghost) continue;
        Ghost->SetActorLocationAndRotation(Candidate,(-Dir).Rotation());
        Ghost->InitializeGhost(LastSpawn,{Candidate,Start});
        Ghost->SetPresent(true);
        const double Now=GetWorld()->GetTimeSeconds();
        Depart=Now+FMath::FRandRange(12.,19.);
        Deadline=Now+34.;
        Cue(14,Candidate);
        return;
    }
}

void AClinicLoop::UpdateEncounter(double Now)
{
    if (bQuiet) return;
    if (Deadline>0)
    {
        auto* Active=Spirits.IsValidIndex(LastSpawn) ? Spirits[LastSpawn].Get():nullptr;
        if (!Active || Now>=Deadline || (Now>=Depart && !Active->IsHunting())) EndEncounter();
        return;
    }
    if (Now<NextAppearance) return;
    NextAppearance=Now+10.;
    for (auto It=GetWorld()->GetPlayerControllerIterator(); It; ++It)
    {
        APawn* P=It->Get() ? It->Get()->GetPawn() : nullptr;
        if (!P || P->ActorHasTag(TEXT("AsylumHidden")) || P->GetActorLocation().Size2D()<810.) continue;
        SpawnEncounter(P);
        if (Deadline>0) return;
    }
}

void AClinicLoop::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    const double Now=GetWorld()->GetTimeSeconds();
    if (IsValid(Music) && !Music->IsPlaying()) Music=nullptr;
    if (IsValid(Music) && MusicUntil>0 && Now>=MusicUntil)
    {
        Music->FadeOut(2.f,0.f);
        MusicUntil=0;
    }
    const double Remaining=EchoUntil-Now;
    Echo->SetVisibility(Remaining>0);
    if (Remaining>0) Echo->SetIntensity(7.f*FMath::Min(1.,Remaining)*(.63+.37*FMath::Cos(6.*Remaining)));
    const bool bLit=Run.bPower && !(Remaining>1.3 && Remaining<2.25);
    if (bLit!=bLastGrid) SetLighting(bLit);
    if (!HasAuthority() || Run.bFree) return;
    for (auto It=GetWorld()->GetPlayerControllerIterator(); It; ++It)
    {
        APawn* Pawn=It->Get() ? It->Get()->GetPawn() : nullptr;
        if (!Pawn || Pawn->ActorHasTag(TEXT("AsylumHidden"))) continue;
        const FVector P=Pawn->GetActorLocation();
        if (P.X>8385 && P.X<8560 && FMath::Abs(P.Y-900.)<144 && P.Z<245)
        {
            CrossThreshold();
            return;
        }
    }
    UpdateEncounter(Now);
}
