#include "WardCameraPawn.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SpotLightComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"

AWardCameraPoint::AWardCameraPoint()
{
    Preview=CreateDefaultSubobject<UCameraComponent>(TEXT("Vorschau"));
    SetRootComponent(Preview);
    Preview->bConstrainAspectRatio=false;
    Preview->bLockToHmd=false;
    Preview->SetFieldOfView(90.f);
    Tags.AddUnique(TEXT("WardMonitor"));
}

AWardCameraPawn::AWardCameraPawn()
{
    bReplicates=true;
    bOnlyRelevantToOwner=true;
    SetReplicateMovement(false);
    SetActorEnableCollision(false);
    SetCanBeDamaged(false);
    Tags.AddUnique(TEXT("WardObserver"));
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Standort")));
    Lens=CreateDefaultSubobject<UCameraComponent>(TEXT("Kamera"));
    Lens->SetupAttachment(GetRootComponent());
    Lens->SetFieldOfView(90.f);
    Lens->bConstrainAspectRatio=false;
    Lens->bLockToHmd=false;
    auto& Grade=Lens->PostProcessSettings;
    Grade.bOverride_ColorSaturation=Grade.bOverride_ColorGain=true;
    Grade.bOverride_VignetteIntensity=Grade.bOverride_FilmGrainIntensity=true;
    Grade.ColorSaturation=FVector4(.18,.18,.18,1.);
    Grade.ColorGain=FVector4(.73,1.15,.91,1.);
    Grade.VignetteIntensity=.57f;
    Grade.FilmGrainIntensity=.36f;
    Infrared=CreateDefaultSubobject<USpotLightComponent>(TEXT("Infrarot"));
    Infrared->SetupAttachment(Lens);
    Infrared->SetRelativeLocation(FVector(17,0,0));
    Infrared->SetLightColor(FLinearColor(.61f,1.f,.72f));
    Infrared->SetIntensityUnits(ELightUnits::Candelas);
    Infrared->SetIntensity(125.f);
    Infrared->SetAttenuationRadius(2360.f);
    Infrared->SetInnerConeAngle(28.f);
    Infrared->SetOuterConeAngle(56.f);
    Infrared->SetCastShadows(true);
    Infrared->SetVisibility(false);
}

void AWardCameraPawn::RefreshCameras()
{
    if (!IsLocallyControlled() || bExteriorFeed) return;
    const int32 Current=Stations.IsValidIndex(Feed) ? Stations[Feed].Index : FirstCamera;
    Stations.Reset();
    // Read the placed assets directly. Their order in the level does not matter.
    for (TActorIterator<AActor> It(GetWorld());It;++It)
    {
        auto* Camera=Cast<AWardCameraPoint>(*It);
        if (!Camera && !It->ActorHasTag("WardMonitor")) continue;
        if (Camera && !Camera->bEnabled) continue;
        FWardFeed& Entry=Stations.AddDefaulted_GetRef();
        Entry.Pose=It->GetActorTransform();
        Entry.FieldOfView=GetClass()->GetDefaultObject<AWardCameraPawn>()->Lens->FieldOfView;
        if (Camera)
        {
            Entry.Index=Camera->Channel;
            Entry.Room=Camera->RoomName.ToUpper();
            if (Camera->bLocalFOV) Entry.FieldOfView=Camera->Preview->FieldOfView;
        }
        else
        {
            // Support levels saved with the original TargetPoint markers.
            for (const FName& Tag:It->Tags)
            {
                FString Name=Tag.ToString();
                if (Name.RemoveFromStart(TEXT("Index="))) Entry.Index=FCString::Atoi(*Name);
                if (Name.RemoveFromStart(TEXT("Room="))) Entry.Room=Name.ToUpper();
            }
        }
    }
    Stations.Sort([](const FWardFeed& A,const FWardFeed& B)
    {
        return A.Index==B.Index ? A.Room<B.Room : A.Index<B.Index;
    });
    for (int32 I=1;I<Stations.Num();++I)
        if (Stations[I].Index==Stations[I-1].Index)
            UE_LOG(LogTemp,Warning,TEXT("Ward monitor: Kameranummer %d doppelt"),Stations[I].Index);
    if (!TuneChannel(Current)) SelectFeed(0);
    UE_LOG(LogTemp,Display,TEXT("Ward monitor: %s, %d stations"),*GetClass()->GetName(),Stations.Num());
}

void AWardCameraPawn::NextCamera() { SelectFeed(Feed+1); }
void AWardCameraPawn::PreviousCamera() { SelectFeed(Feed-1); }
bool AWardCameraPawn::TuneChannel(int32 Number)
{
    if (bExteriorFeed || !IsLocallyControlled()) return false;
    const int32 Slot=Stations.IndexOfByPredicate([Number](const FWardFeed& P){return P.Index==Number;});
    if (Slot==INDEX_NONE) return false;
    SelectFeed(Slot);
    return true;
}

void AWardCameraPawn::SelectFeed(int32 Index)
{
    if (Stations.IsEmpty() || bExteriorFeed || !IsLocallyControlled()) return;
    Feed=(Index+Stations.Num())%Stations.Num();
    const auto& Point=Stations[Feed];
    SetActorLocationAndRotation(Point.Pose.GetLocation(),Point.Pose.GetRotation());
    Lens->SetFieldOfView(Point.FieldOfView);
    Infrared->SetVisibility(bUseIR);
    ChangedFeed=GetWorld()->GetTimeSeconds();
    if (auto* PC=Cast<APlayerController>(GetController()); PC && PC->PlayerCameraManager)
        PC->PlayerCameraManager->SetGameCameraCutThisFrame();
    OnChannelChanged(Point.Index,Point.Room);
}

void AWardCameraPawn::ShowExterior(const FTransform& Entrance)
{
    bExteriorFeed=true;
    const FVector Out=-Entrance.GetUnitAxis(EAxis::X);
    const FVector Tower=Entrance.GetLocation()+Out*OutsideView.X+FVector(0,0,OutsideView.Y);
    SetActorLocationAndRotation(Tower,(Entrance.GetLocation()+FVector(0,0,461)-Tower).Rotation());
    Infrared->SetVisibility(false);
    Lens->PostProcessBlendWeight=0.f;
    ChangedFeed=GetWorld()->GetTimeSeconds();
}
