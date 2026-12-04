import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from scipy.signal import freqz
from scipy.optimize import minimize
from analyse import Measure
S = sys.argv[1]
m = Measure(S + '/in', S + '/out')
f, me, _, _ = m.response('q_eq', -24, 1400)
_, mn, _, _ = m.response('q_none', -24, 1400)
mag = 20*np.log10(np.abs(me / mn))
def peaking(f0, g, q, fr, rate):
    A = 10**(g/40); w0 = 2*np.pi*f0/rate; al = np.sin(w0)/(2*q)
    b = [1+al*A, -2*np.cos(w0), 1-al*A]; a = [1+al/A, -2*np.cos(w0), 1-al/A]
    return 20*np.log10(np.abs(freqz(b, a, worN=2*np.pi*fr/rate)[1]))
for p in [17,18,19,19.5,20,20.5,21,22,24]:
    i = np.argmin(np.abs(f-p)); print(f'{f[i]:7.2f} Hz {mag[i]:7.2f} dB')
lo = (f > 12) & (f < 200); hi = (f > 2000) & (f < 20500)
for rate in (44100, 88200):
    for name, region, f0, g, q in (('band1', lo, 20, -30, 12), ('band4', hi, 20000, -13.8, 0.8)):
        nominal = np.sqrt(np.mean((peaking(f0, g, q, f[region], rate) - mag[region])**2))
        err = lambda p: np.mean((peaking(p[0], p[1], p[2], f[region], rate) - mag[region])**2)
        r = minimize(err, [f0, g, q], method='Nelder-Mead', options={'maxiter': 6000, 'xatol':1e-5,'fatol':1e-10})
        print(f'{rate} {name}: preset values rms {nominal:.3f} dB; free fit f0 {r.x[0]:.2f} gain {r.x[1]:.2f} Q {r.x[2]:.3f} rms {np.sqrt(r.fun):.3f}')
