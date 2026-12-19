"""Rebuild the mono sound effects from mathematical sources, no samples required."""

from array import array
from math import cos, exp, pi, sin, tanh
from pathlib import Path
from random import Random
import sys
import wave


RATE = 44100
ROOT = Path(__file__).resolve().parents[2] / "SourceAssets" / "AsylumAudio"
TAU = 2.0 * pi


def track(seconds):
    return [0.0] * round(seconds * RATE)


def strike(dst, start, strength, modes, seed):
    """Excite independent, slightly detuned modes with a short contact transient."""
    rng = Random(seed)
    offset = round(start * RATE)
    for hz, amplitude, decay in modes:
        phase = rng.uniform(-0.2, 0.2)
        omega = TAU * hz * rng.uniform(.989, 1.011) / RATE
        end = min(len(dst) - offset, int(decay * 8 * RATE))
        for i in range(end):
            t = i / RATE
            dst[offset + i] += (strength * amplitude * sin(phase + omega * i)
                                * (1 - exp(-t * 6500)) * exp(-t / decay))
    for i in range(min(round(.009 * RATE), len(dst) - offset)):
        dst[offset + i] += .21 * strength * rng.uniform(-1, 1) * exp(-i / 43)


def air(dst, start, duration, level, freq, end_freq, bandwidth, seed, envelope):
    """Time-varying band-pass noise for friction, sibilants and resonant breath."""
    rng = Random(seed)
    offset = round(start * RATE)
    n = round(duration * RATE)
    radius = exp(-pi * bandwidth / RATE)
    norm = (1 - radius * radius) ** .5
    y1 = y2 = 0.0
    for i in range(min(n, len(dst) - offset)):
        u = i / n
        omega = TAU * (freq + (end_freq - freq) * u) / RATE
        y = rng.uniform(-1, 1) + 2 * radius * cos(omega) * y1 - radius * radius * y2
        out = norm * (y - y2) * .5
        y2, y1 = y1, y
        dst[offset + i] += level * envelope(u) * out


def emit(name, samples, peak, room):
    # Uneven early reflections and a diffuse, dark tail. The game positions the mono source.
    for delay, gain in ((.013, .26), (.0237, -.21), (.0401, .17),
                        (.0645, .15), (.092, -.09), (.141, .065)):
        lag = round(delay * RATE)
        feedback = 0.0
        for i in range(lag, len(samples)):
            feedback += .31 * (samples[i - lag] - feedback)
            samples[i] += feedback * gain * room
    # 36 Hz high-pass, gentle saturation and short edge fades prevent playback clicks.
    dc = 0.0
    for i, sample in enumerate(samples):
        dc += (1 - exp(-TAU * 36 / RATE)) * (sample - dc)
        samples[i] = tanh((sample - dc) * 1.3) * min(1., i / 30, (len(samples) - 1 - i) / 650)
    gain = peak * 32767 / max(map(abs, samples))
    pcm = array("h", (round(gain * value) for value in samples))
    if sys.byteorder == "big":
        pcm.byteswap()
    with wave.open(str(ROOT / (name + ".wav")), "wb") as target:
        target.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        target.writeframes(pcm.tobytes())


def hinge():
    buf = track(.72)
    bolt = [(137, .65, .041), (356, .49, .031), (712, .23, .019), (1791, .24, .017)]
    strike(buf, .003, .71, bolt, 27)
    strike(buf, .051, .47, bolt, 26)
    air(buf, .032, .5, .096, 780, 260, 440, 2, lambda u: sin(pi * u) ** .7)
    # Stick-slip friction couples to a second, unstable squeaking mode.
    phase = 0.0
    rng = Random(871)
    rough = 0.0
    for i in range(round(.569 * RATE)):
        t = i / RATE
        u = t / .569
        rough += .031 * (rng.uniform(-1, 1) - rough)
        hz = 169 + 99 * sin(pi * u ** .7) + 10 * sin(47 * t) + 35 * rough
        phase += TAU * hz / RATE
        pulse = .76 + .15 * sin(114 * t) + .09 * sin(195 * t)
        tone = .18 * sin(phase) + .13 * sin(phase * 2.028) + .047 * sin(phase * 4.93)
        buf[round(.057 * RATE) + i] += tone * pulse * sin(pi * u) ** .85
    strike(buf, .576, .29, [(103, .85, .039), (319, .14, .025)], 8)
    emit("S_Hinge", buf, .76, .64)


def switch():
    buf = track(.16)
    spring = [(440, .28, .009), (1535, .5, .0045), (2800, .45, .0038),
              (4478, .26, .003), (6151, .16, .002)]
    strike(buf, .002, .41, spring, 2)
    strike(buf, .021, .89, spring, 4)
    strike(buf, .028, .21, spring, 6)
    air(buf, .012, .032, .13, 4100, 1150, 1450, 3, lambda u: sin(pi * u) ** 2)
    emit("S_Switch", buf, .67, .34)


def locker():
    buf = track(.76)
    panel = [(79, .46, .106), (116, .49, .082), (171, .23, .094), (258, .21, .075),
             (389, .16, .065), (581, .14, .049), (832, .1, .036), (1378, .07, .042)]
    strike(buf, .003, .39, panel, 51)
    air(buf, .022, .264, .135, 1050, 370, 410, 98, lambda u: sin(pi * u))
    strike(buf, .214, .77, panel, 52)
    strike(buf, .242, .31, panel, 56)
    for i in range(5):
        strike(buf, .257 + i * .023, .34 * .68 ** i,
               [(953, .55, .013), (1761, .3, .011), (2301, .31, .009)], 99 + i)
    emit("S_Locker", buf, .73, .66)


def whisper():
    buf = track(2.22)
    # Overlapping unvoiced formants, like two distant breaths moving in opposite directions.
    for start, duration, level, seed, bands in [
        (.015, 1.01, .64, 194, [(475, 820, 175, .38), (1380, 1980, 355, .25),
                                (3350, 5260, 1220, .17)]),
        (.64, 1.42, 1., 657, [(615, 280, 104, .31), (1610, 810, 166, .21),
                              (2870, 2650, 456, .09), (5400, 1840, 1451, .079)]),
        (1.32, .75, .48, 11, [(751, 340, 90, .28), (2160, 1240, 271, .23)])]:
        for i, (f0, f1, bw, amplitude) in enumerate(bands):
            air(buf, start, duration, level * amplitude, f0, f1, bw, seed + i,
                lambda u: sin(pi * u) ** 1.7 * (.87 + .09 * sin(39 * u) + .04 * sin(81 * u)))
    air(buf, .09, 2., .105, 178, 98, 36, 81, lambda u: sin(pi * u) ** 2)
    emit("S_Whisper", buf, .61, 1.2)


def story():
    # Short diegetic cues. The separate S_Story slot is left for the team's music.
    buf=track(3.2)
    for i in range(3):
        strike(buf,.19*i+.01,.5,[(86,.68,.052),(186,.32,.073),(754,.13,.05)],49+i)
    rng=Random(81)
    phase=0.
    for i in range(len(buf)):
        t=i/RATE
        phase+=TAU*(26+min(1,t/1.05)*38+sin(25*t)*.48)/RATE
        buf[i]+=(sin(phase)+.29*sin(phase*2)+.18*sin(phase*3)+.24*rng.uniform(-1,1))*min(1,t*t*2)*min(1,(3.2-t)*.87)*.24
    emit("S_Diesel",buf,.78,.72)
    buf=track(3.7)
    for i,t in enumerate((.01,.26,1.34)):
        strike(buf,t,.62,[(55,.56,.31),(130,.45,.17),(431,.27,.11),(1830,.11,.08)],55+i)
    air(buf,.45,2.7,.12,430,1210,91,92,lambda u:sin(pi*u)**2)
    emit("S_Trace",buf,.67,1.3)
    buf=track(3.4)
    air(buf,.02,1.99,.23,1640,65,215,612,lambda u:sin(u*pi)**1.4)
    strike(buf,.15,.96,[(44,.8,.86),(89,.68,.44),(227,.3,.23),(693,.29,.075)],9)
    emit("S_Return",buf,.83,1.12)
    buf=track(5.2)
    for i in range(3):
        strike(buf,.1+i*.36,.33,[(331,.47,1.2),(661,.15,.82),(1004,.06,.55)],142+i)
    air(buf,.25,4.0,.078,1160,3340,710,81,lambda u:sin(pi*u)**2)
    emit("S_Release",buf,.54,1.1)


if __name__ == "__main__":
    ROOT.mkdir(parents=True, exist_ok=True)
    hinge()
    switch()
    locker()
    whisper()
    story()
