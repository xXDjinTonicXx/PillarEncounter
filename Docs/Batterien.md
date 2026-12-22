# Batterien in der Rotunde

**Platzieren** · Unter **Content → Horror → Rotunde → Blueprints** den passenden Akku ins Level ziehen. **BP_Akku_Lampe** ist orange, **BP_Akku_Kamera** türkis. Weitere Funde mit Strg+W duplizieren.

**Einstellen** · **BP_Spieler → Klassenstandardwerte → Rotunde → Batterien** öffnen. Die Laufzeit je Gerät in Sekunden eintragen. 0 übernimmt die Werte der Karte (Lampe 150 s, Kamera 90 s). Hier lassen sich auch Aufnahmeradius, Hinweisdauer, VR-Vibration und rotes Notlicht anpassen. Kompilieren und speichern.

**Testen** · Einen Akku aus höchstens 1,15 m ansehen oder in VR darauf zeigen.

- **F / Trigger** nimmt eine Reserve mit. Pro Gerät passt eine Reserve ins Inventar.
- **R / X oder Griff** setzt den Fund direkt ein. Bei vollem Akku bleibt er liegen.
- **R / X** ohne anvisierten Fund setzt die Reserve ein. Vorher mit **L / B** die Lampe oder **N / Y** die Kamera wählen.

Nur das aktive Gerät verbraucht Strom. Im Schrank pausiert der Verbrauch. Eigene Effekte im Event Graph von BP_Spieler an **Akku aufgenommen oder eingesetzt** oder **Akku leer** anschließen.
