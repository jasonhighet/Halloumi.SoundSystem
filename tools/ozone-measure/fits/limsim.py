import numpy as np
fs=44100; t=np.arange(fs*2)/fs
def harm(y,f):
    y=y[fs:]; w=np.hanning(len(y)); Y=np.abs(np.fft.rfft(y*w)); fr=np.fft.rfftfreq(len(y),1/fs)
    a=lambda k: Y[np.argmin(abs(fr-k*f))]
    return [round(20*np.log10(a(k)/a(1)),1) for k in (3,5,7)]
def lim(x,rel_ms,hold_ms=0,margin=0.5):
    r=np.exp(-1/(fs*rel_ms/1000)); env=0; h=0; hold=int(hold_ms*fs/1000); out=np.empty_like(x)
    for i,v in enumerate(x):
        p=abs(v)
        if p>=env: env=p; h=hold
        elif h>0: h-=1
        else: env=env*r
        g=min(1,margin/env) if env>0 else 1
        out[i]=v*g
    return out
for f in (50,100):
    x=np.sin(2*np.pi*f*t)
    print(f, "instant", harm(lim(x,133.3),f), "hold10ms", harm(lim(x,133.3,10),f), "hold25ms", harm(lim(x,133.3,25),f))
