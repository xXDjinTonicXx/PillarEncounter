#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "WardBattery.h"
#include "WardInteraction.generated.h"

class AHUD;
class AWardCameraPawn;
class UStaticMesh;
class UWardRadio;
class UBoxComponent;
class UCameraComponent;
class UCanvas;
class UPointLightComponent;
class UPostProcessComponent;
class UStaticMeshComponent;
class USkeletalMeshComponent;
class UInputAction;
class UTextRenderComponent;
class USpotLightComponent;
class UAudioComponent;
class USoundWave;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class AClinicLoop;

UENUM(BlueprintType, meta=(ScriptName="WardPropType"))
enum class EWardProp : uint8
{
    Door UMETA(DisplayName="Zimmertür"),
    Switch UMETA(DisplayName="Lichtschalter"),
    Locker UMETA(DisplayName="Spind"),
    Generator UMETA(DisplayName="Generator"),
    Evidence UMETA(DisplayName="Hinweis"),
    Exit UMETA(DisplayName="Ausgang"),
    Gate UMETA(DisplayName="Haupttor"),
    Lift UMETA(DisplayName="Aufzug")
};

// World-space controller poses and axis values, independent of headset vendor.
struct FWardHandPose
{
    bool bTracked = false;
    FVector Palm = FVector::ZeroVector;
    FVector Origin = FVector::ZeroVector;
    FVector Forward = FVector::ForwardVector;
    float Trigger = 0;
    float Grip = 0;
};

UCLASS(Blueprintable)
class PILLARENCOUNTER_API AWardProp : public AActor
{
    GENERATED_BODY()

public:
    AWardProp();
    void Configure(EWardProp InType, const FVector& Lamp, float Width, bool bOn);
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    virtual bool Use(APawn* User);
    virtual FString Prompt() const;
    UFUNCTION(BlueprintPure,Category="Rotunde")
    EWardProp Kind() const { return Type; }
    UFUNCTION(BlueprintPure,Category="Rotunde")
    bool IsActive() const { return bActive; }
    UFUNCTION(BlueprintPure,Category="Rotunde")
    bool HasPower() const { return bPower; }
    void SetPower(bool bOn);
    void ResetFixture();
    void SetRecord(int32 Index) { Record = Index; }
    int32 RecordIndex() const { return Record; }
    virtual FVector TargetPoint(const FVector& From = FVector::ZeroVector) const;
    virtual FVector GripPoint(const FVector& Hand) const;
    void SetHeadsetView(bool bRoomScale);
    bool IsOccupiedBy(const APawn* User) const { return Occupant.Get() == User; }

    // Klassenstandards von BP_Interaktion. Die Positionen kommen aus der Map.
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Türen", meta=(DisplayName="Öffnungszeit der Zimmertür", ToolTip="Dauer einer vollständigen Türbewegung in Sekunden.", ClampMin="0.3", ClampMax="4"))
    float DoorSeconds = .625f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Türen", meta=(DisplayName="Öffnungswinkel", ToolTip="Winkel der geöffneten Zimmertür in Grad. Die Öffnungsrichtung folgt dem Spieler.", ClampMin="85", ClampMax="115"))
    float DoorDegrees = 94.f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Türen", meta=(DisplayName="Tempo des Haupttors", ToolTip="Anteil einer vollständigen Bewegung pro Sekunde. 1 entspricht einer Sekunde.", ClampMin="0.25", ClampMax="1.5"))
    float GateRate = .85f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Licht", meta=(DisplayName="Lichtstärke", ToolTip="Lichtstärke einer eingeschalteten Zimmerlampe in Candela.", ClampMin="0", ClampMax="1000"))
    float RoomCandelas = 18.f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Licht", meta=(DisplayName="Lichtradius", ToolTip="Reichweite der Zimmerlampe in Zentimetern.", ClampMin="50", ClampMax="2500"))
    float RoomRadius = 425.f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Versteck", meta=(DisplayName="Blickwinkel im Schrank", ToolTip="Horizontaler Blickwinkel in Grad auf dem PC. Das Headset verwendet seine eigene Optik.", ClampMin="45", ClampMax="115"))
    float LockerFOV = 84.f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Generator", meta=(DisplayName="Schaltpause", ToolTip="Mindestzeit in Sekunden zwischen zwei Startversuchen. Die Geschichte kann weitere Versuche sperren.", ClampMin="0.1", ClampMax="10"))
    float GeneratorDelay = .4f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Ton", meta=(DisplayName="Lautstärke", ToolTip="Multiplikator für Benutzungsgeräusche. 0 schaltet diese Geräusche stumm.", ClampMin="0", ClampMax="2"))
    float PropVolume = 1.f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Licht", meta=(DisplayName="Lichtfarbe", ToolTip="Farbe der Zimmerbeleuchtung bei aktivem Stromkreis."))
    FLinearColor RoomTint = FLinearColor(.81f,1.f,.9f);
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Modelle", meta=(DisplayName="Zimmertür", ToolTip="Drehpunkt am Scharnier, Breite 100 cm in lokaler Y-Richtung. Leer übernimmt das Projektmodell."))
    TObjectPtr<UStaticMesh> DoorMesh;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Modelle", meta=(DisplayName="Lichtschalter", ToolTip="Der Materialplatz M_Indicator mit Parameter Glow zeigt den Schaltzustand. Leer übernimmt das Projektmodell."))
    TObjectPtr<UStaticMesh> SwitchMesh;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Modelle", meta=(DisplayName="Deckenlampe", ToolTip="Der Materialplatz M_Indicator mit Parameter Glow zeigt den Lichtzustand. Leer übernimmt das Projektmodell."))
    TObjectPtr<UStaticMesh> LampMesh;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Modelle", meta=(DisplayName="Schrank", ToolTip="Sichtöffnung vorne in etwa 158 cm Höhe vorsehen. Leer übernimmt das Projektmodell."))
    TObjectPtr<UStaticMesh> LockerMesh;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Modelle", meta=(DisplayName="Generator", ToolTip="Verwendet die Position des markierten Generators im Keller. Leer übernimmt das Projektmodell."))
    TObjectPtr<UStaticMesh> GeneratorMesh;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Ton", meta=(DisplayName="Öffnen und Einschalten", ToolTip="Pro Objekttyp eine Klangdatei zuweisen. Fehlende Einträge verwenden die bisherigen Geräusche."))
    TMap<EWardProp, TObjectPtr<USoundWave>> ActiveSounds;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Interaktion|Ton", meta=(DisplayName="Schließen und Ausschalten", ToolTip="Pro Objekttyp eine Klangdatei zuweisen. Fehlende Einträge verwenden die bisherigen Geräusche."))
    TMap<EWardProp, TObjectPtr<USoundWave>> InactiveSounds;

    UFUNCTION(BlueprintImplementableEvent, Category="Interaktion", meta=(DisplayName="Interaktion ausgeführt", ToolTip="Server. Nach erfolgreicher Bedienung. Aktiv steht für offen, eingeschaltet oder belegt."))
    void OnWardUse(EWardProp ObjectType, APawn* User, bool bNowActive);

    UFUNCTION(BlueprintImplementableEvent, Category="Interaktion", meta=(DisplayName="Stromversorgung geändert", ToolTip="Server. Der Stromkreis am Schalter oder Generator hat seinen Zustand gewechselt."))
    void OnWardPower(EWardProp ObjectType, bool bPowered);

private:
    friend class AWardLift;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Body;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> HitBox;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Fixture;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Light;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Slit;
    UPROPERTY(Replicated) EWardProp Type = EWardProp::Door;
    UPROPERTY(Replicated) FVector LampLocation = FVector::ZeroVector;
    UPROPERTY(Replicated) float LeafWidth = 100;
    UPROPERTY(ReplicatedUsing=UpdateState) bool bActive = false;
    UPROPERTY(Replicated) float Swing = 1;
    UPROPERTY(Replicated) int32 Record = INDEX_NONE;
    UPROPERTY(ReplicatedUsing=UpdateState) bool bPower = true;
    bool bInitial = false;
    void BuildGate();
    void TickGate(float DeltaSeconds);
    void TickHallLoop();
    bool bCloseAfterPass = false;
    FTransform ClosedLeaves[2];
    UPROPERTY(Replicated) float GatePosition = 0;
    void BuildStoryProp();
    bool bBasementCircuit = false;
    void BuildBasementGenerator();
    void ApplyBasementPower();
    UPROPERTY(Transient) TMap<TObjectPtr<UStaticMeshComponent>,TObjectPtr<UMaterialInterface>> GridBulbs;
    TArray<TWeakObjectPtr<UPointLightComponent>> GridLights;
    TWeakObjectPtr<UAudioComponent> StartSound;
    TWeakObjectPtr<APawn> Occupant;
    double CooldownUntil = 0;
    float Fraction = 0;
    UFUNCTION() void UpdateState();
    UFUNCTION(NetMulticast, Unreliable) void PlayUseSound(bool bOpening);
};

// Owned by the controller, so a client can request use without owning a shared door.
UCLASS(Blueprintable)
class PILLARENCOUNTER_API AWardPlayer : public AActor
{
    GENERATED_BODY()

public:
    AWardPlayer();

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Taschenlampe",
        meta=(DisplayName="Lichtstärke (cd)", ToolTip="Ausgangshelligkeit des Lichtkerns in Candela. Nahe Wände dimmen die Lampe automatisch.", ClampMin="0.16", ClampMax="500"))
    float CoreCandela = 19.f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Taschenlampe",
        meta=(DisplayName="Reichweite (cm)", ToolTip="Maximale Leuchtdistanz in der Rotunde. Die Lichtstärke bestimmt, wie hell der Boden am Ende des Flurs wirkt.", ClampMin="50", ClampMax="12000"))
    float TorchRange = 2250.f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Taschenlampe",
        meta=(DisplayName="Öffnungswinkel des Lichtkerns", ToolTip="Halber Winkel des Hauptkegels in Grad. Größere Werte beleuchten mehr Fläche.", ClampMin="12", ClampMax="85"))
    float TorchCone = 28.f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Taschenlampe",
        meta=(DisplayName="Anteil des Streulichts", ToolTip="Anteil der Kernhelligkeit für die weiche Ausleuchtung um den Lichtfleck. Null schaltet das Streulicht aus.", ClampMin="0", ClampMax="1"))
    float SpillRatio = .115f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Taschenlampe",
        meta=(DisplayName="Öffnungswinkel des Streulichts", ToolTip="Halber Winkel des äußeren Lichtkegels in Grad. Für einen weichen Rand größer als den Lichtkern wählen.", ClampMin="16", ClampMax="88"))
    float SpillCone = 57.f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Taschenlampe",
        meta=(DisplayName="Reichweite des Streulichts (cm)", ToolTip="Maximale Entfernung für den weichen Rand um den Lichtkern.", ClampMin="25", ClampMax="12000"))
    float SpillRange = 1150.f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Taschenlampe",
        meta=(DisplayName="Lichtfarbe", ToolTip="Farbe des Lichtkerns und des Streulichts.", HideAlphaChannel))
    FLinearColor TorchColor = FLinearColor(1.f,.92f,.77f);

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Taschenlampe",
        meta=(DisplayName="Handposition am Bildschirm", ToolTip="Versatz der Hand mit Lampe zur Kamera in cm. X zeigt vorwärts, Y nach rechts und Z nach oben."))
    FVector DesktopOffset = FVector(36,17,-11.8);

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Taschenlampe",
        meta=(DisplayName="Handwinkel am Bildschirm", ToolTip="Drehung der Hand mit Lampe. Der Lichtkegel bleibt auf die Bildmitte ausgerichtet."))
    FRotator DesktopPose = FRotator(7,-16,-9);

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Taschenlampe",
        meta=(DisplayName="VR-Griffposition", ToolTip="Versatz von Hand und Lampe in cm relativ zum rechten Controller."))
    FVector TrackedTorchOffset = FVector::ZeroVector;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Taschenlampe",
        meta=(DisplayName="VR-Griffwinkel", ToolTip="Drehung der Lampe und des Lichtkegels relativ zum rechten Controller."))
    FRotator TrackedTorchPose = FRotator::ZeroRotator;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Nachtsicht",
        meta=(DisplayName="Helligkeit", ToolTip="Helligkeit der Kamera bei aktiver Nachtsicht.", ClampMin="0", ClampMax="20"))
    float NightBrightness = 1.12f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Nachtsicht",
        meta=(DisplayName="Reichweite (cm)", ToolTip="Maximale Entfernung des Infrarotlichts vor der Kamera.", ClampMin="50", ClampMax="12000"))
    float NightRange = 1900.f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Nachtsicht",
        meta=(DisplayName="Bildfarbe", ToolTip="Färbt das entsättigte Kamerabild. Weiß ergibt Schwarzweiß.", HideAlphaChannel))
    FLinearColor NightTint = FLinearColor(.43f,1.f,.49f);

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Nachtsicht",
        meta=(DisplayName="Dunkle Bildränder", ToolTip="Stärke der Abdunklung an den Bildrändern. Null lässt die Ränder unverändert.", ClampMin="0", ClampMax="1"))
    float NightVignette = .76f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Nachtsicht",
        meta=(DisplayName="Filmkorn", ToolTip="Stärke des Bildrauschens während der Nachtsicht.", ClampMin="0", ClampMax="1"))
    float NightGrain = .26f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Nachtsicht",
        meta=(DisplayName="REC-Blinkdauer (s)", ToolTip="Zeit für einmal Aufleuchten und Erlöschen der roten REC-Anzeige auf Bildschirm und Headset.", ClampMin="0.1", ClampMax="10"))
    float RecordingCycle = 1.f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Batterien",
        meta=(DisplayName="Laufzeit der Lampe (s)", ToolTip="Sekunden pro voller Batterie. Bei 0 gilt der Wert der Karte, standardmäßig 150 Sekunden.", ClampMin="0", ClampMax="3600"))
    float TorchBatterySeconds = 0.f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Batterien",
        meta=(DisplayName="Laufzeit der Kamera (s)", ToolTip="Sekunden pro voller Batterie. Bei 0 gilt der Wert der Karte, standardmäßig 90 Sekunden.", ClampMin="0", ClampMax="3600"))
    float NightBatterySeconds = 0.f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Batterien",
        meta=(DisplayName="Aufnahmeradius (cm)", ToolTip="Waagerechter Abstand zum Akku beim Aufheben oder Wechseln. Auch in VR muss der Akku sichtbar sein.", ClampMin="30", ClampMax="500"))
    float BatteryReach = 115.f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Batterien",
        meta=(DisplayName="Hinweisdauer (s)", ToolTip="Anzeigedauer einer Meldung zum Akkustand, zur Reserve oder zum Wechsel.", ClampMin="0", ClampMax="15"))
    double BatteryNoticeSeconds = 2.1;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Batterien",
        meta=(DisplayName="VR-Vibration", ToolTip="Vibrationsstärke am Controller beim erfolgreichen Aufheben oder Einsetzen eines Akkus.", ClampMin="0", ClampMax="1"))
    float BatteryHaptics = .4f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Batterien",
        meta=(DisplayName="Rotes Notlicht", ToolTip="Helligkeit des Notlichts bei zwei leeren Akkus. Null schaltet es aus.", ClampMin="0", ClampMax="2"))
    float EmergencyBrightness = .17f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Bewegung",
        meta=(DisplayName="Gehen (cm/s)", ToolTip="Höchstgeschwindigkeit der Spielfigur beim Gehen. Gilt für Figuren mit Character Movement.", ClampMin="30", ClampMax="2000"))
    float WardWalkSpeed = 330.f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Bewegung",
        meta=(DisplayName="Sprint (cm/s)", ToolTip="Höchstgeschwindigkeit beim Sprinten. Gleicher Wert wie beim Gehen deaktiviert den Geschwindigkeitsbonus.", ClampMin="130", ClampMax="3000"))
    float WardRunSpeed = 580.f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Schritte",
        meta=(DisplayName="Langsamer Schritt (cm)", ToolTip="Zurückgelegter Weg pro Schritt bei langsamem Gehen. Kürzere Schritte erklingen häufiger.", ClampMin="15", ClampMax="400"))
    float ShortStride = 71.f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Schritte",
        meta=(DisplayName="Laufschritt (cm)", ToolTip="Zurückgelegter Weg pro Schritt beim Sprinten. Dazwischen passt sich der Takt an die Geschwindigkeit an.", ClampMin="15", ClampMax="500"))
    float LongStride = 191.f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Schritte",
        meta=(DisplayName="Lautstärke beim Gehen", ToolTip="Grundlautstärke bei langsamen Schritten. Null schaltet leise Schritte stumm.", ClampMin="0", ClampMax="3"))
    float WalkGain = .56f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Schritte",
        meta=(DisplayName="Lautstärke beim Sprint", ToolTip="Lautstärke bei voller Sprintgeschwindigkeit.", ClampMin="0", ClampMax="3"))
    float RunGain = .92f;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Schritte",
        meta=(DisplayName="Eigene Schrittgeräusche", ToolTip="Bis zu sechs Aufnahmen in drei Paaren, jeweils linker und rechter Fuß. Leere Plätze verwenden die Originalaufnahmen."))
    TArray<TObjectPtr<USoundWave>> StepOverrides;

    UFUNCTION(BlueprintPure, Category="Rotunde|Batterien",
        meta=(DisplayName="Ladung der Lampe", ToolTip="Verbleibende Ladung der eingesetzten Lampenbatterie in Prozent."))
    int32 LampPercent() const;

    UFUNCTION(BlueprintPure, Category="Rotunde|Batterien",
        meta=(DisplayName="Ladung der Kamera", ToolTip="Verbleibende Ladung der eingesetzten Kamerabatterie in Prozent."))
    int32 BatteryPercent() const;

    UFUNCTION(BlueprintImplementableEvent, Category="Rotunde|Batterien",
        meta=(DisplayName="Akku aufgenommen oder eingesetzt", ToolTip="Lokale Rückmeldung. Camera kennzeichnet den Kameraakku, Swap den Wechsel statt einer Reserve."))
    void OnWardBatteryUsed(bool bCamera, bool bSwap);

    UFUNCTION(BlueprintImplementableEvent, Category="Rotunde|Batterien",
        meta=(DisplayName="Akku leer", ToolTip="Wird einmal beim Abschalten eines entladenen Geräts ausgelöst. Camera ist für die Nachtsicht aktiv."))
    void OnWardBatteryEmpty(bool bCamera);

    UFUNCTION(BlueprintImplementableEvent, Category="Rotunde|Schritte",
        meta=(DisplayName="Schritt gesetzt", ToolTip="Lokaler Schritt mit Fußseite und aktueller Geschwindigkeit in cm/s."))
    void OnWardStep(bool bRightFoot, float SpeedCmPerSecond);

    virtual void Tick(float DeltaSeconds) override;
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    AWardProp* Focus(APlayerController* PC) const;
    UFUNCTION(Server, Reliable) void ServerUse(AWardProp* Target);
    UFUNCTION(Server, Reliable) void ServerSprint(bool bPressed);
    bool StoryInput(APlayerController* PC,FVector Origin,FVector AimDirection,bool bOtherTarget);
    UFUNCTION(Server,Reliable) void ServerStoryUse(FVector Origin,FVector Direction,bool bOtherTarget);
    UFUNCTION(Client,Reliable) void LiftBlackout();
    UFUNCTION(Client,Reliable) void LiftReturned();
    void FinishAtGate(FRotator Facing);
    bool HasEscaped() const { return bExitSent; }
    bool RetryEscape(FVector Book);
    int32 EscapeSeconds=-1;
    UFUNCTION(BlueprintPure,Category="Rotunde")
    bool IsMonitoring() const { return bMonitor; }
    bool ShowingEndCard() const { return EndTitle!=nullptr; }
#if WITH_EDITOR
    bool TestBatteries();
    int32 TestFootfalls() const { return Footfalls; }
#endif
    void ReturnToEntrance(bool bOutside,int32 Slot);
    UFUNCTION(Client,Reliable) void StoryMessage(const FString& Heading,const FString& Text,float Seconds,bool bFade);

private:
    UPROPERTY(Replicated) bool bMonitor=false;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UWardRadio> Radio;
    TWeakObjectPtr<AWardCameraPawn> Monitor;
    bool bViewInitialized=false;
    void Observe(APlayerController* PC);
    void ShowEndTitle(APlayerController* PC);
    void MonitorHUD(AHUD* HUD,float W,float H);
#if WITH_EDITOR
    void CheckCoop(APlayerController* PC);
    int32 CheckedFeed=-1;
    int32 TestKeyStep=0;
    double CoopStarted=-1.;
#endif
    UPROPERTY(ReplicatedUsing=OnRep_Locker) TObjectPtr<AWardProp> Locker;
    UFUNCTION() void OnRep_Locker();
    void DrawHint(AHUD* HUD, UCanvas* Canvas);
    void UpdateFootsteps(APawn* Pawn,float DeltaSeconds);
    UPROPERTY(Transient) TArray<TObjectPtr<USoundWave>> StepSounds;
    FVector LastShoeLocation=FVector::ZeroVector;
    float ShoeSampleTime=0.f,StepDistance=0.f,StillTime=1.f;
    int32 Footfalls=0,LastPair=0;
    bool bHaveShoeLocation=false;
    void UpdateTorch(APlayerController* PC, float DeltaSeconds);
    void UpdateStoryText(APlayerController* PC);
    void SetSpeed(bool bRun);
    void UpdateHands(APlayerController* PC);
    void ProcessHands(APlayerController* PC, const FWardHandPose (&Hands)[2]);
    friend void RunWardSmokeTest(UWorld& World);
    friend void RunStoryTest(UWorld& World);
    friend void RunRotundeTest(UWorld& World);
    void PrepareHands(APawn* Pawn);
    UPROPERTY() TArray<TObjectPtr<UInputAction>> HandActions;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Rays;
    UPROPERTY() TObjectPtr<UTextRenderComponent> HandHint;
    UPROPERTY() TObjectPtr<UTextRenderComponent> Reading;
    UPROPERTY() TObjectPtr<USpotLightComponent> BeamLight;
    UPROPERTY() TObjectPtr<USpotLightComponent> SpillLight;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Torch;
    TWeakObjectPtr<AClinicLoop> Story;
    TWeakObjectPtr<UInputComponent> WardInput;
    bool bExploreOnly = false;
    bool bLiftBlackout = false;
    bool bExitSent=false;
    double ExitStarted=-1.;
    FRotator ExitFacing;
    FVector ExitLocation;
    double LookBackAt=-1.;
    bool bEndLookLocked=false;
    bool bEndLocked=false;
    UFUNCTION(Client,Reliable) void ClientFinishAtGate(FRotator Facing);
    void UpdateFinalView(APlayerController* PC,float DeltaSeconds);
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> EndTitle;
    double LiftBlackStart=0.;
    double LiftRevealStart=-1.;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> LiftVeil;
    void UpdateLiftFade();
#if WITH_EDITOR
    double LastBlackSeconds=0.;
#endif
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> BlackoutShell;
    void EndLiftBlackout();
    enum class EOptics : uint8 { Off, Torch, NightVision };
    EOptics Optics = EOptics::Torch;
    void ToggleOptics(EOptics Mode);
    FWardBatteries Batteries;
    UPROPERTY(Transient) TObjectPtr<USpotLightComponent> EmergencyLed;
    void InitBatteries();
    AActor* FindBattery(const FVector& Eye,const FVector& Origin,const FVector& Direction) const;
    bool UseBattery(bool bSwap,bool bSound=true);
    FString BatteryPrompt() const;
    void UpdateEmergencyLed(bool bEquipped,const FVector& Eye,const FRotator& View);
    void DrainBattery(double Seconds);
    void BatteryNotice(const FString& Text);
    FString BatteryStatus() const;
    void DrawBattery(AHUD* HUD,float Width,float Scale) const;
    // Local camcorder simulation. Its counter advances only while viewing through it.
    static constexpr double CameraCapacity = 180.;
    double CameraRemaining = CameraCapacity;
    double CameraTime = 0.;
    bool bCameraCharging = false;
    void AdvanceCamera(double DeltaSeconds, bool bEquipped);
    FString CameraTimecode() const;
    bool RecordingLampOn() const;
    void DrawCamera(AHUD* HUD, float Width, float Height, float Scale) const;
    void UpdateHeadsetCamera(APlayerController* PC, bool bEquipped);
    UPROPERTY() TObjectPtr<UTextRenderComponent> CameraReadout;
    UPROPERTY() TObjectPtr<UTextRenderComponent> CameraIndicator;
    UPROPERTY() TObjectPtr<USpotLightComponent> NightBeam;
    UPROPERTY() TObjectPtr<UPostProcessComponent> NightGrade;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> GripHand;
    TWeakObjectPtr<USceneComponent> TorchController;
    TWeakObjectPtr<USkeletalMeshComponent> HiddenRightHand;
    TWeakObjectPtr<USkeletalMeshComponent> HiddenDesktopArms;
    bool bLampTracked = false;
    void ShowGripHand(bool bHolding);
    FString MessageTitle, MessageBody;
    double MessageUntil = 0;
    bool bTrackedPawn = false;
    bool Pressed[2] = {};
    bool Touching[2] = {};
    double RumbleUntil[2] = {};
    double LastHandUse = -1.;
    TWeakObjectPtr<AWardProp> Aim;
    TWeakObjectPtr<APawn> CurrentPawn;
    bool bRunning = false;
    bool bLocked = false;
    double HelpUntil = 0;
    double NextUse = 0;
};

// Only the hospital maps use the ward interactions.
UCLASS()
class PILLARENCOUNTER_API UWardSubsystem : public UWorldSubsystem
{
    GENERATED_BODY()

public:
    static constexpr TCHAR RotundeMap[] = TEXT("L_XR_Rotunde_EG");
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual void OnWorldEndPlay(UWorld& World) override;

private:
    FTimerHandle JoinTimer;
    void AttachPlayers();
    void BuildWard(UWorld& World, const FString& Map);
};
