#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AsylumGhost.generated.h"

class UAudioComponent;
class UPointLightComponent;
class UPoseableMeshComponent;
class USkeletalMesh;
class USoundWave;
class UStaticMeshComponent;

/** Feet-origin apparition. Only the server senses players and moves the root. */
UCLASS(Blueprintable)
class PILLARENCOUNTER_API AAsylumGhost : public AActor
{
    GENERATED_BODY()

public:
    AAsylumGhost();
    void InitializeGhost(int32 Variant, const TArray<FVector>& PatrolPoints);
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    UFUNCTION(BlueprintPure, Category="Geist", meta=(DisplayName="Jagt der Geist?"))
    bool IsHunting() const { return bHunting; }
    UFUNCTION(BlueprintPure, Category="Geist", meta=(DisplayName="Ist der Geist anwesend?"))
    bool IsPresent() const { return bPresent; }
    void SetPresent(bool bShow);

    // One authority-driven encounter at a time in the Rotunde.
    static void StartRotunde(UWorld& World);
    static void StopRotunde(UWorld& World);
#if WITH_EDITOR
    static AAsylumGhost* PreviewRotunde(UWorld& World, bool bShow);
#endif

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Begegnung", meta=(DisplayName="Erste Begegnung", ToolTip="Früheste und späteste Suche nach einem sicheren Startort nach Levelbeginn. X und Y in Sekunden.", ClampMin="5", ClampMax="3600"))
    FVector2D FirstSeconds = FVector2D(18.,33.);
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Begegnung", meta=(DisplayName="Pause", ToolTip="Zufällige Pause nach dem Verschwinden. X und Y in Sekunden.", ClampMin="5", ClampMax="3600"))
    FVector2D QuietSeconds = FVector2D(31.,55.);
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Begegnung", meta=(DisplayName="Dauer der Begegnung", ToolTip="Zeitlimit jeder Begegnung. X und Y in Sekunden. Bei Sichtverlust kann der Geist früher gehen.", ClampMin="5", ClampMax="600"))
    FVector2D EncounterSeconds = FVector2D(18.,26.);
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Begegnung", meta=(DisplayName="Vorsprung", ToolTip="Zeit in Sekunden, in der sich der Geist nähert und noch niemanden fangen kann.", ClampMin="0.5", ClampMax="12"))
    float WarningSeconds = 1.8f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Begegnung", meta=(DisplayName="Annäherung", ToolTip="Tempo vor dem Angriff und bei der Patrouille in cm/s.", ClampMin="25", ClampMax="400"))
    float ApproachSpeed = 175.f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Begegnung", meta=(DisplayName="Jagdtempo Wraith", ToolTip="Höchsttempo in cm/s. Der Spieler sprintet mit 580 cm/s.", ClampMin="1", ClampMax="575"))
    float WraithSpeed = 552.f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Begegnung", meta=(DisplayName="Jagdtempo Mourner", ToolTip="Höchsttempo in cm/s. Der Spieler sprintet mit 580 cm/s.", ClampMin="1", ClampMax="575"))
    float MournerSpeed = 505.f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Begegnung", meta=(DisplayName="Sichtweite", ToolTip="Multiplikator der Sichtweite von 13,5 bzw. 15,5 Metern. Sprintende sind weiter sichtbar.", ClampMin="0.35", ClampMax="2"))
    float DetectionScale = 1.f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Begegnung", meta=(DisplayName="Greifweite", ToolTip="Abstand zum Fangen in Zentimetern bei freiem Weg.", ClampMin="35", ClampMax="180"))
    float CatchDistance = 83.f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Darstellung", meta=(DisplayName="Armbewegung", ToolTip="Stärke des Greifens während der Jagd.", ClampMin="0", ClampMax="1.5"))
    float ReachStrength = 1.f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Darstellung", meta=(DisplayName="Stoff und Haare", ToolTip="Stärke des Nachschwingens von Kleid und Haaren.", ClampMin="0", ClampMax="1.5"))
    float ClothStrength = 1.f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Darstellung", meta=(DisplayName="Leuchtstärke", ToolTip="Multiplikator für den flackernden Lichtschein. 0 schaltet ihn ab.", ClampMin="0", ClampMax="10"))
    float AuraStrength = 1.f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Darstellung", meta=(DisplayName="Lautstärke", ToolTip="Lautstärke der Annäherung. 0 schaltet das Geräusch ab.", ClampMin="0", ClampMax="2"))
    float ApproachVolume = .78f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Darstellung", meta=(DisplayName="Lichtfarbe", ToolTip="Farbe der Aura um die animierten Patienten."))
    FLinearColor AuraTint = FLinearColor(.61f,.77f,.76f);
    UPROPERTY(EditAnywhere, EditFixedSize, BlueprintReadOnly, Category="Geist|Darstellung", meta=(DisplayName="Patientenmodelle", ToolTip="0 für Wraith, 1 für Mourner. Nur mit passendem Patientenskelett. Leere Plätze laden die Standardmodelle."))
    TArray<TObjectPtr<USkeletalMesh>> Variants;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Geist|Darstellung", meta=(DisplayName="Annäherungsgeräusche", ToolTip="Je ein Geräusch pro Variante. Ein einzelner Eintrag gilt für beide. Leer lädt die bisherigen Aufnahmen."))
    TArray<TObjectPtr<USoundWave>> ApproachSounds;

    UFUNCTION(BlueprintImplementableEvent, Category="Geist", meta=(DisplayName="Geist erschienen oder verschwunden", ToolTip="Server. Variante 0 bezeichnet Wraith, 1 bezeichnet Mourner."))
    void OnGhostPresenceChanged(bool bVisible, int32 Variant);

    UFUNCTION(BlueprintImplementableEvent, Category="Geist", meta=(DisplayName="Jagd begonnen oder beendet", ToolTip="Server. Reagiert auf Sichtkontakt und Sichtverlust."))
    void OnGhostHuntChanged(bool bChasing);

    UFUNCTION(BlueprintImplementableEvent, Category="Geist", meta=(DisplayName="Spieler gefangen", ToolTip="Server. Der Geist hat einen Spieler erwischt."))
    void OnGhostCaught(APawn* CaughtPawn);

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
    bool bReportedHunt = false;
    void ReportHunt();

    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UPoseableMeshComponent> Patient;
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
