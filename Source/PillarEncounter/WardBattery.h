#pragma once

#include "CoreMinimal.h"

// Local to the owning player's optics. The level provides a separate copy of
// each pickup on every machine, so one explorer can't strand a teammate.
struct FWardBatteries
{
    bool bFinite = false;
    double LampFull = 150.;
    double CameraFull = 90.;
    double LampRemaining = 150.;
    bool LampSpare = false;
    bool CameraSpare = false;
    bool SelectedCamera = false;
    TWeakObjectPtr<AActor> Target;
    double NoticeUntil = 0.;
    FString Notice;
    TArray<TWeakObjectPtr<AActor>> Pickups;
};
