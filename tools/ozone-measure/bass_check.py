"""How much distortion a plug-in adds to bass-only audio: energy above 300 Hz, against the 20-300 Hz bass.

    py -I bass_check.py <folder> <name> [<name> ...] [--gain dB]

Each name is <folder>/<name>.wav (16-bit). The first is usually the input ("in"). --gain is added back to every
peak except the first, for recordings made with a lowered output (VstProbe's gain, Ozone's out_gain).

A bass stem has little above 300 Hz, so what a plug-in adds there is mostly distortion. Compare with a run that has
the same EQ and gain but no dynamics (bass compressor and limiter off: VSTPROBE_PARAMS="17=0,19=0"), not with the
input, because the EQ and sparkle lift the highs too.

Used on the Blackbird bass stem, 2026-12-04 (measurements/bass): the first SoundSystem limiter added 9 dB of
distortion there; with look-ahead it is within 1 dB of the real Ozone.
"""
import sys

import numpy as np
from scipy.io import wavfile


def load(path):
    _, x = wavfile.read(path)
    return x.astype(np.float64) / 32768


def bands(x):
    mono = x.mean(axis=1)
    f = np.fft.rfftfreq(len(mono), 1 / 44100)
    power = np.abs(np.fft.rfft(mono)) ** 2
    bass = power[(f > 20) & (f < 300)].sum()
    return [10 * np.log10(power[(f > lo) & (f < hi)].sum() / bass) for lo, hi in ((300, 1000), (1000, 3000), (3000, 10000))]


def main():
    args = sys.argv[1:]
    gain = 0.0
    if "--gain" in args:
        i = args.index("--gain")
        gain = float(args[i + 1])
        args = args[:i] + args[i + 2:]
    folder, names = args[0], args[1:]
    print("            peak dBFS   300-1k   1k-3k   3k-10k  (dB re 20-300 Hz)")
    for i, name in enumerate(names):
        x = load(f"{folder}/{name}.wav")
        peak = 20 * np.log10(np.abs(x).max()) + (0 if i == 0 else gain)
        print(f"{name:10s} {peak:8.1f}  " + "  ".join(f"{v:7.1f}" for v in bands(x)))


if __name__ == "__main__":
    main()
