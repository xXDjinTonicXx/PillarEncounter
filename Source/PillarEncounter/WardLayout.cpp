#include "VessStory.h"
#include "WardInteraction.h"
#include "WardLift.h"

#include "AsylumGhost.h"
#include "ClinicLoop.h"
#include "FlashlightActor.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Materials/MaterialInterface.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"

namespace
{
    // Load only on the Rotunde path. Older maps continue to spawn native actors.
    template<class T> UClass* RotundeClass(const TCHAR* Name)
    {
        const FString Path=FString::Printf(TEXT("/Game/Horror/Rotunde/Blueprints/%s.%s_C"),Name,Name);
        if (UClass* Template=LoadClass<T>(nullptr,*Path))
        {
            UE_LOG(LogTemp,Display,TEXT("Rotunde Blueprint: %s"),*Template->GetName());
            return Template;
        }
        UE_LOG(LogTemp,Warning,TEXT("Rotunde: %s fehlt, verwende die Basisklasse"),Name);
        return T::StaticClass();
    }
}

void UWardSubsystem::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!World.IsGameWorld()) return;
    const FString Map = UGameplayStatics::GetCurrentLevelName(&World,true);
    const bool bTaggedLayout = Map == TEXT("L_XR_Kirkbride") || Map == RotundeMap;
    if (Map != TEXT("L_XR_Asylum") && !bTaggedLayout) return;

    // The reimported ground floor has no ceiling. Hang fixtures under a dark slab
    // spanning the existing exterior walls; leave the outside grounds untouched.
    if (auto* Ceiling = Map == TEXT("L_XR_Asylum") ?
        World.SpawnActor<AStaticMeshActor>(FVector(0,500,304),FRotator::ZeroRotator) : nullptr)
    {
        auto* Slab = Ceiling->GetStaticMeshComponent();
        Slab->SetMobility(EComponentMobility::Movable);
        Slab->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
        Slab->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Horror/Ghosts/M_Iron.M_Iron")));
        Slab->SetWorldScale3D(FVector(60,10,.18));
        Slab->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    }

    // Hide the XR template's floating spectator sign without removing its camera.
    // Non-replicated props also exist in the client's local copy of the map.
    for (TActorIterator<AActor> It(&World); It; ++It)
    {
        const FName Class = It->GetClass()->GetFName();
        const bool bSpectatorLabel = Class == TEXT("TextRenderActor") &&
            FVector::Dist2D(It->GetActorLocation(),FVector(250,231,0)) < 30;
        if (Class == TEXT("VRSpectator_C") || bSpectatorLabel)
            It->SetActorHiddenInGame(true);
        if (Class == TEXT("BP_Pistol_C") || (bTaggedLayout && It->IsA<AFlashlightActor>()))
        {
            It->SetActorHiddenInGame(true);
            It->SetActorEnableCollision(false);
        }
    }
    if (World.GetNetMode() == NM_Client) return;
    BuildWard(World,Map);
    AttachPlayers();
#if WITH_EDITOR
    if (Map==RotundeMap && World.GetNetMode()==NM_Standalone && FParse::Param(FCommandLine::Get(),TEXT("WardHuntTest")))
    {
        extern void RunWardHuntTest(UWorld&);
        RunWardHuntTest(World);
    }
    if (Map==RotundeMap && World.GetNetMode()==NM_Standalone && FParse::Param(FCommandLine::Get(),TEXT("VessTest")))
    {
        extern void RunVessTest(UWorld&);
        RunVessTest(World);
    }
    if (Map==RotundeMap && World.GetNetMode()==NM_Standalone && FParse::Param(FCommandLine::Get(),TEXT("RotundeTest")))
    {
        extern void RunRotundeTest(UWorld&);
        RunRotundeTest(World);
    }
    if (Map!=RotundeMap && World.GetNetMode() == NM_Standalone && FParse::Param(FCommandLine::Get(),TEXT("WardSmoke")))
    {
        extern void RunWardSmokeTest(UWorld&);
        RunWardSmokeTest(World);
    }
    if (Map==TEXT("L_XR_Kirkbride") && World.GetNetMode()==NM_Standalone && FParse::Param(FCommandLine::Get(),TEXT("StoryTest")))
    {
        extern void RunStoryTest(UWorld&);
        RunStoryTest(World);
    }
#endif
    World.GetTimerManager().SetTimer(JoinTimer, this, &UWardSubsystem::AttachPlayers,.5f,true);
}

void UWardSubsystem::OnWorldEndPlay(UWorld& World)
{
    World.GetTimerManager().ClearTimer(JoinTimer);
    Super::OnWorldEndPlay(World);
}

void UWardSubsystem::AttachPlayers()
{
    UWorld* World = GetWorld();
    TSet<AActor*> Attached;
    for (TActorIterator<AWardPlayer> It(World); It; ++It) Attached.Add(It->GetOwner());
    for (auto It=World->GetPlayerControllerIterator(); It; ++It)
    {
        APlayerController* PC = It->Get();
        if (!IsValid(PC) || Attached.Contains(PC)) continue;
        FActorSpawnParameters Params;
        Params.Owner = PC;
        UClass* PlayerClass=UGameplayStatics::GetCurrentLevelName(World,true)==RotundeMap ?
            RotundeClass<AWardPlayer>(TEXT("BP_Spieler")) : AWardPlayer::StaticClass();
        World->SpawnActor<AWardPlayer>(PlayerClass,Params);
    }
}

void UWardSubsystem::BuildWard(UWorld& World, const FString& Map)
{
    // Use the actual door frame bounds. Imported pivots alternate between the two jambs.
    TArray<FVector> Frames;
    TArray<AActor*> Weapons;
    UClass* PropClass=Map==RotundeMap ? RotundeClass<AWardProp>(TEXT("BP_Interaktion")) : AWardProp::StaticClass();
    auto Prop = [&World,PropClass](EWardProp Type, FVector Position, float Yaw, FVector Lamp = FVector::ZeroVector,
                         bool bOn = false, float Width = 100.f)
    {
        FTransform Transform(FRotator(0,Yaw,0), Position);
        auto* Item = World.SpawnActorDeferred<AWardProp>(PropClass, Transform,
            nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
        if (!Item) return;
        Item->Configure(Type,Lamp,Width,bOn);
        Item->FinishSpawning(Transform);
    };
    auto Ghost = [&World](int32 Variant, const TArray<FVector>& Route)
    {
        if (auto* Spirit = World.SpawnActor<AAsylumGhost>(Route[0],FRotator::ZeroRotator))
            Spirit->InitializeGhost(Variant, Route);
    };
    if (Map==TEXT("L_XR_Kirkbride") || Map==RotundeMap)
    {
        int32 Rooms = 0, Cabinets = 0;
        AActor* GeneratorMarker=nullptr;
        // The room mesh pivot is the threshold. Local +Y points into the room.
        // This keeps the switch, door and fixture aligned when a bay is moved.
        for (TActorIterator<AActor> It(&World); It; ++It)
        {
            const FVector P = It->GetActorLocation();
            if (Map==RotundeMap && !GeneratorMarker && It->ActorHasTag(TEXT("RotundeGenerator")))
                GeneratorMarker=*It;
            if (It->ActorHasTag(TEXT("WardRoom")))
            {
                const FVector In = It->GetActorRightVector();
                const FVector Along = It->GetActorForwardVector();
                const float OutYaw = (-In).Rotation().Yaw;
                Prop(EWardProp::Door,P-Along*51.5,OutYaw,FVector::ZeroVector,It->ActorHasTag(TEXT("WardOpen")),103.f);
                Prop(EWardProp::Switch,P-In*11.5-Along*101.+FVector(0,0,124),OutYaw,
                     P+In*233.+FVector(0,0,380),It->ActorHasTag(TEXT("WardLit")));
                ++Rooms;
            }
            else if (It->ActorHasTag(TEXT("WardLocker")))
            {
                Prop(EWardProp::Locker,P,It->GetActorRotation().Yaw);
                ++Cabinets;
            }
        }
        if (Map==RotundeMap)
        {
            // The paired leaves remain independently editable in the level.
            for (TActorIterator<AStaticMeshActor> Leaf(&World); Leaf; ++Leaf)
                if (Leaf->ActorHasTag(TEXT("RotundeGatePivot")))
                {
                    Prop(EWardProp::Gate,Leaf->GetActorLocation(),Leaf->GetActorRotation().Yaw);
                    break;
                }
            for (TActorIterator<AStaticMeshActor> Part(&World);Part;++Part)
                if (Part->ActorHasTag(TEXT("LiftDeparture")))
                {
                    World.SpawnActor<AWardLift>(RotundeClass<AWardLift>(TEXT("BP_Aufzug")),Part->GetActorLocation(),Part->GetActorRotation());
                    break;
                }
            if (GeneratorMarker)
                Prop(EWardProp::Generator,GeneratorMarker->GetActorLocation(),GeneratorMarker->GetActorRotation().Yaw);
            else
                UE_LOG(LogTemp,Warning,TEXT("Rotunde: missing RotundeGenerator marker in the basement"));
            AVessStory::Start(World);
            AAsylumGhost::StartRotunde(World);
            UE_LOG(LogTemp,Display,TEXT("Rotunde: %d doors and circuits, %d lockers"),Rooms,Cabinets);
            return;
        }
        Ghost(0, {{2630,0,11},{590,0,11},{-490,0,11},{4700,0,11},{4700,900,11},
                  {8330,900,11},{4700,900,11},{4700,0,11}});
        Ghost(1, {{-3650,0,11},{-4700,0,11},{-4700,900,11},{-8290,900,11},
                  {-4700,900,11},{-4700,0,11},{-560,0,11},{580,0,11}});
        Prop(EWardProp::Generator,{688,-484,6},180);
        Prop(EWardProp::Exit,{8547,900,6},180);
        World.SpawnActor<AClinicLoop>();
        UE_LOG(LogTemp,Display,TEXT("Kirkbride: %d doors and circuits, %d lockers, 2 possible apparitions"),Rooms,Cabinets);
        return;
    }
    for (TActorIterator<AActor> It(&World); It; ++It)
    {
        if (It->GetClass()->GetName() == TEXT("BP_Pistol_C")) Weapons.Add(*It);
        auto* Component = Cast<UStaticMeshComponent>(It->GetRootComponent());
        if (!Component || !Component->GetStaticMesh() ||
            !Component->GetStaticMesh()->GetName().StartsWith(TEXT("Wall_HalfPaintGreen_DoorwaySingle"))) continue;
        const FVector Center = Component->Bounds.Origin;
        if (Frames.ContainsByPredicate([Center](FVector Point) {return Point.Equals(Center,5);})) continue;
        Frames.Add(Center);
        const bool bAcrossX = Component->Bounds.BoxExtent.X > Component->Bounds.BoxExtent.Y;
        const float Width = Center.Y < 25 ? 109.f : 101.f;
        const FVector Along = bAcrossX ? FVector::ForwardVector : FVector::RightVector;
        // Leave the connection from reception to the morgue open at the beginning.
        const bool bOpen = FMath::Abs(Center.X-400.) < 5 && FMath::Abs(Center.Y-900.) < 5;
        Prop(EWardProp::Door, FVector(Center.X,Center.Y,6.)-Along*Width*.5,
             bAcrossX ? -90.f : 0.f,FVector::ZeroVector,bOpen,Width);
    }
    for (AActor* Weapon : Weapons) Weapon->Destroy();

    // Wall contact, inward normal (yaw) and ceiling anchor in L_XR_Asylum, in cm.
    struct FCircuit { double X,Y; float Yaw; double LampX,LampY; bool bOn; };
    const FCircuit Rooms[] = {
        {  179,  20,  90,   35,270,true },  // reception
        {  389, 826, 180,   35,820,false },
        {  584, 778, -90,  600,413,false },
        { -578, 389, -90, -500,196,false },
        { -822, 389, -90, -800,197,false },
        {-1222, 389, -90,-1370,200,false },
        {-2022, 389, -90,-2000,181,false },
        {-2422, 389, -90,-2580,186,false },
        {-1622, 789, -90,-1680,580,false },
        {-988,  785,   0, -690,810,true },
        {-2611, 822, 180,-2800,684,false },
        { 1225, 221,  90, 1190,460,false },
        { 1577, 221,  90, 1580,460,false },
        { 2223, 389, -90, 2190,200,false },
        { 2577, 389, -90, 2600,200,false },
        { 2823, 389, -90, 2900,184,false },
        { 1977, 611,  90, 2010,800,false },
        { 2423, 611,  90, 2400,800,false },
        { 2777, 611,  90, 2800,800,false },
        { -428, 411,  90, -818,498,true },
    };
    for (const FCircuit& Room : Rooms)
        Prop(EWardProp::Switch,{Room.X,Room.Y,138},Room.Yaw,{Room.LampX,Room.LampY,295},Room.bOn);

    const FVector Lockers[] = { {345,185,180}, {280,941,-90}, {-780,941,-90}, {-1110,60,90},
        {-1344,650,0}, {-2340,60,90}, {943,320,180}, {1950,935,-90}, {2070,65,90} };
    for (const FVector& Spot : Lockers) Prop(EWardProp::Locker,{Spot.X,Spot.Y,6},Spot.Z);

    Ghost(0, {{-1190,507,11},{-730,510,11},{-260,505,11},{-245,160,11},{-240,510,11},{-830,508,11}});
    Ghost(1, {{893,902,11},{482,920,11},{162,900,11},{225,488,11},{215,845,11},{479,914,11}});
    UE_LOG(LogTemp,Display,TEXT("Asylum: %d doors, %d circuits, %d lockers, 2 patrols, %d template pistols removed"),
        Frames.Num(),int32(UE_ARRAY_COUNT(Rooms)),int32(UE_ARRAY_COUNT(Lockers)),Weapons.Num());
}
