import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from scipy.signal import freqz, butter, bilinear
from analyse import Measure
S = sys.argv[1]
m = Measure(S + '/in', S + '/out')
f, mw, sw, _ = m.response('widen', -40, 300)
_, mn, sn, _ = m.response('alloff', -40, 300)
H = (sw / sn - 1) / 0.75
print('mid ratio max dev dB', np.max(np.abs(20*np.log10(np.abs(mw/mn))[(f>30)&(f<18000)])))
rate = 44100
def resp(b, a): return freqz(b, a, worN=2*np.pi*f/rate)[1]
models = {}
for order in (1, 2, 3, 4):
    b, a = butter(order, 200, 'high', fs=rate); models[f'butter HP{order}'] = resp(b, a)
# Linkwitz-Riley 4 = butter2 squared
b, a = butter(2, 200, 'high', fs=rate); models['LR4 HP'] = resp(b, a)**2
b, a = butter(1, 200, 'high', fs=rate); models['1st order squared'] = resp(b, a)**2
# 1 - lowpass (complementary)
for order in (1, 2, 4):
    b, a = butter(order, 200, 'low', fs=rate); models[f'1 - butter LP{order}'] = 1 - resp(b, a)
sel = (f > 30) & (f < 5000)
print(f"{'Hz':>6} {'|H| dB':>8} {'phase':>7}")
for p in (50, 100, 141, 200, 283, 400, 800, 2000):
    i = np.argmin(np.abs(f-p)); print(f'{p:6} {20*np.log10(abs(H[i])):8.2f} {np.degrees(np.angle(H[i])):7.1f}')
for k, v in models.items():
    err = np.sqrt(np.mean(np.abs(H[sel] - v[sel])**2))
    errm = np.sqrt(np.mean((20*np.log10(np.abs(H[sel])+1e-9) - 20*np.log10(np.abs(v[sel])+1e-9))[(f[sel]>100)]**2))
    print(f'{k:20} complex err {err:.4f}  mag err (>100Hz) {errm:.2f} dB')
