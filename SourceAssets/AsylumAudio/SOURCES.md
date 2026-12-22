# Aufnahmequellen

Alle hier benutzten Aufnahmen sind auf Freesound als [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) gekennzeichnet. Die WAV-Dateien im Projekt wurden aus den öffentlichen HQ-MP3s geschnitten. Sie enthalten keine generierten Töne. Die Quelldateien für den erneuten Schnitt tragen die jeweilige Freesound-ID als Dateinamen.

| Im Spiel | Aufnahme | Quelle | HQ-MP3 |
| --- | --- | --- | --- |
| Türfalle und Türschluss | Alte Holztür im Flur | [kyles](https://freesound.org/people/kyles/sounds/629903/) | [629903.mp3](https://cdn.freesound.org/previews/629/629903_612689-hq.mp3) |
| Türangeln | Short creaks | [HowardV](https://freesound.org/people/HowardV/sounds/393800/) | [393800.mp3](https://cdn.freesound.org/previews/393/393800_1654262-hq.mp3) |
| Spind auf und zu | Metal locker | [Garuda1982](https://freesound.org/people/Garuda1982/sounds/522043/) | [522043.mp3](https://cdn.freesound.org/previews/522/522043_2061858-hq.mp3) |
| Wandschalter und Generator aus | Light Switch On Off | [qubodup](https://freesound.org/people/qubodup/sounds/183994/) | [183994.mp3](https://cdn.freesound.org/previews/183/183994_71257-hq.mp3) |
| Taschenlampe | Small Flashlight Click 02 | [Rudmer_Rotteveel](https://freesound.org/people/Rudmer_Rotteveel/sounds/457463/) | [457463.mp3](https://cdn.freesound.org/previews/457/457463_4921277-hq.mp3) |
| Generatorstart | Kaltstart eines Dieselmotors | [Mihacappy](https://freesound.org/people/Mihacappy/sounds/845320/) | [845320.mp3](https://cdn.freesound.org/previews/845/845320_10594370-hq.mp3) |
| Papierakte | Page turned | [Beussa](https://freesound.org/people/Beussa/sounds/749880/) | [749880.mp3](https://cdn.freesound.org/previews/749/749880_6525386-hq.mp3) |
| Geist und Wandinschrift | Frightened Breathing | [nickrave](https://freesound.org/people/nickrave/sounds/112557/) | [112557.mp3](https://cdn.freesound.org/previews/112/112557_591423-hq.mp3) |
| Rückkehr zur Aufnahme | Kirchenglocke in Deutschland | [Aeonemi](https://freesound.org/people/Aeonemi/sounds/180329/) | [180329.mp3](https://cdn.freesound.org/previews/180/180329_3356065-hq.mp3) |
| Befreiung und Außenhof | Blackbird at dawn | [CoolSonicAudio](https://freesound.org/people/CoolSonicAudio/sounds/730235/) | [730235.mp3](https://cdn.freesound.org/previews/730/730235_10944929-hq.mp3) |

## Schnitt und Import

Die Schnittzeiten, Pegel und Überblendungen stehen in `Scripts/AssetBuild/create_asylum_audio.py`. Das Skript benötigt Python sowie FFmpeg im Suchpfad oder das Python-Paket `imageio-ffmpeg`. Beim erneuten Schneiden das Verzeichnis mit den zehn MP3-Dateien als Argument übergeben. Nach dem Schnitt die WAV-Dateien mit dem Unreal-Python-Skript `Scripts/AssetBuild/import_story_audio.py` importieren. Beide Schritte entfallen beim normalen Spielen.
