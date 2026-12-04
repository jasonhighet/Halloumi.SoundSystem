import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from scipy.optimize import minimize
from numba import njit
from analyse import Measure
rate = 44100
m = Measure(sys.argv[1] + '/in', sys.argv[1] + '/out')
runs = {'c_t25_r1.5': (-25, 1.5), 'c_t25_r3': (-25, 3), 'c_t25_r4.5': (-25, 4.5), 'c_t25_r10': (-25, 10), 'c_t25_r20': (-25, 20),
        'c_default': (-15.9, 4.5), 'c_less': (-12.6627, 3.8475)}
lows = {'c_t25_r1.5': 0, 'c_t25_r3': 0, 'c_t25_r4.5': 0, 'c_t25_r10': 0, 'c_t25_r20': 0, 'c_default': 11.27, 'c_less': 8.46}
data = {r: {L: lows[r] - g for L, g in m.stair(r, 50, 'c_none').items() if L >= -28 and L % 2 == 0} for r in runs}
h3 = {50: -24.8, 100: -34.1, 200: -42.7}

@njit(cache=True)
def env_gain(v, aa, ar, T, R, knee, rms):
    n = len(v); g = np.empty(n); e = 0.0
    for i in range(n):
        c = aa if v[i] > e else ar
        e = c*e + (1-c)*v[i]
        lv = 10*np.log10(e+1e-20) if rms else 20*np.log10(e+1e-20)
        o = lv - T
        if o < -knee/2: gr = 0.0
        elif o > knee/2: gr = o*(1-1/R)
        else: gr = (1-1/R)*(o + knee/2)**2/(2*knee)
        g[i] = -gr
    return g

def sim(freq, level, T, R, p, rms):
    att, rel, knee = p
    n = int(0.25 * rate)
    x = 10**(level/20) * np.sin(2*np.pi*freq*np.arange(n)/rate)
    v = x*x if rms else np.abs(x)
    g = env_gain(v, np.exp(-1/(att*rate)), np.exp(-1/(rel*rate)), T, R, max(knee, 1e-3), rms)
    y = x * 10**(g/20)
    seg = y[-int(0.1*rate):]; t = np.arange(len(seg))/rate
    amp = lambda f: 2*abs(np.dot(seg, np.exp(-2j*np.pi*f*t)))/len(seg)
    return -20*np.log10(amp(freq)/10**(level/20)), 20*np.log10(amp(3*freq)/amp(freq))

def cost(q, rms, verbose=False):
    p = (np.exp(q[0]), np.exp(q[1]), abs(q[2]))
    err = []
    for r, (T, R) in runs.items():
        for L, gr in data[r].items():
            mg, _ = sim(50, L, T, R, p, rms); err.append(mg - gr)
            if verbose and L in (-24, -20, -16, -12, -8, -4, 0): print(f'   {r} {L}: {gr:.2f} vs {mg:.2f}')
    for f, h in h3.items():
        _, mh = sim(f, -6, -15.9, 4.5, p, rms); err.append((mh - h)/3)
        if verbose: print(f'   h3 {f}: {h} vs {mh:.1f}')
    return np.sqrt(np.mean(np.square(err)))

for rms in (True, False):
    best = None
    for a0, r0 in ((0.002, 0.01), (0.005, 0.02), (0.0005, 0.005)):
        r = minimize(cost, [np.log(a0), np.log(r0), 4], args=(rms,), method='Nelder-Mead', options={'maxiter': 250})
        if best is None or r.fun < best.fun: best = r
    print(f"{'rms' if rms else 'peak'}: attack {np.exp(best.x[0])*1000:.2f} ms, release {np.exp(best.x[1])*1000:.2f} ms, knee {abs(best.x[2]):.1f} dB -> rms err {best.fun:.3f} dB", flush=True)
    cost(best.x, rms, True)
