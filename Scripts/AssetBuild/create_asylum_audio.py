"""Re-cut the CC0 field recordings listed in SourceAssets/AsylumAudio/SOURCES.md.

Usage: python create_asylum_audio.py PATH_TO_SOURCE_MP3S
Use Freesound's high quality MP3 previews named by sound ID, for example 522043.mp3.
The checked-in PCM WAV files are sufficient to import or play the game offline.
"""
from array import array
from pathlib import Path
import math
import shutil
import subprocess
import sys
import wave

RATE = 44100
OUT = Path(__file__).resolve().parents[2] / "SourceAssets" / "AsylumAudio"
FFMPEG = shutil.which("ffmpeg")
if not FFMPEG:
    from imageio_ffmpeg import get_ffmpeg_exe
    FFMPEG = get_ffmpeg_exe()

# Each layer is a real take. Fields are sound ID, in, out, timeline offset, relative gain.
CUTS = {
    "Hinge": [(629903, .747, 1.38, 0, .66), (393800, 3.272, 4.16, .093, .83)],
    "DoorClose": [(393800, 1.14, 1.56, 0, .34), (629903, 4.18, 5.85, .24, 1.)],
    "Locker": [(522043, .60, 1.091, 0, .7), (522043, 1.31, 2.19, .155, 1.)],
    "LockerClose": [(522043, 5.26, 6.85, 0, 1.)],
    "Switch": [(183994, 1.392, 1.69, 0, 1.)],
    "SwitchOff": [(183994, 3.848, 4.133, 0, 1.)],
    "TorchClick": [(457463, 0, .156, 0, 1.)],
    "Diesel": [(845320, 0, 6.4, 0, 1.)],
    "Trace": [(749880, 0, .674, 0, 1.)],
    "Breath": [(112557, .09, 2.17, 0, 1.)],
    "Whisper": [(112557, 6.81, 10.37, 0, 1.)],
    "Return": [(180329, .224, 5.66, 0, 1.)],
    "Release": [(730235, 2.35, 10.9, 0, 1.)],
}
FADES = {"Diesel": 1.55, "Release": 1.8, "Return": .88, "Whisper": .42, "Breath": .33}


def cut(folder, name, layers):
    mix = [0.] * math.ceil(max(end - start + offset for _, start, end, offset, _ in layers) * RATE)
    for ident, start, end, offset, gain in layers:
        # Remove handling rumble, retaining the low engine and church bell fundamentals.
        hp = 32 if name in ("Diesel", "Return") else 68
        raw = subprocess.check_output([
            FFMPEG, "-v", "error", "-ss", str(start), "-i", str(folder / f"{ident}.mp3"),
            "-t", str(end-start), "-af", f"highpass=f={hp}", "-ac", "1",
            "-ar", str(RATE), "-f", "s16le", "-"
        ])
        take = array("h", raw)
        if sys.byteorder == "big":
            take.byteswap()
        if len(take) < (end-start-.018)*RATE:
            raise ValueError(f"{name} source truncated")
        scale = gain / max(map(abs, take))
        left = round(offset*RATE)
        fade = min(.25*len(take), RATE*.05) if len(layers)>1 else FADES.get(name,.04)*RATE
        attack = (.3 if name=="Release" else .003)*RATE
        for i, sample in enumerate(take[:len(mix)-left]):
            env = min(1., i/attack, (len(take)-i-1)/fade)
            mix[left+i] += sample*scale*env

    # Limit by gain only. Preserve the recorded transients and natural decay.
    rms = math.sqrt(sum(x*x for x in mix)/len(mix))
    target = .089 if name in ("Release","Diesel","Return") else .126
    scale = 32767 * min(.76 / max(map(abs, mix)), target / rms)
    pcm = array("h", (round(x*scale) for x in mix))
    if sys.byteorder=="big":
        pcm.byteswap()
    with wave.open(str(OUT / f"S_{name}.wav"),"wb") as w:
        w.setparams((1,2,RATE,0,"NONE","not compressed"))
        w.writeframes(pcm.tobytes())
    print(name,len(pcm),max(map(abs,pcm)))


if __name__=="__main__":
    folder = Path(sys.argv[1])
    OUT.mkdir(parents=True,exist_ok=True)
    for name,layers in CUTS.items():
        cut(folder,name,layers)
