#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AsylumGhost.generated.h"

class UAudioComponent;
class UPointLightComponent;
class UPoseableMeshComponent;
class USkeletalMesh;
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

    // One authority-driven encounter at a time in the Rotunde.
    static void StartRotunde(UWorld& World);
    static void StopRotunde(UWorld& World);
#if WITH_EDITOR
    static AAsylumGhost* PreviewRotunde(UWorld& World, bool bShow);
#endif

    // Seconds. Kept in Class Defaults for a designer's derived blueprint.
    UPROPERTY(EditAnywhere, Category="Rotunde|Encounters", meta=(ClampMin="5.0"))
    FVector2D QuietSeconds = FVector2D(31.,55.);
    UPROPERTY(EditAnywhere, Category="Rotunde|Encounters", meta=(ClampMin="5.0"))
    FVector2D FirstSeconds = FVector2D(18.,33.);
    UPROPERTY(EditAnywhere, Category="Rotunde|Encounters", meta=(ClampMin="0.5"))
    float WarningSeconds = 1.8f;
    // Peak chase speeds in cm/s. Leave room to escape at a sprint (580 cm/s).
    UPROPERTY(EditAnywhere, Category="Rotunde|Encounters", meta=(ClampMin="1.0",ClampMax="575.0"))
    float WraithSpeed = 552.f;
    UPROPERTY(EditAnywhere, Category="Rotunde|Encounters", meta=(ClampMin="1.0",ClampMax="575.0"))
    float MournerSpeed = 505.f;
    UPROPERTY(EditAnywhere, Category="Rotunde|Motion", meta=(ClampMin="0.0",ClampMax="1.5"))
    float ReachStrength = 1.f;
    UPROPERTY(EditAnywhere, Category="Rotunde|Motion", meta=(ClampMin="0.0",ClampMax="1.5"))
    float ClothStrength = 1.f;

private:
    virtual void BeginPlay() override;

    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UStaticMeshComponent> Apparition;

    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UPointLightComponent> Aura;

    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UAudioComponent> Whisper;
    UPROPERTY(Transient) TArray<TObjectPtr<class USoundWave>> ApproachSounds;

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

    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UPoseableMeshComponent> Patient;
    UPROPERTY(EditAnywhere, Category="Rotunde|Motion")
    TArray<TObjectPtr<USkeletalMesh>> Variants;
    TArray<FTransform> BindPose;
    TArray<FQuat> ParentBasis;
    float MirrorSign=1.f;
    float PoseAge=0.f;
    float AttackWeight=0.f;
    float TravelWeight=0.f;
    FVector LastPosition=FVector::ZeroVector;
    FTransform Entrance;
    FTransform Elevator;
    bool bRotunde=false;
    bool bPreview=false;
    bool bAutoSpawn=false;
    bool bPendingPose=false;
    TWeakObjectPtr<APawn> StagedTarget;
    TOptional<FVector> StagedTurn;
    double NextAppearance=0.;
    double Retreat=0.;
    double LastSeenAt=0.;
    double WakeAt=0.;
    int32 NextVariant=0;

    void InitPatients();
    bool BindPatient();
    void PosePatient(float Seconds);
    bool InWard(const FVector& Point) const;
    bool TryManifest(double Now);
    void Dissipate(double Now);
    void SensePlayers(double Now);
    void CatchPlayer(APlayerController& Controller, APawn& Player, double Now);
    void PickStop(double Now);
    bool CanMove(const FVector& From, const FVector& To) const;
    void PlanDetour(const FVector& Start);
    void MoveGhost(float DeltaSeconds, double Now);
};
