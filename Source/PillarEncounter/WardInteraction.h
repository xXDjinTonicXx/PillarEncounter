#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "WardInteraction.generated.h"

class AHUD;
class UBoxComponent;
class UCameraComponent;
class UCanvas;
class UPointLightComponent;
class UPostProcessComponent;
class UStaticMeshComponent;
class UInputAction;
class UTextRenderComponent;
class USpotLightComponent;
class UAudioComponent;
class AClinicLoop;

UENUM()
enum class EWardProp : uint8 { Door, Switch, Locker, Generator, Evidence, Exit };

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
    bool Use(APawn* User);
    FString Prompt() const;
    EWardProp Kind() const { return Type; }
    bool IsActive() const { return bActive; }
    void SetPower(bool bOn);
    void ResetFixture();
    void SetRecord(int32 Index) { Record = Index; }
    int32 RecordIndex() const { return Record; }
    FVector TargetPoint() const;
    FVector GripPoint(const FVector& Hand) const;
    void SetHeadsetView(bool bRoomScale);
    bool IsOccupiedBy(const APawn* User) const { return Occupant.Get() == User; }

private:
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
    void BuildStoryProp();
    TWeakObjectPtr<APawn> Occupant;
    double CooldownUntil = 0;
    float Fraction = 0;
    UFUNCTION() void UpdateState();
    UFUNCTION(NetMulticast, Unreliable) void PlayUseSound();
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
    void ReturnToEntrance(bool bOutside,int32 Slot);
    UFUNCTION(Client,Reliable) void StoryMessage(const FString& Heading,const FString& Text,float Seconds,bool bFade);

private:
    UPROPERTY(ReplicatedUsing=OnRep_Locker) TObjectPtr<AWardProp> Locker;
    UFUNCTION() void OnRep_Locker();
    void DrawHint(AHUD* HUD, UCanvas* Canvas);
    void UpdateTorch(APlayerController* PC, float DeltaSeconds);
    void UpdateStoryText(APlayerController* PC);
    void SetSpeed(bool bRun);
    void UpdateHands(APlayerController* PC);
    void ProcessHands(APlayerController* PC, const FWardHandPose (&Hands)[2]);
    friend void RunWardSmokeTest(UWorld& World);
    friend void RunStoryTest(UWorld& World);
    void PrepareHands(APawn* Pawn);
    UPROPERTY() TArray<TObjectPtr<UInputAction>> HandActions;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Rays;
    UPROPERTY() TObjectPtr<UTextRenderComponent> HandHint;
    UPROPERTY() TObjectPtr<UTextRenderComponent> Reading;
    UPROPERTY() TObjectPtr<USpotLightComponent> BeamLight;
    UPROPERTY() TObjectPtr<USpotLightComponent> SpillLight;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Torch;
    TWeakObjectPtr<AClinicLoop> Story;
    enum class EOptics : uint8 { Off, Torch, NightVision };
    EOptics Optics = EOptics::Torch;
    void ToggleOptics(EOptics Mode);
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
    bool bHasPointer = false;
    FTransform PointerPose;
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

// Only the playable Asylum map gets the encounter. Other templates keep their own rules.
UCLASS()
class PILLARENCOUNTER_API UWardSubsystem : public UWorldSubsystem
{
    GENERATED_BODY()

public:
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual void OnWorldEndPlay(UWorld& World) override;

private:
    FTimerHandle JoinTimer;
    void AttachPlayers();
    void BuildWard(UWorld& World);
};
