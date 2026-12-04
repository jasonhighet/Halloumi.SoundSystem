import os, sys, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from scipy.io import wavfile
S, run, freq = sys.argv[1], sys.argv[2], int(sys.argv[3])
plan = json.load(open(S + '/in/plan.json'))
_, x = wavfile.read(S + '/in/tones.wav'); _, y = wavfile.read(f'{S}/out/{run}/tones.wav')
x = x[:, 0] / 32768; y = y[:, 0] / 32768 * 10**(18/20)
rate = 44100
for seg in plan['files']['tones']['segments']:
    if seg['freq'] != freq: continue
    i0 = int((seg['start'] + 0.5) * rate); n = int(0.5 * rate)
    xs, ys = x[i0:i0+n], y[i0:i0+n]
    # align: the lag that best matches (plug-in delay)
    lags = range(150, 260)
    lag = max(lags, key=lambda L: abs(np.dot(xs[:-300], y[i0+L:i0+L+n-300])))
    ys = y[i0+lag:i0+lag+n]
    sgn = np.sign(np.dot(xs, ys))
    ys = ys * sgn
    # single-valued fit: odd polynomial in x; residual = what a static curve cannot explain
    A = np.column_stack([xs**k for k in (1, 3, 5, 7, 9)])
    coef, *_ = np.linalg.lstsq(A, ys, rcond=None)
    res = ys - A @ coef
    # rising vs falling halves: hysteresis
    d = np.gradient(xs)
    peak_in, peak_out = np.max(np.abs(xs)), np.max(np.abs(ys))
    print(f"{freq} Hz {seg['level']:4} dB: lag {lag} sign {int(sgn):+d}; peak in {peak_in:.3f} out {peak_out:.3f}; "
          f"static-curve residual {20*np.log10(np.std(res)/np.std(ys)):6.1f} dB; "
          f"slope near 0 {coef[0]:.3f}")
    if seg['level'] in (-6, -1):
        for q in (0.1, 0.3, 0.5, 0.7, 0.9, 0.99):
            v = q * peak_in
            up = np.mean(ys[(np.abs(xs - v) < 0.01*peak_in) & (d > 0)]); dn = np.mean(ys[(np.abs(xs - v) < 0.01*peak_in) & (d < 0)])
            print(f"     x={v:.3f}: y rising {up:.4f} falling {dn:.4f}")
