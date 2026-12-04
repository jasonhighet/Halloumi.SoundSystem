import os, sys, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from scipy.io import wavfile
S, run, freq = sys.argv[1], sys.argv[2], int(sys.argv[3])
plan = json.load(open(S + '/in/plan.json'))
_, x = wavfile.read(S + '/in/tones.wav'); _, y = wavfile.read(f'{S}/out/{run}/tones.wav')
x = x[:, 0] / 32768; y = y[:, 0] / 32768 * 10**(18/20)
rate = 44100; pts = []
for seg in plan['files']['tones']['segments']:
    if seg['freq'] != freq: continue
    i0 = int((seg['start'] + 0.5) * rate); n = int(0.3 * rate)
    xs = x[i0:i0+n]
    best = max(range(0, 400), key=lambda L: np.dot(xs, y[i0+L:i0+L+n]))
    c = [np.dot(xs, y[i0+L:i0+L+n]) for L in (best-1, best, best+1)]
    ys = y[i0+best:i0+best+n]
    # sample-level scatter quality: how single-valued is y(x)?
    order = np.argsort(xs); xo, yo = xs[order], ys[order]
    k = 15; smooth = np.convolve(yo, np.ones(k)/k, 'same')
    spread = np.std((yo - smooth)[k:-k]) / np.std(ys)
    pk = np.max(np.abs(xs))
    print(f"{seg['level']:4} dB lag {best} (neighbours {c[0]/c[1]:.3f} {c[2]/c[1]:.3f}) spread {20*np.log10(spread):6.1f} dB")
    for q in np.linspace(0, 1, 11)[1:]:
        sel = np.abs(xs - q*pk) < 0.02*pk
        if sel.any(): pts.append((q*pk, np.mean(ys[sel])))
pts.sort()
print('curve (x -> y, gain dB):')
for a, b in pts: print(f'  {a:.4f} -> {b:.4f}  ({20*np.log10(b/a):+.2f} dB)')
np.save(f'{S}/curve_{run}_{freq}.npy', np.array(pts))
