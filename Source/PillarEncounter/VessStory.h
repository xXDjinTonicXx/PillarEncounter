#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Camera/CameraModifier.h"
#include "VessStory.generated.h"

class UAudioComponent;
class USoundWave;
class AWardLift;
class AWardProp;
class APlayerController;
class APointLight;
class UPointLightComponent;
class UInstancedStaticMeshComponent;
class AWardPlayer;

UENUM()
enum class EVessStage : uint8
{
    Doll, Tremor, Nurse, Power, Letter, Lift, Office, Fire, Released, Outside
};

UCLASS()
class UVessTremor : public UCameraModifier
{
    GENERATED_BODY()
public:
    double Started=0.;
    virtual bool ModifyCamera(float DeltaTime, FMinimalViewInfo& InOutPOV) override;
};

// The story knows placed actors by tag. Moving a prop or a message also moves
// its interaction point. No text objectives are generated from these states.
UCLASS()
class AVessStory : public AActor
{
    GENERATED_BODY()
public:
    AVessStory();
    static AVessStory* Find(UWorld* World);
    static void Start(UWorld& World);
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    EVessStage Stage() const { return Phase; }
    bool Locked(const AWardProp* Item) const;
    void Powered();
    void BackFromLift();
    bool TryAction(APlayerController* PC,FVector Origin,FVector Aim,bool bOtherTarget,bool bExecute);
    bool AtExit() const { return Phase>=EVessStage::Released; }
    void Escape();
    void ShareEndTitle() { if (HasAuthority() && Phase==EVessStage::Outside) { bEndTitle=true; ForceNetUpdate(); } }
    bool HasEndTitle() const { return bEndTitle; }
    FTransform EntrancePose() const { return Point("RotundeGatePivot")->GetActorTransform(); }
    void PlayEpilogue();
    void PlayLiftReturn();
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
#if WITH_EDITOR
    bool ScoreWasPlayed(FName Cue) const { return Played.Contains(Cue); }
    void ExpireForTest() { Deadline=Now(); }
    void PreviewFinale() { IgnitedAt=0.; Deadline=Now()+EscapeTime; Phase=EVessStage::Fire; Advance(EVessStage::Released); }
#endif
private:
    UPROPERTY(Replicated) EVessStage Phase=EVessStage::Doll;
    UPROPERTY(Replicated) double Since=0.;
    UPROPERTY(Replicated) TObjectPtr<APawn> Holder;
    UPROPERTY(Replicated) FVector ToyAt=FVector::ZeroVector;
    UPROPERTY(Replicated) bool bAirborne=false;
    UPROPERTY(Replicated) bool bEndTitle=false;
    FVector ThrowVelocity,Home;
    FTransform Barrier;
    FVector BookScale;
    double ThrownAt=0.;
    TMap<TWeakObjectPtr<APlayerController>,double> Reading;
    TMap<FName,TWeakObjectPtr<AActor>> Points;
    TArray<TWeakObjectPtr<AActor>> Exterior,Flames;
    TWeakObjectPtr<AWardLift> Lift;
    EVessStage Shown=static_cast<EVessStage>(255);
    bool Ready=false;
    float LastMist=-1.f;
    static constexpr double EscapeTime=55.;
    UPROPERTY(Replicated) double IgnitedAt=-1.;
    UPROPERTY(Replicated) double Deadline=-1.;
    struct FBlaze
    {
        TWeakObjectPtr<AActor> Actor;
        FVector Scale;
        double Delay=0.;
        bool Exterior=false;
        bool Lit=false;
    };
    TArray<FBlaze> Fires;
    TWeakObjectPtr<AWardPlayer> Listener;
    UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Reflections;
    UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Soot;
    UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Sparks;
    UPROPERTY(Transient) TObjectPtr<USoundWave> Roar;
    TWeakObjectPtr<UAudioComponent> BurningSound;
    double NextEffects=0.;
    void RegisterFire(AActor* Source);
    void StartFireEffects();
    void UpdateInferno();
    void AnimateFire(double Time,const FVector& Eye);
    void RetryEscape();
    // Each listener owns their own score. No events are sent back to the server.
    UPROPERTY(Transient) TMap<FName,TObjectPtr<USoundWave>> Score;
    TWeakObjectPtr<UAudioComponent> Voice;
    TSet<FName> Played;
    FName CurrentCue;
    double NextHunt=0.,NextListen=0.,RevealUntil=0.;
    bool bInCab=false,bHunted=false,bEpilogue=false;
    void LoadScore();
    void PlayCue(FName Cue,float Gain,float Attack=.22f);
    void FadeScore(float Seconds);
    void Listen();
    FName FocusedMessage;
    double FocusStarted=0.;
    bool LookingAtWords(APlayerController* PC,const AActor* Words) const;
    void ScoreReading(APlayerController* PC,double Time);
    void Advance(EVessStage Next);
    void Reveal(float Age);
    void UpdateDoll(float DeltaSeconds);
    void CheckReading();
    AActor* Point(FName Key) const;
    double Now() const;
};
