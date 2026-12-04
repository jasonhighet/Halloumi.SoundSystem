"""Runs the test signals through the real Ozone Free with chosen settings.

    py -I run.py <work folder> <signals folder> <out folder> <setting name> [field=value ...] [--only a,b]

The work folder holds OzoneProbe.exe, the BASS DLLs and Plugins\\dsp_iZOzoneFree.dll with its OzoneFree folder
(copies: the preset file there is rewritten). Ozone plays the first settings block of OzoneFree\\iZOzone.cfg,
read when the plug-in loads, so each setting is a separate run. Fields not given keep Default's value.
"""
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

# the first settings block in iZOzone.cfg: 32 floats from byte 30 (see docs/ozone-research.md)
BLOCK_START = 30
FIELDS = [
    "in_gain", "out_gain",
    "eq_f1", "eq_f2", "eq_f3", "eq_f4",
    "eq_g1", "eq_g2", "eq_g3", "eq_g4",
    "eq_q1", "eq_q2", "eq_q3", "eq_q4",
    "bass_cutoff", "bass_gain", "bass_threshold", "bass_ratio",
    "lim_threshold", "lim_unknown", "lim_margin", "lim_release",
    "sat_cutoff", "sat_amount", "sat_mix",
    "room_size", "room_damping", "room_wet", "room_dry", "room_width",
    "widen", "widen_cutoff",
]

# each module switched off, for measuring one at a time
OFF = {
    "eq": {"eq_g1": 0, "eq_g2": 0, "eq_g3": 0, "eq_g4": 0},
    "bass": {"bass_gain": 0, "bass_threshold": 0},
    "lim": {"lim_threshold": 0, "lim_margin": 0},
    "sat": {"sat_amount": 0},
    "room": {"room_wet": 0},
    "widen": {"widen": 0},
}


def read_block(cfg):
    data = cfg.read_bytes()
    return dict(zip(FIELDS, struct.unpack_from("<32f", data, BLOCK_START)))


def write_block(original, target, values):
    data = bytearray(original.read_bytes())
    struct.pack_into("<32f", data, BLOCK_START, *[values[f] for f in FIELDS])
    target.write_bytes(bytes(data))


def settings(overrides):
    """'off=eq,room' switches modules off; 'only=sat' switches every other module off; field=value sets one."""
    values = {}
    for item in overrides:
        key, value = item.split("=", 1)
        if key in ("off", "only"):
            names = value.split(",")
            for module, fields in OFF.items():
                if (key == "off" and module in names) or (key == "only" and module not in names):
                    values.update(fields)
        else:
            if key not in FIELDS:
                raise SystemExit(f"unknown field {key}")
            values[key] = float(value)
    return values


def main():
    work, signals, out, name = (Path(a) for a in sys.argv[1:5])
    rest = sys.argv[5:]
    only = None
    if "--only" in rest:
        i = rest.index("--only")
        only = set(rest[i + 1].split(","))
        rest = rest[:i] + rest[i + 2:]

    cfg = work / "Plugins" / "OzoneFree" / "iZOzone.cfg"
    original = work / "iZOzone.original.cfg"
    if not original.exists():
        shutil.copy(cfg, original)

    values = read_block(original)
    values.update(settings(rest))
    write_block(original, cfg, values)

    target = out / str(name)
    target.mkdir(parents=True, exist_ok=True)
    (target / "settings.txt").write_text("\n".join(f"{f}={values[f]:g}" for f in FIELDS))

    inputs = sorted(p for p in signals.glob("*.wav") if only is None or p.stem in only)
    args = [str(work / "OzoneProbe.exe"), str(work / "Plugins" / "dsp_iZOzoneFree.dll")]
    for p in inputs:
        args += [str(p), str(target / p.name)]
    try:
        result = subprocess.run(args, cwd=work, capture_output=True, text=True, timeout=600, env=os.environ)
    finally:
        shutil.copy(original, cfg)
    if result.returncode != 0:
        raise SystemExit(f"OzoneProbe failed {result.returncode}: {result.stderr}")
    print(f"{name}: {len(inputs)} files")


if __name__ == "__main__":
    main()
