# Ablauf für das Team · Spoiler

1. **EG** · Zelle 21 neben dem Westflügel. Auf die Puppe auf der mittleren Werkbank im Hausmeisterraum zielen, F oder Trigger drücken. Durch die offene Zellentür zielen, erneut drücken. Landet sie dort, hebt sich das Gitter.
2. **1. OG** · Im Schwesternzimmer die Schrift an der Rückwand kurz ansehen. Über die Westtreppe in den Keller, Generator starten. Zurück im 1. OG den Brief in Zelle 27 ansehen. Der Aufzug wartet offen. Beim Aussteigen bringt euch der Aufzug mit Horrormusik zurück zum Haupteingang. Nach 0,5 s Schwarz blendet die Halle 1,5 s lang ein.
3. **Dr. Vess** · Buch mit F oder Trigger anzünden. Ab jetzt bleiben 55 Sekunden bis zum Haupttor. Zu spät? Ihr startet die Flucht erneut im Büro. Auf dem Waldweg könnt ihr euch zur brennenden Klinik umdrehen. Ohne Rückblick endet das Spiel nach rund 15 Sekunden.

## Umbauen

- **Rotunde EG → Geschichte → Vorplatz** enthält Wald und Außenlicht direkt am echten Tor. Boden, Reifenspuren und Geröll gemeinsam verschieben. Tags `AfterVess` und `DawnGround` behalten. [Wald in Blender](../SourceAssets/Rotunde/Waldweg.blend) · [Musik](Musik.md)

- **Geschichte** im Outliner aufklappen. Puppe und Schriften verschieben, die Tags bleiben dran. Der Auslöser fürs Lesen folgt der Schrift. Die Rückgabezone folgt dem Zielpunkt **Rückgabe Mitte**. X/Y-Skalierung 1 ergibt 392 × 432 cm. Unterboden auf Fußbodenhöhe lassen.
- **Ritualbuch** mit Flammen, Licht und Asche gemeinsam verschieben. Im Editor liegen mehrere Spielzustände übereinander. Über das Auge im Outliner zum Bearbeiten ausblenden. Die Spiellogik steckt in [VessStory.cpp](../Source/PillarEncounter/VessStory.cpp).
- **Geschichte → Brand** pro Etage im Outliner aufklappen. Feuer verschieben, skalieren oder duplizieren. Der Actor-Tag `Delay=4.5` zündet 4,5 Sekunden nach dem Buch. `WardInferno` behalten. Über das Auge ausblenden, um normal am Level zu arbeiten.
- **Flammen** in `M_Klinikbrand` und `M_Flammenlicht` über **Kern**, **Saum** und **Tempo** anpassen. Fluchtzeit unter [EscapeTime](../Source/PillarEncounter/VessStory.h). [Brandgeräusch](../SourceAssets/Rotunde/Brand/SOURCES.md)
- **Wortlaut** in [Botschaften.json](../SourceAssets/Rotunde/Botschaften.json) ändern. Großbuchstaben A bis Z, Umlaute als AE, OE, UE. Im Projektordner `blender -b --factory-startup -P Scripts/AssetBuild/vess_models.py -- --writing` ausführen. In Unreal am betroffenen **SM_Spur_** Rechtsklick → Reimport. Die Map bleibt dabei unangetastet.
- **Modelle** in [Klinik.blend](../SourceAssets/Rotunde/Klinik.blend) öffnen. Mit dem Auge im Outliner immer ein Modell einblenden. Im Edit Mode mit L über einem Teil dessen zusammenhängende Geometrie auswählen. Als eigene FBX mit „Selected Objects“ und Achsen −Y/Z exportieren, ins Projekt importieren und im Actor das Static Mesh tauschen.
