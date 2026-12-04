# Halloumi SoundSystem

A VST2 plug-in (64-bit and 32-bit) that recreates the sound of the old iZotope Ozone Free Winamp DSP
(`dsp_iZOzoneFree.dll`, 2001), so it can be used in Halloumi Shuffler's 64-bit build, where Winamp DSPs can't load.
It is built from measurements of the real plug-in, written up in
[docs/ozone-research.md](docs/ozone-research.md). It also builds as a VST3 and a standalone app.

Every Ozone setting is a plug-in parameter, with the same names as the measuring scripts use
(`tools/ozone-measure/run.py`, which calls the limiter ratio `lim_unknown`). Ozone Free's presets are the plug-in's programs:
**Default** and **Less bass** first, then Less sparkle, Subtle, Extra wide, Warm and airy, and Headphones.

## Building

Needs CMake 3.22 or later and Visual Studio 2022 with the C++ desktop tools (Visual Studio 2026 works too once
its C++ tools are installed). Run:

```
build.bat
```

It builds both sizes. The first run downloads JUCE (8.0.17) and takes a few minutes. The VST2 is at
`build\x64\HalloumiSoundSystem_artefacts\Release\VST\Halloumi SoundSystem.dll` (and the same under `build\Win32`
for 32-bit). Copy it to the folder Shuffler loads VST plug-ins from.

The VST2 is built without Steinberg's SDK, from compatibility headers: see [third_party/README.md](third_party/README.md).
It is for personal use.

## The sound chain

As measured on the real plug-in:

1. **Input gain**
2. **DC high-pass**, first order, 23 Hz
3. **Equaliser:** four RBJ peaking filters. Default cuts everything under about 20 Hz hard (−30 dB, Q 12) and
   rolls off the top (−13.8 dB at 20 kHz).
4. At twice the sample rate:
   - the signal is split into three bands with Linkwitz-Riley crossovers at the bass cutoff and the sparkle cutoff;
   - **Bass:** the low band goes through a compressor with an RMS detector (7.8 ms attack, 7.5 ms release, 10 dB soft
     knee, both channels linked). Bass gain is its makeup gain, so quiet bass is lifted by that much;
   - **Sparkle:** the high band is saturated, y = g·x / (1 + g·|x|) with g from the amount in dB, and blended with
     the clean high band by the mix;
   - **Speaker widening:** the side signal above the widening cutoff is turned up by (1 + widening).
5. **Room:** Freeverb, with Ozone's own scaling: dry × 2, wet × 3, and a width that goes past 1.
6. **Limiter:** peak limiter with 3.5 ms of look-ahead. It turns the signal up by margin − threshold and holds peaks
   at the margin. It lowers the gain smoothly before each peak arrives, holds it for 25 ms, then releases with the
   setting divided by 3.75 as a time constant; ratio 1 turns it off. Without the look-ahead and the hold, the gain
   moved mid-waveform and distorted the bass: Default lifts bass by 11.4 dB, so on bass alone the limiter takes
   about 9 dB off.
7. **Output gain**

## How close it is

Measured with `tools/vst-probe` (which hosts the plug-in through BASS_VST, as Shuffler does) on the same test
signals as the real Ozone, Default preset:

- Frequency response: within about 0.3 dB from 300 Hz up; within about 1.5 dB from 20 to 300 Hz.
- Sparkle and limiter at 5 kHz: within 0.1 dB at every level, the same harmonics.
- Loud bass tones: at 50 Hz and 100 Hz within about 1 dB, with the same or less distortion than Ozone.
- A bass stem on its own (Blackbird, 40 s): distortion above 300 Hz −41.8 dB re the bass, Ozone −42.8 dB.
- The plug-in delays the sound by 203 samples (Ozone: 202), and tells the host so.

Still different:

- The limiter is a little cleaner than Ozone's on mid tones when it works hard (3rd harmonic at 1 kHz: −80 dB,
  Ozone −68 dB).
- Ozone's band splits colour the sound a little even with their effects off (dips at the cutoffs). These
  crossovers sum flat.
- Ozone has a brick-wall low-pass at about 19.5 kHz; here only the EQ's top cut and the oversampling filter roll
  off the top.

## Measuring against the real Ozone

See [docs/measuring.md](docs/measuring.md): the real Ozone is driven by `tools/ozone-measure` (32-bit, through
BASS_WADSP), SoundSystem by `tools/vst-probe` (through BASS_VST, as Shuffler hosts it), and the recordings of both
are compared with `tools/ozone-measure/analyse.py`.

## More

- [docs/history.md](docs/history.md): how this came about, where it stands, next steps
- [docs/ozone-research.md](docs/ozone-research.md): what the real plug-in does, module by module
- [docs/shuffler-integration.md](docs/shuffler-integration.md): how Halloumi Shuffler hosts and saves it
- [docs/measurement-runs-table.md](docs/measurement-runs-table.md): every recorded run
