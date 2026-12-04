import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from scipy.signal import freqz
from analyse import Measure
S = sys.argv[1]
m = Measure(S + '/in', S + '/out')
f, me, _, _ = m.response('q_eq', -24, 100)
_, mn, _, _ = m.response('q_none', -24, 100)
ratio = me / mn
mag = 20*np.log10(np.abs(ratio))
rate = 44100
def peaking(f0, g, q, w):
    A = 10**(g/40); w0 = 2*np.pi*f0/rate; al = np.sin(w0)/(2*q)
    b = [1+al*A, -2*np.cos(w0), 1-al*A]; a = [1+al/A, -2*np.cos(w0), 1-al/A]
    return 20*np.log10(np.abs(freqz(b, a, worN=w)[1]))
def peaking_bw(f0, g, bw, w):  # bandwidth in octaves
    w0 = 2*np.pi*f0/rate
    q = 1/(2*np.sinh(np.log(2)/2*bw*w0/np.sin(w0)))
    return peaking(f0, g, q, w)
w = 2*np.pi*f/rate
sel = (f > 15) & (f < 20500)
pts = [16,18,19,20,21,22,25,30,40,60,100,1000,5000,8000,10000,12000,14000,16000,17000,18000,19000,19500,20000,20500]
idx = [np.argmin(np.abs(f-p)) for p in pts]
print('Hz      measured')
for p,i in zip(pts, idx): print(f'{p:6} {mag[i]:8.2f}')
# fit band 1 (20 Hz) and band 4 (20 kHz) separately, over q and over the meaning of "Q"
from scipy.optimize import minimize_scalar, minimize
lo = (f > 12) & (f < 200)
hi = (f > 2000) & (f < 20500)
for name, region, f0, g in (('band1', lo, 20, -30), ('band4', hi, 20000, -13.8)):
    for label, fn in (('Q', peaking), ('octaves', peaking_bw)):
        err = lambda q: np.mean((fn(f0, g, q, w[region]) - mag[region])**2)
        r = minimize_scalar(err, bounds=(0.05, 60), method='bounded')
        print(f'{name} as {label}: best {r.x:.3f}, rms error {np.sqrt(r.fun):.3f} dB')
    # free fit of all three
    err = lambda p: np.mean((peaking(p[0], p[1], p[2], w[region]) - mag[region])**2)
    r = minimize(err, [f0, g, 1.0], method='Nelder-Mead', options={'maxiter': 4000, 'xatol':1e-4,'fatol':1e-8})
    print(f'{name} free fit (RBJ peaking): f0 {r.x[0]:.2f} gain {r.x[1]:.2f} Q {r.x[2]:.3f}, rms {np.sqrt(r.fun):.3f} dB')
