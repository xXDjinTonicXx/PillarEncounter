#include "WardBattery.h"
#include "WardInteraction.h"
#include "Components/SpotLightComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"

namespace
{
const FName TorchPack(TEXT("BatteryTorch"));
const FName CameraPack(TEXT("BatteryCamera"));
}

void AWardPlayer::InitBatteries()
{
    if (UGameplayStatics::GetCurrentLevelName(this,true)!=UWardSubsystem::RotundeMap) return;
    Batteries.bFinite=true;
    for (TActorIterator<AActor> It(GetWorld());It;++It)
    {
        if (It->ActorHasTag(TorchPack) || It->ActorHasTag(CameraPack))
            Batteries.Pickups.Add(*It);
        if (!It->ActorHasTag(TEXT("BatterySettings"))) continue;
        for (const FName& Tag:It->Tags)
        {
            const FString Setting=Tag.ToString();
            float Seconds=0.f;
            if (FParse::Value(*Setting,TEXT("TorchSeconds="),Seconds) && Seconds>0.f)
                Batteries.LampFull=FMath::Clamp(Seconds,1.f,3600.f);
            if (FParse::Value(*Setting,TEXT("CameraSeconds="),Seconds) && Seconds>0.f)
                Batteries.CameraFull=FMath::Clamp(Seconds,1.f,3600.f);
        }
    }
    Batteries.ApplyOverrides(TorchBatterySeconds,NightBatterySeconds);
    CameraRemaining=Batteries.CameraFull;
}

void AWardPlayer::BatteryNotice(const FString& Text)
{
    Batteries.NoticeUntil=GetWorld()->GetTimeSeconds()+BatteryNoticeSeconds;
    Batteries.Notice=Text;
}

AActor* AWardPlayer::FindBattery(const FVector& Eye,const FVector& Origin,const FVector& Direction) const
{
    if (!Batteries.bFinite || Locker || bLiftBlackout || LiftRevealStart>=0.) return nullptr;
    AActor* Best=nullptr;
    double Score=.94;
    for (const auto& Ref:Batteries.Pickups)
    {
        AActor* Item=Ref.Get();
        if (!Item || Item->IsHidden()) continue;
        const FVector Delta=Item->GetActorLocation()-Eye;
        if (Delta.SizeSquared2D()>FMath::Square(BatteryReach) || FMath::Abs(Delta.Z)>230.) continue;
        FVector Center,Extent;
        Item->GetActorBounds(false,Center,Extent);
        const FVector ToPack=Center-Origin;
        const double Match=ToPack.SizeSquared()<FMath::Square(16.) ? 1. : Direction.Dot(ToPack.GetSafeNormal());
        if (Match<=Score) continue;
        FCollisionQueryParams Query(SCENE_QUERY_STAT(BatteryReach),false,CurrentPawn.Get());
        Query.AddIgnoredActor(Item);
        if (GetWorld()->LineTraceTestByChannel(Eye,Center+FVector(0,0,Extent.Z*.80),ECC_Visibility,Query)) continue;
        Score=Match;
        Best=Item;
    }
    return Best;
}

FString AWardPlayer::BatteryPrompt() const
{
    const AActor* Item=Batteries.Target.Get();
    if (!Item) return FString();
    const bool Camera=Item->ActorHasTag(CameraPack);
    const bool Spare=Camera ? Batteries.CameraSpare : Batteries.LampSpare;
    const bool Full=(Camera ? BatteryPercent() : LampPercent())>=100;
    const FString Name=Camera ? TEXT("KAMERA") : TEXT("LAMPE");
    const FString Take=Spare ? TEXT("Reserve voll") : bTrackedPawn ? TEXT("Trigger nehmen") : TEXT("[F] Nehmen");
    const FString Swap=Full ? TEXT("Akku voll") : bTrackedPawn ? TEXT("Griff wechseln") : TEXT("[R] Wechseln");
    return Name+TEXT("    ")+Take+TEXT("    ")+Swap;
}

// A take always stores a spare. A swap uses the targeted pack first, or
// the selected device's carried spare when looking away from pickups.
bool AWardPlayer::UseBattery(bool bSwap,bool bSound)
{
    if (!Batteries.bFinite || Locker || bLiftBlackout || LiftRevealStart>=0.) return false;
    AActor* Pack=Batteries.Target.Get();
    if ((!Pack && !bSwap) || (Pack && Pack->IsHidden())) return false;
    const bool Camera=Pack ? Pack->ActorHasTag(CameraPack) : Batteries.SelectedCamera;
    double& Left=Camera ? CameraRemaining : Batteries.LampRemaining;
    bool& Spare=Camera ? Batteries.CameraSpare : Batteries.LampSpare;
    const FString Name=Camera ? TEXT("KAMERA") : TEXT("LAMPE");
    if (bSwap)
    {
        if ((Camera ? BatteryPercent() : LampPercent())>=100)
        {
            BatteryNotice(Name+TEXT("   AKKU VOLL"));
            return false;
        }
        if (!Pack && !Spare)
        {
            BatteryNotice(Name+TEXT("   KEINE RESERVE"));
            return false;
        }
        if (!Pack) Spare=false;
        Left=Camera ? Batteries.CameraFull : Batteries.LampFull;
        Optics=Camera ? EOptics::NightVision : EOptics::Torch;
        BatteryNotice(Name+TEXT("   100%"));
    }
    else
    {
        if (Spare) { BatteryNotice(Name+TEXT("   RESERVE VOLL")); return false; }
        Spare=true;
        BatteryNotice(Name+TEXT("   +1 RESERVE"));
    }
    Batteries.SelectedCamera=Camera;
    if (Pack)
    {
        Pack->SetActorHiddenInGame(true);
        Batteries.Pickups.RemoveSingleSwap(Batteries.Target);
        Batteries.Target.Reset();
    }
    if (bSound)
    {
        if (auto* Click=LoadObject<USoundWave>(nullptr,TEXT("/Game/Horror/Audio/S_TorchClick.S_TorchClick")))
            UGameplayStatics::PlaySound2D(this,Click,.31f,bSwap ? 1.05f : 1.3f);
        OnWardBatteryUsed(Camera,bSwap);
    }
    return true;
}

void AWardPlayer::DrainBattery(double Seconds)
{
    if (Optics==EOptics::Off || Seconds<=0.) return;
    const bool Camera=Optics==EOptics::NightVision;
    double& Left=Camera ? CameraRemaining : Batteries.LampRemaining;
    if (Camera) CameraTime+=FMath::Min(Seconds,Left);
    Left=FMath::Max(0.,Left-Seconds);
    if (Left>0.) return;
    Optics=EOptics::Off;
    Batteries.SelectedCamera=Camera;
    if (Batteries.LampRemaining<=0. && CameraRemaining<=0.) BatteryNotice(TEXT("NOTLICHT"));
    else BatteryNotice(Camera ? TEXT("KAMERA   LEER") : TEXT("LAMPE   LEER"));
    OnWardBatteryEmpty(Camera);
}

void AWardPlayer::UpdateEmergencyLed(bool bEquipped,const FVector& Eye,const FRotator& View)
{
    // A red indicator light can reveal the next step when both packs are
    // exhausted. It cannot illuminate a hallway or replace night vision.
    if (!bEquipped || Batteries.LampRemaining>0. || CameraRemaining>0.)
    {
        if (EmergencyLed) EmergencyLed->SetVisibility(false);
        return;
    }
    if (!EmergencyLed)
    {
        EmergencyLed=NewObject<USpotLightComponent>(this);
        EmergencyLed->SetMobility(EComponentMobility::Movable);
        EmergencyLed->SetUseInverseSquaredFalloff(false);
        EmergencyLed->SetIntensityUnits(ELightUnits::Unitless);
        EmergencyLed->SetIntensity(EmergencyBrightness);
        EmergencyLed->SetLightFalloffExponent(1.6f);
        EmergencyLed->SetOuterConeAngle(42.f);
        EmergencyLed->SetInnerConeAngle(13.f);
        EmergencyLed->SetAttenuationRadius(225.f);
        EmergencyLed->SetLightColor(FLinearColor(1.f,.17f,.08f));
        EmergencyLed->SetCastShadows(true);
        EmergencyLed->RegisterComponent();
    }
    const FRotator AimDown(FMath::Max(-85.,View.Pitch-24.),View.Yaw,0.);
    EmergencyLed->SetWorldLocationAndRotation(Eye-FVector(0,0,24),AimDown);
    EmergencyLed->SetVisibility(true);
}

int32 AWardPlayer::LampPercent() const
{
    return FMath::CeilToInt(100.*Batteries.LampRemaining/Batteries.LampFull);
}

FString AWardPlayer::BatteryStatus() const
{
    if (EscapeSeconds>=0 && EscapeSeconds<=25)
        return FString::Printf(TEXT("BRAND    00:%02d"),EscapeSeconds);
    if (GetWorld()->GetTimeSeconds()<Batteries.NoticeUntil) return Batteries.Notice;
    const bool Camera=Batteries.SelectedCamera;
    const bool Spare=Camera ? Batteries.CameraSpare : Batteries.LampSpare;
    if (Spare && (Camera ? BatteryPercent() : LampPercent())<100)
    {
        const TCHAR* Key=bTrackedPawn ? TEXT("X") : TEXT("R");
        const TCHAR* Name=Camera ? TEXT("KAMERA") : TEXT("LAMPE");
        if (Optics==EOptics::Torch)
            return FString::Printf(TEXT("LAMPE %d%%    [%s] %s +1"),LampPercent(),Key,Name);
        return FString::Printf(TEXT("[%s] %s   RESERVE +1"),Key,Name);
    }
    if (Optics==EOptics::Off && Batteries.LampRemaining<=0. && CameraRemaining<=0.)
        return bTrackedPawn ? TEXT("B  LAMPE    Y  KAMERA") : TEXT("L  LAMPE    N  KAMERA");
    if (Optics==EOptics::NightVision) return Batteries.CameraSpare ? TEXT("+1 RESERVE") : TEXT("");
    if (Optics==EOptics::Torch)
        return FString::Printf(TEXT("LAMPE   %d%%%s"),LampPercent(),Batteries.LampSpare ? TEXT("   +1") : TEXT(""));
    return FString();
}

void AWardPlayer::DrawBattery(AHUD* HUD,float Width,float Scale) const
{
    const FString Status=BatteryStatus();
    if (Status.IsEmpty()) return;
    const bool bCamera=Optics==EOptics::NightVision;
    const int32 Pct=bCamera ? BatteryPercent() : LampPercent();
    const float S=FMath::Min(Scale,Width/800.f);
    auto* Font=GEngine->GetMediumFont();
    const FLinearColor Ink(.001f,.006f,.004f,.82f);
    const bool Emergency=EscapeSeconds>=0 && EscapeSeconds<=25;
    const FLinearColor Color=Emergency || Pct<=10 || Optics==EOptics::Off ? FLinearColor(1.f,.18f,.08f) :
        bCamera ? FLinearColor(.61f,.94f,.99f) : FLinearColor(1.f,.76f,.41f);
    float W=0,H=0;
    HUD->GetTextSize(Status,W,H,Font);
    const float Right=Width-22.f;
    const float Y=21.f+(bCamera ? 41.f*S : 0.f);
    const float Left=Right-(W+24.f+(bCamera || Emergency ? 0.f : 48.f))*S;
    HUD->DrawRect(Ink,Left,Y,Right-Left,30.f*S);
    HUD->DrawText(Status,Color,Left+12.f*S,Y+(15.f-H*.5f)*S,Font,S);
    if (bCamera || Emergency) return;
    const float X=Right-48.f*S;
    for (int32 Index=0;Index<5;++Index)
    {
        const float Bar=X+7.f*Index*S;
        const float Fill=FMath::Clamp(Pct/20.f-Index,0.f,1.f);
        HUD->DrawRect(FLinearColor(.09f,.09f,.08f),Bar,Y+9.f*S,5.f*S,12.f*S);
        if (Fill>0.f) HUD->DrawRect(Color,Bar,Y+9.f*S,5.f*S*Fill,12.f*S);
    }
}

#if WITH_EDITOR
bool AWardPlayer::TestBatteries()
{
    if (!Batteries.bFinite) return false;
    TGuardValue<FWardBatteries> RestoreState(Batteries,Batteries);
    TGuardValue<EOptics> RestoreOptics(Optics,EOptics::Torch);
    TGuardValue<double> RestoreTime(CameraTime,0.);
    TGuardValue<double> RestorePower(CameraRemaining,Batteries.CameraFull);
    int32 Lamps=0,Cameras=0;
    for (const auto& Ref:Batteries.Pickups)
    {
        AActor* Pack=Ref.Get();
        if (!Pack || Pack->ActorHasTag(TorchPack)==Pack->ActorHasTag(CameraPack)) return false;
        if (Pack->ActorHasTag(TorchPack)) ++Lamps; else ++Cameras;
    }
    UE_LOG(LogTemp,Display,TEXT("Rotunde batteries: %d torch (%.0fs), %d camera (%.0fs)"),
        Lamps,Batteries.LampFull,Cameras,Batteries.CameraFull);
    if (Lamps<3 || Cameras<3) return false;
    Batteries.CameraSpare=Batteries.LampSpare=true;
    Batteries.LampRemaining=Batteries.LampFull;
    Batteries.Target.Reset();
    AdvanceCamera(.5*Batteries.LampFull,true);
    if (LampPercent()!=50 || BatteryPercent()!=100) return false;
    AdvanceCamera(.75*Batteries.LampFull,true);
    if (!Batteries.LampSpare || LampPercent()!=0 || Optics!=EOptics::Off) return false;
    ToggleOptics(EOptics::NightVision);
    AdvanceCamera(.5*Batteries.CameraFull,true);
    AdvanceCamera(Batteries.CameraFull,false);
    if (LampPercent()!=0 || BatteryPercent()!=50) return false;
    AdvanceCamera(Batteries.CameraFull,true);
    if (BatteryPercent()!=0 || !Batteries.CameraSpare || Optics!=EOptics::Off || CameraTime!=Batteries.CameraFull) return false;
    ToggleOptics(EOptics::Torch);
    if (!UseBattery(true,false) || Batteries.LampSpare || LampPercent()!=100 || !Batteries.CameraSpare) return false;
    ToggleOptics(EOptics::NightVision);
    if (!UseBattery(true,false) || Batteries.CameraSpare || BatteryPercent()!=100 || Optics!=EOptics::NightVision) return false;
    if (UseBattery(true,false)) return false;

    const auto Placements=Batteries.Pickups;
    for (const FName Kind : {TorchPack,CameraPack})
    {
        bool bReached=false;
        const bool Camera=Kind==CameraPack;
        bool& Spare=Camera ? Batteries.CameraSpare : Batteries.LampSpare;
        double& Left=Camera ? CameraRemaining : Batteries.LampRemaining;
        const double Full=Camera ? Batteries.CameraFull : Batteries.LampFull;
        for (const auto& Ref:Placements)
        {
            AActor* Pack=Ref.Get();
            if (!Pack || Pack->IsHidden() || !Pack->ActorHasTag(Kind)) continue;
            Batteries.Pickups.Reset();
            Batteries.Pickups.Add(Ref);
            const FVector Pivot=Pack->GetActorLocation();
            const FVector Front=-Pack->GetActorRightVector();
            const FVector Far=Pivot+Front*(BatteryReach+40.)+FVector(0,0,90);
            const FVector Near=Pivot+Front*FMath::Min(75.f,BatteryReach*.9f)+FVector(0,0,90);
            if (FindBattery(Far,Far,(Pivot-Far).GetSafeNormal()) || FindBattery(Near,Near,(Near-Pivot).GetSafeNormal())) return false;
            Batteries.Target=FindBattery(Near,Near,(Pivot-Near).GetSafeNormal());
            if (!Batteries.Target.IsValid()) continue;
            Left=0.;
            Spare=false;
            if (Pack->IsHidden() || BatteryPrompt().IsEmpty()) return false;
            const bool Took=UseBattery(false,false) && Pack->IsHidden() && Spare && Left==0.;
            Pack->SetActorHiddenInGame(false);
            if (!Took) return false;
            Batteries.Pickups.Add(Ref);
            Batteries.Target=Pack;
            if (UseBattery(false,false) || Pack->IsHidden()) return false;
            const bool Swapped=UseBattery(true,false) && Pack->IsHidden() && Spare && Left==Full;
            Pack->SetActorHiddenInGame(false);
            if (!Swapped || UseBattery(true,false) || !Spare) return false;
            bReached=true;
            break;
        }
        if (!bReached) return false;
    }
    return true;
}
#endif
