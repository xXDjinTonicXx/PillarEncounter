#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Engine/EngineTypes.h"
#include "FlashlightActor.generated.h"

class UStaticMeshComponent;
class USpotLightComponent;
class USkeletalMeshComponent;

UCLASS()
class PILLARENCOUNTER_API AFlashlightActor : public AActor
{
    GENERATED_BODY()

public:

    AFlashlightActor();

protected:

    virtual void BeginPlay() override;

public:

    // Licht ein- und ausschalten
    UFUNCTION(BlueprintCallable, Category = "Flashlight")
    void ToggleLight();

    // Lichtstatus abfragen
    UFUNCTION(BlueprintPure, Category = "Flashlight")
    bool IsLightOn() const;

    // Taschenlampe an Character Mesh 01 am Socket HandGrip_R anhängen
    UFUNCTION(BlueprintCallable, Category = "Flashlight", meta = (DisplayName = "Pick Up (Character Mesh 01 / HandGrip_R)"))
    void PickUp(UPARAM(DisplayName = "Character Mesh 01") USkeletalMeshComponent* CharacterMesh01);

    // Taschenlampe ablegen
    UFUNCTION(BlueprintCallable, Category = "Flashlight")
    void Drop();

    // Prüfen, ob Taschenlampe gehalten wird
    UFUNCTION(BlueprintPure, Category = "Flashlight")
    bool IsHeld() const;

protected:

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Flashlight")
    TObjectPtr<UStaticMeshComponent> BodyMesh;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Flashlight")
    TObjectPtr<USpotLightComponent> SpotLight;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flashlight", meta = (DisplayName = "Grip Position Offset"))
    FVector GripRelativeLocation = FVector::ZeroVector;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flashlight", meta = (DisplayName = "Grip Rotation Offset"))
    FRotator GripRelativeRotation = FRotator::ZeroRotator;

private:

    bool bIsHeld = false;
    bool bIsLightOn = false;

    // Vorherigen Physikzustand speichern
    bool bWasSimulatingPhysics = false;

    // Vorherigen Kollisionszustand speichern
    ECollisionEnabled::Type PreviousCollision =
        ECollisionEnabled::QueryAndPhysics;
};