import os, sys, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from scipy.optimize import minimize_scalar
from analyse import Measure
S = sys.argv[1]
m = Measure(S + '/in', S + '/out')
levels = [-36, -24, -18, -12, -9, -6, -3, -1]
t = np.arange(4096) / 4096
def fund_gain(g, a, mix):
    x = a * np.sin(2*np.pi*t)
    y = (1-mix)*x + mix*g*x/(1+g*np.abs(x))
    return 20*np.log10(2*np.abs(np.dot(y, np.sin(2*np.pi*t)))/len(t)/a)
def measured(run, f):
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): m.tones(run, [f])
    rows = [l.split() for l in buf.getvalue().splitlines()[1:]]
    base = {}
    return {int(r[2]): float(r[5]) + 18 for r in rows}
none = measured('q_none', 8000)
for run, mix in (('s_amt3', 1), ('q_sat', 1), ('s_amt12', 1), ('s_mix50', 0.5), ('s_c1000', 1)):
    meas = measured(run, 8000)
    gains = {L: meas[L] - none[L] for L in levels}
    err = lambda lg: np.mean([(fund_gain(10**lg, 10**(L/20), mix) - gains[L])**2 for L in levels])
    r = minimize_scalar(err, bounds=(-1, 2), method='bounded')
    g = 10**r.x
    print(f'{run:8} g {g:.3f} ({20*np.log10(g):+.2f} dB) rms err {np.sqrt(r.fun):.2f} dB | ' +
          ' '.join(f'{L}:{gains[L]:+.2f}/{fund_gain(g, 10**(L/20), mix):+.2f}' for L in levels))
