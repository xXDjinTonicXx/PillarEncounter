# Blueprints der Rotunde

Unter **Content → Horror → Rotunde → Blueprints** den Blueprint öffnen und **Klassenstandardwerte** wählen. Änderungen **kompilieren**, **speichern** und Play neu starten. Diese fünf Blueprints startet das Spiel automatisch.

| Blueprint | Einstellungen |
|---|---|
| BP_Spieler | Ergänzt `BP_FlatCharacter` (PC) oder `BP_XRPawn_Coop` (VR). **Rotunde** enthält Lampe, Nachtsicht, [Batterien](Batterien.md), Bewegung und Schritte. |
| BP_CameraPawn | **Rotunde → Leitstelle** für Startkamera und Infrarotlicht. **Anzeige** für Monitorfarbe und Umschaltzeit. Q/E, ←/→ und Mausrad sind im **Event Graph** verdrahtet. |
| BP_Geschichte | **Rotunde** für Beben, Lesen, [Musik](Musik.md) und Geräusche. **Brand → Fluchtzeit** setzt das Zeitlimit. **Neustart** regelt Position und Schwarzblende. |
| BP_Interaktion | **Interaktion** für Türen, Licht, Schrank, Generator, Modelle und Ton. |
| BP_Aufzug | **Aufzug → Ablauf** für Türen, Fahrt und Weg bis zur Rückkehr. Fahrgeräusche unter **Ton**. |

**Eigene Effekte** im **Event Graph** an die beschrifteten Knoten anschließen. Zum Beispiel in BP_CameraPawn vom weißen Ausgang **Kamerabild gewechselt** zu **Play Sound 2D** ziehen und einen Klickton wählen.

Die Grundlogik läuft in C++. [Spielstart](../Source/PillarEncounter/WardLayout.cpp) · [Leitstelle](../Source/PillarEncounter/WardMonitor.cpp) · [Kamerawechsel](../Source/PillarEncounter/WardCameraPawn.cpp) · [Funk](../Source/PillarEncounter/WardRadio.cpp) · [Spielfigur](../Source/PillarEncounter/WardPlayer.cpp) · [Geschichte](../Source/PillarEncounter/VessStory.cpp) · [Türen und Schalter](../Source/PillarEncounter/WardProp.cpp) · [Aufzug](../Source/PillarEncounter/WardLift.cpp)

## Direkt im Level

- **Kameras** · BP_Kamerapunkt platzieren und ausrichten. Unter **Details → Rotunde → Leitstelle** eine freie **Kameranummer** (1–99) und **Raumname** eintragen. Für einen eigenen Bildwinkel **Eigenes Sichtfeld** aktivieren und am Bauteil **Vorschau** das Sichtfeld einstellen. Speichern und in [Start-LAN.cmd](../Start-LAN.cmd) mit **4** testen.
- **Feuer** · BP_Brandstelle platzieren. **Details → Rotunde → Brand → Zündzeit** zählt ab dem Anzünden des Buchs. BP_Geschichte multipliziert die Sekunden mit **Verzögerung der Brandherde**. Für Feuer außen **Außenfassade** aktivieren. Zum Bauen **Geschichte → Brand** per Auge ausblenden. [Brandgeräusch](../SourceAssets/Rotunde/Brand/SOURCES.md)
- **Puppe und Schrift** · Unter **Geschichte** verschieben und Tags behalten. Der Lesebereich folgt der Schrift. **Rückgabe Mitte** auf Fußbodenhöhe legt die Rückgabezone fest. X/Y-Skalierung 1 ergibt 392 × 432 cm.
- **Buch und Wald** · Ritualbuch, Flammen, Licht und Asche gemeinsam verschieben. Unter **Geschichte → Vorplatz** Boden, Reifenspuren und Geröll zusammen bewegen. [Wald in Blender](../SourceAssets/Rotunde/Waldweg.blend)
- [Geister](Geister.md) und [Akkus](Batterien.md) haben eigene Anleitungen.

## Ablauf zum Testen · Spoiler

1. **EG** · Nachricht in Zelle 21 lesen. Mit F oder Trigger die Puppe von der mittleren Werkbank im Hausmeisterraum nehmen. Durch die offene Zellentür zielen und erneut drücken. Nach dem Beben öffnet sich das Gitter.
2. **1. OG** · Schrift im Schwesternzimmer lesen. Nur vom OG führt die Westtreppe in den Keller. Generator starten, oben den Brief in Zelle 27 lesen und in den Aufzug steigen. Beim Aussteigen in der Stadt wird es kurz schwarz. Ihr seid wieder am Haupteingang.
3. **Dr. Vess** · Buch im Büro anzünden und innerhalb von 55 Sekunden durchs Haupttor fliehen. Wer zu spät kommt, startet wieder im Büro. Auf dem Waldweg könnt ihr euch zur brennenden Klinik umdrehen.

## Eigene Texte und Modelle

- **Schrift** in [Botschaften.json](../SourceAssets/Rotunde/Botschaften.json) ändern. Großbuchstaben A bis Z, Umlaute als AE, OE, UE. Im Projektordner `blender -b --factory-startup -P Scripts/AssetBuild/vess_models.py -- --writing` ausführen. In Unreal am geänderten `SM_Spur_*` Rechtsklick → **Reimport**.
- **Modelle** in [Klinik.blend](../SourceAssets/Rotunde/Klinik.blend) einzeln einblenden. Im Edit Mode mit L über einem Teil die zusammenhängende Geometrie auswählen. Als FBX mit **Selected Objects** und Achsen −Y/Z exportieren, in Unreal importieren und im Actor das Static Mesh tauschen.
