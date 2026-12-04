import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from scipy.signal import freqz, butter
from analyse import Measure
S, run_on, run_off, gain_db, fc = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
lo_ref, hi_ref = float(sys.argv[6]), float(sys.argv[7])
m = Measure(S + '/in', S + '/out')
f, on, _, _ = m.response(run_on, -40, 1000)
_, off, _, _ = m.response(run_off, -40, 1000)
g = 10**(gain_db/20)
low = (on - off) / (g - 1); high = off - low
ref = (f > lo_ref) & (f < hi_ref)
ph = np.unwrap(np.angle(off[ref])); a, b = np.polyfit(2*np.pi*f[ref], ph, 1)
# take out a pure delay and the passband level/polarity of the off path
level = np.mean(np.abs(off[ref]))
D = np.exp(-1j*(2*np.pi*f*a + b)) / level
L, H = low*D, high*D
print(f'delay {-a*44100:.2f} samples into window, phase offset {np.degrees(b):.1f} deg')
rate = 44100
w = 2*np.pi*f/rate
cands = {}
for o in (2, 4):
    bl, al = butter(o, fc, 'low', fs=rate); bh, ah = butter(o, fc, 'high', fs=rate)
    cands[f'LR{2*o} IIR'] = (freqz(bl, al, worN=w)[1]**2, freqz(bh, ah, worN=w)[1]**2)
    cands[f'linphase LR{2*o}'] = (np.abs(freqz(bl, al, worN=w)[1])**2, np.abs(freqz(bh, ah, worN=w)[1])**2)
    cands[f'BW{o} IIR'] = (freqz(bl, al, worN=w)[1], freqz(bh, ah, worN=w)[1])
sel = (f > fc/4) & (f < fc*4)
print(f"{'Hz':>6} {'LOW':>7} {'ph':>5} {'HIGH':>7} {'ph':>5}")
for r in (0.25, 0.5, 0.71, 1, 1.41, 2, 4):
    i = np.argmin(np.abs(f - fc*r))
    print(f'{f[i]:6.0f} {20*np.log10(abs(L[i])):7.2f} {np.degrees(np.angle(L[i])):5.0f} {20*np.log10(abs(H[i])):7.2f} {np.degrees(np.angle(H[i])):5.0f}')
for k, (cl, ch) in cands.items():
    el = np.sqrt(np.mean(np.abs(L[sel]-cl[sel])**2)); eh = np.sqrt(np.mean(np.abs(H[sel]-ch[sel])**2))
    print(f'{k:16} low err {el:.3f}  high err {eh:.3f}')
