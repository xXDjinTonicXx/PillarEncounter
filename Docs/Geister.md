# Geister in der Rotunde

- **Stoff, Haut und Haare** unter `Content/Horror/Ghosts/Patient` ändern. In `MI_Patient_*` regeln **Farbe**, **Webstruktur**, **Rauheit** und **Glanz** das Material. Für eine eigene Variante das Material duplizieren und im passenden Slot von `SK_Wraith` oder `SK_Mourner` einsetzen.
- **Häufigkeit** unter **Rotunde EG → Geschichte → Begegnungen → Geist · Verhalten → Details → Rotunde** einstellen. **First Seconds** setzt den ersten Versuch nach 18–33 s, **Quiet Seconds** die Pause nach dem Verschwinden auf 31–55 s (X = Minimum, Y = Maximum). Fehlt ein freier Platz, prüft das Spiel nach 2,5 s erneut.
- **Verfolgung** am selben Actor anpassen. **Warning Seconds** gibt 1,8 s Vorwarnung. **Wraith Speed** und **Mourner Speed** bestimmen das Spitzentempo (552 und 505 cm/s, Sprint 580 cm/s). **Reach Strength** steuert den Griff und **Cloth Strength** das Nachschwingen.
- **Modell** in `SourceAssets/Ghosts/SK_*.blend` mit Blender 5 öffnen. Die Materialvorschau zeigt die Texturen, solange beide PNGs neben der Datei liegen. Im Pose Mode die Arme, Finger, Haare und den Saum testen. Beim FBX-Export Mesh und Armature auswählen, Achsen −Y/Z, **Add Leaf Bones** und **Bake Animation** aus. Die Knochennamen behalten und das passende Skeletal Mesh in Unreal reimportieren.
- **Animation** läuft direkt auf 29 Knochen. Kopf, Hände und Stoff in [WardGhostMotion.cpp](../Source/PillarEncounter/WardGhostMotion.cpp) feinabstimmen. Der Geist kommt bevorzugt hinter einer offenen Tür oder Ecke hervor. Sonst nähert er sich von hinten. Beide Varianten prüfen die Sicht vor dem Erscheinen. Zum Entkommen sprinten oder in einem Spind verstecken.

- **Geräusche** unter `Horror → Rotunde → Audio → S_Naehe01` und `S_Naehe02` tauschen. Für die Ortung Mono verwenden. [Aufnahmen und Quellen](../SourceAssets/Rotunde/Spuk/SOURCES.md)

Die Erzeugungsskripte `ward_ghosts.py` und `import_ward_ghosts.py` überschreiben die jeweiligen Quelldateien und Materialparameter. Manuelle Varianten vor dem erneuten Erzeugen separat sichern.
