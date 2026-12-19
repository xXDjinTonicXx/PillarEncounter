#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ClinicLoop.generated.h"

class AWardProp;
class AWardPlayer;
class AAsylumGhost;
class UPointLightComponent;
class UAudioComponent;

USTRUCT()
struct FClinicRun
{
    GENERATED_BODY()
    UPROPERTY() uint8 Phase = 1;
    UPROPERTY() uint8 Evidence = 0;
    UPROPERTY() bool bPower = false;
    UPROPERTY() bool bFree = false;
    UPROPERTY() int32 Pass = 0;
};

struct FClinicPage
{
    FVector Point;
    float Yaw;
    int32 Writing;
    const TCHAR* Place;
    const TCHAR* Title;
    const TCHAR* Short;
    const TCHAR* Reading;
};

UCLASS()
class PILLARENCOUNTER_API AClinicLoop : public AActor
{
    GENERATED_BODY()
public:
    AClinicLoop();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    static AClinicLoop* Find(const UWorld* World);
    static const FClinicPage& Page(int32 Index);
    const FClinicRun& State() const { return Run; }
    bool Interact(AWardProp* Prop,APawn* Pawn);
    FString Objective() const;
    FString Chapter() const;
    void ApplyGrid();
    void CrossThreshold();

private:
    UPROPERTY(ReplicatedUsing=OnRep_Run) FClinicRun Run;
    UFUNCTION() void OnRep_Run();
    UFUNCTION(NetMulticast, Reliable) void Cue(int32 Event,FVector Origin);
    void SpawnPages();
    void BuildChanges();
    void SetUpEncounter();
    void UpdateEncounter(double Now);
    void EndEncounter();
    void SpawnEncounter(APawn* Target);
    void SetLighting(bool bPowered);
    friend void RunStoryTest(UWorld& World);
    TArray<TWeakObjectPtr<AAsylumGhost>> Spirits;
    UPROPERTY() TArray<TObjectPtr<USceneComponent>> Alterations;
    UPROPERTY() TObjectPtr<UPointLightComponent> Echo;
    UPROPERTY() TObjectPtr<UAudioComponent> Music;
    double MusicUntil = 0;
    double NextAppearance = 0;
    double Depart = 0;
    double Deadline = 0;
    double EchoUntil = 0;
    double ExitReady = 0;
    double NextRead = 0;
    int32 BuiltPass = -1;
    int32 LastSpawn = -1;
    bool bQuiet = false;
    bool bLastGrid = false;
};
