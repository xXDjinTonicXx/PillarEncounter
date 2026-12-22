"""Rotunde score. Edit MIDI notes and start times below, then run with Python 3.
Dependencies: numpy, scipy, soundfile, pyloudnorm. Optional argument: one cue name.
Real acoustic recordings remain untouched in Piano/ and Streicher/.
"""
from pathlib import Path
from functools import lru_cache
import sys
import numpy as np
from scipy import signal
from scipy.ndimage import map_coordinates
import soundfile as sf
import pyloudnorm as pyln

folder=Path(__file__).resolve().parents[2]/'SourceAssets/Rotunde/Musik'
sr=32000
tau=2*np.pi
def time(s):
    return np.arange(round(sr*s))/sr

def filter_audio(x,low,high):
    sos=signal.butter(2,[low,high],btype='bandpass',fs=sr,output='sos')
    return signal.sosfilt(sos,x,axis=0)

def freq(key):
    return 440*2**((key-69)/12)

def envelope(t,a,r):
    return np.sin(.25*tau*np.clip(t/a,0,1))**2*np.sin(.25*tau*np.clip((t[-1]-t)/r,0,1))**2

keys={36:'C2',48:'C3',54:'Fs3',60:'C4',66:'Fs4',72:'C5',78:'Fs5'}
@lru_cache(None)
def source(kind,key):
    if kind in ('p','m'):
        path=folder/'Piano'/(keys[key]+('_md' if kind=='m' else '')+'.wav')
    else:
        path=folder/'Streicher'/f'{kind}_{key}.wav'
    data,rate=sf.read(path,always_2d=True)
    assert rate==44100 and data.shape[1]==2
    return data,rate

def room_ir():
    rng=np.random.default_rng(1162)
    t=time(4.4)
    room=[]
    for i in range(2):
        noise=rng.standard_normal(len(t))
        ir=filter_audio(noise,150,3600)*np.exp(-1.85*t)+filter_audio(noise,820,7600)*np.exp(-4.3*t)*.46
        ir*=np.clip((t-.036-i*.007)*12.,0,1)
        ir/=np.linalg.norm(ir)
        for delay,gain in ((.025,.35),(.051,-.23),(.077,.19),(.107,.2),(.155,-.22)):
            ir[int((delay+rng.uniform(-.005,.005))*sr)]=gain
        room.append(ir)
    return room

class Score:
    def __init__(self,length,seed):
        self.mix=np.zeros((round(length*sr),2))
        self.rng=np.random.default_rng(seed)

    def put(self,at,x,gain,pan=0):
        i=round(at*sr)
        if i>=len(self.mix):return
        if x.ndim==1:x=x[:,None]
        length=min(len(x),len(self.mix)-i)
        self.mix[i:i+length]+=x[:length]*gain*np.sqrt([1-pan,1+pan])

    def play(self,kind,at,note,dur,gain,pan=0,bend=0,reverse=False,attack=None):
        piano=kind in ('p','m')
        roots=keys if piano else {'Cello':[36,43,50,57,64],'Violine':[57,64],'Tremolo':[50]}[kind]
        key=min(roots,key=lambda x:abs(note-x))
        raw,rate=source(kind,key)
        t=time(dur)
        speed=2**((note-key+bend*(t/dur)**1.8)/12.)
        pos=np.cumsum(speed)*rate/sr
        if not piano:pos+=rate*self.rng.uniform(.012,.14)
        pos=pos[pos<len(raw)-2]
        t=t[:len(pos)]
        sound=np.column_stack([map_coordinates(c,[pos],order=1) for c in raw.T])
        if piano:
            sound=filter_audio(sound,max(freq(note)*.44,35),2950 if kind=='p' else 5400)
            a,r=.002,min(1.42,dur*.57)
            level=np.std(sound[:sr//3])
        else:
            sound=filter_audio(sound,43,4800 if kind=='Tremolo' else 3300)
            a,r=min(dur*.34,.93),min(dur*.42,1.52)
            level=np.std(sound)
        if reverse:sound=sound[::-1]
        sound*=envelope(t,attack or a,.065 if reverse else r)[:,None]
        self.put(at,sound,gain/(level+1e-8),pan)

    def piano(self,seq):
        for at,note,gain,*rest in seq:
            self.play('m' if gain>=.64 else 'p',at,note,rest[0] if rest else 4.65,gain,
                      float(np.clip((note-60)/85,-.26,.24)))

    def bow(self,seq,kind='Cello'):
        for at,note,duration,gain,*extra in seq:
            self.play(kind,at,note,duration,gain,.23 if kind=='Violine' else -.19,*extra)

    def pad(self,at,note,dur,gain,fall=0,rate=.18):
        # Detuned partials and a slowly opening low register. Shape the beating
        # on each side independently while keeping bass in the centre.
        t=time(dur)
        base=np.cumsum(freq(note+fall*(t/dur)**2))*tau/sr
        lfo=np.sin(tau*t*rate)
        wave=.84*np.sin(base)+.47*np.sin(2.003*base+.68*lfo)
        split=[]
        for i in (-1,1):
            tail=.28*np.sin((3+i*.008)*base)+.2*np.sin((5-i*.018)*base+.9*lfo)
            split.append((wave+tail)*(.81+.19*np.sin(t*.91+i*.49)))
        self.put(at,np.column_stack(split)*envelope(t,min(dur*.33,1.64),min(dur*.48,2.4))[:,None],gain)

    def knock(self,at,note,gain):
        t=time(.72)
        body=np.sin(tau*(freq(note)*t+2.85*(1-np.exp(-26*t))))+.3*np.sin(tau*freq(note)*2*t)
        air=filter_audio(self.rng.standard_normal(len(t)),93,1410)
        self.put(at,(body*np.exp(-6*t)+air*np.exp(-17*t))*envelope(t,.012,.22),gain)

    def export(self,name,room=.48):
        dry=self.mix
        for i,h in enumerate(impulses):
            wet=signal.oaconvolve(.74*dry[:,i]+.26*dry[:,1-i],h)[:len(dry)]
            dry[:,i]+=wet*room
        dry=filter_audio(dry,30,12500)
        dry*=envelope(np.arange(len(dry))/sr,.023,1.55)[:,None]
        meter=pyln.Meter(sr)
        dry*=10**((-19.-meter.integrated_loudness(dry))/20)
        out=signal.resample_poly(.87*np.tanh(dry/.87),3,2,axis=0)
        loud=pyln.Meter(48000).integrated_loudness(out)
        peak=np.max(np.abs(out))
        assert -21<loud<-18 and peak<.9 and np.isfinite(out).all()
        dest=folder/('S_'+name+'.wav')
        sf.write(dest,out,48000,subtype='PCM_16')
        print(name,len(out)/48000,round(loud,2),'LUFS',round(20*np.log10(peak),2),'dBFS',flush=True)

# (time in seconds, MIDI note, gain, optional length). String tuples use
# (time, MIDI note, length, gain, optional pitch drift in semitones).
def hilferuf():
    # The floor at the entrance. Leave space for footsteps and the first door.
    s=Score(14,108)
    s.play('m',.04,38,5.25,.78,-.13,-.39)
    s.bow([(.03,38,6.1,.38,-.3),(2.81,45,6.43,.34,.1),(6.13,39,5.5,.26,-.77)])
    s.play('Violine',.21,69,3.54,.22,.33,-.95,True,1.58)
    s.pad(.02,26,10.22,.71,-.51,.18)
    s.bow([(2.63,51,5.43,.24,-1.16)],'Tremolo')
    s.piano([(3.78,74,.54),(4.69,69,.41),(6.16,70,.49),(8.48,63,.37)])
    s.export('Hilferuf',.72)

def lotte():
    s=Score(29,101)
    s.piano([
        (.12,74,.86),(1.05,69,.49),(1.64,72,.72),(2.8,65,.61),(4.15,64,.53),
        (5.80,46,.58),(5.89,53,.42),(6.13,65,.76),(7.13,69,.66),(8.28,62,.6),
        (10.4,60,.49),(11.3,43,.54),(11.4,50,.51),(11.88,62,.82),(13.1,69,.58),
        (13.77,70,.71),(15.1,65,.59),(16.57,45,.57),(16.69,52,.51),(17.16,64,.81),
        (18.71,61,.64),(20.28,57,.56),(21.83,38,.68),(21.94,53,.4),(22.19,64,.36),
        (22.81,62,.76),(24.5,74,.32)])
    s.bow([(1.35,50,5.5,.23),(5.65,46,6.1,.35),(10.96,43,6.44,.36),
           (16.15,45,6.3,.28),(21.28,38,5.95,.27)])
    s.pad(3.84,33,6.4,.15)
    s.pad(15.5,33,9.3,.21)
    s.export('Lotte',.69)

def brief():
    s=Score(31,102)
    s.piano([
        (.2,46,.77),(.35,53,.54),(.61,62,.73),(1.92,69,.86),(2.68,65,.67),
        (4.11,64,.62),(5.33,48,.65),(5.49,55,.55),(5.8,60,.7),(7.4,67,.87),
        (8.3,65,.56),(9.05,64,.51),(10.3,38,.78),(10.41,57,.58),(10.9,62,.69),
        (12.27,74,.91),(13.06,69,.61),(13.82,72,.66),(15.5,41,.63),
        (15.63,57,.56),(15.98,65,.69),(17.48,64,.56),(18.21,60,.39),
        (19.76,43,.6),(19.89,53,.5),(20.48,58,.69),(21.11,62,.74),
        (22.73,69,.47),(24.22,38,.56),(24.35,53,.41),(24.54,57,.4),(24.85,64,.52)])
    s.bow([(.05,46,6,.45),(4.87,48,6.4,.49),(9.98,50,6.1,.46),
           (15.12,53,5.8,.34),(19.1,43,5.8,.37),(23.98,38,5.3,.27)])
    s.bow([(2.81,65,4.4,.21),(6.38,64,5.47,.26),(10.67,65,4.89,.32),
           (14.33,69,6.5,.32),(19.8,70,3.55,.27),(22.31,69,5.6,.19)],'Violine')
    s.pad(9.8,38,8,.28)
    s.pad(18.64,31,6.3,.25)
    s.export('Brief',.54)

def nacht():
    s=Score(19,103)
    s.pad(.14,26,12,.87,-.33,.11)
    s.pad(3.2,45,13,.37,-1.34,.27)
    s.bow([(.52,50,6.6,.43,-.65),(4.76,51,7.1,.29,-.45),(9.04,38,6.6,.33)])
    s.play('p',.18,74,3.5,.64,.31,0,True,1.3)
    s.piano([(3.7,62,.78),(4.61,57,.5),(5.72,60,.62),(8.38,53,.53),(10.2,51,.55),(13.3,50,.44)])
    s.bow([(5.15,69,5.8,.21,-.19),(8.1,70,4.8,.12,-.78)],'Violine')
    for i in range(5):s.knock(2.1+i*2.15,38,.51-i*.055)
    s.export('Nachtwache',.7)

def jagd():
    s=Score(15,104)
    s.bow([(.03,38,5.4,.45,.74),(2.1,50,6.4,.4,-1.3),(6.1,51,6.8,.43,-.76)],'Tremolo')
    s.bow([(.12,69,4.2,.23,1.02),(.58,70,4.6,.19,-.4),(4.27,75,5.97,.23,-2.14)],'Violine')
    s.pad(.01,26,7.9,.86,-1.28,1.34)
    s.pad(3.5,27,9,.64,-2.42,.97)
    s.play('m',.04,33,3.6,.88,-.17)
    for i,t in enumerate([.19,1.46,2.62,3.69,4.7,5.59,6.47,7.31,8.06,8.84,9.61]):
        s.knock(t,33 if i%4!=3 else 32,1.39)
        s.knock(t+.225,38,.74)
        if i%2==1:s.play('Cello',t,38+i%3,.53,.27,.15,-.5,False,.068)
    s.play('m',6.9,52,3.18,.88,-.41,-1.3,True,1.14)
    s.play('m',10.1,28,4.3,.91,.2)
    s.export('Jagd',.49)

def fahrt():
    s=Score(5,105)
    s.pad(.01,26,3.34,.91,-7.2,1.75)
    s.play('Tremolo',.04,42,3.01,.57,-.06,7.2,False,.22)
    s.play('Violine',.32,65,2.8,.42,.3,4.3,True,.86)
    s.play('m',.01,49,3.04,.91,-.21,1.6,True,.87)
    for i,t in enumerate([.33,1.03,1.68,2.19,2.63,3.01]):s.knock(t,29+i,1.21)
    s.export('Fahrt',.4)

def rueckkehr():
    # The street breaks off on a low piano strike. Two reversed bows
    # converge on the first clear view of the entrance, then pull apart.
    s=Score(14,109)
    s.knock(.015,31,1.66)
    s.play('m',.027,38,5.1,1.04,-.11,-.6)
    s.play('m',.061,44,3.8,.68,.13)
    s.play('Tremolo',.018,51,1.61,.71,-.32,-3.4,True,1.27)
    s.play('Violine',.102,63,1.54,.48,.41,4.2,True,1.29)
    s.pad(.01,26,6.93,1.05,-1.7,.32)
    s.knock(1.59,26,1.49)
    s.bow([(1.44,38,5.83,.56,-.39),(5.73,37,4.84,.39,.33),(8.61,38,4.65,.3,-1.24)])
    s.bow([(1.39,63,3.31,.27,-1.7),(1.51,62,3.9,.26,.23)],'Violine')
    s.piano([(1.63,39,.79),(2.87,63,.58),(3.29,62,.6),(4.36,56,.74),
             (6.21,49,.46),(7.57,51,.55),(7.94,50,.51),(9.46,44,.39)])
    s.play('p',4.98,68,2.52,.41,-.49,-1.54,True,1.77)
    s.pad(5.36,32,7.44,.68,-.58,.65)
    s.export('Rueckkehr',.6)

def vess():
    s=Score(23,106)
    s.pad(.02,25,11,.76,1.1)
    s.pad(7.6,26,13.3,.9,-.35)
    s.bow([(.18,37,6.7,.39),(4.44,38,7.8,.38),(10.1,45,6.1,.37),(14.6,39,6.13,.37)])
    s.bow([(2.68,51,6.1,.18,-1.6),(10.15,49,7.4,.24,.93)],'Tremolo')
    s.piano([(.33,50,.88),(.42,51,.54),(1.81,45,.57),(2.96,48,.63),
             (5.63,41,.76),(7.87,40,.72),(10.68,38,.84),(11.25,69,.39),
             (13.09,68,.49),(14.27,62,.59),(16.61,51,.47),(17.64,38,.76)])
    s.play('m',9.38,46,5.8,.86,.29,.2,True,2.8)
    s.export('Vess',.7)

def heimweg():
    s=Score(13,107)
    s.piano([(.04,50,.55),(.19,74,.83),(1.08,69,.6),(1.86,72,.73),(2.88,65,.47),
             (3.66,38,.65),(3.8,57,.55),(4.05,66,.66),(5.79,64,.52),(7.24,62,.57)])
    s.bow([(.17,50,5.1,.38),(3.76,38,6.76,.39)])
    s.bow([(1.07,69,4.9,.21),(4.24,66,5.65,.18)],'Violine')
    s.pad(.28,38,10.45,.31)
    s.export('Heimweg',.66)

if __name__=='__main__':
    impulses=room_ir()
    for composition in [hilferuf,lotte,brief,nacht,jagd,fahrt,rueckkehr,vess,heimweg]:
        if len(sys.argv)==1 or composition.__name__ in sys.argv[1:]:composition()
