#include "AsylumGhost.h"
#include "Components/PointLightComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"

bool AAsylumGhost::BindPatient()
{
    BindPose.Reset();
    ParentBasis.Reset();
    if (!Variants.IsValidIndex(GhostType) || !Variants[GhostType]) return false;
    auto* Skin=Variants[GhostType].Get();
    Patient->SetSkinnedAssetAndUpdate(Skin,true);
    const auto& Skeleton=Skin->GetRefSkeleton();
    const auto& Rest=Skeleton.GetRefBonePose();
    const int32 Right=Skeleton.FindBoneIndex(TEXT("arm_R"));
    const int32 Left=Skeleton.FindBoneIndex(TEXT("arm_L"));
    const int32 Head=Skeleton.FindBoneIndex(TEXT("skull"));
    if (Right==INDEX_NONE || Left==INDEX_NONE || Head==INDEX_NONE)
    {
        UE_LOG(LogTemp,Warning,TEXT("Ward ghost: expected arm_R, arm_L and skull on %s"),*Skin->GetName());
        Patient->SetSkinnedAssetAndUpdate(nullptr,true);
        return false;
    }
    // FBX bone axes differ between Blender, Unreal and reimports. Reconstruct
    // the bind frame once so all animation values below are in body axes.
    BindPose=Rest;
    // The two patients have equal bone counts but different rest poses.
    // PoseableMesh otherwise reuses the previous patient's local positions.
    Patient->BoneSpaceTransforms=Rest;
    TArray<FTransform> Frames=Rest;
    for (int32 I=0;I<Rest.Num();++I)
    {
        const int32 Parent=Skeleton.GetParentIndex(I);
        if (Parent!=INDEX_NONE) Frames[I]=Rest[I]*Frames[Parent];
    }
    const FVector Side=(Frames[Right].GetLocation()-Frames[Left].GetLocation()).GetSafeNormal2D();
    FVector Front=FVector::CrossProduct(Side,FVector::UpVector);
    const FVector Lean=Frames[Head].GetLocation()-.5*(Frames[Left].GetLocation()+Frames[Right].GetLocation());
    MirrorSign=FVector::DotProduct(Lean,Front)<0.?-1.f:1.f;
    Front*=MirrorSign;
    const FQuat Alignment=FRotator(0,-Front.Rotation().Yaw,0).Quaternion();
    Patient->SetRelativeRotation(Alignment);
    for (int32 I=0;I<Rest.Num();++I)
    {
        const int32 Parent=Skeleton.GetParentIndex(I);
        ParentBasis.Add(Parent==INDEX_NONE?Alignment:Alignment*Frames[Parent].GetRotation());
    }
    UE_LOG(LogTemp,Display,TEXT("Ward ghost: %s, %d bones, head %s, forward %s"),
        *Skin->GetName(),Rest.Num(),*Frames[Head].GetLocation().ToString(),*Front.ToString());
    return true;
}

void AAsylumGhost::PosePatient(float Seconds)
{
    auto& Bones=Patient->BoneSpaceTransforms;
    if (Bones.Num()!=BindPose.Num()) return;
    auto Bend=[&](FName Name,double Pitch,double Yaw,double Roll)
    {
        const int32 I=Patient->GetBoneIndex(Name);
        if (I==INDEX_NONE) return;
        const FQuat Delta=FRotator(Pitch,Yaw,Roll).Quaternion();
        const FQuat Frame=ParentBasis[I];
        Bones[I].SetRotation((Frame.Inverse()*Delta*Frame*BindPose[I].GetRotation()).GetNormalized());
    };
    PoseAge+=Seconds;
    const float Speed=FVector::Dist2D(GetActorLocation(),LastPosition)/FMath::Max(Seconds,.001f);
    LastPosition=GetActorLocation();
    const double Run=TravelWeight=FMath::FInterpTo(TravelWeight,FMath::Clamp(Speed/405.f,0.f,1.f),Seconds,7.f);
    const double Attack=AttackWeight=FMath::FInterpTo(AttackWeight,bHunting?1.f:0.f,Seconds,bHunting?6.6f:2.f);
    const bool Reaching=GhostType==0;
    const double T=PoseAge*(Reaching?1.:.87);
    const double Breath=FMath::Sin(T*2.35);
    const double Sway=FMath::Sin(T*1.72+.1*FMath::Sin(T*3.1));
    const double Rush=FMath::Sin(T*5.36+.6*FMath::Sin(T*1.88));
    const double Hold=FMath::Clamp((T-.34)*2.1,0.,1.);
    // A held, tilted stare. Two brief recovery twitches, then a different
    // hesitation on each loop so all the joints never cycle in lockstep.
    auto Pulse=[&](double At,double Width)
    {
        const double Distance=(FMath::Fmod(T,6.7)-At)/Width;
        return FMath::Exp(-Distance*Distance);
    };
    const double Flinch=Pulse(.83,.065)-.63*Pulse(.98,.052)+.76*Pulse(3.92,.1)-Pulse(4.18,.08);
    const double Look=FMath::Sin(T*1.24+.55*FMath::Sin(T*1.89));
    const double Tilt=(Reaching?1.:-1.)*(24.*Hold*(1.-Attack)+8.*Sway+15.*Flinch);
    const double Hunch=-3.+2.6*Breath-Attack*(12.+3.*Rush);
    const double Nodding=-14.+17.*Hold+11.*Attack-7.*Flinch;

    Apparition->SetRelativeLocation(FVector(1.7*Rush*Attack,2.1*Sway,9.+1.9*Breath+Run*1.65*Rush));
    Bend(TEXT("hips"),0.,-3.*Sway,1.9*Sway);
    Bend(TEXT("ribcage"),Hunch,5.*Sway-7.*Attack*Rush,2.5*Look);
    Bend(TEXT("neck"),Nodding*.55,11.*Look*(1.-Attack),Tilt*.4);
    Bend(TEXT("skull"),Nodding*.45+3.*Breath,7.*Look-13.*Flinch,Tilt*.6);

    for (int32 I=0;I<2;++I)
    {
        const bool R=I==1;
        const double Sign=MirrorSign*(R?1.:-1.);
        const double Delay=R?.58:0.;
        const double Swing=FMath::Sin(T*3.3+Delay);
        const double Pull=FMath::Sin(T*4.8+.46*Swing+Delay);
        const double Reach=Attack*ReachStrength;
        const double Arm=Reaching?
            (R?-18.:-34.)+(R?49.:45.)*Reach : (R?3.:-7.)+(R?49.:71.)*Reach;
        const double Elbow=Reaching?
            (R?21.:-5.)*Reach : (R?24.:18.)*Reach;
        Bend(R?TEXT("arm_R"):TEXT("arm_L"),Arm+4.8*Swing+5.*Pull*Attack,
            Sign*(3.*Look-15.*Reach),-Sign*(4.+4.4*Breath+6.*Reach));
        Bend(R?TEXT("elbow_R"):TEXT("elbow_L"),Elbow+5.6*Pull-7.*Flinch,
            Sign*(2.-7.*Swing-7.*Reach),Sign*6.*Swing);
        Bend(R?TEXT("wrist_R"):TEXT("wrist_L"),-9.-9.*Pull+13.*Flinch,Sign*10.*Rush,Sign*(17.*Breath+14.*Reach));
        static const FName Fingers[2][5]={
            {TEXT("finger0_L"),TEXT("finger1_L"),TEXT("finger2_L"),TEXT("finger3_L"),TEXT("finger4_L")},
            {TEXT("finger0_R"),TEXT("finger1_R"),TEXT("finger2_R"),TEXT("finger3_R"),TEXT("finger4_R")}
        };
        for (int32 D=0;D<5;++D)
        {
            const double Curl=FMath::Sin(T*4.1-Delay-.34*D);
            Bend(Fingers[I][D],-6.-8.*Curl-14.*Attack,Sign*(D-2)*(1.7+1.5*Attack),Sign*4.*Curl);
        }
        // Hair recovers toward gravity after the head's snap. The weighted
        // dress has a separate, delayed hem dragged behind the hips.
        const double Drag=ClothStrength;
        Bend(R?TEXT("locks_R"):TEXT("locks_L"),-Hunch*.72-Nodding*.62+1.7*Swing*Drag,
            -3.*Pull*Drag,-Tilt*.66+1.65*Look);
        Bend(R?TEXT("tips_R"):TEXT("tips_L"),Drag*(-9.*Run+4.*Rush),Drag*2.4*Swing,
            Drag*(5.*Swing+6.*Flinch));
        Bend(R?TEXT("skirt_R"):TEXT("skirt_L"),Drag*(-7.*Run+2.6*Sign*Rush),2.3*Look,
            Drag*(1.9*Look-Sign*Run*1.5));
        Bend(R?TEXT("hem_R"):TEXT("hem_L"),Drag*(-13.*Run+5.*Swing),Drag*4.3*Swing,Drag*(4.*Pull+2.*Sign*Breath));
    }
    Patient->MarkRefreshTransformDirty();
    Aura->SetIntensity(AuraStrength*(.083f+.021f*Breath+.035f*Attack));
}
