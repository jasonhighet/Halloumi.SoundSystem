"""Makes the test signals that OzoneProbe runs through the real plug-in.

    py -I signals.py <out folder>

All files are 44.1 kHz, 16-bit stereo, with 2 s of silence before and after, so each starts from a quiet
plug-in and the reverb tail is captured.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

RATE = 44100
PAD = 2.0
SWEEP_SECONDS = 10.0
SWEEP_F1, SWEEP_F2 = 20.0, 20000.0


def db(x):
    return 10 ** (x / 20)


def pad(stereo):
    silence = np.zeros((int(PAD * RATE), 2))
    return np.vstack([silence, stereo, silence])


def save(folder, name, stereo):
    data = np.clip(np.round(stereo * 32767), -32768, 32767).astype(np.int16)
    wavfile.write(folder / f"{name}.wav", RATE, data)


def sweep():
    """Exponential (Farina) sweep, peak 1.0."""
    t = np.arange(int(SWEEP_SECONDS * RATE)) / RATE
    k = np.log(SWEEP_F2 / SWEEP_F1)
    x = np.sin(2 * np.pi * SWEEP_F1 * SWEEP_SECONDS / k * (np.exp(t / SWEEP_SECONDS * k) - 1))
    fade = int(0.05 * RATE)
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    return x


def tone(freq, seconds, level_db):
    t = np.arange(int(seconds * RATE)) / RATE
    x = db(level_db) * np.sin(2 * np.pi * freq * t)
    fade = int(0.01 * RATE)
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    return x


def main():
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    plan = {"rate": RATE, "pad": PAD, "sweep": [SWEEP_SECONDS, SWEEP_F1, SWEEP_F2], "files": {}}

    s = sweep()
    for level in (-40, -24, -12):
        for side, column in (("L", 0), ("R", 1)):
            stereo = np.zeros((len(s), 2))
            stereo[:, column] = db(level) * s
            name = f"sweep_{side}_{-level}"
            save(folder, name, pad(stereo))
            plan["files"][name] = {"kind": "sweep", "side": side, "level": level}

    # steady tones, the same in both channels: harmonics (saturation) and level in vs out (compression)
    freqs = [50, 100, 200, 500, 1000, 2000, 3000, 5000, 8000, 12000]
    levels = [-36, -24, -18, -12, -9, -6, -3, -1]
    segments, layout, position = [], [], PAD
    gap = np.zeros(int(0.5 * RATE))
    for f in freqs:
        for level in levels:
            x = tone(f, 1.5, level)
            layout.append({"freq": f, "level": level, "start": position, "seconds": 1.5})
            segments += [x, gap]
            position += 2.0
    mono = np.concatenate(segments)
    save(folder, "tones", pad(np.column_stack([mono, mono])))
    plan["files"]["tones"] = {"kind": "tones", "segments": layout}

    # level steps: quiet, loud, quiet, for attack and release
    for f in (80, 1000, 5000):
        t =np.arange(int(9.0 * RATE)) / RATE
        level = np.where((t >= 3) & (t < 6), db(-6), db(-30))
        x = level * np.sin(2 * np.pi * f * t)
        name = f"step_{f}"
        save(folder, name, pad(np.column_stack([x, x])))
        plan["files"][name] = {"kind": "step", "freq": f, "low": -30, "high": -6, "at": [3.0, 6.0]}

    # staircase: 50 Hz from -40 to 0 dBFS in 1 dB steps, 0.4 s each, for fine static curves
    for f in (50,):
        steps = list(range(-40, 1))
        t = np.arange(int(0.4 * RATE)) / RATE
        x = np.concatenate([db(level) * np.sin(2 * np.pi * f * (t + i * 0.4)) for i, level in enumerate(steps)])
        name = f"stair_{f}"
        save(folder, name, pad(np.column_stack([x, x])))
        plan["files"][name] = {"kind": "stair", "freq": f, "levels": steps, "seconds": 0.4}

    (folder / "plan.json").write_text(json.dumps(plan, indent=1))
    print(f"{len(plan['files'])} files in {folder}")


if __name__ == "__main__":
    main()
