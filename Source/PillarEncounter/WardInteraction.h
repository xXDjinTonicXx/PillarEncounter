#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "WardBattery.h"
#include "WardInteraction.generated.h"

class AHUD;
class ACameraActor;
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

UENUM()
enum class EWardProp : uint8 { Door, Switch, Locker, Generator, Evidence, Exit, Gate, Lift };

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

UCLASS()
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
    EWardProp Kind() const { return Type; }
    bool IsActive() const { return bActive; }
    bool HasPower() const { return bPower; }
    void SetPower(bool bOn);
    void ResetFixture();
    void SetRecord(int32 Index) { Record = Index; }
    int32 RecordIndex() const { return Record; }
    virtual FVector TargetPoint(const FVector& From = FVector::ZeroVector) const;
    virtual FVector GripPoint(const FVector& Hand) const;
    void SetHeadsetView(bool bRoomScale);
    bool IsOccupiedBy(const APawn* User) const { return Occupant.Get() == User; }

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
UCLASS()
class PILLARENCOUNTER_API AWardPlayer : public AActor
{
    GENERATED_BODY()

public:
    AWardPlayer();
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
    TWeakObjectPtr<ACameraActor> Monitor;
    struct FStation
    {
        int32 Index=0;
        FString Room;
        FTransform Pose;
    };
    TArray<FStation> Stations;
    int32 Feed=0;
    double ChangedFeed=-1.;
    void Observe(APlayerController* PC);
    bool bExteriorFeed=false;
    void SelectFeed(int32 Index);
    void ShowEndTitle(APlayerController* PC);
    void MonitorHUD(AHUD* HUD,float W,float H);
#if WITH_EDITOR
    void CheckCoop(APlayerController* PC);
    int32 CheckedFeed=-1;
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
    int32 LampPercent() const;
    // Local camcorder simulation. Its counter advances only while viewing through it.
    static constexpr double CameraCapacity = 180.;
    double CameraRemaining = CameraCapacity;
    double CameraTime = 0.;
    bool bCameraCharging = false;
    void AdvanceCamera(double DeltaSeconds, bool bEquipped);
    int32 BatteryPercent() const;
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
