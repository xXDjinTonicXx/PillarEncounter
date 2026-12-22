#include "RotundeBlueprintsCommandlet.h"

#if WITH_EDITOR
#include "AsylumGhost.h"
#include "VessStory.h"
#include "WardCameraPawn.h"
#include "WardInteraction.h"
#include "WardLift.h"
#include "WardPlaceables.h"
#include "EdGraph/EdGraph.h"
#include "EdGraphNode_Comment.h"
#include "EdGraphSchema_K2.h"
#include "Engine/Blueprint.h"
#include "Engine/BlueprintGeneratedClass.h"
#include "K2Node_CallFunction.h"
#include "K2Node_Event.h"
#include "K2Node_IfThenElse.h"
#include "K2Node_InputKey.h"
#include "K2Node_SwitchEnum.h"
#include "Kismet2/BlueprintEditorUtils.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "Misc/PackageName.h"
#include "UObject/SavePackage.h"

namespace RotundeEditor
{
    // Only touched when seeding an empty package, never when loading a level.
    struct FGraph
    {
        UEdGraph* G;
        UClass* Parent;
        bool Valid=true;

        template<class T, class Init>
        T* Add(int X, int Y, Init Setup)
        {
            FGraphNodeCreator<T> Creator(*G);
            auto* Node=Creator.CreateNode(false);
            Node->NodePosX=X;
            Node->NodePosY=Y;
            Setup(Node);
            Creator.Finalize();
            return Node;
        }

        void Link(UEdGraphPin* Output, UEdGraphPin* Input)
        {
            if (!Output || !Input || !G->GetSchema()->TryCreateConnection(Output,Input))
            {
                UE_LOG(LogTemp,Error,TEXT("Rotunde: missing graph link in %s"),*Parent->GetName());
                Valid=false;
            }
        }

        void Note(const TCHAR* Title,int X,int Y,int Width,int Height,bool Accent=false)
        {
            auto* Box=Add<UEdGraphNode_Comment>(X,Y,[](auto*){});
            Box->NodeComment=Title;
            Box->CommentColor=Accent ? FLinearColor(.24f,.105f,.055f) : FLinearColor(.035f,.16f,.165f);
            Box->NodeWidth=Width;
            Box->NodeHeight=Height;
            Box->FontSize=18;
            Box->bCommentBubbleVisible=false;
        }

        void Key(FKey Input,FName Function,int X,int Y)
        {
            auto* Button=Add<UK2Node_InputKey>(X,Y,[&](auto* N){ N->InputKey=Input; });
            auto* Call=Add<UK2Node_CallFunction>(X+320,Y,[&](auto* N)
            {
                N->SetFromFunction(Parent->FindFunctionByName(Function));
            });
            Link(Button->GetPressedPin(),Call->FindPin(UEdGraphSchema_K2::PN_Execute));
        }

        void Event(FName Name, const TCHAR* Title, int Y, FName Param=NAME_None, UEnum* Enum=nullptr)
        {
            auto* Start=Add<UK2Node_Event>(0,Y,[&](auto* N)
            {
                N->EventReference.SetExternalMember(Name,Parent);
                N->bOverrideFunction=true;
            });
            const int Height=Enum ? 248+Enum->NumEnums()*32 : 240;
            Note(Title,-48,Y-80,1010,Height,Param.IsNone());
            if (Param.IsNone()) return;
            UEdGraphNode* Next=nullptr;
            if (Enum)
                Next=Add<UK2Node_SwitchEnum>(456,Y,[&](auto* N){ N->SetEnum(Enum); });
            else
                Next=Add<UK2Node_IfThenElse>(456,Y,[](auto*){});
            Link(Start->FindPin(UEdGraphSchema_K2::PN_Then),Next->FindPin(UEdGraphSchema_K2::PN_Execute));
            UEdGraphPin* Value=nullptr;
            for (auto* Pin:Next->Pins)
            {
                if (Pin->Direction==EGPD_Input && !Pin->bHidden && Pin->PinType.PinCategory!=UEdGraphSchema_K2::PC_Exec)
                {
                    Value=Pin;
                    break;
                }
            }
            Link(Start->FindPin(Param),Value);
        }

        void Populate(const TCHAR* Description)
        {
            while (G->Nodes.Num()) G->RemoveNode(G->Nodes.Last());
            if (Parent==AWardCameraPawn::StaticClass())
            {
                Note(TEXT("01   Zurück   •   Taste anklicken und in Details ändern"),-48,-80,704,660);
                Note(TEXT("02   Weiter   •   Tastenhinweis in Klassenstandardwerte anpassen"),720,-80,736,660);
                Key(EKeys::Q,"PreviousCamera",0,0);
                Key(EKeys::Left,"PreviousCamera",0,192);
                Key(EKeys::MouseScrollDown,"PreviousCamera",0,384);
                Key(EKeys::E,"NextCamera",768,0);
                Key(EKeys::Right,"NextCamera",768,192);
                Key(EKeys::MouseScrollUp,"NextCamera",768,384);
                Event("OnChannelChanged",TEXT("03   Optional   •   Hier z. B. einen Ton beim Bildwechsel anschließen"),704);
            }
            else if (Parent==AVessStory::StaticClass())
            {
                Event("OnStageChanged",TEXT("Die Geschichte läuft automatisch. Zusätzliche Effekte rechts an die Phase anschließen."),0,"NewStage",StaticEnum<EVessStage>());
                Event("OnEscapeRetried",TEXT("Neuer Fluchtversuch   •   Attempt zählt die Wiederholungen"),672);
            }
            else if (Parent==AWardLift::StaticClass())
            {
                Event("OnLiftPhaseChanged",TEXT("Aufzug   •   Hier zusätzliche Effekte zum Türöffnen, zur Fahrt oder zur Ankunft anschließen"),0,"NewPhase",StaticEnum<ELiftStep>());
                Event("OnPassengerReturned",TEXT("Zurück in der Klinik   •   Passenger ist die zurückgekehrte Spielfigur"),608);
            }
            else if (Parent==AWardProp::StaticClass())
            {
                Event("OnWardUse",TEXT("Benutzung   •   Effekt rechts an den passenden Objekttyp anschließen"),0,"ObjectType",StaticEnum<EWardProp>());
                Event("OnWardPower",TEXT("Strom   •   True = eingeschaltet, False = ausgeschaltet"),608,"bPowered");
            }
            else if (Parent==AAsylumGhost::StaticClass())
            {
                Event("OnGhostPresenceChanged",TEXT("Sichtbarkeit   •   True = erscheint, False = verschwindet"),0,"bVisible");
                Event("OnGhostHuntChanged",TEXT("Verfolgung   •   True = beginnt, False = endet"),304,"bChasing");
                Event("OnGhostCaught",TEXT("Gefangen   •   Hier einen zusätzlichen Effekt für die erwischte Figur anschließen"),608);
            }
            else if (Parent==AWardPlayer::StaticClass())
            {
                Event("OnWardBatteryUsed",TEXT("Akku   •   True = eingesetzt, False = mitgenommen"),0,"bSwap");
                Event("OnWardBatteryEmpty",TEXT("Akku leer   •   True = Kamera, False = Taschenlampe"),304,"bCamera");
                Event("OnWardStep",TEXT("Schritt   •   Zusätzliche Effekte nach Fuß und Geschwindigkeit steuern"),608);
            }
            else if (Parent==AWardBlaze::StaticClass())
                Event("OnIgnited",TEXT("Flammen   •   Zündzeit am Objekt einstellen. Hier weitere Effekte anschließen."),0);
            else Note(Description,0,0,1120,128);
        }
    };

    static bool Seed(UClass* Parent,const TCHAR* Name,const TCHAR* Description)
    {
        const FString Path=FString(TEXT("/Game/Horror/Rotunde/Blueprints/"))+Name;
        if (FPackageName::DoesPackageExist(Path))
        {
            UE_LOG(LogTemp,Display,TEXT("Rotunde: keeping %s"),Name);
            return true;
        }
        UPackage* Package=CreatePackage(*Path);
        auto* BP=FKismetEditorUtilities::CreateBlueprint(Parent,Package,FName(Name),BPTYPE_Normal,
            UBlueprint::StaticClass(),UBlueprintGeneratedClass::StaticClass(),TEXT("Rotunde"));
        if (!BP || BP->UbergraphPages.IsEmpty()) return false;
        BP->BlueprintDescription=Description;
        FGraph Graph{BP->UbergraphPages[0],Parent};
        Graph.Populate(Description);
        if (!Graph.Valid) return false;
        FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
        FKismetEditorUtilities::CompileBlueprint(BP);
        if (BP->Status==BS_Error) return false;
        const FString Filename=FPackageName::LongPackageNameToFilename(Path,FPackageName::GetAssetPackageExtension());
        IFileManager::Get().MakeDirectory(*FPaths::GetPath(Filename),true);
        FSavePackageArgs Save;
        Save.TopLevelFlags=RF_Public|RF_Standalone;
        if (!UPackage::SavePackage(Package,BP,*Filename,Save)) return false;
        UE_LOG(LogTemp,Display,TEXT("Rotunde: created %s"),Name);
        return true;
    }
}
#endif

URotundeBlueprintsCommandlet::URotundeBlueprintsCommandlet()
{
    IsClient=false;
    IsServer=false;
    IsEditor=true;
    LogToConsole=true;
    ShowErrorCount=true;
}

int32 URotundeBlueprintsCommandlet::Main(const FString& Params)
{
#if WITH_EDITOR
    using RotundeEditor::Seed;
    bool Ok=Seed(AWardCameraPawn::StaticClass(),TEXT("BP_CameraPawn"),TEXT("Spieler 2 im LAN. Tasten im Event Graph, Anzeige und Startkamera in den Klassenstandardwerten."));
    Ok&=Seed(AWardCameraPoint::StaticClass(),TEXT("BP_Kamerapunkt"),TEXT("Im Level ausrichten. Unter Leitstelle eine freie Kameranummer und den Raumnamen eintragen."));
    Ok&=Seed(AWardPlayer::StaticClass(),TEXT("BP_Spieler"),TEXT("Automatisch pro Spieler. Licht, Hände, Schritte und Akkus in den Klassenstandardwerten einstellen."));
    Ok&=Seed(AVessStory::StaticClass(),TEXT("BP_Geschichte"),TEXT("Automatischer Ablauf. Zeiten, Musik und Flucht in den Klassenstandardwerten einstellen."));
    Ok&=Seed(AAsylumGhost::StaticClass(),TEXT("BP_Geist"),TEXT("Im Outliner den Geist auswählen. Hier lassen sich Verhalten, Modell und Geräusche ändern."));
    Ok&=Seed(AWardProp::StaticClass(),TEXT("BP_Interaktion"),TEXT("Steuert die interaktiven Objekte der Map. Türwinkel und Geräusche in den Klassenstandardwerten ändern."));
    Ok&=Seed(AWardLift::StaticClass(),TEXT("BP_Aufzug"),TEXT("Steuert die Fahrt und die Rückkehr aus der Stadt. Wird beim Spielstart erzeugt."));
    Ok&=Seed(AWardBlaze::StaticClass(),TEXT("BP_Brandstelle"),TEXT("Ins Level ziehen. Zündzeit und Außenfassade pro Feuer einstellen."));
    Ok&=Seed(AWardTorchPack::StaticClass(),TEXT("BP_Akku_Lampe"),TEXT("Ersatz für die Taschenlampe. Direkt auf eine erreichbare Fläche ziehen. Laufzeit in BP_Spieler einstellen."));
    Ok&=Seed(AWardCameraPack::StaticClass(),TEXT("BP_Akku_Kamera"),TEXT("Ersatz für die Nachtsichtkamera. Direkt auf eine erreichbare Fläche ziehen. Laufzeit in BP_Spieler einstellen."));
    return Ok ? 0 : 1;
#else
    return 1;
#endif
}
