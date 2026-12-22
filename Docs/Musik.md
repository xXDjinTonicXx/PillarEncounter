# Musik und Schritte

**BP_Geschichte → Klassenstandardwerte → Rotunde → Musik** · Einsatz aufklappen, unter **Aufnahme** eine Sound Wave oder einen Sound Cue wählen und die **Lautstärke** einstellen. Ein leeres Feld bleibt stumm. Die Stücke liegen unter **Horror → Rotunde → Audio → Musik**. Looping für Musik ausschalten, kompilieren und speichern.

Jede Nachricht löst ihre Musik pro Spieler einmal aus. Standardmäßig 0,32 s direkt hinsehen, höchstens 4,75 m entfernt. Für den Fortschritt im Schwesternzimmer und in Zelle 27 rund eine Sekunde lesen. Beides lässt sich unter **Rotunde → Lesen** ändern.

| Feld | Einsatz |
|---|---|
| HELP US | Hilferuf am Eingang |
| Lotte | Klavier beim Puppenwunsch |
| Nachtwache | Hilferuf im Schwesternzimmer |
| Brief | Streicher beim Liebesbrief in Zelle 27 |
| Verfolgung | Ein Geist jagt in der Nähe |
| Aufzugfahrt | Die Türen schließen sich vor der Fahrt |
| Rückkehr | Von der Stadt zurück zum Eingang |
| Dr. Vess | Bodenschrift über das Buch |
| Heimweg | Haupttor nach dem Brand durchquert |

**Mischen** · Unter **Musik** die Gesamtlautstärke und die Pause zwischen Jagdmusiken einstellen. Unter **Geräusche** etwa Beben oder Flüstern ersetzen. Für **Gebäudebrand** eine Aufnahme mit aktivierter Schleife wählen. **Neuer Versuch** bleibt standardmäßig stumm.

**Schritte** · In **BP_Spieler → Klassenstandardwerte → Rotunde → Schritte** Schrittlänge und Lautstärke für Gehen und Sprint einstellen. **Eigene Schrittgeräusche** nimmt drei Paare auf, jeweils links und rechts. Leere Plätze verwenden `S_Step01…06`. Für eigene Effekte den Knoten **Schritt gesetzt** im Event Graph nutzen. [CC0-Aufnahmen](../SourceAssets/Rotunde/Schritte/SOURCES.md)

**Eigene Noten** im [Musikskript](../Scripts/AssetBuild/rotunde_musik.py) ändern. Mit Python und `numpy scipy soundfile pyloudnorm` im Projektordner etwa `python Scripts/AssetBuild/rotunde_musik.py lotte` aufrufen. Das überschreibt nur `S_Lotte.wav`. Anschließend diese Datei in Unreal reimportieren.

[WAVs](../SourceAssets/Rotunde/Musik) · [Klavier](../SourceAssets/Rotunde/Musik/Piano/QUELLEN.md) · [Streicher](../SourceAssets/Rotunde/Musik/Streicher/CREDITS.md)
