# Batterien in der Rotunde

- **Fund ansehen** oder in VR darauf zeigen, höchstens 1,15 m entfernt. Orange gehört zur Lampe, Türkis zur Kamera. Ohne Tastendruck bleibt der Fund liegen.
- **F / Trigger** nimmt eine Reserve mit. **R / X oder Griff** setzt den Fund direkt ein und schaltet das Gerät ein. Eine Reserve pro Gerät ist möglich. Bei vollem Akku bleibt der Fund liegen, wenn ihr Wechseln drückt.
- **Reserve einsetzen** mit **R / X**, während ihr auf keinen Fund zeigt. Bei Bedarf vorher die Lampe mit **L / B** oder die Kamera mit **N / Y** auswählen. Das geht auch bei leeren Akkus. Beide Geräte leer bedeutet rotes Notlicht.
- Nur das aktive Gerät verbraucht Strom. Im Schrank pausiert der Verbrauch. Jeder Fund zählt pro Teammitglied einzeln.
- **Platzieren** geht im Outliner unter **Rotunde EG / OG / KG → Batterien**. Ein Fundstück mit Strg+W duplizieren und per W verschieben. Die Actor Tags `BatteryTorch` bzw. `BatteryCamera` und die Einstellung **NoCollision** beibehalten.
- **Laufzeiten** lassen sich im Outliner bei **Batteriezeiten → Details → Actor → Tags** ändern. In `TorchSeconds=150` und `CameraSeconds=90` nur die Zahl ersetzen. Nach dem Speichern Play neu starten.
