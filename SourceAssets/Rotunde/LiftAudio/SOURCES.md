# Aufzug und Straße

Alle vier Aufnahmen sind bei Freesound mit [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) gekennzeichnet. Die WAV-Dateien basieren auf den öffentlichen HQ-MP3s. Die Zeitangaben beziehen sich auf diese Fassungen.

| SoundWave | Original und Urheber | Quelle und Ausschnitt | Länge |
| --- | --- | --- | --- |
| S_LiftDoor | [Elevator_Door_Ding – T.I.B](https://freesound.org/people/T.I.B/sounds/788698/) | [788698](https://cdn.freesound.org/previews/788/788698_16827643-hq.mp3) · 4,64–6,29 s | 1,08 s |
| S_LiftRide | [Elevator Approaching Motor – maxmaxmaxmaxmaxmaxmax](https://freesound.org/people/maxmaxmaxmaxmaxmaxmax/sounds/439419/) | [439419](https://cdn.freesound.org/previews/439/439419_8080193-hq.mp3) · 17,40–21,89 s | 2,02 s |
| S_LiftDing | [Elevator bell dings closeup nice – kyles](https://freesound.org/people/kyles/sounds/453980/) | [453980](https://cdn.freesound.org/previews/453/453980_612689-hq.mp3) · 23,64–24,84 s | 1,20 s |
| S_City | [City street with traffic and people passing by – joao44](https://freesound.org/people/joao44/sounds/841502/) | [841502](https://cdn.freesound.org/previews/841/841502_10087015-hq.mp3) · 0,12–31,32 s | 30,00 s |

Tür und Fahrt wurden beschleunigt. Die drei Aufzugseffekte sind mono und spielen einmal. Die Straßenaufnahme mit Passanten und Fahrzeugen läuft in Stereo mit einer 1,2 Sekunden langen Kreuzblende. Alle Dateien sind als PCM mit 48 kHz und 16 Bit gespeichert.

`Scripts/AssetBuild/import_lift_audio.py` importiert diese vier SoundWaves nach `/Game/Horror/Rotunde/Audio` und aktiviert die Wiederholung nur für `S_City`.
