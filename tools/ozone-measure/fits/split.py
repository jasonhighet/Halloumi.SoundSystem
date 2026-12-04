import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from scipy.signal import freqz, butter
from analyse import Measure
S, run_on, run_off, gain_db, fc = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
m = Measure(S + '/in', S + '/out')
f, on, _, p1 = m.response(run_on, -40, 1000)
_, off, _, p0 = m.response(run_off, -40, 1000)
g = 10**(gain_db/20)
low = (on - off) / (g - 1)
high = off - low
# reference: the all-off response well above the split, to take out the plug-in's delay and other filters
ref_i = (f > 2000) & (f < 8000)
delay = np.exp(-1j*2*np.pi*f*(p0 - 0.005*44100 + 0)/44100)  # windows start 5 ms before the peak
# use the measured off response's phase at high freq as the reference by normalising by the bin-wise
# fitted pure delay: estimate group delay from the off response above 1 kHz
ph = np.unwrap(np.angle(off[ref_i])); slope = np.polyfit(2*np.pi*f[ref_i], ph, 1)[0]
D = np.exp(1j*2*np.pi*f*slope)
lowN, highN, offN = low*D, high*D, off*D
print(f'group delay {-slope*44100:.1f} samples into the window')
print(f"{'Hz':>6} {'LOW dB':>7} {'LOWph':>6} {'HIGH dB':>7} {'HIGHph':>7} {'sum dB':>7}")
for r in (0.125, 0.25, 0.5, 0.71, 1, 1.41, 2, 4, 8):
    i = np.argmin(np.abs(f - fc*r))
    print(f'{f[i]:6.0f} {20*np.log10(abs(lowN[i])):7.2f} {np.degrees(np.angle(lowN[i])):6.0f} {20*np.log10(abs(highN[i])):7.2f} {np.degrees(np.angle(highN[i])):7.0f} {20*np.log10(abs(offN[i])):7.2f}')
