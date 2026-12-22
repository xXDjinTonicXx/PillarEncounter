#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "WardRadio.generated.h"

class IVoiceCapture;
class UAudioComponent;
class USoundWaveProcedural;
class APlayerController;

// AWardPlayer is owned by one controller. The server bridges just the local
// and remote controller, including an unpossessed camera operator.
UCLASS()
class PILLARENCOUNTER_API UWardRadio : public UActorComponent
{
    GENERATED_BODY()
public:
    UWardRadio();
    virtual void BeginPlay() override;
    virtual void TickComponent(float Delta, ELevelTick Type, FActorComponentTickFunction* Tick) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;

    UFUNCTION(BlueprintPure, Category="Rotunde|Funk")
    bool HasPartner() const { return bPaired; }
    UFUNCTION(BlueprintPure, Category="Rotunde|Funk")
    bool IsTransmitting() const { return Mic.IsValid(); }
    UFUNCTION(BlueprintPure, Category="Rotunde|Funk")
    bool IsPartnerSpeaking() const { return Playback.IsValid(); }

private:
    UPROPERTY(Replicated) bool bPaired=false;
    UPROPERTY(Transient) TObjectPtr<USoundWaveProcedural> Stream;
    TWeakObjectPtr<UAudioComponent> Playback;
    TWeakObjectPtr<UWardRadio> Partner;
    TSharedPtr<IVoiceCapture> Mic;
    TArray<uint8> Pending;
    uint16 Serial=0, LastSerial=0;
    double NextPairScan=0., LastReceive=-1., LastRelay=0.;
    float SendCredit=6.f;
    bool bTest=false;
    int32 TestSent=0;
    double NextTest=0.;
    bool bTestReceived=false;

    APlayerController* Controller() const;
    void Pair();
    void Capture(APlayerController* PC);
    void StopCapture();
    void StopPlayback();
    UFUNCTION(Server, Unreliable)
    void ServerTalk(uint16 Number, const TArray<uint8>& PCM);
    UFUNCTION(Client, Unreliable)
    void ClientHear(uint16 Number, const TArray<uint8>& PCM);
};
