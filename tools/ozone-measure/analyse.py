"""Reads what came out of the plug-in (run.py) and reports what it did.

    py -I analyse.py <signals folder> <out folder> fr    <run> [level] [--window ms]  frequency response, mid/side
    py -I analyse.py <signals folder> <out folder> ir    <run> [level]                delay, room tail
    py -I analyse.py <signals folder> <out folder> tones <run> [freqs]                level in/out and harmonics
    py -I analyse.py <signals folder> <out folder> step  <run> <freq>                 envelope after level steps
    py -I analyse.py <signals folder> <out folder> diff  <run a> <run b> <file>       how close two runs are
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

BANDS = [20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600,
         2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500, 16000, 20000]


def load(path):
    rate, data = wavfile.read(path)
    return rate, data.astype(np.float64) / 32768


def db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-12))


class Measure:
    def __init__(self, signals, out):
        self.signals = Path(signals)
        self.out = Path(out)
        self.plan = json.loads((self.signals / "plan.json").read_text())

    def pair(self, run, name):
        rate, x = load(self.signals / f"{name}.wav")
        _, y = load(self.out / run / f"{name}.wav")
        return rate, x, y

    def transfer(self, run, level):
        """Impulse responses [input side][output channel] by deconvolving the sweeps; level is the sweep's dB."""
        irs = {}
        for side, column in (("L", 0), ("R", 1)):
            rate, x, y = self.pair(run, f"sweep_{side}_{-level}")
            n = 1 << int(np.ceil(np.log2(2 * len(x))))
            X = np.fft.rfft(x[:, column], n)
            f = np.fft.rfftfreq(n, 1 / rate)
            # regularised inverse: only trusted between the sweep's own limits
            inside = (f > 22) & (f < 19500)
            inverse = np.where(inside, np.conj(X) / (np.abs(X) ** 2 + 1e-9 * np.max(np.abs(X)) ** 2), 0)
            for out_column, out_name in ((0, "L"), (1, "R")):
                Y = np.fft.rfft(y[:, out_column], n)
                irs[side + out_name] = np.fft.irfft(Y * inverse, n)
        return rate, irs

    def bands(self, run, level, window_ms):
        """Band levels (dB) of mid, side and each in>out path; window_ms limits the impulse response."""
        rate, irs = self.transfer(run, level)
        peak = int(np.argmax(np.abs(irs["LL"][: rate])))
        start = max(0, peak - int(0.005 * rate))
        length = int((window_ms or 1000) / 1000 * rate)
        cut = {k: v[start:start + length] for k, v in irs.items()}
        n = 1 << int(np.ceil(np.log2(len(cut["LL"]) * 2)))
        n = max(n, 1 << 16)
        H = {k: np.fft.rfft(v, n) for k, v in cut.items()}
        f = np.fft.rfftfreq(n, 1 / rate)
        # mid in -> mid out, side in -> side out; cross terms from left in -> right out
        H["mid"] = (H["LL"] + H["RL"] + H["LR"] + H["RR"]) / 2
        H["side"] = (H["LL"] - H["RL"] - H["LR"] + H["RR"]) / 2
        rows = {}
        for b in BANDS:
            lo, hi = b / 2 ** (1 / 12), b * 2 ** (1 / 12)
            sel = (f >= lo) & (f < hi)
            rows[b] = {k: 10 * np.log10(np.mean(np.abs(H[k][sel]) ** 2) + 1e-24)
                       for k in ("mid", "side", "LL", "LR", "RR", "RL")}
        return peak, rows

    def response(self, run, level=-24, window_ms=100):
        """Complex mid and side responses at full resolution: (freqs, mid, side, peak sample)."""
        rate, irs = self.transfer(run, level)
        peak = int(np.argmax(np.abs(irs["LL"][: rate])))
        start = max(0, peak - int(0.005 * rate))
        length = int(window_ms / 1000 * rate)
        H = {k: np.fft.rfft(v[start:start + length], 1 << 16) for k, v in irs.items()}
        f = np.fft.rfftfreq(1 << 16, 1 / rate)
        mid = (H["LL"] + H["RL"] + H["LR"] + H["RR"]) / 2
        side = (H["LL"] - H["RL"] - H["LR"] + H["RR"]) / 2
        return f, mid, side, peak

    def fr(self, run, level=-24, window_ms=None, ref=None):
        peak, rows = self.bands(run, level, window_ms)
        if ref:
            _, base = self.bands(ref, level, window_ms)
            rows = {b: {k: v - base[b][k] if k in ("mid", "side", "LL", "RR") else v for k, v in r.items()}
                    for b, r in rows.items()}
        print(f"run {run}{' re ' + ref + ' (mid, side, L>L, R>R)' if ref else ''}, sweep {level} dBFS, "
              f"direct sound {peak} samples in, window {window_ms or 1000} ms")
        print(f"{'Hz':>7} {'mid':>7} {'side':>7} {'L>L':>7} {'L>R':>7} {'R>R':>7} {'R>L':>7}")
        for b, r in rows.items():
            print(f"{b:7g} " + " ".join(f"{r[k]:7.2f}" for k in ("mid", "side", "LL", "LR", "RR", "RL")))

    def ir(self, run, level=-24):
        rate, irs = self.transfer(run, level)
        ll = irs["LL"]
        peak = int(np.argmax(np.abs(ll[: rate])))
        print(f"run {run}: direct peak at sample {peak} ({peak / rate * 1000:.2f} ms), value {ll[peak]:+.4f}")
        # energy after the direct sound, in 10 ms slices, both outputs
        energy = ll ** 2 + irs["LR"] ** 2
        total = np.sum(energy[peak - 50: peak + rate * 3])
        print("time ms   energy dB re total (L in, both outs)")
        for t in [0, 1, 2, 5, 10, 20, 30, 50, 75, 100, 150, 200, 300, 500, 750, 1000, 1500, 2000]:
            i = peak + int(t / 1000 * rate)
            seg = energy[i: i + int(0.005 * rate)]
            print(f"{t:7} {10 * np.log10(np.sum(seg) / total + 1e-24):8.2f}")
        # the first reflections: biggest peaks in the first 100 ms after the direct sound
        early = np.abs(ll[peak + 20: peak + int(0.1 * rate)])
        tops = np.argsort(early)[-12:][::-1]
        print("strongest early taps L>L (ms after direct, dB re direct):",
              ", ".join(f"{(t + 20) / rate * 1000:.2f}:{db(early[t] / abs(ll[peak])):.1f}" for t in sorted(tops)))
        early_r = np.abs(irs["LR"][peak - 20: peak + int(0.1 * rate)])
        tops = np.argsort(early_r)[-8:][::-1]
        print("strongest taps L>R (ms after direct, dB re direct):",
              ", ".join(f"{(t - 20) / rate * 1000:.2f}:{db(early_r[t] / abs(ll[peak])):.1f}" for t in sorted(tops)))

    def tones(self, run, freqs=None):
        rate, x, y = self.pair(run, "tones")
        print(f"run {run}: out level of the tone (dB re input, L and R), harmonics 2-7 dB re the fundamental (L)")
        for seg in self.plan["files"]["tones"]["segments"]:
            f, level = seg["freq"], seg["level"]
            if freqs and f not in freqs:
                continue
            i0 = int((seg["start"] + 0.4) * rate)
            i1 = i0 + rate  # 1 s from 0.4 s in: settled
            w = np.hanning(i1 - i0)
            def spectrum(sig):
                return np.fft.rfft(sig[i0:i1] * w)
            def at(S, freq):
                k = int(round(freq * (i1 - i0) / rate))
                return np.sqrt(np.sum(np.abs(S[max(k - 2, 0):k + 3]) ** 2))
            Sx = spectrum(x[:, 0])
            SL, SR = spectrum(y[:, 0]), spectrum(y[:, 1])
            ref = at(Sx, f)
            gl, gr = db(at(SL, f) / ref), db(at(SR, f) / ref)
            fund = at(SL, f)
            harm = [db(at(SL, f * h) / fund) if f * h < rate / 2 - 500 else np.nan for h in range(2, 8)]
            # everything that is not the fundamental: noise, harmonics and anything else, re the fundamental
            power = np.abs(SL) ** 2
            k = int(round(f * (i1 - i0) / rate))
            rest = np.sum(power) - np.sum(power[max(k - 3, 0):k + 4])
            thd = 10 * np.log10(rest / fund ** 2 + 1e-24)
            print(f"{f:6} Hz {level:4} dB  out {gl:+6.2f} {gr:+6.2f}  (abs {level + gl:+6.2f})  "
                  + " ".join(f"{h:6.1f}" for h in harm) + f"  rest {thd:6.1f}")

    def step(self, run, freq):
        rate, x, y = self.pair(run, f"step_{freq}")
        pad = self.plan["pad"]
        hop = int(0.002 * rate)
        win = max(int(2 * rate / freq), int(0.004 * rate))
        def env(sig):
            p = sig ** 2
            c = np.concatenate([[0], np.cumsum(p)])
            idx = np.arange(0, len(sig) - win, hop)
            return idx / rate, 10 * np.log10((c[idx + win] - c[idx]) / win * 2 + 1e-24)
        t, ex = env(x[:, 0])
        _, ey = env(y[:, 0])
        gain = ey - ex
        print(f"run {run}: gain (out - in, L) around each step, {freq} Hz, -30 -> -6 at {pad + 3} s, back at {pad + 6} s")
        for at in (pad + 3, pad + 6):
            print(f"  step at {at} s")
            for dt in [-0.1, 0.002, 0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0, 2.9]:
                i = np.searchsorted(t, at + dt)
                print(f"    {dt * 1000:7.0f} ms  gain {gain[i]:+6.2f} dB")

    def stair(self, run, freq=50, ref=None):
        """Gain of the fundamental at each step of the staircase (the last 0.2 s of each 0.4 s step)."""
        def gains(r):
            rate, x, y = self.pair(r, f"stair_{freq}")
            info = self.plan["files"][f"stair_{freq}"]
            out = {}
            for i, level in enumerate(info["levels"]):
                a = int((self.plan["pad"] + i * info["seconds"] + 0.2) * rate)
                n = int(0.2 * rate)
                t = np.arange(n) / rate
                basis = np.exp(-2j * np.pi * freq * t)
                out[level] = db(abs(np.dot(y[a:a + n, 0], basis)) / abs(np.dot(x[a:a + n, 0], basis)))
            return out
        g = gains(run)
        if ref:
            base = gains(ref)
            g = {k: v - base[k] for k, v in g.items()}
        return g

    def diff(self, a, b, name):
        _, ya = load(self.out / a / f"{name}.wav")
        _, yb = load(self.out / b / f"{name}.wav")
        n = min(len(ya), len(yb))
        d = ya[:n] - yb[:n]
        print(f"{a} vs {b} on {name}: difference {db(np.sqrt(np.mean(d ** 2)) / np.sqrt(np.mean(ya[:n] ** 2))):.1f} dB re signal")


def main():
    signals, out, cmd = sys.argv[1], sys.argv[2], sys.argv[3]
    args = sys.argv[4:]
    m = Measure(signals, out)
    if cmd == "fr":
        options = {}
        for flag in ("--window", "--ref"):
            if flag in args:
                i = args.index(flag)
                options[flag] = args[i + 1]
                args = args[:i] + args[i + 2:]
        window = float(options["--window"]) if "--window" in options else None
        m.fr(args[0], int(args[1]) if len(args) > 1 else -24, window, options.get("--ref"))
    elif cmd == "ir":
        m.ir(args[0], int(args[1]) if len(args) > 1 else -24)
    elif cmd == "tones":
        m.tones(args[0], [int(f) for f in args[1].split(",")] if len(args) > 1 else None)
    elif cmd == "step":
        m.step(args[0], int(args[1]))
    elif cmd == "diff":
        m.diff(args[0], args[1], args[2])


if __name__ == "__main__":
    main()
