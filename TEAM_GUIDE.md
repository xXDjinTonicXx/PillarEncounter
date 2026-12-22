# Rotunde · Kurzguide

**Voraussetzungen** · UE 5.8 mit Meta XR (OculusXR), Visual Studio C++ Build Tools, Windows SDK. Im Projektordner `git lfs pull` ausführen.

**Start** · [Rotunde-Editor.cmd](Rotunde-Editor.cmd) baut und öffnet **L_XR_Rotunde_EG** mit allen Etagen.

**Umbauen** · Play beenden. Im Outliner auswählen. W/E/R verschieben, drehen, skalieren · Strg+W duplizieren · Alt+3 hell · Alt+4 Spiellicht.

**Content → Horror → Rotunde → Blueprints** · Kamerapunkte, Brandstellen und Akkus ins Level ziehen. Globale Werte unter **Klassenstandardwerte** ändern. Effekte im **Event Graph** an beschriftete Knoten anschließen. Kompilieren und speichern.

**Spielen** · F/Trigger benutzen · R/X Akku wechseln · L Lampe · N Nachtsicht.

**Kameras testen** · [Start-LAN.cmd](Start-LAN.cmd) → **4** startet die Vorschau ohne zweiten PC. Q/E, ←/→ oder Mausrad wechseln Kameras.

**LAN** · Gleichen Stand auf beiden PCs bauen. In Start-LAN.cmd wählt der Host **1** (PC) oder **2** (VR). Sobald die Klinik geladen ist, am zweiten PC **3** wählen und die Host-IPv4 eingeben. Für Funk V oder rechten VR-Stick gedrückt halten.

[Blueprints und Ablauf](Docs/Geschichte.md) · [Musik](Docs/Musik.md) · [Geister](Docs/Geister.md) · [Batterien](Docs/Batterien.md) · [Ausstattung](Docs/Ausstattung.md)

[EG](Docs/Rotunde_EG.svg) · [OG](Docs/Rotunde_OG.svg) · [Keller](Docs/Rotunde_KG.svg) · [Quellen](SourceAssets/Rotunde/CREDITS.md)
