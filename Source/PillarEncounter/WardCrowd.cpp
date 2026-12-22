#include "WardCrowd.h"

#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"

namespace WardCrowd
{
    constexpr double Stride = 132.; // two steps in local cm
    constexpr double Limb = 44.;
    constexpr double BindHeight = 96.;
    using FJoint = TWeakObjectPtr<UStaticMeshComponent>;

    struct FSide
    {
        FJoint Thigh, Shin, Shoe, Arm, Forearm;
    };

    struct FWalker
    {
        FJoint Body;
        FSide Sides[2];
        FTransform Start;
        double Speed = 0.;
        double Phase = 0.;

        void Pose(const FJoint& Joint, const FVector& Position, const FQuat& Rotation) const
        {
            if (UStaticMeshComponent* Part = Joint.Get())
            {
                Part->SetWorldLocationAndRotation(Start.TransformPosition(Position),
                    Start.GetRotation() * Rotation, false, nullptr, ETeleportType::TeleportPhysics);
            }
        }

        void Animate(double Seconds) const;
    };

    // The small heel/forefoot rolls pivot around the shoe's actual contact points.
    // Between contacts a cubic swing joins the positions and ground speeds.
    struct FFoot
    {
        double X, Z, Pitch;
    };

    static FFoot Contact(double Phase)
    {
        const double Roll = 12. * FMath::SmoothStep(0., .09, .09 - Phase)
            - 37. * FMath::SmoothStep(.45, .61, Phase);
        const double Angle = FMath::DegreesToRadians(Roll);
        const double Pivot = Phase < .45 ? -5. : 14.;
        const double S = FMath::Sin(Angle);
        const double C = FMath::Cos(Angle);
        // Beyond the bevel angle, the outer end of the sole becomes the lowest point.
        const double Rocker = FMath::Max3(0., -5.6 * (S + .24 * C), 2.65 * (S - .18 * C));
        return {34. - Phase * Stride + Pivot * (1. - C) - 8. * S, 8. * C - Pivot * S + Rocker, Roll};
    }

    static FFoot FootAt(double Phase)
    {
        constexpr double Lift = .61;
        if (Phase <= Lift) return Contact(Phase);
        const FFoot A = Contact(Lift);
        const FFoot B = Contact(0.);
        const double T = (Phase - Lift) / (1. - Lift);
        const double Blend = T * T * (3. - 2. * T);
        const double Arc = FMath::Square(FMath::Sin(UE_DOUBLE_PI * T));
        return {
            FMath::Lerp(A.X, B.X, Blend) - Stride * (1. - Lift) * (T - Blend),
            FMath::Lerp(A.Z, B.Z, Blend) + Arc * (9. - 6. * T),
            FMath::Lerp(A.Pitch, B.Pitch, Blend) - Arc * (32. - 48. * T)
        };
    }

    void FWalker::Animate(double Seconds) const
    {
        if (!Body.IsValid()) return;
        const double Distance = Seconds * Speed / Start.GetScale3D().X;
        const double Cycle = FMath::Frac(Phase + Distance / Stride);
        const double Angle = 2. * UE_DOUBLE_PI * Cycle;
        const double Swing = FMath::Cos(Angle - .25);
        const double Height = 90.3 - 2.05 * FMath::Cos(2. * Angle);
        const FVector Pelvis(Distance, -1.65 * FMath::Sin(Angle), Height - BindHeight);
        const FQuat Trunk = FRotator(-1.6, -4.1 * Swing, .82 * FMath::Sin(Angle)).Quaternion();
        Pose(Body, Pelvis, Trunk);

        for (int32 Index = 0; Index < 2; ++Index)
        {
            const FSide& Side = Sides[Index];
            const double Sign = Index == 0 ? -1. : 1.;
            const FFoot Foot = FootAt(FMath::Frac(Cycle + .5 * Index));
            // Equal-length two-link IK, knee always bends towards the walking direction.
            const double Drop = Height - Foot.Z;
            // Keep each shoe on its own track while weight shifts between the hips.
            const double PlaneDrop = FMath::Sqrt(Drop * Drop + Pelvis.Y * Pelvis.Y);
            const FQuat Tilt = FRotator(0., 0., FMath::RadiansToDegrees(FMath::Atan2(Pelvis.Y, Drop))).Quaternion();
            const double Reach = FMath::Sqrt(Foot.X * Foot.X + PlaneDrop * PlaneDrop);
            const double Aim = FMath::Atan2(Foot.X, PlaneDrop);
            const double Bend = FMath::Acos(FMath::Clamp(Reach / (2. * Limb), 0., 1.));
            const FQuat Upper = Tilt * FRotator(FMath::RadiansToDegrees(Aim + Bend), 0., 0.).Quaternion();
            const FQuat Lower = Tilt * FRotator(FMath::RadiansToDegrees(Aim - Bend), 0., 0.).Quaternion();
            const FVector Hip = Pelvis + FVector(0., Sign * 8., 0.);
            const FVector Knee = Hip + Upper.RotateVector(FVector(0., 0., -Limb));
            Pose(Side.Thigh, Hip, Upper);
            Pose(Side.Shin, Knee, Lower);
            Pose(Side.Shoe, Hip + FVector(Foot.X, -Pelvis.Y, -Drop), FRotator(Foot.Pitch, 0., 0.).Quaternion());

            // Counter-swing from the rotated shoulder, with a delayed elbow bend.
            const FVector Shoulder = Pelvis + Trunk.RotateVector(FVector(0., Sign * 20., 53.));
            const double Humerus = -6. + Sign * 18. * Swing;
            const double ElbowFlex = 16. + Sign * 7. * FMath::Cos(Angle - .68);
            const FQuat Arm = FRotator(Humerus, 0., -Sign * 6.).Quaternion();
            const FQuat Wrist = FRotator(Humerus + ElbowFlex, 0., -Sign * 1.5).Quaternion();
            Pose(Side.Arm, Shoulder, Arm);
            Pose(Side.Forearm, Shoulder + Arm.RotateVector(FVector(0., 0., -31.)), Wrist);
        }
    }

    static TArray<FWalker> Collect(UWorld& World)
    {
        // Tag schema from rotunde_crowd.py: Walk|person|part|side|speed|phase.
        TMap<int32, FWalker> People;
        for (TActorIterator<AStaticMeshActor> It(&World); It; ++It)
        {
            if (!It->ActorHasTag(TEXT("WardCrowd"))) continue;
            UStaticMeshComponent* Mesh = It->GetStaticMeshComponent();
            if (!Mesh) continue;
            for (const FName& Tag : It->Tags)
            {
                TArray<FString> Fields;
                Tag.ToString().ParseIntoArray(Fields, TEXT("|"), false);
                if (Fields.Num() != 6 || !Fields[0].Equals(TEXT("Walk"), ESearchCase::IgnoreCase)) continue;
                if (Mesh->Mobility != EComponentMobility::Movable)
                    Mesh->SetMobility(EComponentMobility::Movable);
                FWalker& Walker = People.FindOrAdd(FCString::Atoi(*Fields[1]));
                FSide& Side = Walker.Sides[FCString::Atoi(*Fields[3]) < 0 ? 0 : 1];
                const FString& Part = Fields[2];
                if (Part == TEXT("Rumpf"))
                {
                    Walker.Body = Mesh;
                    Walker.Start = Mesh->GetComponentTransform();
                    Walker.Speed = FCString::Atod(*Fields[4]);
                    Walker.Phase = FCString::Atod(*Fields[5]);
                }
                else if (Part == TEXT("Oberschenkel")) Side.Thigh = Mesh;
                else if (Part == TEXT("Unterschenkel")) Side.Shin = Mesh;
                else if (Part == TEXT("Schuh")) Side.Shoe = Mesh;
                else if (Part == TEXT("Oberarm")) Side.Arm = Mesh;
                else if (Part == TEXT("Unterarm")) Side.Forearm = Mesh;
                break;
            }
        }
        TArray<FWalker> Walkers;
        People.GenerateValueArray(Walkers);
        UE_LOG(LogTemp, Display, TEXT("Lift street: %d pedestrians"), Walkers.Num());
        return Walkers;
    }
}

void TickWardCrowd(UWorld& World, float ElapsedSeconds)
{
    // One bind pose per PIE world. Never recapture a moved pose when the lift returns.
    static TMap<TWeakObjectPtr<UWorld>, TArray<WardCrowd::FWalker>> Cache;
    const TWeakObjectPtr<UWorld> Key(&World);
    TArray<WardCrowd::FWalker>* Walkers = Cache.Find(Key);
    if (!Walkers)
    {
        for (auto It = Cache.CreateIterator(); It; ++It)
            if (!It.Key().IsValid()) It.RemoveCurrent();
        Walkers = &Cache.Add(Key, WardCrowd::Collect(World));
    }
    for (const auto& Walker : *Walkers) Walker.Animate(FMath::Max(0.f, ElapsedSeconds));
}
