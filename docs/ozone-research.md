# iZotope Ozone Free for Winamp — what it does

Research for building our own version of the old Winamp plug-in, so its sound works without a 32-bit Winamp DSP. Every module has been measured on the real plug-in (see [Measured behaviour](#measured-behaviour)). The rebuild is this repo's plug-in, Halloumi SoundSystem: [Learned while building it](#learned-while-building-it) has what building and testing it added to this research, and [README.md](../README.md) how close it is.

This research was done in the Halloumi.Shuffler repo on 2026-12-04 and moved here on 2026-12-05.

## The plug-in

- `C:\Program Files (x86)\Winamp\Plugins\dsp_iZOzoneFree.dll`, dated 2001, "Ozone Free 1.0" (registry `HKCU\Software\iZotope\Ozone\Winamp2`).
- Its install folder `Plugins\OzoneFree\` holds the help file `iZOzone.chm` (it decompiles with `hh.exe -decompile`) and the presets in `iZOzone.cfg`. Everything below comes from those two files unless marked **inferred**.
- iZotope describes it as "models of vintage analog equipment": warmth, fullness, fidelity and depth. Ozone Free plays only its nine presets. The full version had the same engine, with about 30 adjustable controls and about 200 more presets.

## The three modules

### 1. Valve Equalizer (Ctrl+1)

A four-band parametric EQ. Each band has a frequency, a gain (±30 dB) and a width. The help says the width works like Q: 0.2–0.3 is wide, 1.5–2.5 is narrow, and 12 notches out hum. Any band can go anywhere from 20 Hz to 20 kHz. Nothing says that bands 1 and 4 are shelves. The hum presets put all four bands in a row as peaking notches.

Its selling point was a smooth EQ "reminiscent of classic valve equalizers" that avoids phase problems. The help doesn't say how it is built (minimum-phase biquads or something else).

### 2. Room Simulator (Ctrl+2)

| Control | Range in the help | Notes |
|---|---|---|
| Room Size | 0.1–0.8+ | Bigger room |
| Damping | 0.1 (tile, glass) – 1.0 (carpet) | Takes the highs out of the reflections |
| Dry/Wet Mix | 0–70 % | Stored as separate wet and dry levels |
| Room Width | 0–3.0 (1–3 sounds natural) | Moves the side walls apart |
| Speaker Widening | −1.0 … +1.0 | Negative brings headphone sound in front of you |
| Widening Cutoff | Hz, default 200 | Only frequencies above this are widened. Below 150 Hz spreads the bass |

iZotope says it is "not a 3D sound process". It adds a room's reflections and widens the stereo image without upsetting the phase.

**Inferred:** room size, damping, wet, dry and width are exactly Freeverb's controls. Freeverb is Jezar's public-domain reverb from 2000, and Ozone came out in 2001. The room is probably Freeverb or something very close to it, with the width range stretched to 0–3. Speaker widening is probably mid/side gain applied above a crossover at the cutoff.

### 3. Tube Amplifier (Ctrl+3)

Three effects, each can be switched off on its own:

- **Bass Compression:** a compressor on the low band only. The controls are Cutoff (Hz), Threshold (dB), Ratio (the help suggests 2–5) and Gain (dB). The Simple view has one Boost knob (0–22) that lowers the threshold and raises the gain together. The help calls it "turning up the bass when it's soft and down when it's loud". With a cutoff of 300–500 Hz it sounds warmer rather than just bassier.
- **Tube Limiting:** smooth limiting across the whole range. The controls are Threshold (default about −3 dB), Margin (how much the limited signal is turned back up; 0 dB means all the way) and Release ("lower is smoother, higher is punchier"). It's makeup-gain loudness: soft parts come up, loud parts are held back.
- **Tube Saturation:** distortion on the high frequencies only, for "sparkle", "air" and "presence". The controls are Cutoff (Hz; only frequencies above it are saturated), Amount (about 4.5 is subtle, sparkle shows by 7) and Mix (normally 100 %). Turned down to about 1 kHz it gets harsh. The help suggests it to "cut through club noise".

There are also input and output gain, and Invert L / Invert R / Mono / Swap. The help also mentions a phase meter.

## How the presets are stored

Each preset in `iZOzone.cfg` is a block of 32-bit floats, then a two-byte marker, then a length (the name's length plus one), then the name. The settings for each name come after it. The first block in the file has no name: it's the settings the plug-in loads with, Ozone Free's Default (confirmed by measurement, see below).

The order of the fields, worked out by comparing presets ("less bass" changes only bass gain and threshold, "less sparkle" only saturation amount, "without room sim" sets wet to 0):

| # | Field | Default |
|---|---|---|
| 1 | Input gain dB | 0 |
| 2 | Output gain dB | 0 |
| 3–6 | EQ frequencies, Hz | 20, 250, 1500, 20000 |
| 7–10 | EQ gains, dB | −30, 0, 0, −13.8 |
| 11–14 | EQ widths (Q) | 12, 0.3, 0.3, 0.8 |
| 15 | Bass compression cutoff, Hz | 126 |
| 16 | Bass compression gain, dB | 11.4 |
| 17 | Bass compression threshold, dB | −15.9 |
| 18 | Bass compression ratio | 4.5 |
| 19 | Limiter threshold, dB | −1.8 |
| 20 | Limiter ratio (measured; 20 in every preset) | 20 |
| 21 | Limiter margin, dB | −2.8 |
| 22 | Limiter release (probably ms) | 500 |
| 23 | Saturation cutoff, Hz | 2932 |
| 24 | Saturation amount | 7.1 |
| 25 | Saturation mix, % | 100 |
| 26 | Room size | 0.47 |
| 27 | Room damping | 0.73 |
| 28 | Room wet | 0.07 |
| 29 | Room dry | 0.93 |
| 30 | Room width | 2.19 |
| 31 | Speaker widening | 0.75 |
| 32 | Widening cutoff, Hz | 200 |

Read in plain terms, the default sound is:

- A narrow notch at 20 Hz (a subsonic cut).
- A broad −13.8 dB cut centred on 20 kHz, which tames the very top. The saturation then puts back "sparkle" with harmonics from about 3 kHz up.
- Strong bass compression below 126 Hz: about 16 dB of threshold made up with 11 dB of gain.
- Gentle limiting just below full scale.
- 7 % of a medium, fairly damped room.
- Strong widening above 200 Hz.

### The Ozone Free presets

| Preset | EQ (f / gain / Q) | Bass comp (cut / gain / thr / ratio) | Limiter (thr / margin / rel) | Saturation (cut / amt / mix) | Room (size / damp / wet / dry / width) | Widening (amt / cut) |
|---|---|---|---|---|---|---|
| Default | 20/−30/12, 250/0, 1500/0, 20k/−13.8/0.8 | 126 / 11.4 / −15.9 / 4.5 | −1.8 / −2.8 / 500 | 2932 / 7.1 / 100 | .47 / .73 / .07 / .93 / 2.19 | .75 / 200 |
| Default, less sparkle | same | 126 / 11.4 / −15.9 / 3.85 | −1.78 / −2.29 / 500 | 3415 / **2.8** / 100 | .47 / .74 / .07 / .93 / 2.19 | .75 / 200 |
| Default, less bass | same | 126 / **8.58 / −12.66** / 3.85 | −1.78 / −2.29 / 500 | 3415 / 7.12 / 100 | same | same |
| Subtle analog modeling | 60/0/.2, 626/−.07/.3, 1714/−3.35/1.52, 8081/−.95/.3 | 238 / 2.98 / −5.73 / 4.46 | −1.53 / −2.16 / 500 | 4381 / 3.94 / 100 | .45 / .81 / .05 / .65 / 1.96 | .58 / 702 |
| Extra wide sound | 20/−30/12, 269/−1.6, 2952/−1.38/.42, 20k/−18.6/.8 | 152 / 11.4 / −15.9 / 3.85 | −1.78 / −2.29 / 500 | 3415 / 7.5 / 100 | .57 / .62 / .08 / .62 / 3.0 | 1.0 / 28 |
| Warm and airy | 20/−30/12, 349/−1.82/.91, 2463/−1.6/.63, 20k/−.29/.8 | 205 / 8.39 / −15.9 / 3.24 | −1.78 / −2.29 / 500 | 9856 / 8.01 / 100 | .62 / .64 / .05 / .65 / 2.19 | .47 / 200 |
| For headphone listening | 21/−29.6/6.1, 89/+2.1/.47, 502/−2.0/.59, 15.4k/+2.8/.21 | 205 / 10.25 / −14.6 / 3.85 | −1.78 / −2.25 / 500 | 5831 / 8.26 / 100 | .47 / .5 / .07 / .63 / 2.42 | **−0.68** / 220 |

(The three "Free FX" presets, phone, next door and department store, are novelty effects and are left out.) All 219 presets, including the full version's genre and artist presets, decode the same way. The table extracted from them is [`tools/ozone-measure/presets.tsv`](../tools/ozone-measure/presets.tsv) (names cut to 34 characters, as stored; values rounded).

## Which presets matter

The user mostly listens with **Default**, and sometimes **Default with less bass**. Match those two first. Everything else can wait.

## Measured behaviour

Measured on 2026-12-04 by running test signals through the real plug-in (`tools/ozone-measure/`, see [How it was measured](#how-it-was-measured)). Everything in this section comes from measurement unless marked **inferred**.

The plug-in plays the **first settings block of `iZOzone.cfg`**, read from the folder beside the DLL when it loads. That block is what Ozone Free calls Default. Ozone Free also plays any values written into that block, not only its presets, which is how each module was measured on its own.

Field 20, always 20 in the presets, is the **limiter's ratio** (see below).

### Signal chain

Worked out by switching on two modules at a time:

```text
input gain
  → DC-blocking high-pass (always on, about 1st order, near 23 Hz)
  → Valve EQ (4 peaking biquads)
  → band split:
       low band  (below bass cutoff)       → bass compressor → makeup gain
       high band (above saturation cutoff) → saturation, blended by Mix
     + widening on the side signal above the widening cutoff
  → Freeverb room (wet + dry×2)
  → tube limiter (always on: threshold 0 still caps at 0 dBFS)
  → output gain
  → brick-wall low-pass at about 19.5 kHz (−3 dB at 19.5 kHz, −40 dB at 20 kHz)
```

- The EQ comes before the saturation: a notch at 9 kHz doesn't touch the 9 kHz harmonic of a 3 kHz tone. It also comes before the bass compressor: an EQ boost at 60 Hz makes the compressor work harder.
- The saturation comes before the room, and the room before the limiter. With the limiter on, a loud tone's reverb tail comes out about 7 dB stronger relative to the tone: the quiet tail gets the limiter's full makeup gain while the tone is limited.
- The widening comes before the room. The reverb tail isn't widened, and Freeverb takes L+R as its input, so it never hears the side signal.
- Delay: about **202 samples (4.6 ms)**. The splits are linear-phase, so they need that much look-ahead.
- **Inferred:** the brick-wall low-pass and the ripple before the main peak in the impulse response point to 2× oversampling, probably for the saturation.

### The band splits are never quite neutral

With every module off (EQ gains 0, compressor gain and threshold 0, saturation amount 0, wet 0, widening 0, dry 0.5), the plug-in isn't flat. Dips of about 1 dB sit at each split frequency (−0.85 dB around 100–125 Hz, −0.2 dB around 4–5 kHz), and they follow the cutoffs when the cutoffs move. With the bass cutoff moved to 500 Hz, the dip there is −13 dB. The bands don't add back up perfectly, and the bass compressor's two bands meet about 55° out of phase.

The bass compressor's high band falls at about 48 dB per octave below the cutoff. Both of its bands are −6 dB at the cutoff, like a Linkwitz-Riley crossover. The exact design wasn't pinned down: the other splits sit in the same path, so there's no clean reference for the phase. **Suggestion for our version:** for the two presets that matter, use the measured "everything off" response as an FIR filter, then add the low band's compressor and the high band's saturation on top of it. That copies the dips exactly.

### Valve EQ

**Exactly the Audio EQ Cookbook peaking biquad** (Robert Bristow-Johnson), at 44.1 kHz, with the preset's frequency, gain and Q. 1 kHz +6 dB Q 1 together with 5 kHz −9 dB Q 0.3 matches within 0.012 dB rms. 60 Hz +8 dB Q 2 matches within 0.05 dB. Default's band 4 (20 kHz, −13.8 dB, Q 0.8) fits within 0.5 dB. Near 20 kHz the brick-wall filter gets in the way, so this is as close as can be measured. Band 1 (20 Hz) can't be measured: the sweeps start at 20 Hz.

### Bass compressor

A fast feed-forward compressor on the low band.

- **Detection is before the makeup gain.** Makeup 10 dB and makeup 0 dB give the same gain reduction.
- Below threshold the low band simply gets the **Gain** in dB (+11.26 dB measured at 50 Hz for Gain 11.4).
- Gain reduction starts at threshold, measured as **RMS** (for a sine, peak − 3 dB): with threshold −25 it starts at an input of −24 dBFS peak.
- **Ratio is a normal ratio.** Gain reduction per dB over threshold, measured: 0.32 (1.5), 0.47 (2), 0.62 (3), 0.71 (4.5), 0.75 (6), 0.81 (10), 0.84 (20), against the textbook 1 − 1/R. High ratios come out a little short because the gain ripples with each waveform cycle.
- **Fit:** RMS detector with **7.8 ms attack and 7.5 ms release** (one-pole), **soft knee about 10 dB**, standard ratio. It fits the 50 Hz curves for seven settings within 0.34 dB rms, and the user's two presets within about 0.5 dB.
- **It's fast enough to shape the waveform.** While compressing, it adds odd harmonics, 3rd at −25 dB on 50 Hz, −34 dB on 100 Hz and −43 dB on 200 Hz, whatever the level. That is the ripple of a fast detector, not a waveshaper: a static curve would distort every frequency alike. **This is a large part of the "warm, punchy" bass.** The fit gets −28/−34/−40 dB, close but not exact.
- Level jumps settle within about 10–20 ms both ways.

Default's curve (gain of a 50 Hz tone against peak input, limiter off):

| Input dBFS | −40…−16 | −14 | −12 | −10 | −8 | −6 | −4 | −2 | 0 |
|---|---|---|---|---|---|---|---|---|---|
| Default | +11.27 | +10.82 | +9.86 | +8.55 | +7.01 | +5.48 | +3.95 | +2.42 | +0.91 |
| Less bass | +8.46 | +8.46 | +8.40 | +7.73 | +6.69 | +5.32 | +3.87 | +2.41 | +0.95 |

So at full scale, both presets end up with the same bass level. "Less bass" only gives less bass when the music is quiet.

### Saturation

**A memoryless soft clipper on the high band:**

> y = g·x / (1 + g·|x|), with **g = 10^(Amount / 20)**, blended with the dry high band by **Mix** (y_out = (1 − mix)·x + mix·y)

- Plotting output samples against input samples gives a single thin curve (scatter −50 dB), so it has no memory.
- It produces only odd harmonics (3rd strongest, 5th about 15 dB below), and they're the same at every frequency above the cutoff.
- Fitted drive: Amount 3 → +3.02 dB, 7.1 → +7.12 dB, 12 → +12.02 dB. The model matches the fundamental's level at every input level within 0.02–0.04 dB.
- Because g > 1, a quiet high band is **boosted** by up to Amount dB (Default: +7.1 dB) and squashed as it gets loud (−1.4 dB at −1 dBFS). The |x| makes it distort even when quiet: the 3rd harmonic is at −33 dB with the input at −24 dBFS. This is the "sparkle". It also explains why Default cuts 20 kHz by 13.8 dB in the EQ.

### Widening

Mid is untouched. **side_out = side × (1 + Widen × H(f))**, where H has the magnitude of a 4th-order Linkwitz-Riley high-pass at the widening cutoff and **zero phase** (linear-phase, fitting within 0.04 dB). Default: side +4.86 dB above about 500 Hz (×1.75), +2.8 dB at 200 Hz. Widen −0.68 (headphones): side −9.9 dB.

### Room

**Exactly Freeverb** (Jezar, public domain, 2000) with its original constants: combs 1116–1617 samples, allpasses 556/441/341/225, stereo spread 23, input gain 0.015, wet×3, dry×2, room = size×0.28 + 0.7, damping = damping×0.4. Ozone's width is Freeverb's width allowed past 1 (wet1 = wet·3·(width/2 + 0.5), wet2 = wet·3·(1 − width)/2).

With Default's settings, Freeverb's impulse response passed through the plug-in's "all off" response matches the measured wet response with **correlation 1.000**. Energy matches within 0.01 dB and RT60 within 0.01 s (1.02 s). `tools/ozone-measure/freeverb.py` is the reference version.

The dry level is doubled like Freeverb's, so Default's dry 0.93 is **+5.4 dB**. Most of Default's loudness comes from this, before the limiter.

### Tube limiter

- Below threshold the gain is **margin − threshold** (Default: −2.8 − (−1.8) = −1.0 dB).
- Above threshold, peaks are held at the threshold and then raised by the same makeup, so the ceiling is the margin. The ratio is **field 20** (20:1 in every preset). Ratio 1 switches limiting off completely, and 100 limits slightly harder.
- Attack is instant (within 5 ms, the resolution of the test).
- Release is exponential, with a time constant of about **Release ÷ 3.75**: about 27 ms at 100, 133 ms at 500 (Default), 530 ms at 2000.
- It's always on. Threshold 0 still caps the inside of the plug-in at 0 dBFS, and the output gain comes after it.

### How it was measured

`tools/ozone-measure/`:

| File | What it does |
|---|---|
| `OzoneProbe.cs` | 32-bit console program: loads the Winamp DSP through BASS_WADSP, runs WAV files through it on decode streams, writes the output. Built with the .NET Framework `csc.exe -platform:x86`. Ozone hangs on unload, so the program terminates itself once its files are written. |
| `signals.py` | Makes the test signals: sweeps (left only and right only, at −40, −24 and −12 dBFS), steady tones (10 frequencies × 8 levels), level steps, and a 50 Hz 1 dB staircase. |
| `run.py` | Writes chosen settings into the first block of a **copy** of `iZOzone.cfg` beside a **copy** of the DLL, then runs the probe. `only=sat` switches every other module off; `field=value` sets one control. |
| `analyse.py` | Frequency response (mid, side, each in→out path), impulse response, tone gain and harmonics, step envelopes, staircase gains. |
| `freeverb.py`, `compare_room.py` | Reference Freeverb, and the check of the room against it. |

Points to watch when measuring:
- The plug-in outputs 16-bit audio, and its limiter caps the inside at 0 dBFS even when "off". For loud signals, set `out_gain=-18`, `room_dry=0.5` (unity), and **`lim_unknown=1`** (limiter ratio 1, fully off).
- The sweeps carry no information below about 22 Hz.
- Measure each module against an "everything off" run with the same cutoffs, not against the input: the splits colour the sound even when they do nothing.

The Bass.Net registration is passed in through the `BASSNET_REG` environment variable (`email|key`, as in `AudioEngineHelper`), so the key isn't copied into the tool.

## Learned while building it

Building SoundSystem and comparing it with these recordings (2026-12-04) added these:

- **The widening keeps mid and side in phase.** Splitting only the side signal with an LR4 crossover rotates its phase at the cutoff against the mid, and left and right then cancel there (L>L dipped to −25 dB at 200 Hz). Putting the mid through the matching all-pass fixed it: L>L now tracks Ozone's within about 1.5 dB. This is what "zero phase relative to the all-off path" above means.
- **The limiter looks ahead.** An instant-attack limiter clamps down mid-waveform. On a bass stem through Default (bass +11.4 dB, so the limiter takes about 9 dB off peaks) it added 6 dB more distortion than Ozone. Looking 3.5 ms ahead and lowering the gain smoothly before each peak brought it within 1 dB of Ozone. **Inferred:** that is where most of Ozone's 202-sample delay goes; "instant attack" above was measured against the delayed output.
- **The limiter holds its peaks.** Without a hold of about 25 ms, the gain follows each bass cycle and adds 5th and 7th harmonics (−39 and −45 dB at 50 Hz, Ozone −58 and −50).
- Ozone itself distorts solo bass audibly with Default: its bass compressor ripples (3rd harmonic −26 dB at 50 Hz when compressing). On the Blackbird bass stem, distortion above 300 Hz is −42.8 dB re the bass, against −44.9 dB for the same EQ and gain with no dynamics.

## Still open

- The exact crossover design of the splits (see above). The FIR suggestion avoids needing it.
- The bass compressor's distortion is 3 dB off at 50 Hz in the fit, and the fit compresses slightly too hard at large overshoots. For the two presets, a lookup table of the measured curves would remove the second issue.
- What the last 42 bytes of each settings block do (all zero in the presets), and the cfg header (`01 6C 0F 00 5B 7A 73 00 …`).
- An end-to-end check on real music (whole tracks, not stems): SoundSystem against the plug-in (`analyse.py diff`, VstProbe for SoundSystem's side).
