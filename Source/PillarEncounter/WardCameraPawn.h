#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "WardCameraPawn.generated.h"

class UCameraComponent;
class USpotLightComponent;

/** Fester Kamerastandort. Im Level verschieben und drehen. Die Vorschau zeigt den Bildausschnitt. */
UCLASS(Blueprintable)
class PILLARENCOUNTER_API AWardCameraPoint : public AActor
{
    GENERATED_BODY()
public:
    AWardCameraPoint();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Rotunde|Leitstelle")
    TObjectPtr<UCameraComponent> Preview;

    /** Eindeutige Nummer im Kameraring. Die kleinste Nummer steht an erster Stelle. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rotunde|Leitstelle", meta=(DisplayName="Kameranummer", ClampMin="1", ClampMax="99"))
    int32 Channel=1;
    /** Kurzer Name oben links im Bild, z. B. WESTFLUR. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rotunde|Leitstelle", meta=(DisplayName="Raumname"))
    FString RoomName=TEXT("FLUR");
    /** Ausschalten, um die Kamera beim nächsten Spielstart zu überspringen. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rotunde|Leitstelle", meta=(DisplayName="Aktiv"))
    bool bEnabled=true;
    /** Übernimmt das Sichtfeld der Vorschaukamera anstelle des Wertes in BP_CameraPawn. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rotunde|Leitstelle", meta=(DisplayName="Eigenes Sichtfeld"))
    bool bLocalFOV=false;
};

USTRUCT(BlueprintType)
struct FWardFeed
{
    GENERATED_BODY()
    UPROPERTY(BlueprintReadOnly, Category="Rotunde") int32 Index=0;
    UPROPERTY(BlueprintReadOnly, Category="Rotunde") FString Room;
    UPROPERTY(BlueprintReadOnly, Category="Rotunde") FTransform Pose;
    UPROPERTY(BlueprintReadOnly, Category="Rotunde") float FieldOfView=90.f;
};

/** Spieler 2 im LAN. Die Knoten in BP_CameraPawn wechseln zwischen den Kameras der Leitstelle. */
UCLASS(Blueprintable)
class PILLARENCOUNTER_API AWardCameraPawn : public APawn
{
    GENERATED_BODY()
public:
    AWardCameraPawn();
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Rotunde|Leitstelle")
    TObjectPtr<UCameraComponent> Lens;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Rotunde|Leitstelle")
    TObjectPtr<USpotLightComponent> Infrared;
    /** Nummer des ersten Kamerabilds. Bei fehlender Nummer wird die erste aktive Kamera benutzt. */
    UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category="Rotunde|Leitstelle",meta=(DisplayName="Startkamera",ClampMin="1",ClampMax="99"))
    int32 FirstCamera=1;
    /** Das Infrarotlicht ist ausschließlich auf dem Kamerarechner sichtbar. */
    UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category="Rotunde|Leitstelle",meta=(DisplayName="Infrarotlicht"))
    bool bUseIR=true;
    UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category="Rotunde|Anzeige",meta=(DisplayName="Monitorfarbe"))
    FLinearColor Phosphor=FLinearColor(.55f,1.f,.74f);
    UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category="Rotunde|Anzeige",meta=(DisplayName="Rasterstärke",ClampMin="0",ClampMax="1"))
    float Scanlines=.065f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category="Rotunde|Anzeige",meta=(DisplayName="Umschaltzeit",ClampMin="0",ClampMax="2",Units="s"))
    float FadeDuration=.12f;
    UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category="Rotunde|Anzeige",meta=(DisplayName="Tastenhinweis"))
    FString KeyHint=TEXT("[Q]   [E]     KAMERA WECHSELN");
    /** Abstand vom echten Tor und Kamerahöhe für den gemeinsamen Abspann. */
    UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category="Rotunde|Finale",meta=(DisplayName="Abstand und Höhe",Units="cm"))
    FVector2D OutsideView=FVector2D(1430.,350.);
    UPROPERTY(BlueprintReadOnly, Category="Rotunde|Leitstelle") TArray<FWardFeed> Stations;
    UPROPERTY(BlueprintReadOnly, Category="Rotunde|Leitstelle") int32 Feed=0;
    UPROPERTY(BlueprintReadOnly, Category="Rotunde|Leitstelle") bool bExteriorFeed=false;

    /** Liest alle aktiven Kamerapunkte neu ein, z. B. nach einer Änderung zur Laufzeit. */
    UFUNCTION(BlueprintCallable,Category="Rotunde|Leitstelle",meta=(DisplayName="Kamerapunkte einlesen"))
    void RefreshCameras();
    UFUNCTION(BlueprintCallable,Category="Rotunde|Leitstelle",meta=(DisplayName="Nächste Kamera"))
    void NextCamera();
    UFUNCTION(BlueprintCallable,Category="Rotunde|Leitstelle",meta=(DisplayName="Vorherige Kamera"))
    void PreviousCamera();
    /** Direkte Auswahl nach der Nummer aus dem Details-Fenster. */
    UFUNCTION(BlueprintCallable,Category="Rotunde|Leitstelle",meta=(DisplayName="Kamera nach Nummer wählen"))
    bool TuneChannel(int32 Number);
    UFUNCTION(BlueprintImplementableEvent,Category="Rotunde|Leitstelle",meta=(DisplayName="Kamerabild gewechselt"))
    void OnChannelChanged(int32 Number,const FString& RoomName);

    void SelectFeed(int32 Index);
    void ShowExterior(const FTransform& Entrance);
    double ChangedFeed=-1.;
};
