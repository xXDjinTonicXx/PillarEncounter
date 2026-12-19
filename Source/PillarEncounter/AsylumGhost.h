#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AsylumGhost.generated.h"

class UAudioComponent;
class UPointLightComponent;
class UStaticMeshComponent;

/** Feet-origin apparition. Only the server senses players and moves the root. */
UCLASS()
class PILLARENCOUNTER_API AAsylumGhost : public AActor
{
    GENERATED_BODY()

public:
    AAsylumGhost();
    void InitializeGhost(int32 Variant, const TArray<FVector>& PatrolPoints);
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    UFUNCTION(BlueprintPure, Category="Asylum")
    bool IsHunting() const { return bHunting; }
    bool IsPresent() const { return bPresent; }
    void SetPresent(bool bShow);

private:
    virtual void BeginPlay() override;

    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UStaticMeshComponent> Apparition;

    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UPointLightComponent> Aura;

    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UAudioComponent> Whisper;

    UPROPERTY(ReplicatedUsing=UpdateAppearance)
    uint8 GhostType = 0;

    UPROPERTY(Replicated)
    bool bHunting = false;
    UPROPERTY(ReplicatedUsing=OnRep_Present)
    bool bPresent = true;
    UFUNCTION() void OnRep_Present();

    UFUNCTION()
    void UpdateAppearance();

    struct FPlayerMemory
    {
        FTransform Start;
        double SafeUntil;
    };

    TMap<TWeakObjectPtr<APawn>, FPlayerMemory> Players;
    TWeakObjectPtr<APawn> PursuedPlayer;
    TArray<FVector> Stops;
    TArray<FVector> Route;
    FVector Goal = FVector::ZeroVector;
    int32 StopIndex = INDEX_NONE;
    double NextSense = 0;
    double NextPlan = 0;
    double SearchUntil = 0;
    double NextStop = 0;
    double NextWhisper = 0;
    bool bWasHunting = false;

    void SensePlayers(double Now);
    void CatchPlayer(APlayerController& Controller, APawn& Player, double Now);
    void PickStop(double Now);
    bool CanMove(const FVector& From, const FVector& To) const;
    void PlanDetour(const FVector& Start);
    void MoveGhost(float DeltaSeconds, double Now);
};
