# Ablauf für das Team · Spoiler

1. **EG** · Zelle 21 neben dem Westflügel. Auf die Puppe auf der mittleren Werkbank im Hausmeisterraum zielen, F oder Trigger drücken. Durch die offene Zellentür zielen, erneut drücken. Landet sie dort, hebt sich das Gitter.
2. **1. OG** · Im Schwesternzimmer die Schrift an der Rückwand kurz ansehen. Über die Westtreppe in den Keller, Generator starten. Zurück im 1. OG den Brief in Zelle 27 ansehen. Der Aufzug wartet offen. Beim Aussteigen bringt euch der Aufzug mit Horrormusik zurück zum Haupteingang. Nach 0,5 s Schwarz blendet die Halle 1,5 s lang ein.
3. **Dr. Vess** · Im Büro das Buch im Bannkreis mit F oder Trigger anzünden. Nach dem Brand führt das Haupttor in den Wald. Umdrehen zeigt die Villa. Nach dem Rückblick erscheint „THE END“, ohne Rückblick nach rund 15 s.

## Umbauen

- **Rotunde EG → Geschichte → Vorplatz** enthält die Villa, den Weg, das Licht und den Wald. Teile einzeln im Level verschieben oder in [Vorplatz.blend](../SourceAssets/Rotunde/Vorplatz.blend) bearbeiten. Der Ordner **Torblick** zeigt den Wald durch das Tor, **Waldweg** denselben Ausschnitt draußen. Änderungen am Weg auf beiden Seiten mitnehmen. Die Tags `AfterVess` und `DawnArrival` behalten. [Musik anpassen](Musik.md).

- **Geschichte** im Outliner aufklappen. Puppe und Schriften verschieben, die Tags bleiben dran. Der Auslöser fürs Lesen folgt der Schrift. Die Rückgabezone folgt dem Zielpunkt **Rückgabe Mitte**. X/Y-Skalierung 1 ergibt 392 × 432 cm. Unterboden auf Fußbodenhöhe lassen.
- **Ritualbuch** mit Flammen, Licht und Asche gemeinsam verschieben. Im Editor liegen mehrere Spielzustände übereinander. Über das Auge im Outliner zum Bearbeiten ausblenden. Die Spiellogik steckt in [VessStory.cpp](../Source/PillarEncounter/VessStory.cpp).
- **Flammen** in `M_Flammenlicht` über **Kern**, **Saum** und **Tempo** anpassen. Beim Test der Story mit Play wird das Buch erst in der letzten Phase brennbar.
- **Wortlaut** in [Botschaften.json](../SourceAssets/Rotunde/Botschaften.json) ändern. Großbuchstaben A bis Z, Umlaute als AE, OE, UE. Im Projektordner `blender -b --factory-startup -P Scripts/AssetBuild/vess_models.py -- --writing` ausführen. In Unreal am betroffenen **SM_Spur_** Rechtsklick → Reimport. Die Map bleibt dabei unangetastet.
- **Modelle** in [Klinik.blend](../SourceAssets/Rotunde/Klinik.blend) öffnen. Mit dem Auge im Outliner immer ein Modell einblenden. Im Edit Mode mit L über einem Teil dessen zusammenhängende Geometrie auswählen. Als eigene FBX mit „Selected Objects“ und Achsen −Y/Z exportieren, ins Projekt importieren und im Actor das Static Mesh tauschen.
