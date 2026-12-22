#include "VessStory.h"
#include "AsylumGhost.h"
#include "WardLift.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"

namespace
{
TAutoConsoleVariable<float> RotundeMusic(TEXT("pe.Music"),1.f,
    TEXT("Rotunde music level, 0 to 1. Does not change voices or effects."));
}

void AVessStory::LoadScore()
{
    if (GetNetMode()==NM_DedicatedServer) return;
    // Loading the wave assets at map start avoids file lookups during a scare.
    for (const TCHAR* Name : {TEXT("Hilferuf"),TEXT("Lotte"),TEXT("Brief"),TEXT("Nachtwache"),TEXT("Vess"),
                              TEXT("Jagd"),TEXT("Fahrt"),TEXT("Rueckkehr"),TEXT("Heimweg")})
    {
        const FString Path=FString::Printf(TEXT("/Game/Horror/Rotunde/Audio/Musik/S_%s.S_%s"),Name,Name);
        if (auto* Wave=LoadObject<USoundWave>(nullptr,*Path)) Score.Add(FName(Name),Wave);
    }
}

void AVessStory::FadeScore(float Seconds)
{
    if (Voice.IsValid()) Voice->FadeOut(Seconds,0.f);
    Voice.Reset();
    CurrentCue=NAME_None;
}

void AVessStory::PlayCue(FName Cue,float Gain,float Attack)
{
    if (bEpilogue || !Score.Contains(Cue)) return;
    FadeScore(Cue=="Jagd" || Cue=="Fahrt" ? .48f : 1.48f);
    CurrentCue=Cue;
    Played.Add(Cue);
    const float Volume=FMath::Clamp(RotundeMusic.GetValueOnGameThread(),0.f,1.f);
    if (Volume>0.f)
    {
        Voice=UGameplayStatics::CreateSound2D(this,Score.FindRef(Cue),Gain*Volume);
        if (Voice.IsValid()) Voice->FadeIn(Attack,1.f);
    }
    UE_LOG(LogTemp,Display,TEXT("Rotunde music %s audio=%d"),*Cue.ToString(),int(Voice.IsValid()));
}

void AVessStory::PlayLiftReturn()
{
    // Only the passenger who actually made it back hears this sting.
    FocusedMessage=NAME_None;
    RevealUntil=GetWorld()->GetTimeSeconds()+AWardLift::RevealSeconds;
    PlayCue("Rueckkehr",.58f,.025f);
}

void AVessStory::PlayEpilogue()
{
    // Triggered locally when THIS player walks through the door, not when
    // the first survivor crosses the threshold in multiplayer.
    PlayCue("Heimweg",.59f,.085f);
    bEpilogue=true;
    if (BurningSound.IsValid()) BurningSound->FadeOut(3.2f,0.f);
}

// Music follows the local gaze. Only CheckReading on the server changes
// objectives, so the optional messages never block progression.
void AVessStory::ScoreReading(APlayerController* PC,double Time)
{
    struct FMessageScore { FName Tag, Cue; float Gain; };
    static const FMessageScore Messages[]={
        {"HelpUs",    "Hilferuf",   .38f},
        {"DollWords", "Lotte",      .47f},
        {"NurseWords","Nachtwache", .41f},
        {"LastWords", "Brief",      .48f},
        {"BookWords", "Vess",       .43f}
    };
    for (const auto& Message:Messages)
    {
        if (Played.Contains(Message.Cue) || !LookingAtWords(PC,Point(Message.Tag))) continue;
        if (FocusedMessage!=Message.Tag)
        {
            FocusedMessage=Message.Tag;
            FocusStarted=Time;
        }
        // Ignore quick glances past a sign. Leave the start of the piano audible.
        if (Time-FocusStarted>=.32)
        {
            PlayCue(Message.Cue,Message.Gain,.11f);
            FocusedMessage=NAME_None;
        }
        return;
    }
    FocusedMessage=NAME_None;
}

void AVessStory::Listen()
{
    if (bEpilogue || Phase>=EVessStage::Fire || Score.IsEmpty()) return;
    const double T=GetWorld()->GetTimeSeconds();
    if (T<NextListen || T<RevealUntil) return;
    NextListen=T+.08;
    auto* PC=GetWorld()->GetFirstPlayerController();
    APawn* P=PC ? PC->GetPawn() : nullptr;
    if (!P || !PC->IsLocalController()) return;
    const FVector Here=P->GetActorLocation();
    if (Phase==EVessStage::Lift && Lift.IsValid())
    {
        const ELiftStep Step=Lift->Phase();
        const bool Riding=(Step==ELiftStep::Closing || Step==ELiftStep::Rush) &&
            FVector::DistSquared(Here,Lift->GetActorLocation())<FMath::Square(510.);
        if (Riding && !bInCab) PlayCue("Fahrt",.4f,.12f);
        if (!Riding && bInCab && CurrentCue=="Fahrt") FadeScore(.68f);
        bInCab=Riding;
        if (Riding || Step==ELiftStep::Arrival || Step==ELiftStep::Street)
        {
            FocusedMessage=NAME_None;
            return;
        }
    }
    bool Threat=false;
    for (TActorIterator<AAsylumGhost> It(GetWorld());It;++It)
    {
        const FVector Delta=Here-It->GetActorLocation();
        if (It->IsPresent() && It->IsHunting() && FMath::Abs(Delta.Z)<285. &&
            Delta.SizeSquared()<FMath::Square(1520.))
        {
            Threat=true;
            break;
        }
    }
    if (Threat && !bHunted && T>=NextHunt)
    {
        PlayCue("Jagd",.34f,.85f);
        NextHunt=T+50.;
    }
    if (!Threat && bHunted && CurrentCue=="Jagd") FadeScore(2.15f);
    bHunted=Threat;
    if (Phase==EVessStage::Tremor) FocusedMessage=NAME_None;
    else ScoreReading(PC,T);
}
