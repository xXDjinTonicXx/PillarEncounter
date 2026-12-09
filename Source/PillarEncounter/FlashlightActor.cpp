#include "FlashlightActor.h"

#include "Components/StaticMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/SkeletalMeshComponent.h"

AFlashlightActor::AFlashlightActor()
{
    PrimaryActorTick.bCanEverTick = false;

    // Gehäuse der Taschenlampe
    BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(
        TEXT("BodyMesh")
    );

    SetRootComponent(BodyMesh);

    // Muss beweglich sein, damit wir die Taschenlampe
    // später an Kamera oder VR-Controller befestigen können
    BodyMesh->SetMobility(EComponentMobility::Movable);

    // Lichtstrahl
    SpotLight = CreateDefaultSubobject<USpotLightComponent>(
        TEXT("SpotLight")
    );

    SpotLight->SetupAttachment(BodyMesh);
    SpotLight->SetMobility(EComponentMobility::Movable);

    // Licht tritt entlang der positiven X-Achse aus
    SpotLight->SetRelativeLocation(FVector(20.f, 0.f, 0.f));

    // Lichteinstellungen
    SpotLight->SetIntensity(5000.f);
    SpotLight->SetAttenuationRadius(1500.f);
    SpotLight->SetInnerConeAngle(15.f);
    SpotLight->SetOuterConeAngle(25.f);

    // Anfangs ausgeschaltet
    SpotLight->SetVisibility(false);
}

void AFlashlightActor::BeginPlay()
{
    Super::BeginPlay();

    if (!bIsHeld && BodyMesh)
    {
        BodyMesh->SetEnableGravity(true);
        BodyMesh->SetSimulatePhysics(true);
    }
}


// ==========================================
// LICHT EIN- UND AUSSCHALTEN
// ==========================================

void AFlashlightActor::ToggleLight()
{
    if (!SpotLight)
    {
        return;
    }

    bIsLightOn = !bIsLightOn;
    SpotLight->SetVisibility(bIsLightOn, true);
}


// ==========================================
// LICHTSTATUS ABFRAGEN
// ==========================================

bool AFlashlightActor::IsLightOn() const
{
    return bIsLightOn;
}


// ==========================================
// TASCHENLAMPE AUFHEBEN
// ==========================================

void AFlashlightActor::PickUp(USkeletalMeshComponent* CharacterMesh01)
{
    if (bIsHeld)
    {
        return;
    }

    if (!CharacterMesh01 || !BodyMesh)
    {
        UE_LOG(LogTemp, Warning,
            TEXT("Flashlight pickup failed: Character Mesh 01 or Body Mesh is invalid."));
        return;
    }

    const FName SocketName(TEXT("HandGrip_R"));
    if (!CharacterMesh01->DoesSocketExist(SocketName))
    {
        UE_LOG(LogTemp, Warning,
            TEXT("Flashlight Socket '%s' nicht gefunden!"), *SocketName.ToString());
        return;
    }

    bWasSimulatingPhysics = BodyMesh->IsSimulatingPhysics();
    PreviousCollision = BodyMesh->GetCollisionEnabled();

    BodyMesh->SetSimulatePhysics(false);
    BodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

    const bool bAttached = AttachToComponent(
        CharacterMesh01,
        FAttachmentTransformRules::SnapToTargetNotIncludingScale,
        SocketName
    );

    if (!bAttached)
    {
        BodyMesh->SetCollisionEnabled(PreviousCollision);
        BodyMesh->SetSimulatePhysics(bWasSimulatingPhysics);
        return;
    }

    SetActorRelativeLocation(GripRelativeLocation);
    SetActorRelativeRotation(GripRelativeRotation);

    bIsHeld = true;
}


// ==========================================
// TASCHENLAMPE FALLEN LASSEN
// ==========================================

void AFlashlightActor::Drop()
{
    if (!bIsHeld || !BodyMesh)
    {
        return;
    }

    // Taschenlampe von Kamera oder VR-Hand lösen
    DetachFromActor(
        FDetachmentTransformRules::KeepWorldTransform
    );

    // Vorherige Kollisions- und Physikeinstellungen wiederherstellen
    BodyMesh->SetCollisionEnabled(PreviousCollision);
    BodyMesh->SetSimulatePhysics(bWasSimulatingPhysics);

    // Taschenlampe wird nicht mehr gehalten
    bIsHeld = false;
}


// ==========================================
// PRÜFEN, OB TASCHENLAMPE GEHALTEN WIRD
// ==========================================

bool AFlashlightActor::IsHeld() const
{
    return bIsHeld;
}