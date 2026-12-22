#include "WardRadio.h"
#include "WardInteraction.h"
#include "Components/AudioComponent.h"
#include "Engine/NetConnection.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Net/UnrealNetwork.h"
#include "Sound/SoundWaveProcedural.h"
#if PLATFORM_WINDOWS
#include "VoiceModule.h"
#endif

namespace WardRadio
{
    // One 20 ms frame fits in a single ordinary unreliable LAN packet.
    constexpr int32 Rate=16000;
    constexpr int32 FrameBytes=Rate/50*sizeof(int16);
    constexpr int32 MaxBuffered=FrameBytes*12;
}

UWardRadio::UWardRadio()
{
    SetIsReplicatedByDefault(true);
    PrimaryComponentTick.bCanEverTick=true;
    PrimaryComponentTick.bTickEvenWhenPaused=true;
    PrimaryComponentTick.TickGroup=TG_PostUpdateWork;
}

void UWardRadio::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(UWardRadio,bPaired,COND_OwnerOnly);
}

void UWardRadio::BeginPlay()
{
    Super::BeginPlay();
    bTest=FParse::Param(FCommandLine::Get(),TEXT("WardCoopTest"));
    if (UGameplayStatics::GetCurrentLevelName(this,true)!=UWardSubsystem::RotundeMap)
        SetComponentTickEnabled(false);
}

APlayerController* UWardRadio::Controller() const
{
    return Cast<APlayerController>(GetOwner()->GetOwner());
}

void UWardRadio::Pair()
{
    APlayerController* Self=Controller();
    UWardRadio* Other=nullptr;
    if (IsValid(Self) && GetWorld()->GetNetMode()==NM_ListenServer)
    {
        for (TActorIterator<AWardPlayer> It(GetWorld()); It; ++It)
        {
            auto* PC=Cast<APlayerController>(It->GetOwner());
            if (!IsValid(PC) || PC==Self) continue;
            if (Other || PC->IsLocalController()==Self->IsLocalController() ||
                It->IsMonitoring()==CastChecked<AWardPlayer>(GetOwner())->IsMonitoring())
            {
                Other=nullptr;
                break;
            }
            APlayerController* Remote=PC->IsLocalController() ? Self : PC;
            if (auto* Connection=Remote->GetNetConnection(); Connection && !Connection->IsClosingOrClosed())
                Other=It->FindComponentByClass<UWardRadio>();
        }
    }
    Partner=Other;
    if (bPaired!=(Other!=nullptr))
    {
        bPaired=Other!=nullptr;
        GetOwner()->ForceNetUpdate();
    }
}

void UWardRadio::TickComponent(float Delta,ELevelTick Type,FActorComponentTickFunction* Tick)
{
    Super::TickComponent(Delta,Type,Tick);
    const double Now=GetWorld()->GetRealTimeSeconds();
    if (GetOwner()->HasAuthority() && Now>=NextPairScan)
    {
        NextPairScan=Now+.15;
        Pair();
    }
    auto* PC=Controller();
    if (!bPaired || !IsValid(PC) || !PC->IsLocalController())
    {
        StopCapture();
        StopPlayback();
        return;
    }
    if (Stream && Now-LastReceive>.48) StopPlayback();
    if (bTest)
    {
        // Test both directions without opening an input device, even if a key is held.
        // The camera is last to load. Its first packets signal the host that it can reply.
        if ((!GetOwner()->HasAuthority() || bTestReceived) && TestSent<12 && Now>=NextTest)
        {
            TArray<uint8> Silence;
            Silence.SetNumZeroed(WardRadio::FrameBytes);
            ServerTalk(++Serial,Silence);
            if (++TestSent==1) UE_LOG(LogTemp,Display,TEXT("WardRadio TEST TX silence mic=off"));
            NextTest=Now+.045;
        }
        return;
    }
    Capture(PC);
}

void UWardRadio::Capture(APlayerController* PC)
{
#if PLATFORM_WINDOWS
    const FKey Buttons[]={EKeys::V,EKeys::Gamepad_RightThumbstick,EKeys::OculusTouch_Right_Thumbstick_Click,
        EKeys::ValveIndex_Right_Thumbstick_Click};
    bool Down=false,Pressed=false;
    for (const FKey& Key:Buttons)
    {
        Down|=PC->IsInputKeyDown(Key);
        Pressed|=PC->WasInputKeyJustPressed(Key);
    }
    if (!Down || !FApp::HasFocus() || UGameplayStatics::IsGamePaused(this))
    {
        StopCapture();
        return;
    }
    if (!Mic)
    {
        // Require a new press after joining, reconnecting or returning to the window.
        if (!Pressed) return;
        Mic=FVoiceModule::Get().CreateVoiceCapture(FString(),WardRadio::Rate,1);
        if (!Mic || !Mic->Start())
        {
            UE_LOG(LogTemp,Warning,TEXT("WardRadio: cannot start microphone. Check Windows input and permissions."));
            StopCapture();
            return;
        }
    }
    uint32 Available=0;
    const auto State=Mic->GetCaptureState(Available);
    if (State==EVoiceCaptureState::NoData) return;
    if (State!=EVoiceCaptureState::Ok || Available>WardRadio::Rate*sizeof(int16))
    {
        StopCapture();
        return;
    }
    if (!Available) return;
    TArray<uint8> Buffer;
    Buffer.SetNumUninitialized(Available);
    uint32 Written=0;
    if (Mic->GetVoiceData(Buffer.GetData(),Available,Written)!=EVoiceCaptureState::Ok || Written>Available) return;

    constexpr int32 Frame=WardRadio::FrameBytes;
    Pending.Append(Buffer.GetData(),int32(Written));
    // After a stall, discard old samples instead of bursting stale speech onto the connection.
    if (Pending.Num()>Frame*5) Pending.RemoveAt(0,Pending.Num()-Frame*5,EAllowShrinking::No);
    TArray<uint8> Packet;
    while (Pending.Num()>=Frame)
    {
        Packet.Reset(Frame);
        Packet.Append(Pending.GetData(),Frame);
        ServerTalk(++Serial,Packet);
        Pending.RemoveAt(0,Frame,EAllowShrinking::No);
    }
#endif
}

void UWardRadio::ServerTalk_Implementation(uint16 Number,const TArray<uint8>& PCM)
{
    UWardRadio* To=Partner.Get();
    if (PCM.Num()!=WardRadio::FrameBytes || !bPaired || !To || To->Partner.Get()!=this) return;
    // The sender cannot specify a destination. Limit bursts on the authority, too.
    const double Now=GetWorld()->GetRealTimeSeconds();
    SendCredit=FMath::Min(6.f,SendCredit+float(Now-LastRelay)*52.f);
    LastRelay=Now;
    if (SendCredit<1.f) return;
    SendCredit-=1.f;
    To->ClientHear(Number,PCM);
}

void UWardRadio::ClientHear_Implementation(uint16 Number,const TArray<uint8>& PCM)
{
    auto* PC=Controller();
    if (!bPaired || !IsValid(PC) || !PC->IsLocalController() || PCM.Num()!=WardRadio::FrameBytes) return;
    const double Now=GetWorld()->GetRealTimeSeconds();
    if (Stream && Now-LastReceive<.48 && int16(Number-LastSerial)<=0) return;
    LastReceive=Now;
    LastSerial=Number;
    if (!Stream)
    {
        Stream=NewObject<USoundWaveProcedural>(this);
        Stream->SetSampleRate(WardRadio::Rate);
        Stream->NumChannels=1;
        Stream->Duration=INDEFINITELY_LOOPING_DURATION;
        Stream->SoundGroup=SOUNDGROUP_Voice;
        Stream->bLooping=false;
    }
    if (Stream->GetAvailableAudioByteCount()>=WardRadio::MaxBuffered) return;
    Stream->QueueAudio(PCM.GetData(),PCM.Num());
    if (!Playback.IsValid() && Stream->GetAvailableAudioByteCount()>=WardRadio::FrameBytes*3)
    {
        Playback=UGameplayStatics::SpawnSound2D(this,Stream,.87f);
        if (bTest && !bTestReceived)
        {
            bTestReceived=true;
            UE_LOG(LogTemp,Display,TEXT("WardRadio TEST RX silence queued on partner, audio=%d mic=off"),int(Playback.IsValid()));
        }
    }
}

void UWardRadio::StopCapture()
{
#if PLATFORM_WINDOWS
    if (Mic)
    {
        Mic->Stop();
        Mic.Reset();
        Pending.Empty();
    }
#endif
}

void UWardRadio::StopPlayback()
{
    if (Playback.IsValid()) Playback->Stop();
    Playback.Reset();
    Stream=nullptr;
}

void UWardRadio::EndPlay(const EEndPlayReason::Type Reason)
{
    StopCapture();
    StopPlayback();
    Super::EndPlay(Reason);
}
