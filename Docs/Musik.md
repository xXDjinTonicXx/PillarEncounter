# Musik der Rotunde

**In Unreal** unter `Horror → Rotunde → Audio → Musik` ein Stück doppelklicken. Zum Ersetzen Rechtsklick → Reimport With New File. Namen behalten und Looping ausschalten. Die Lautstärke der nächsten Einsätze lässt sich in der Konsole mit `pe.Music 0.6` testen. 0 schaltet sie aus, 1 ist Standard.

Jede der fünf Nachrichten löst ihre Musik pro Spieler einmal aus. Etwa 0,32 Sekunden direkt hinschauen, Abstand höchstens 4,75 m. Für den Fortschritt im Schwesternzimmer und in Zelle 27 weiterhin gut eine Sekunde lesen.

| Stück | Einsatz |
|---|---|
| Hilferuf | Horror bei „HELP US“ am Eingang |
| Lotte | Trauriges Klavier beim Puppenwunsch |
| Nachtwache | Horror beim Hilferuf im Schwesternzimmer |
| Brief | Traurige Streicher beim Liebesbrief in Zelle 27 |
| Jagd | Geist verfolgt jemanden in der Nähe |
| Fahrt | Aufzug schließt und fährt los |
| Rückkehr | Horror beim Zurückversetzen von der Straße in die Eingangshalle |
| Vess | Horror beim Lesen der Bodenschrift über das Buch |
| Heimweg | Haupttor nach dem Brand durchquert |

**Schritte** unter `Horror → Rotunde → Audio → S_Step01…06` austauschen. Ungerade und gerade Nummern wechseln sich ab. [CC0-Aufnahmen](../SourceAssets/Rotunde/Schritte/SOURCES.md) · [Schrittlänge und Lautstärke](../Source/PillarEncounter/WardPlayer.cpp)

[Zeitpunkte und Pegel](../Source/PillarEncounter/VessScore.cpp) · [WAVs](../SourceAssets/Rotunde/Musik) · [Klavier](../SourceAssets/Rotunde/Musik/Piano/QUELLEN.md) · [Streicher](../SourceAssets/Rotunde/Musik/Streicher/CREDITS.md)

**Eigene Noten** im [Musikskript](../Scripts/AssetBuild/rotunde_musik.py) ändern. Mit Python und `numpy scipy soundfile pyloudnorm` im Projektordner etwa `python Scripts/AssetBuild/rotunde_musik.py lotte` aufrufen. Das überschreibt nur `S_Lotte.wav`. Anschließend diese Datei in Unreal reimportieren.
