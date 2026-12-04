import numpy as np
from scipy.optimize import minimize
from numba import njit

@njit(cache=True)
def run_env(v, aa, ar, T, R, knee, rms):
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

rate = 44100
# measured at 50 Hz: input peak dBFS -> gain reduction dB (re the below-threshold gain); runs share the same plug-in
data = {
    # (threshold, ratio, makeup): {level: GR}
    ('q_bass', -15.9, 4.5, 11.4): {-12: 1.40, -9: 3.48, -6: 5.78, -3: 8.08, -1: 9.91},
    ('b_r2', -15.9, 2.0, 11.4): {-12: 0.92, -9: 2.26, -6: 4.78, -3: 7.55, -1: 9.41},
    ('b_t25', -25.0, 4.5, 0.0): {-24: 0.15, -18: 3.50, -12: 7.95, -9: 10.15, -6: 12.27, -3: 14.37, -1: 15.69},
}
h3 = {50: -24.8, 100: -34.1, 200: -42.7}  # b_c400 at -6 dBFS (T -15.9, R 4.5, makeup 11.4)

def sim(freq, level, T, R, G, p, mode):
    att, rel, knee, post = p
    n = int(0.6 * rate)
    x = 10**(level/20) * np.sin(2*np.pi*freq*np.arange(n)/rate)
    aa, ar = np.exp(-1/(att*rate)), np.exp(-1/(rel*rate))
    d = x * (10**(G/20) if post > 0.5 else 1.0)
    v = d*d if mode == 'rms' else np.abs(d)
    g = run_env(v, aa, ar, T, R, max(knee, 1e-3), mode == 'rms')
    y = x * 10**(g/20)
    seg = y[-int(0.4*rate):]; t = np.arange(len(seg))/rate
    def amp(f): return 2*abs(np.dot(seg, np.exp(-2j*np.pi*f*t)))/len(seg)
    return 20*np.log10(amp(freq)/10**(level/20)), 20*np.log10(amp(3*freq)/amp(freq))

def cost(q, mode, verbose=False):
    att, rel, knee, post = np.exp(q[0]), np.exp(q[1]), abs(q[2]), POST
    err = []
    for (name, T, R, G), pts in data.items():
        for L, gr in pts.items():
            fg, _ = sim(50, L, T, R, G, (att, rel, knee, post), mode)
            err.append(-fg - gr)
            if verbose: print(f'  {name} {L}: measured GR {gr:.2f} model {-fg:.2f}')
    for f, h in h3.items():
        _, mh = sim(f, -6, -15.9, 4.5, 11.4, (att, rel, knee, post), mode)
        err.append((mh - h) / 3)
        if verbose: print(f'  h3 {f} Hz: measured {h:.1f} model {mh:.1f}')
    return np.sqrt(np.mean(np.square(err)))

for mode in ('rms', 'peak'):
    for POST in (0, 1):
        best = None
        for a0, r0 in ((0.001, 0.01), (0.003, 0.03), (0.0003, 0.005)):
            r = minimize(cost, [np.log(a0), np.log(r0), 6], args=(mode,), method='Nelder-Mead', options={'maxiter': 300, 'xatol': 1e-3, 'fatol': 1e-4})
            if best is None or r.fun < best.fun: best = r
        print(f'{mode} detection, {"after" if POST else "before"} makeup: attack {np.exp(best.x[0])*1000:.2f} ms release {np.exp(best.x[1])*1000:.2f} ms knee {abs(best.x[2]):.1f} dB -> rms err {best.fun:.2f} dB')
        if POST == 0: cost(best.x, mode, True)
