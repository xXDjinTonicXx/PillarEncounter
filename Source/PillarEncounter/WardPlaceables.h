#pragma once

#include "CoreMinimal.h"
#include "Engine/StaticMeshActor.h"
#include "WardPlaceables.generated.h"

/** Ins Level ziehen. Der Spieler erkennt den Akkutyp automatisch. */
UCLASS(Blueprintable)
class PILLARENCOUNTER_API AWardTorchPack : public AStaticMeshActor
{
    GENERATED_BODY()
public:
    AWardTorchPack();
};

/** Ersatzakku für die Nachtsichtkamera. */
UCLASS(Blueprintable)
class PILLARENCOUNTER_API AWardCameraPack : public AStaticMeshActor
{
    GENERATED_BODY()
public:
    AWardCameraPack();
};

/** Position, Ausrichtung, Größe und Flammenmodell können pro Brandstelle abweichen. */
UCLASS(Blueprintable)
class PILLARENCOUNTER_API AWardBlaze : public AStaticMeshActor
{
    GENERATED_BODY()
public:
    AWardBlaze();
    /** Sekunden ab dem Entzünden des Buchs. Der globale Zeitfaktor in BP_Geschichte gilt zusätzlich. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rotunde|Brand",meta=(DisplayName="Zündzeit",ClampMin="0",Units="s"))
    float DelaySeconds=5.f;
    /** An der Außenfassade leuchten die Flammen weiter und der Rauch steigt höher. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rotunde|Brand",meta=(DisplayName="Außenfassade"))
    bool bExterior=false;
    /** Wird bei der ersten Zündung auf dem jeweiligen Rechner aufgerufen. */
    UFUNCTION(BlueprintImplementableEvent,Category="Rotunde|Brand",meta=(DisplayName="Brandstelle entzündet"))
    void OnIgnited();
};
