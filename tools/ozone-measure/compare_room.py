"""Compares Ozone's room (wet part only) with Freeverb at the same settings.

    py -I compare_room.py <signals> <out> <room run> <dry-only run> size damping wet dry width [dry_ref]

The room run has the room on; the dry-only run has wet 0 and dry = dry_ref (default 0.5), with the same
output gain. The wet part is the room run's response minus the dry-only run's, scaled for the dry level.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from analyse import Measure  # noqa: E402
from freeverb import freeverb  # noqa: E402


def edc(ir):
    e = np.cumsum((ir ** 2)[::-1])[::-1]
    return 10 * np.log10(e / e[0] + 1e-30)


def main():
    signals, out, room_run, dry_run = sys.argv[1:5]
    size, damping, wet, dry, width = (float(v) for v in sys.argv[5:10])
    dry_ref = float(sys.argv[10]) if len(sys.argv) > 10 else 0.5
    m = Measure(signals, out)
    rate, room = m.transfer(room_run, -24)
    _, base = m.transfer(dry_run, -24)
    peak = int(np.argmax(np.abs(base["LL"][:rate])))
    length = int(1.5 * rate)
    wet_ll = room["LL"][peak:peak + length] - dry / dry_ref * base["LL"][peak:peak + length]
    wet_lr = room["LR"][peak:peak + length] - dry / dry_ref * base["LR"][peak:peak + length]
    # the plug-in's dry path is a short filter, not a pure delay (its band splits): the room is fed through
    # the same filter, so Freeverb's output is passed through the dry path's response, taken back to unity
    dry_path = base["LL"][peak - 200:peak + 2000] / (dry_ref * 2)

    impulse = np.zeros(length)
    impulse[0] = 1.0
    fl, fr = freeverb(impulse, np.zeros(length), size, damping, wet, 0.0, width)
    fl = np.convolve(fl, dry_path)[200:200 + length]
    fr = np.convolve(fr, dry_path)[200:200 + length]

    def report(name, measured, model):
        first_m = np.argmax(np.abs(measured) > 0.05 * np.max(np.abs(measured)))
        first_f = np.argmax(np.abs(model) > 0.05 * np.max(np.abs(model)))
        em, ef = np.sum(measured ** 2), np.sum(model ** 2)
        # best alignment within +-5 ms, then correlation
        best = max(range(-220, 221), key=lambda s: np.dot(np.roll(model, s)[:length], measured))
        corr = np.dot(np.roll(model, best), measured) / np.sqrt(em * ef)
        dm, df = edc(measured), edc(model)
        t60 = [np.argmax(d < -30) / rate * 2 for d in (dm, df)]
        print(f"{name}: energy measured {10 * np.log10(em):.2f} dB, Freeverb {10 * np.log10(ef):.2f} dB; "
              f"onset {first_m / rate * 1000:.1f} vs {first_f / rate * 1000:.1f} ms; "
              f"best shift {best} samples, correlation {corr:.3f}; RT60 (from T30) {t60[0]:.2f} vs {t60[1]:.2f} s")

    report("L>L", wet_ll, fl)
    report("L>R", wet_lr, fr)
    print("energy decay, dB (measured / Freeverb), L>L")
    dm, df = edc(wet_ll), edc(fl)
    for t in (0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0):
        i = int(t * rate)
        print(f"  {t * 1000:6.0f} ms  {dm[i]:7.2f} {df[i]:7.2f}")
    np.savez(Path(out) / f"room_{room_run}.npz", wet_ll=wet_ll, wet_lr=wet_lr, fv_ll=fl, fv_lr=fr, rate=rate)


if __name__ == "__main__":
    main()
