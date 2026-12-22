# Geister in der Rotunde

Im Outliner unter **Rotunde EG → Geschichte → Begegnungen** den vorhandenen **BP_Geist** auswählen. Er steuert beide Varianten. Ein zweiter Actor ist dafür unnötig.

**Details → Geist → Begegnung** · X setzt das Minimum, Y das Maximum in Sekunden.

| Feld | Standard |
|---|---|
| Erste Begegnung | 18–33 s bis zum ersten Versuch |
| Pause | 31–55 s nach dem Verschwinden |
| Dauer der Begegnung | 18–26 s, bei Sichtverlust auch kürzer |
| Vorsprung | 1,8 s bis der Geist zugreifen kann |
| Jagdtempo Wraith / Mourner | 552 / 505 cm/s, Sprint 580 cm/s |

**Details → Geist → Darstellung** · Armbewegung, Stoff und Haare, Lichtfarbe und Leuchtstärke anpassen. Bei **Patientenmodelle** ist Platz 0 für Wraith, 1 für Mourner. Das Skelett muss passen. Unter **Annäherungsgeräusche** Mono-Aufnahmen für die Ortung einsetzen. Ein Eintrag gilt für beide, eine leere Liste lädt die [Originalaufnahmen](../SourceAssets/Rotunde/Spuk/SOURCES.md).

**BP_Geist → Event Graph** · Eigene Effekte an die vorhandenen Knoten **Geist erschienen oder verschwunden**, **Jagd begonnen oder beendet** oder **Spieler gefangen** anschließen. Diese Ereignisse laufen auf dem Server.

## Eigene Varianten

- **Material** · Unter `Content/Horror/Ghosts/Patient` eine `MI_Patient_*` duplizieren. Farbe, Webstruktur, Rauheit und Glanz ändern und die Kopie am gewünschten Skeletal Mesh einsetzen.
- **Blender** · [SK_Wraith](../SourceAssets/Ghosts/SK_Wraith.blend) oder [SK_Mourner](../SourceAssets/Ghosts/SK_Mourner.blend) in Blender 5 öffnen. Beide PNGs neben der Datei lassen. Im Pose Mode testen und die Knochennamen behalten. Mesh und Armature als FBX exportieren, Achsen −Y/Z, **Add Leaf Bones** und **Bake Animation** aus. Unter eigenem Namen importieren und bei **Patientenmodelle** einsetzen.

Die [Animation](../Source/PillarEncounter/WardGhostMotion.cpp) bewegt 29 Knochen. Eigene Varianten separat sichern, bevor ihr die Erzeugungsskripte erneut ausführt.
