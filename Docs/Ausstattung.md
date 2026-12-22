# Klinik einrichten

- Im Outliner **Rotunde EG / OG / KG → Ausstattung** öffnen und den Raum wählen. Bei Aushängen die Schrift mitnehmen, beim Gepäckwagen die Koffer.
- In **Inhalt → Horror → Rotunde** nach `SM_Klinik_` suchen. Jedes der 20 Modelle lässt sich einzeln platzieren. Die Banner hängen am oberen Stab, Sehtafel und Diensttafel sitzen mittig an der Wand.
- Mit **W / E / R** verschieben, drehen oder skalieren. Türschwenkbereiche, Fundstücke und Schriftzüge frei halten. **Strg+S** speichert. Ein kompletter Skript-Neubau der Map überschreibt manuelle Änderungen.

## Quellen

[Buffalo State Hospital](https://www.desolatemetropolis.com/architecture-and-abandoned/hospitals/asylums/buffalo-state-hospital/buffalo-state-hospital-september-2023/) und [Rundgang durch die Flure](https://www.thenotsoinnocentsabroad.com/blog/mayhem-madness-and-mystery-at-the-abandoned-buffalo-state-asylum) dienten als Bildreferenzen. Die Fotos bleiben bei den Urhebern.

[Metal Trash Can](https://polyhaven.com/a/metal_trash_can) von GurJas Studios und [Metal Jerrycan Green](https://polyhaven.com/a/metal_jerrycan_green) von Ulan Cabanilla stehen bei Poly Haven unter [CC0](https://polyhaven.com/license). Originale, 1K-Texturen und FBX liegen in `SourceAssets/Rotunde/CC0/Klinik`.

Die 18 übrigen Modelle sind Eigenanfertigungen. Die Infusion und die Sehtafel lassen sich in [Sculta](https://github.com/wrong-nebula/sculta/releases/tag/v0.4.7) unter `SourceAssets/Rotunde/Sculta` ändern. Für den FBX-Export mit Blender 5 im Projektordner ausführen.

```powershell
foreach ($teil in 'Infusion','Sehtest') {
    sculta eval --strict --scene --out "$env:TEMP/$teil.glb" "SourceAssets/Rotunde/Sculta/$teil.sculta"
}
blender -b --factory-startup --python-exit-code 1 -P Scripts/AssetBuild/rotunde_dressing_models.py -- "$env:TEMP"
```

Danach nur die geänderten FBX in Unreal reimportieren.
