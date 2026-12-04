"""Jezar's Freeverb (public domain, 2000), as a reference to compare Ozone's room simulator against.

Constants are Freeverb's own tuning at 44.1 kHz. Ozone's room controls are Freeverb's (size, damping, wet,
dry, width), with width allowed past 1 (Ozone's goes to 3).
"""
import numpy as np

COMBS = [1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617]
ALLPASSES = [556, 441, 341, 225]
SPREAD = 23
FIXED_GAIN = 0.015
SCALE_WET, SCALE_DRY, SCALE_DAMP, SCALE_ROOM, OFFSET_ROOM = 3.0, 2.0, 0.4, 0.28, 0.7


def comb(x, delay, feedback, damp):
    out = np.zeros_like(x)
    buf = np.zeros(delay)
    store = 0.0
    i = 0
    for n in range(len(x)):
        y = buf[i]
        store = y * (1 - damp) + store * damp
        buf[i] = x[n] + store * feedback
        out[n] = y
        i += 1
        if i == delay:
            i = 0
    return out


def allpass(x, delay, feedback=0.5):
    out = np.zeros_like(x)
    buf = np.zeros(delay)
    i = 0
    for n in range(len(x)):
        b = buf[i]
        out[n] = -x[n] + b
        buf[i] = x[n] + b * feedback
        i += 1
        if i == delay:
            i = 0
    return out


def wet_bank(x, size, damping, spread):
    feedback = size * SCALE_ROOM + OFFSET_ROOM
    damp = damping * SCALE_DAMP
    y = sum(comb(x, d + spread, feedback, damp) for d in COMBS)
    for d in ALLPASSES:
        y = allpass(y, d + spread)
    return y


def freeverb(left, right, size, damping, wet, dry, width):
    """Returns (left out, right out)."""
    x = (left + right) * FIXED_GAIN
    wl = wet_bank(x, size, damping, 0)
    wr = wet_bank(x, size, damping, SPREAD)
    wet1 = wet * SCALE_WET * (width / 2 + 0.5)
    wet2 = wet * SCALE_WET * ((1 - width) / 2)
    return (wl * wet1 + wr * wet2 + left * dry * SCALE_DRY,
            wr * wet1 + wl * wet2 + right * dry * SCALE_DRY)
