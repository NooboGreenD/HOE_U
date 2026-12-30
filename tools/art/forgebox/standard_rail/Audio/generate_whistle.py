import math, random, wave, pathlib
from array import array
OUT=pathlib.Path(__file__).resolve().parent
SR=48000

def render(name, pulses, duration):
    rng=random.Random(1435)
    frames=array('f',[0.0])*round(SR*duration)
    for start,length in pulses:
        base=round(start*SR); n=round((length+.24)*SR)
        phases=[rng.random()*2*math.pi for _ in range(3)]
        fast=0.; slow=0.; pressure_noise=0.
        for i in range(n):
            at=base+i
            if at>=len(frames): break
            t=i/SR
            attack=1-math.exp(-max(t-.025,0)/.058)
            release=math.exp(-max(t-length,0)/.07)
            pressure=attack*release
            w=rng.uniform(-1,1); fast+=.18*(w-fast); slow+=.018*(w-slow); pressure_noise+=.0025*(w-pressure_noise)
            pitch=1-.048*math.exp(-max(t-.025,0)/.085)-.105*(1-release)+.004*math.sin(2*math.pi*4.8*t)+.002*math.sin(2*math.pi*10.9*t)+.005*pressure_noise
            resonant=0.
            for k,(freq,gain) in enumerate(((226.0,.76),(301.4,.40),(357.1,.23))):
                phases[k]+=2*math.pi*freq*pitch/SR
                p=phases[k]
                resonant+=gain*(math.sin(p)+.31*math.sin(2*p+.25)+.14*math.sin(3*p+.9)+.07*math.sin(4*p)+.033*math.sin(5*p))
            hiss=(w-.65*fast)*.14+(fast-slow)*.29
            air=(1-math.exp(-t/.021))*math.exp(-max(t-length,0)/.115)
            frames[at]+=resonant*pressure*(.92+.04*math.sin(2*math.pi*14.1*t)) + hiss*air*(.45+.35*(1-pressure))
    raw=frames[:]
    for delay,amp in ((.014,.09),(.039,.045)):
        d=round(delay*SR)
        for i in range(d,len(frames)): frames[i]+=amp*raw[i-d]
    peak=max(abs(v) for v in frames); gain=.85/peak; fade=round(.02*SR)
    pcm=array('h',(round(32767*gain*v*max(0,min(1,i/fade,(len(frames)-1-i)/fade))) for i,v in enumerate(frames)))
    with wave.open(str(OUT/name),'wb') as f:
        f.setparams((1,2,SR,0,'NONE','not compressed')); f.writeframes(pcm.tobytes())
    with wave.open(str(OUT/name),'rb') as f: print(name,f.getparams(), 'seconds=',f.getnframes()/f.getframerate(),'peak=',max(abs(v) for v in pcm))

render('SFX_StandardSteamWhistle_Single.wav',[(.06,.87)],1.30)
render('SFX_StandardSteamWhistle_Double.wav',[(.06,.62),(.99,.88)],2.22)
