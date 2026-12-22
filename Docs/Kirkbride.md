# Kirkbride · Story spielen

Öffnet in Unreal [Levels/L_XR_Kirkbride](../Content/Levels/L_XR_Kirkbride.umap) und drückt **Play**. Testet am Eingang **N** für grüne Nachtsicht und **L** für die Taschenlampe. Am Tresen der Aufnahme die Akte anvisieren und **F** drücken. Der Zähler sollte auf **1/3** wechseln.

## Wann brauche ich die Kamera?

Die Kamera ist optional und zeigt im Dunkeln mehr vom Flur als die Taschenlampe. Zum Sammeln von Hinweisen reicht Interagieren. **REC** und Zeitcode simulieren die Aufnahme. Es wird kein Video gespeichert.

| Aktion | PC | VR mit Quest-Controllern |
| --- | --- | --- |
| Nachtsicht ein oder aus | N | Y links |
| Taschenlampe ein oder aus | L | B rechts |
| Tür, Schalter, Generator, Hinweis oder Ausgang benutzen | Anvisieren und F drücken | Nahe am Objekt greifen oder zeigen und Trigger drücken. A rechts für das Blickziel. |
| Im Schrank verstecken oder ihn verlassen | F | Griff drücken |
| Fehlende Hinweise anzeigen | Tab halten | X links halten |

Am PC mit **WASD** bewegen, zum Sprinten **Shift links** halten. Für die Zimmerschalter zuerst den Generator beim Eingang starten. Taschenlampe und Nachtsicht funktionieren auch ohne Strom. In VR lassen sich die Zimmerschalter auch antippen.

Nach **180 Sekunden** ist der Akku leer und die Lampe geht an. Die Kamera lädt bei Nichtgebrauch in 90 Sekunden auf und ist ab 5 % wieder nutzbar. Im Schrank pausiert der Zähler.

## Was passiert am Ausgang?

Der Ausgang am Ende von **Station B** gilt für das ganze Team. Fehlt eine Spur, beginnt dieselbe Phase am Eingang mit 0/3 und ohne Strom. Mit 3/3 verändert sich das Gebäude und ihr startet dort die nächste Phase. Nach gelöster Phase III führt der Ausgang ins Freie. Manche Runden bleiben geisterfrei.

<details>
<summary>Testweg mit allen Fundorten (Spoiler)</summary>

| Phase | Fundorte |
| --- | --- |
| I · Die Akten | Aufnahme, A 02, B 06 |
| II · Die Bindung | C 02, D 06, Saal I im Obergeschoss an der Rückwand |
| III · Die Namen | Erst B 10 und D 10, danach die letzte Seite am OP-Tisch in Saal I |

</details>

## Ein Zimmer in Unreal bearbeiten

1. Im **Outliner** nach `Zimmer A 02` suchen oder **Kirkbride → Station A → Zimmer A 02** aufklappen. Spielmodus vorher beenden.
2. **Zimmer A 02 - Fenstergitter** auswählen und mit **W** verschieben. Mit **Strg+Z** rückgängig machen. Glas, Fensterbank und Wand bleiben dabei stehen. Genauso lassen sich die anderen Bauteile auswählen, drehen, ersetzen und in den Details mit eigenen Materialien versehen.
3. Mit **Play** prüfen, ob der Durchgang frei und der Schalter erreichbar ist. Änderungen der Position und des Materials am ausgewählten Actor betreffen nur diese Stelle. Änderungen am geteilten Static Mesh im Asset-Editor betreffen alle Kopien. Für eine eigene Geometrievariante zuerst das Asset duplizieren und nur dem gewünschten Actor zuweisen.

Die Teile liegen im Content Browser unter `Horror/Kirkbride/Parts`. Im Outliner sind sie nach Station und Baugruppe sortiert. **Trennwand** und **Durchgang** sind eigene Ordner der Station, weil zwei Zimmer dieselbe Wand benutzen. Betten, Beschriftungen, Schränke und die Akten gehören zu separaten Objekten. Der Ordner eines Zimmers bewegt sie nicht automatisch mit.

| Beim Umbau | Was davon abhängt |
| --- | --- |
| **Tuerrahmen** mit `WardRoom` | Der Drehpunkt liegt auf der Türschwelle. Seine Position und Blickrichtung bestimmen beim Start die Tür, den Schalter und die Zimmerleuchte. Beim Verschieben auch den Wandausschnitt und die Zimmernummer anpassen. Den Tag beim Duplizieren nur für neue Türen übernehmen. |
| `WardOpen` und `WardLit` | Bestimmen am Türrahmen den Anfangszustand der Tür und des Lichtschalters. |
| `WardLocker` | Aus diesem Marker wird im Spiel ein Versteck. Den Platz davor freihalten. |
| `WardGrid` und `WardBulb` | Der Generator steuert die markierten Lichtquellen und die Leuchtmaterialien. Die acht Leuchten im Versuchssaal sind einzeln auswählbar. |
| Hinweise, Ausgänge und Geisterrouten | Die Positionen stehen in `ClinicLoop.cpp` und `WardLayout.cpp`. Beim Verlegen eines Flurs auch diese Positionen prüfen. |

**Wenn eine Fläche flackert**, im Outliner abwechselnd die Sichtbarkeit der beiden Bauteile umschalten. Bleibt dieselbe Fläche nach Ausblenden eines Teils stehen, auf einen doppelten Actor oder überlappende Flächen prüfen. Überflüssige Kopien entfernen oder die Kanten bündig aneinander setzen. Anschließend aus zwei Blickwinkeln und mit Nachtsicht testen.

## Wo ändere ich was?

[DefaultEngine.ini](../Config/DefaultEngine.ini) legt Startmap und GameMode fest. Im Content Browser unter `Blueprints` folgt ihr `GM/BP_CoopGameMode` → `Controller/BP_CoopPlayerController` → `Charakter/BP_FlatCharacter` (PC) oder `Pawn/BP_XRPawn_Coop` (VR). Die Bewegungssteuerung liegt unter `Input` und `XRFramework/Input`. Die Klinik prüft ihre Sondertasten direkt in C++.

| Gesuchte Funktion | Einstieg im Quellcode |
| --- | --- |
| Was entsteht erst bei Play? | [WardLayout.cpp](../Source/PillarEncounter/WardLayout.cpp) · `BuildWard` erzeugt interaktive Objekte anhand der Level-Tags und fester Positionen. `AttachPlayers` legt je Controller einen `AWardPlayer` an. |
| PC-Eingaben, Fadenkreuz, Taschenlampe | [WardPlayer.cpp](../Source/PillarEncounter/WardPlayer.cpp) · `Focus` ermittelt das Ziel, `ServerUse` prüft Reichweite und Sicht. `UpdateTorch` steuert die Lampe. Kirkbride blendet die alte `BP_Flashlight` aus. |
| Nachtsicht, REC, Akku | [WardCamera.cpp](../Source/PillarEncounter/WardCamera.cpp) · `AdvanceCamera` verwaltet Zeit und Ladung. `CameraCapacity` steht in [WardInteraction.h](../Source/PillarEncounter/WardInteraction.h). |
| Greifen, Berührung, Controllerstrahl | [WardHands.cpp](../Source/PillarEncounter/WardHands.cpp) · `ProcessHands` führt zur gleichen Serverprüfung wie F. |
| Türen, Licht, Schränke | [WardProp.cpp](../Source/PillarEncounter/WardProp.cpp) · `Use` schaltet Objekte und leitet Story-Aktionen weiter. |
| Hinweise, Phasen, Strom, Musik | [ClinicLoop.cpp](../Source/PillarEncounter/ClinicLoop.cpp) · `Interact` zählt Funde, `CrossThreshold` wechselt die Phase, `BuildChanges` verändert die Map. `Cue` spielt optional `/Game/Horror/Audio/S_Story`. |
| Geister | `SetUpEncounter` in [ClinicLoop.cpp](../Source/PillarEncounter/ClinicLoop.cpp) entscheidet, ob eine Begegnung möglich ist. [AsylumGhost.cpp](../Source/PillarEncounter/AsylumGhost.cpp) steuert Sicht, Verfolgung und Fangen. |

**Akte ändern** – In `ClinicLoop.cpp` unter `Pages` nach `AKTE  17` suchen. Der kurze Text steht auf dem Blatt, der längere erscheint beim Lesen. Verschiebt ihr den Tisch, prüft auch die Weltposition des Hinweises in `Pages`.

## Bauen und prüfen

1. Git LFS, Unreal Engine **5.8**, passendes **Meta XR**-Plugin (`OculusXR`) und [Visual-Studio-Komponenten](.vsconfig) installieren.
2. `git lfs pull` im Projektordner ausführen. Für [PillarEncounter.uproject](PillarEncounter.uproject) die Visual-Studio-Projektdateien erzeugen und **Development Editor · Win64** bauen.
3. Projekt öffnen. Blender und die [Python-Skripte](../Scripts/AssetBuild) braucht ihr nur zum Erstellen und Importieren der Assets.

Für Tests den Editor schließen, PowerShell im Projektordner öffnen und bei Bedarf den Engine-Pfad anpassen. Beide Tests einzeln starten.

```powershell
$ue = 'C:\Program Files\Epic Games\UE_5.8\Engine'
$project = (Resolve-Path .\PillarEncounter.uproject).Path
$editor = Join-Path $ue 'Binaries\Win64\UnrealEditor-Cmd.exe'
& $editor $project -game -NoHMD -NoXR -NoLiveCoding -stdout -WardSmoke
& $editor $project -game -NoHMD -NoXR -NoLiveCoding -stdout -StoryTest
```

[WardSmokeTest.cpp](../Source/PillarEncounter/WardSmokeTest.cpp) prüft Interaktionen und Wege, [StoryTest.cpp](../Source/PillarEncounter/StoryTest.cpp) Kamera und Phasen. Erwartet werden `WardTest DONE failures=0` und `StoryTest DONE failures=0`. VR-Eingaben sind simuliert. Griff und Tasten zusätzlich im Headset prüfen.

## Welche Python-Skripte erzeugen das Gebäude?

**Für normale Änderungen reicht der Unreal-Editor.** Die Python-Skripte laufen nur beim Erstellen oder Importieren der Modelle. Die gespeicherte Map enthält die Bauteile bereits.

| Datei | Aufgabe |
| --- | --- |
| [create_kirkbride.py](../Scripts/AssetBuild/create_kirkbride.py) | Erstellt Zimmer, Flure, Fenster und Empfang in Blender. `m.part(...)` beginnt jeweils ein separat auswählbares Bauteil. |
| [clinic_annex.py](../Scripts/AssetBuild/clinic_annex.py) | Ergänzt Treppenhaus, Versuchssaal, Versorgungsgänge, Tore und Hof. Wird vom Blender-Skript aufgerufen. |
| [kirkbride_parts.py](../Scripts/AssetBuild/kirkbride_parts.py) | Schreibt die einzelnen FBX-Dateien nach [Parts](../SourceAssets/Kirkbride/Parts) und die Positionen nach [Parts.json](../SourceAssets/Kirkbride/Parts.json). |
| [mesh_overlap.py](../Scripts/AssetBuild/mesh_overlap.py) | Prüft mit `--check` innerhalb jedes Modells auf flächig überlappende, gleich ausgerichtete Dreiecke ab 0,05 cm². Die Prüfung umfasst auch verdeckte Flächen. |
| [import_kirkbride.py](../Scripts/AssetBuild/import_kirkbride.py) | Importiert die FBX-Dateien als Unreal Static Meshes mit Materialslots und Kollision. |
| [edit_kirkbride.py](../Scripts/AssetBuild/edit_kirkbride.py) | Teilt einmalig das alte Layout auf. Prüft mit `-CheckKirkbride` den gespeicherten Ausgangsbestand, die Tags und die Lichtzuordnung, ohne zu speichern. |
| [build_kirkbride.py](../Scripts/AssetBuild/build_kirkbride.py) | Erstellt das gesamte Layout neu. **`-RebuildKirkbride` ersetzt auch manuell platzierte Objekte.** Vorher eine getrennte Kopie der Map sichern. |

<details>
<summary>Ein Basismodell mit Blender 5 und UE 5.8 neu erzeugen</summary>

Das Beispiel ersetzt die gemeinsamen Zimmer-Assets. Es behält die Actor-Positionen in der Map bei. Die Bezeichnungen, Drehpunkte und Abmessungen der Teile sollten dabei gleich bleiben. Falls ihr sie verschiebt oder neue Teile hinzufügt, müsst ihr die Platzierung in der Map anpassen. Den Editor vor dem Import schließen. Den folgenden Abschnitt in PowerShell im Projektordner starten.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
$editor = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$project = (Resolve-Path .\PillarEncounter.uproject).Path
$scripts = (Resolve-Path .\Scripts\AssetBuild).Path
& $blender -b --factory-startup --python-exit-code 1 -P "$scripts\create_kirkbride.py" -- --only=SM_Room --check
if ($LASTEXITCODE -ne 0) { throw 'Blender-Export fehlgeschlagen' }
$flags = @('-run=pythonscript','-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities',
    '-unattended','-nullrhi','-NoSound','-nop4','-NoLiveCoding','-NoHMD','-NoXR',
    '-ini:Engine:[ConsoleVariables]:Interchange.FeatureFlags.Import.FBX=False','-stdout')
& $editor $project @flags "-script=$scripts\import_kirkbride.py" -ArchitectureOnly -KirkbrideModel=SM_Room
if ($LASTEXITCODE -ne 0) { throw 'Unreal-Import fehlgeschlagen' }
& $editor $project @flags "-script=$scripts\edit_kirkbride.py" -CheckKirkbride
```

`Overlap SM_Room 0 pairs` ist der erwartete Blender-Befund für das unveränderte Zimmer. Der Level-Check erwartet die ursprüngliche Stückzahl je Baugruppe. Er kann nach beabsichtigtem Löschen oder Duplizieren abweichen. Zum Test einer einzelnen Stelle zusätzlich mit **Play** hineingehen.

</details>
