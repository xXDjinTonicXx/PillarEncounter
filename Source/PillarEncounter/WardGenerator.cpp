#include "WardInteraction.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"

// Keep the generator and its emergency lights editable in the map. Only the
// interaction actor is replicated. Each client binds its own placed fixtures.
void AWardProp::BuildBasementGenerator()
{
    for (TActorIterator<AActor> It(GetWorld()); It; ++It)
    {
        if (It->ActorHasTag(TEXT("RotundeGenerator")))
        {
            auto* Source=It->FindComponentByClass<UStaticMeshComponent>();
            if (!Source || !Source->GetStaticMesh()) continue;
            Body->SetWorldTransform(Source->GetComponentTransform());
            UStaticMesh* OriginalMesh=Source->GetStaticMesh();
            Body->SetStaticMesh(GeneratorMesh ? GeneratorMesh.Get() : OriginalMesh);
            if (!GeneratorMesh)
                for (int32 Slot=0; Slot<Source->GetNumMaterials(); ++Slot)
                    Body->SetMaterial(Slot,Source->GetMaterial(Slot));
            Source->SetCanEverAffectNavigation(false);
            It->SetActorEnableCollision(false);
            It->SetActorHiddenInGame(true);
            continue;
        }
        if (!It->ActorHasTag(TEXT("RotundeGrid"))) continue;
        if (auto* Point=It->FindComponentByClass<UPointLightComponent>())
            GridLights.Add(Point);
        if (auto* Bulb=It->FindComponentByClass<UStaticMeshComponent>())
        {
            const int32 Slot=Bulb->GetMaterialIndex(TEXT("M_Light"));
            if (Slot!=INDEX_NONE) GridBulbs.Add(Bulb,Bulb->GetMaterial(Slot));
        }
    }
    UpdateState();
    UE_LOG(LogTemp,Display,TEXT("Rotunde generator: %d emergency lights, %d lamp shades"),GridLights.Num(),GridBulbs.Num());
}

void AWardProp::ApplyBasementPower()
{
    // The switches preserve their individual positions during a blackout.
    // SetPower replicates the supply separately from the wall switch itself.
    if (HasAuthority())
        for (TActorIterator<AWardProp> It(GetWorld()); It; ++It)
            if (It->Kind()==EWardProp::Switch) It->SetPower(bPower);
    for (const auto& Lamp : GridLights)
        if (Lamp.IsValid()) Lamp->SetVisibility(bPower);
    for (const auto& Entry : GridBulbs)
    {
        auto* Bulb=Entry.Key.Get();
        if (!IsValid(Bulb) || !Bulb->GetStaticMesh()) continue;
        const int32 Slot=Bulb->GetMaterialIndex(TEXT("M_Light"));
        if (Slot!=INDEX_NONE)
            Bulb->SetMaterial(Slot,bPower ? Bulb->GetStaticMesh()->GetMaterial(Slot) : Entry.Value.Get());
    }
}
