#pragma once

#include "CoreMinimal.h"
#include "Commandlets/Commandlet.h"
#include "RotundeBlueprintsCommandlet.generated.h"

/** Authoring tool. Only creates missing Rotunde Blueprints. Never called by the game. */
UCLASS()
class URotundeBlueprintsCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    URotundeBlueprintsCommandlet();
    virtual int32 Main(const FString& Params) override;
};
