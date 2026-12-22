#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/TextRenderActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"

namespace
{
// The front door faces the stairs, then the barred courtyard. At either side
// the view ends in the first few metres of the cross corridor. Keep the copy
// inside this strip: the caretaker's wing starts 18.2 m from the gate axis.
constexpr double HallHalfWidth=1650.;
constexpr double HallDepth=2925.;

bool FitHallPiece(const FBox& Bounds, FTransform& Local)
{
    // Gate space X points inward, Y along the threshold. The threshold, its
    // side returns on the gate plane and the lintel are shared by both halls.
    if (Bounds.GetCenter().X<=1. || Bounds.Min.X < -12. || Bounds.Min.X>HallDepth ||
        Bounds.Max.Y<=-HallHalfWidth || Bounds.Min.Y>=HallHalfWidth ||
        Bounds.Max.Z < -1. || Bounds.Min.Z>960.) return false;
    if (Bounds.Min.Y>=-HallHalfWidth && Bounds.Max.Y<=HallHalfWidth) return true;

    // Long, centred slab meshes span multiple wings. Trim just the lateral
    // extent of the copy, keeping the joint at the hall exactly in place.
    if (Bounds.GetSize().Z>26. || Bounds.GetSize().Y<320.) return false;
    const double Lo=FMath::Max(Bounds.Min.Y,-HallHalfWidth);
    const double Hi=FMath::Min(Bounds.Max.Y, HallHalfWidth);
    const double Ratio=(Hi-Lo)/Bounds.GetSize().Y;
    FVector Scale=Local.GetScale3D();
    if (FMath::Abs(Local.GetUnitAxis(EAxis::X).Y)>.99999) Scale.X*=Ratio;
    else if (FMath::Abs(Local.GetUnitAxis(EAxis::Y).Y)>.99999) Scale.Y*=Ratio;
    else return false;
    FVector Origin=Local.GetLocation();
    Origin.Y=Lo+(Origin.Y-Bounds.Min.Y)*Ratio;
    Local.SetScale3D(Scale);
    Local.SetLocation(Origin);
    return true;
}
}

// Each machine builds only scenery from the local level. No replicated actors,
// interaction tags, duplicate light sources, camera captures or ticking parts.
void BuildWardHallCopy(UWorld& World, const FVector& Center, const FVector& Inward)
{
    static const FName CopyTag(TEXT("WardHallCopy"));
    for (TActorIterator<AActor> It(&World); It; ++It)
        if (It->ActorHasTag(CopyTag)) return;

    FActorSpawnParameters Params;
    Params.ObjectFlags|=RF_Transient;
    AActor* Copy=World.SpawnActor<AActor>(AActor::StaticClass(),Center,FRotator::ZeroRotator,Params);
    if (!Copy) return;
    Copy->Tags.Add(CopyTag);
    const FTransform Entrance(Inward.Rotation(),Center);
    auto* Root=NewObject<USceneComponent>(Copy,TEXT("ReturnHall"),RF_Transient);
    Copy->SetRootComponent(Root);
    Root->SetMobility(EComponentMobility::Static);
    Root->SetWorldLocationAndRotation(Center,FQuat(0.,0.,1.,0.)*Entrance.GetRotation());
    Root->RegisterComponent();

    auto Attach=[Root](UPrimitiveComponent* Part,const FTransform& Local)
    {
        Part->SetMobility(EComponentMobility::Static);
        Part->SetCanEverAffectNavigation(false);
        Part->SetGenerateOverlapEvents(false);
        Part->SetupAttachment(Root);
        Part->SetRelativeTransform(Local);
        Part->RegisterComponent();
    };

    int32 MeshCount=0, SignCount=0;
    for (TActorIterator<AStaticMeshActor> It(&World); It; ++It)
    {
        auto* Source=It->GetStaticMeshComponent();
        const bool StoryPart=It->ActorHasTag("HelpUs") || It->ActorHasTag("BookWords") || It->ActorHasTag("WardBarrier");
        if (It->ActorHasTag("AfterVess") || !Source || !Source->IsVisible()) continue;
        if (!StoryPart && (It->IsHidden() || Source->GetMobility()!=EComponentMobility::Static)) continue;
        UStaticMesh* Mesh=Source->GetStaticMesh();
        if (!Mesh || Mesh->GetName().StartsWith(TEXT("SM_MainGate_"))) continue;
        FTransform Local=Source->GetComponentTransform().GetRelativeTransform(Entrance);
        if (!FitHallPiece(Mesh->GetBoundingBox().TransformBy(Local),Local)) continue;
        auto* Part=NewObject<UStaticMeshComponent>(Copy,NAME_None,RF_Transient);
        Part->SetStaticMesh(Mesh);
        // World-projected clinic materials read the gate pivot and copy flag.
        Part->SetCustomPrimitiveDataVector3(12,FVector(Center.X,Center.Y,1.));
        for (int32 Slot=0; Slot<Source->GetNumMaterials(); ++Slot)
            if (Source->GetMaterial(Slot)!=Mesh->GetMaterial(Slot))
                Part->SetMaterial(Slot,Source->GetMaterial(Slot));
        Part->SetCastShadow(Source->CastShadow);
        Part->SetCollisionProfileName(Source->GetCollisionProfileName());
        Part->SetCollisionEnabled(Source->GetCollisionEnabled());
        if (StoryPart)
        {
            Part->ComponentTags=It->Tags;
            Part->SetVisibility(!It->IsHidden());
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        }
        Attach(Part,Local);
        ++MeshCount;
    }

    for (TActorIterator<ATextRenderActor> It(&World); It; ++It)
    {
        auto* Source=It->GetTextRender();
        if (It->IsHidden() || !Source || !Source->IsVisible()) continue;
        const FTransform Local=Source->GetComponentTransform().GetRelativeTransform(Entrance);
        const FVector P=Local.GetLocation();
        if (P.X<=1. || P.X>HallDepth || FMath::Abs(P.Y)>HallHalfWidth) continue;
        auto* Sign=NewObject<UTextRenderComponent>(Copy,NAME_None,RF_Transient);
        Sign->SetText(Source->Text);
        Sign->SetFont(Source->Font);
        Sign->SetTextMaterial(Source->TextMaterial);
        Sign->SetWorldSize(Source->WorldSize);
        Sign->SetXScale(Source->XScale);
        Sign->SetYScale(Source->YScale);
        Sign->SetTextRenderColor(Source->TextRenderColor);
        Sign->SetHorizontalAlignment(Source->HorizontalAlignment);
        Sign->SetVerticalAlignment(Source->VerticalAlignment);
        Sign->SetCastShadow(Source->CastShadow);
        Sign->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Attach(Sign,Local);
        ++SignCount;
    }
    UE_LOG(LogTemp,Display,TEXT("WardHallCopy: %d meshes, %d signs"),MeshCount,SignCount);
}
