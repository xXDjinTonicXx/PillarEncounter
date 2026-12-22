#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Camera/CameraModifier.h"
#include "VessStory.generated.h"

class UAudioComponent;
class USoundBase;
class AWardLift;
class AWardProp;
class APlayerController;
class APointLight;
class UPointLightComponent;
class UInstancedStaticMeshComponent;
class AWardPlayer;

UENUM(BlueprintType)
enum class EVessStage : uint8
{
    Doll UMETA(DisplayName="Puppe"),
    Tremor UMETA(DisplayName="Beben"),
    Nurse UMETA(DisplayName="Schwesternzimmer"),
    Power UMETA(DisplayName="Generator"),
    Letter UMETA(DisplayName="Brief"),
    Lift UMETA(DisplayName="Aufzug"),
    Office UMETA(DisplayName="Büro"),
    Fire UMETA(DisplayName="Buchbrand"),
    Released UMETA(DisplayName="Ausgang frei"),
    Outside UMETA(DisplayName="Draußen")
};

USTRUCT(BlueprintType)
struct FVessAudio
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ton",
        meta=(DisplayName="Aufnahme", ToolTip="Sound Wave oder Sound Cue wählen. Ohne Aufnahme bleibt dieser Einsatz stumm."))
    TSoftObjectPtr<USoundBase> Sound;
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ton",
        meta=(DisplayName="Lautstärke", ClampMin="0", ClampMax="2", ToolTip="Lautstärkefaktor für diesen Einsatz."))
    float Gain=1.f;
    UPROPERTY(Transient) TObjectPtr<USoundBase> Loaded;
};

UCLASS()
class UVessTremor : public UCameraModifier
{
    GENERATED_BODY()
public:
    double Started=0.,Duration=2.4,Strength=1.;
    virtual bool ModifyCamera(float DeltaTime, FMinimalViewInfo& InOutPOV) override;
};

// The story knows placed actors by tag. Moving a prop or a message also moves
// its interaction point. No text objectives are generated from these states.
UCLASS(Blueprintable, BlueprintType)
class PILLARENCOUNTER_API AVessStory : public AActor
{
    GENERATED_BODY()
public:
    AVessStory();

    UPROPERTY(BlueprintReadOnly, Replicated, Category="Rotunde|Ablauf", meta=(DisplayName="Aktuelle Phase"))
    EVessStage Phase=EVessStage::Doll;
    UPROPERTY(BlueprintReadOnly, ReplicatedUsing=OnRep_Retries, Category="Rotunde|Neustart",
        meta=(DisplayName="Wiederholungen", ToolTip="Anzahl der Rücksetzungen am Buch in dieser Partie."))
    int32 RetryCount=0;
    UFUNCTION(BlueprintPure, Category="Rotunde|Ablauf", meta=(DisplayName="Verbleibende Fluchtzeit", ToolTip="Sekunden bis zum nächsten Versuch, sonst null."))
    double GetEscapeSecondsRemaining() const;
    UFUNCTION(BlueprintImplementableEvent, Category="Rotunde|Ablauf", meta=(DisplayName="Phase gewechselt", ToolTip="Beim Start und bei jedem Phasenwechsel auf Server und Clients."))
    void OnStageChanged(EVessStage NewStage);
    UFUNCTION(BlueprintImplementableEvent, Category="Rotunde|Neustart", meta=(DisplayName="Flucht wiederholt", ToolTip="Wird nach einer Rücksetzung am Buch lokal ausgelöst."))
    void OnEscapeRetried(int32 Attempt);

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Ablauf",
        meta=(DisplayName="Beben", ClampMin="0.15", ClampMax="30", ToolTip="Dauer des Bebens und der Gitterbewegung in Sekunden."))
    double ShakeTime=2.4;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Ablauf",
        meta=(DisplayName="Stärke des Bebens", ClampMin="0", ClampMax="2", ToolTip="Faktor der Kamerabewegung am PC und der Vibration in VR. Null schaltet beides ab."))
    double ShakeStrength=1.;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Ablauf",
        meta=(DisplayName="Puppe zurücklegen", ClampMin="1", ClampMax="600", ToolTip="Sekunden bis eine falsch geworfene Puppe beim Hausmeister wieder erscheint."))
    double DollReturnTime=24.;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Lesen",
        meta=(DisplayName="Lesezeit", ClampMin="0.25", ClampMax="30", ToolTip="Sekunden mit freier Sicht auf eine Pflichtnachricht bis die Handlung weitergeht."))
    double ReadTime=1.05;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Lesen",
        meta=(DisplayName="Leseabstand", ClampMin="50", ClampMax="1800", ToolTip="Größter Abstand der Augen von einer Nachricht in Zentimetern."))
    double GazeDistance=475.;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Lesen",
        meta=(DisplayName="Blickdauer für Musik", ClampMin="0", ClampMax="5", ToolTip="Musik nach dieser Blickdauer in Sekunden starten. Bei Pflichttexten auf maximal die halbe Lesezeit begrenzt."))
    double MusicLeadTime=0.32;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Musik",
        meta=(DisplayName="Gesamtlautstärke", ClampMin="0", ClampMax="2", ToolTip="Gemeinsamer Lautstärkefaktor der neun Musikstücke."))
    double MusicVolume=1.;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Musik",
        meta=(DisplayName="Pause zwischen Jagdmusiken", ClampMin="0", ClampMax="600", ToolTip="Mindestabstand zweier Jagdmusik-Einsätze in Sekunden."))
    double HuntInterval=50.;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Brand",
        meta=(DisplayName="Brenndauer des Buchs", ClampMin="1.25", ClampMax="120", ToolTip="Sekunden vom Anzünden bis zur Freigabe des Haupttors."))
    double FireTime=4.;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Brand",
        meta=(DisplayName="Fluchtzeit", ClampMin="3", ClampMax="1200", ToolTip="Sekunden ab dem Anzünden. Mindestens eine Sekunde länger als die Brenndauer des Buchs."))
    double EscapeTime=55.;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Brand",
        meta=(DisplayName="Verzögerung der Brandherde", ClampMin="0", ClampMax="10", ToolTip="Multipliziert die Zündzeit jeder Brandstelle. Bei null entzündet sich alles zusammen."))
    double SpreadTimeScale=1.;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Brand",
        meta=(DisplayName="Anwachsen der Flammen", ClampMin="0.1", ClampMax="30", ToolTip="Zeit in Sekunden, bis ein neuer Brandherd seine volle Größe erreicht."))
    double GrowthTime=1.5;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Brand",
        meta=(DisplayName="Feuerschein", ClampMin="0", ClampMax="4", ToolTip="Helligkeitsfaktor des Feuers auf Wänden und im Büro."))
    double FireLightScale=1.;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Brand",
        meta=(DisplayName="Rauch", ClampMin="0", ClampMax="2", ToolTip="Faktor für die Rauchgröße und die Dichte des Dunstes im Gebäude."))
    double SmokeScale=1.;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Brand",
        meta=(DisplayName="Rauchentwicklung", ClampMin="0.1", ClampMax="180", ToolTip="Sekunden bis zum dichtesten Dunst im Gebäude und zum vollen Grundpegel des Brandes."))
    double HazeTime=12.;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Brand",
        meta=(DisplayName="Brand ein- und ausblenden", ClampMin="0.01", ClampMax="20", ToolTip="Ein- und Ausblenddauer des Brandgeräusches in Sekunden."))
    double RoarFade=3.2;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Neustart",
        meta=(DisplayName="Versatz zum Buch", ToolTip="Position für den neuen Versuch relativ zum Buch in Weltachsen, in Zentimetern. Kapselhöhe wird ergänzt."))
    FVector RetryOffset=FVector(0,148,0);
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Replicated, Category="Rotunde|Neustart",
        meta=(DisplayName="Schwarzblende", ToolTip="Kurze Schwarzblende bei der Rücksetzung zum Buch."))
    bool bRetryFade=true;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Musik",
        meta=(DisplayName="HELP US", ToolTip="Blick auf die erste Botschaft am Boden."))
    FVessAudio HelpMusic;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Musik",
        meta=(DisplayName="Lotte", ToolTip="Beim Lesen des Puppenwunsches."))
    FVessAudio DollMusic;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Musik",
        meta=(DisplayName="Nachtwache", ToolTip="Bitte um Licht im Schwesternzimmer."))
    FVessAudio NurseMusic;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Musik",
        meta=(DisplayName="Brief", ToolTip="Nachricht in der Zelle im Obergeschoss."))
    FVessAudio LetterMusic;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Musik",
        meta=(DisplayName="Dr. Vess", ToolTip="Botschaft nach der Rückkehr aus dem Aufzug."))
    FVessAudio BookMusic;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Musik",
        meta=(DisplayName="Verfolgung", ToolTip="Ein Geist jagt in der Nähe."))
    FVessAudio HuntMusic;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Musik",
        meta=(DisplayName="Aufzugfahrt", ToolTip="Die Türen schließen sich vor der Fahrt in die Stadt."))
    FVessAudio RideMusic;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Musik",
        meta=(DisplayName="Rückkehr", ToolTip="Beim Verlassen der falschen Stadt."))
    FVessAudio ReturnMusic;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Musik",
        meta=(DisplayName="Heimweg", ToolTip="Beim Schritt durch den echten Ausgang."))
    FVessAudio EndMusic;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Geräusche",
        meta=(DisplayName="Beben", ToolTip="Geräusch beim Öffnen des Sperrgitters."))
    FVessAudio TremorSound;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Geräusche",
        meta=(DisplayName="Buch anzünden", ToolTip="Das Buch geht im Büro in Flammen auf."))
    FVessAudio BurnSound;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Geräusche",
        meta=(DisplayName="Flüstern", ToolTip="Nach dem Lesen der Bitte um Licht."))
    FVessAudio WhisperSound;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Geräusche",
        meta=(DisplayName="Aufzugglocke", ToolTip="Wenn die Nachricht in der Zelle den Aufzug freischaltet."))
    FVessAudio BellSound;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Geräusche",
        meta=(DisplayName="Verbrennung abgeschlossen", ToolTip="Kurz nach dem Buchbrand ist der Weg nach draußen frei."))
    FVessAudio ReleaseSound;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Geräusche",
        meta=(DisplayName="Gebäudebrand", ToolTip="Ein Sound mit aktivierter Schleife begleitet die Flucht."))
    FVessAudio BlazeSound;
    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rotunde|Geräusche",
        meta=(DisplayName="Neuer Versuch", ToolTip="Optionaler Ton bei Zeitablauf. Standardmäßig stumm."))
    FVessAudio RetrySound;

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
    UFUNCTION() void OnRep_Retries();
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
    TWeakObjectPtr<UAudioComponent> BurningSound;
    double NextEffects=0.;
    void RegisterFire(AActor* Source);
    void StartFireEffects();
    void UpdateInferno();
    void AnimateFire(double Time,const FVector& Eye);
    void RetryEscape();
    // Each listener owns their own score. No events are sent back to the server.
    TWeakObjectPtr<UAudioComponent> Voice;
    TSet<FName> Played;
    FName CurrentCue;
    double NextHunt=0.,NextListen=0.,RevealUntil=0.;
    bool bInCab=false,bHunted=false,bEpilogue=false;
    void LoadScore();
    void PlayCue(FName Cue,const FVessAudio& Audio,float Attack=.22f);
    void PlayEffect(const FVessAudio& Audio);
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
