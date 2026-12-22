#include "WardInteraction.h"
#include "Components/TextRenderComponent.h"
#include "Engine/Engine.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"

void AWardPlayer::AdvanceCamera(double DeltaSeconds, bool bEquipped)
{
    if (Batteries.bFinite)
    {
        if (bEquipped) DrainBattery(DeltaSeconds);
        return;
    }
    if (bEquipped && Optics==EOptics::NightVision)
    {
        const double Used=FMath::Min(DeltaSeconds,CameraRemaining);
        CameraTime+=Used;
        CameraRemaining-=Used;
        if (CameraRemaining<=0.)
        {
            Optics=EOptics::Torch;
            bCameraCharging=true;
        }
    }
    else
    {
        CameraRemaining=FMath::Min(CameraCapacity,CameraRemaining+2.*DeltaSeconds);
        // Keep a small reserve so repeated button presses cannot flash the view on and off.
        if (CameraRemaining>=CameraCapacity*.05) bCameraCharging=false;
    }
}

int32 AWardPlayer::BatteryPercent() const
{
    const double Pct=100.*CameraRemaining/(Batteries.bFinite ? Batteries.CameraFull : CameraCapacity);
    return bCameraCharging ? FMath::FloorToInt(Pct) : FMath::CeilToInt(Pct);
}

FString AWardPlayer::CameraTimecode() const
{
    const int32 T=FMath::FloorToInt(CameraTime);
    return FString::Printf(TEXT("%02d:%02d:%02d"),(T/3600)%100,(T/60)%60,T%60);
}

bool AWardPlayer::RecordingLampOn() const
{
    const double Cycle=FMath::Max(.1,double(RecordingCycle));
    return FMath::Fmod(CameraTime,Cycle)<.65*Cycle;
}

void AWardPlayer::DrawCamera(AHUD* HUD,float Width,float Height,float Scale) const
{
    const FLinearColor White(.86f,.99f,.89f);
    const FLinearColor Green(.38f,1.f,.54f);
    const FLinearColor Red(1.f,.046f,.024f);
    const FLinearColor Shade(.001f,.006f,.004f,.79f);
    const int32 Percent=BatteryPercent();
    const FLinearColor ChargeColor=Percent<=10 ? Red : Percent<=20 ? FLinearColor(1.f,.56f,.09f) : Green;
    const float S=FMath::Min(Scale,Width/800.f);
    UFont* Font=GEngine->GetMediumFont();
    // Work in logical pixels relative to the upper-right edge of the finder.
    const float Right=Width-22.f;
    const float Middle=21.f+17.5f*S;
    auto Box=[&](float X,float Y,float W,float H,FLinearColor Color)
    {
        HUD->DrawRect(Color,Right+X*S,Middle+Y*S,W*S,H*S);
    };
    auto Label=[&](const FString& Text,float X,FLinearColor Color)
    {
        float W,H;
        HUD->GetTextSize(Text,W,H,Font);
        HUD->DrawText(Text,Color,Right+(X-W*.625f)*S,Middle-H*.625f*S,Font,1.25f*S);
    };
    Box(-283,-17.5f,283,35,Shade);
    if (bCameraCharging)
    {
        Label(TEXT("NV  AKKU LÄDT"),-198,White);
    }
    else
    {
        // A pulsing red tally lamp, separate from the always readable REC legend.
        const FLinearColor Led=RecordingLampOn() ? Red : FLinearColor(.19f,.01f,.009f);
        for (int32 Row=-6; Row<=6; ++Row)
        {
            const float Radius=FMath::Sqrt(42.25f-Row*Row);
            Box(-265-Radius,Row-.5f,2*Radius,1.05f,Led);
        }
        Label(TEXT("REC"),-232,White);
        Label(CameraTimecode(),-161,White);
    }
    Box(-111,-9,1,18,FLinearColor(.51f,.69f,.55f,.52f));
    Label(FString::Printf(TEXT("%d%%"),Percent),-80,ChargeColor);

    // Battery outline, terminal and five cells. The last cell drains continuously.
    Box(-52,-8,38,2,White);
    Box(-52,6,38,2,White);
    Box(-52,-6,2,12,White);
    Box(-16,-6,2,12,White);
    Box(-13,-3,3,6,White);
    for (int32 i=0;i<5;++i)
    {
        const double Full=Batteries.bFinite ? Batteries.CameraFull : CameraCapacity;
        const float Fraction=FMath::Clamp(float(5.*CameraRemaining/Full)-i,0.f,1.f);
        if (Fraction>0) Box(-48+i*6.4f,-4,5.f*Fraction,8,ChargeColor);
    }
    if (bCameraCharging) return;

    const float Pad=33.f*S,Arm=22.f*S;
    for (float Side : {-1.f,1.f})
    {
        const float Left=Side<0 ? Pad : Width-Pad-Arm;
        const float Edge=Side<0 ? Pad : Width-Pad-2;
        for (float Top : {Pad+50.f*S,Height-Pad-Arm})
        {
            HUD->DrawRect(Green,Edge,Top,2,Arm);
            HUD->DrawRect(Green,Left,Top<Height*.5f ? Top : Top+Arm-2,Arm,2);
        }
    }
    const float Bottom=Height-Pad-36.f*S;
    HUD->DrawRect(Green,Pad+16*S,Bottom,31*S,21*S);
    HUD->DrawText(TEXT("NV"),FLinearColor::Black,Pad+23*S,Bottom+3*S,Font,S);
    HUD->DrawText(TEXT("CAM  01"),White,Pad+56*S,Bottom+3*S,Font,S);
}

void AWardPlayer::UpdateHeadsetCamera(APlayerController* PC,bool bEquipped)
{
    const bool bRecording=Optics==EOptics::NightVision;
    const FString Battery=bTrackedPawn && Batteries.bFinite ?
        (Batteries.Target.IsValid() ? BatteryPrompt() : BatteryStatus()) : FString();
    const bool bActive=bTrackedPawn && bEquipped && !bLiftBlackout &&
        (bRecording || bCameraCharging || !Battery.IsEmpty());
    if (!bActive)
    {
        if (CameraReadout) CameraReadout->SetVisibility(false);
        if (CameraIndicator) CameraIndicator->SetVisibility(false);
        return;
    }
    if (!CameraReadout)
    {
        auto* Unlit=LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/EngineMaterials/UnlitText.UnlitText"));
        auto CreateLabel=[&]()
        {
            auto* Label=NewObject<UTextRenderComponent>(this);
            Label->SetHorizontalAlignment(EHTA_Center);
            Label->SetVerticalAlignment(EVRTA_TextCenter);
            Label->SetWorldSize(3.1f);
            Label->SetCastShadow(false);
            Label->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            if (Unlit) Label->SetTextMaterial(Unlit);
            Label->RegisterComponent();
            return Label;
        };
        CameraReadout=CreateLabel();
        CameraIndicator=CreateLabel();
        CameraIndicator->SetText(FText::FromString(TEXT("REC")));
    }
    FVector Eye;
    FRotator Look;
    PC->GetPlayerViewPoint(Eye,Look);
    const int32 Percent=Batteries.bFinite && !bRecording ? LampPercent() : BatteryPercent();
    const FString Status=bCameraCharging ? FString::Printf(TEXT("NV  AKKU LÄDT   %d%%"),Percent)
        : !bRecording ? Battery : FString::Printf(TEXT("%s      NV   %d%%"),*CameraTimecode(),Percent)+
            (Battery.IsEmpty() ? FString() : TEXT("<br>")+Battery);
    if (!CameraReadout->Text.EqualTo(FText::FromString(Status)))
        CameraReadout->SetText(FText::FromString(Status));
    CameraReadout->SetTextRenderColor(Percent<=20 ? FColor(255,169,74) : FColor(204,255,215));
    CameraIndicator->SetTextRenderColor(RecordingLampOn() ? FColor(255,64,43) : FColor(129,40,31));
    CameraReadout->SetVisibility(true);
    CameraIndicator->SetVisibility(bRecording);
    // Keep both pieces at the same stereo depth above the gameplay and story text.
    const FRotator Facing=FRotator(-Look.Pitch,Look.Yaw+180.,-Look.Roll);
    CameraReadout->SetWorldLocationAndRotation(Eye+Look.RotateVector(FVector(130,bRecording?5.:0.,27)),Facing);
    CameraIndicator->SetWorldLocationAndRotation(Eye+Look.RotateVector(FVector(130,-18,27)),Facing);
}
