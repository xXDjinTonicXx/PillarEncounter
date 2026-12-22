#include "VessStory.h"
#include "AsylumGhost.h"
#include "WardLift.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

namespace
{
TAutoConsoleVariable<float> RotundeMusic(TEXT("pe.Music"),1.f,
    TEXT("Rotunde music level, 0 to 1. Does not change voices or effects."));
}

void AVessStory::LoadScore()
{
    if (GetNetMode()==NM_DedicatedServer) return;
    for (FVessAudio* Item : {&HelpMusic,&DollMusic,&NurseMusic,&LetterMusic,&BookMusic,&HuntMusic,
            &RideMusic,&ReturnMusic,&EndMusic,&TremorSound,&BurnSound,&WhisperSound,&BellSound,
            &ReleaseSound,&BlazeSound,&RetrySound})
        Item->Loaded=Item->Sound.LoadSynchronous();
}

void AVessStory::PlayEffect(const FVessAudio& Audio)
{
    if (Audio.Loaded && Audio.Gain>0.f)
        UGameplayStatics::PlaySound2D(this,Audio.Loaded,Audio.Gain);
}

void AVessStory::FadeScore(float Seconds)
{
    if (Voice.IsValid()) Voice->FadeOut(Seconds,0.f);
    Voice.Reset();
    CurrentCue=NAME_None;
}

void AVessStory::PlayCue(FName Cue,const FVessAudio& Audio,float Attack)
{
    if (bEpilogue || !Audio.Loaded) return;
    FadeScore(Cue=="Jagd" || Cue=="Fahrt" ? .48f : 1.48f);
    CurrentCue=Cue;
    Played.Add(Cue);
    const float Volume=FMath::Clamp(RotundeMusic.GetValueOnGameThread(),0.f,1.f);
    if (Volume>0.f && Audio.Gain>0.f && MusicVolume>0.)
    {
        Voice=UGameplayStatics::CreateSound2D(this,Audio.Loaded,Audio.Gain*Volume*float(MusicVolume));
        if (Voice.IsValid()) Voice->FadeIn(Attack,1.f);
    }
    UE_LOG(LogTemp,Display,TEXT("Rotunde music %s audio=%d"),*Cue.ToString(),int(Voice.IsValid()));
}

void AVessStory::PlayLiftReturn()
{
    // Only the passenger who actually made it back hears this sting.
    FocusedMessage=NAME_None;
    RevealUntil=GetWorld()->GetTimeSeconds()+AWardLift::RevealSeconds;
    PlayCue("Rueckkehr",ReturnMusic,.025f);
}

void AVessStory::PlayEpilogue()
{
    // Triggered locally when THIS player walks through the door, not when
    // the first survivor crosses the threshold in multiplayer.
    PlayCue("Heimweg",EndMusic,.085f);
    bEpilogue=true;
    if (BurningSound.IsValid()) BurningSound->FadeOut(float(RoarFade),0.f);
}

// Music follows the local gaze. Only CheckReading on the server changes
// objectives, so the optional messages never block progression.
void AVessStory::ScoreReading(APlayerController* PC,double Time)
{
    struct FMessageScore { FName Tag, Cue; const FVessAudio* Audio; };
    const FMessageScore Messages[]={
        {"HelpUs",    "Hilferuf",   &HelpMusic},
        {"DollWords", "Lotte",      &DollMusic},
        {"NurseWords","Nachtwache", &NurseMusic},
        {"LastWords", "Brief",      &LetterMusic},
        {"BookWords", "Vess",       &BookMusic}
    };
    for (const auto& Message:Messages)
    {
        if (!Message.Audio->Loaded || Played.Contains(Message.Cue) || !LookingAtWords(PC,Point(Message.Tag))) continue;
        if (FocusedMessage!=Message.Tag)
        {
            FocusedMessage=Message.Tag;
            FocusStarted=Time;
        }
        // Ignore quick glances past a sign. Leave the start of the piano audible.
        if (Time-FocusStarted>=FMath::Min(MusicLeadTime,ReadTime*.5))
        {
            PlayCue(Message.Cue,*Message.Audio,.11f);
            FocusedMessage=NAME_None;
        }
        return;
    }
    FocusedMessage=NAME_None;
}

void AVessStory::Listen()
{
    if (bEpilogue || Phase>=EVessStage::Fire) return;
    const double T=GetWorld()->GetTimeSeconds();
    if (T<NextListen || T<RevealUntil) return;
    NextListen=T+.08;
    auto* PC=GetWorld()->GetFirstPlayerController();
    APawn* P=PC ? PC->GetPawn() : nullptr;
    if (!P || P->ActorHasTag("WardObserver") || !PC->IsLocalController()) return;
    const FVector Here=P->GetActorLocation();
    if (Phase==EVessStage::Lift && Lift.IsValid())
    {
        const ELiftStep Step=Lift->Phase();
        const bool Riding=(Step==ELiftStep::Closing || Step==ELiftStep::Rush) &&
            FVector::DistSquared(Here,Lift->GetActorLocation())<FMath::Square(510.);
        if (Riding && !bInCab) PlayCue("Fahrt",RideMusic,.12f);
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
        PlayCue("Jagd",HuntMusic,.85f);
        NextHunt=T+HuntInterval;
    }
    if (!Threat && bHunted && CurrentCue=="Jagd") FadeScore(2.15f);
    bHunted=Threat;
    if (Phase==EVessStage::Tremor) FocusedMessage=NAME_None;
    else ScoreReading(PC,T);
}
