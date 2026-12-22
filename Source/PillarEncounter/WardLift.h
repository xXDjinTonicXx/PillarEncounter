#pragma once

#include "CoreMinimal.h"
#include "WardInteraction.h"
#include "WardLift.generated.h"

class APointLight;
class ATextRenderActor;
class UAudioComponent;

UENUM()
enum class ELiftStep : uint8
{
    Idle, Opening, Boarding, Closing, Rush, Arrival, Street, Reset
};

// One replicated service per Rotunde. The cabins, lights, doors and street
// are ordinary level actors, addressed by tag on each machine.
UCLASS()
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
    ELiftStep Phase() const { return Step; }
    static constexpr float BlackSeconds=.50f;
    static constexpr float RevealSeconds=1.5f;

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
