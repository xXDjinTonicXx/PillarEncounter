#pragma once

#include "CoreMinimal.h"
#include "WardInteraction.h"
#include "WardLift.generated.h"

class APointLight;
class ATextRenderActor;
class UAudioComponent;

UENUM(BlueprintType)
enum class ELiftStep : uint8
{
    Idle UMETA(DisplayName="Bereit"),
    Opening UMETA(DisplayName="Öffnen"),
    Boarding UMETA(DisplayName="Einsteigen"),
    Closing UMETA(DisplayName="Schließen"),
    Rush UMETA(DisplayName="Fahrt"),
    Arrival UMETA(DisplayName="Ankunft"),
    Street UMETA(DisplayName="Stadt"),
    Reset UMETA(DisplayName="Rückstellung")
};

// One replicated service per Rotunde. The cabins, lights, doors and street
// are ordinary level actors, addressed by tag on each machine.
UCLASS(Blueprintable, HideCategories=(Interaktion))
class PILLARENCOUNTER_API AWardLift : public AWardProp
{
    GENERATED_BODY()
public:
    AWardLift();
    virtual void BeginPlay() override;
    virtual void Tick(float Seconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    virtual bool Use(APawn* User) override;
    virtual FString Prompt() const override;
    virtual FVector TargetPoint(const FVector& From=FVector::ZeroVector) const override;
    virtual FVector GripPoint(const FVector& From) const override;
    void CallForStory();
    UFUNCTION(BlueprintPure, Category="Aufzug", meta=(DisplayName="Aktuelle Aufzugphase"))
    ELiftStep Phase() const { return Step; }
    static constexpr float BlackSeconds=.50f;
    static constexpr float RevealSeconds=1.5f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Aufzug|Ablauf", meta=(DisplayName="Türlaufzeit", ToolTip="Sekunden zum vollständigen Öffnen oder Schließen der Kabine.", ClampMin="0.4", ClampMax="6"))
    float DoorTime = .91f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Aufzug|Ablauf", meta=(DisplayName="Fahrzeit", ToolTip="Dauer der schnellen Fahrt bis zur Stadt in Sekunden.", ClampMin="0.5", ClampMax="20"))
    float RideTime = 2.1f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Aufzug|Ablauf", meta=(DisplayName="Wartezeit vor Abfahrt", ToolTip="Sekunden nach dem Einsteigen. Eine Person im Türrahmen unterbricht das Schließen.", ClampMin="0.2", ClampMax="12"))
    float BoardingDelay = .85f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Aufzug|Ablauf", meta=(DisplayName="Weg bis zur Rückkehr", ToolTip="Zentimeter über die Türschwelle der Stadt hinaus, bevor die Rückkehr ausgelöst wird.", ClampMin="10", ClampMax="420"))
    float StepOut = 48.f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Aufzug|Ablauf", meta=(DisplayName="Zielanzeige", ToolTip="Letzte Nummer auf der Etagenanzeige. Das Ziel bleibt die Stadt.", ClampMin="2", ClampMax="99"))
    int32 DestinationFloor = 16;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Aufzug|Ton", meta=(DisplayName="Schiebetüren", ToolTip="Leer verwendet die Klangdatei aus Rotunde/Audio."))
    TObjectPtr<USoundWave> DoorAudio;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Aufzug|Ton", meta=(DisplayName="Fahrt", ToolTip="Leer verwendet die Klangdatei aus Rotunde/Audio."))
    TObjectPtr<USoundWave> RideAudio;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Aufzug|Ton", meta=(DisplayName="Ankunftsglocke", ToolTip="Leer verwendet die Klangdatei aus Rotunde/Audio."))
    TObjectPtr<USoundWave> DingAudio;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Aufzug|Ton", meta=(DisplayName="Stadtgeräusche", ToolTip="Leer verwendet die Klangdatei aus Rotunde/Audio."))
    TObjectPtr<USoundWave> CityAudio;

    UFUNCTION(BlueprintImplementableEvent, Category="Aufzug", meta=(DisplayName="Aufzugphase gewechselt", ToolTip="Auf Server und Clients beim Wechsel der dargestellten Aufzugphase."))
    void OnLiftPhaseChanged(ELiftStep PreviousPhase, ELiftStep NewPhase);

    UFUNCTION(BlueprintImplementableEvent, Category="Aufzug", meta=(DisplayName="Am Eingang zurück", ToolTip="Server. Der Fahrgast ist nach dem Ausstieg wieder am Klinikeingang."))
    void OnPassengerReturned(APawn* Passenger);

private:
    UPROPERTY(Replicated) ELiftStep Step=ELiftStep::Idle;
    UPROPERTY(Replicated) double Since=0.;
    UPROPERTY(Replicated) float OpenFrom=0.f;
    FTransform Depart,Arrive;
    FVector Entrance;
    FRotator EntryFacing;
    bool bReady=false;
    ELiftStep Shown=ELiftStep::Idle;
    double BoardedAt=-1.;
    int32 LastNumber=-1;
    struct FMovingPart
    {
        TWeakObjectPtr<AActor> Actor;
        FVector Closed,Travel;
        bool bStreet;
    };
    TArray<FMovingPart> Doors,Bands,Dials;
    TArray<TWeakObjectPtr<APointLight>> CabinLights,CityLights;
    TArray<TWeakObjectPtr<ATextRenderActor>> Displays;
    TWeakObjectPtr<UAudioComponent> StreetSound;
    TMap<TWeakObjectPtr<APawn>,double> Returning;
    double Clock() const;
    void SetStep(ELiftStep Next);
    void StepSounds();
    void Animate(float Age);
    void Drive(double Now,float Age);
    bool RideToCity(APawn* P);
    bool Restore(APawn* P);
    void Blackout(APawn* P);
};
