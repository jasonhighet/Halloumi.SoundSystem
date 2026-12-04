"""Lists the recorded runs: what each changed from Default, and which signals it holds, as a Markdown table.

    py -I list_runs.py <out folder> > ../../docs/measurement-runs-table.md

Runs recorded by run.py have a settings.txt (the 32 fields as played). Runs without one were recorded through
SoundSystem by VstProbe (hs_*).
"""
import sys
from pathlib import Path

DEFAULT = {
    "in_gain": 0, "out_gain": 0, "eq_f1": 20, "eq_f2": 250, "eq_f3": 1500, "eq_f4": 20000,
    "eq_g1": -30, "eq_g2": 0, "eq_g3": 0, "eq_g4": -13.8, "eq_q1": 12, "eq_q2": 0.3, "eq_q3": 0.3, "eq_q4": 0.8,
    "bass_cutoff": 125.8, "bass_gain": 11.4, "bass_threshold": -15.9, "bass_ratio": 4.5,
    "lim_threshold": -1.8, "lim_unknown": 20, "lim_margin": -2.8, "lim_release": 500,
    "sat_cutoff": 2932, "sat_amount": 7.1, "sat_mix": 100,
    "room_size": 0.47, "room_damping": 0.73, "room_wet": 0.07, "room_dry": 0.93, "room_width": 2.19,
    "widen": 0.75, "widen_cutoff": 200,
}

# the values run.py's only=/off= switch a module off with (keep in step with run.py's OFF)
OFF = {
    "eq": {"eq_g1": 0, "eq_g2": 0, "eq_g3": 0, "eq_g4": 0},
    "bass": {"bass_gain": 0, "bass_threshold": 0},
    "lim": {"lim_threshold": 0, "lim_margin": 0},
    "sat": {"sat_amount": 0},
    "room": {"room_wet": 0},
    "widen": {"widen": 0},
}


def describe(values):
    """Modules fully off, then any other field that differs from Default."""
    off = [m for m, fields in OFF.items() if all(abs(values.get(k, 1e9) - v) < 1e-4 for k, v in fields.items())]
    covered = {k for m in off for k in OFF[m]}
    changed = [f"{k}={values[k]:g}" for k in DEFAULT
               if k in values and k not in covered and abs(values[k] - DEFAULT[k]) > 1e-3]
    parts = []
    if off:
        parts.append("off: " + ", ".join(off))
    parts += changed
    return "; ".join(parts) if parts else "Default"


def main():
    out = Path(sys.argv[1])
    print("| Run | Settings (off: modules switched off; then fields that differ from Default) | Signals |")
    print("|---|---|---|")
    for run in sorted(p for p in out.iterdir() if p.is_dir()):
        wavs = sorted(p.stem for p in run.glob("*.wav"))
        signals = "all" if len(wavs) >= 10 else ", ".join(wavs)
        settings = run / "settings.txt"
        if settings.exists():
            values = {}
            for line in settings.read_text().splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    values[k.strip()] = float(v)
            text = describe(values)
        else:
            text = "SoundSystem through VstProbe (no settings.txt)"
        print(f"| `{run.name}` | {text} | {signals} |")


if __name__ == "__main__":
    main()
