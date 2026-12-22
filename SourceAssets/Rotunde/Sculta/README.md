# Dr. Vess’ Wecker

`Wecker.sculta` enthält alle Bauteile in cm. Die Zeiger stehen auf 02:17. Die Winkel der Teile `hour` und `minute` ändern die Uhrzeit.

Den Wecker im Projektordner mit [Sculta 0.4.7](https://github.com/wrong-nebula/sculta/releases/tag/v0.4.7) (GPL-3.0-or-later, separat) und Blender 5 neu erzeugen.

```powershell
sculta eval --strict --scene --out "$env:TEMP/Wecker.glb" SourceAssets/Rotunde/Sculta/Wecker.sculta
blender -b --factory-startup --python-exit-code 1 -P Scripts/AssetBuild/rotunde_wecker.py -- "$env:TEMP/Wecker.glb"
```

Danach `SM_Vess_Wecker.fbx` in Unreal reimportieren. Das Zifferblatt zeigt nach −Y.
