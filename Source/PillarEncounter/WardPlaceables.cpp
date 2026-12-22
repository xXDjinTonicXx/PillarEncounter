#include "WardPlaceables.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
    void PrepareItem(AStaticMeshActor* Item, UStaticMesh* Mesh, FName Tag)
    {
        Item->Tags.AddUnique(Tag);
        auto* C=Item->GetStaticMeshComponent();
        C->SetMobility(EComponentMobility::Movable);
        C->SetStaticMesh(Mesh);
        C->SetCollisionProfileName(TEXT("NoCollision"));
        C->SetCanEverAffectNavigation(false);
    }
}

AWardTorchPack::AWardTorchPack()
{
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Model(TEXT("/Game/Horror/Rotunde/SM_Batterie_Lampe.SM_Batterie_Lampe"));
    PrepareItem(this,Model.Object,"BatteryTorch");
}
AWardCameraPack::AWardCameraPack()
{
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Model(TEXT("/Game/Horror/Rotunde/SM_Batterie_Kamera.SM_Batterie_Kamera"));
    PrepareItem(this,Model.Object,"BatteryCamera");
}
AWardBlaze::AWardBlaze()
{
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Model(TEXT("/Game/Horror/Rotunde/SM_Brand_Lohfeuer.SM_Brand_Lohfeuer"));
    PrepareItem(this,Model.Object,"WardInferno");
    GetStaticMeshComponent()->SetCastShadow(false);
    SetActorHiddenInGame(true);
}
