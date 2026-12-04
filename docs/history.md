# How SoundSystem came about, and where it stands

A hand-over for whoever picks this up next (person or AI session). The research itself is in
[ozone-research.md](ozone-research.md), the measuring how-to in [measuring.md](measuring.md), and Shuffler's side in
[shuffler-integration.md](shuffler-integration.md).

## The user and what they want

- The user DJs with their own application, Halloumi Shuffler (`E:\Github\Halloumi.Shuffler`). They have loved
  the sound of an old Winamp DSP for years: **iZotope Ozone Free** (`dsp_iZOzoneFree.dll`, 2001), which they call
  "Isotope". In their words: "a very old Winamp version that I really enjoy the sound of". The modern iZotope
  Ozone is a mastering tool and doesn't sound the same.
- Shuffler now has a 64-bit build, and Winamp DSPs are 32-bit only. Rather than bridge the old DLL, they chose to
  **recreate it**: "Creating our own version of it... as much as possible."
- They use **Default** mostly, and **Default with less bass** sometimes. Match those two first.
- They chose **a JUCE C++ VST2**, with the unofficial VST2 headers ("it's just for me"), in its own repo outside
  Shuffler, named **Halloumi.SoundSystem**. From 2026-12-05 they work on the plug-in here.
- The user has **dyspraxia**: the UI needs big click targets and menus; no fine drags, double-clicks or keyboard
  shortcuts. In the plug-in's editor: big preset buttons, and sliders that jump to where you click.
- They like documentation as Markdown files rather than long code comments.
- Don't commit unless they ask. Their email and licence details are private, and the Bass.Net key must never
  be copied into a file.

## Timeline

**2026-12-04, research (in the Shuffler repo).** Decoded the preset file `iZOzone.cfg` (32 floats per preset from
byte 30) and the help file. Built a 32-bit probe (OzoneProbe) that runs WAVs through the real DSP via BASS_WADSP,
and a set of test signals. Measured every module on the real plug-in, about 60 runs
([measurement-runs-table.md](measurement-runs-table.md)), and fitted a model to each. Everything is in
ozone-research.md. Snags along the way: the probe hung on exit (Ozone hangs on unload, fixed with
TerminateProcess); the always-on limiter capped the inside at 0 dBFS and spoilt loud tests until field 20 (the
limiter ratio) was set to 1.

**2026-12-04, building.** The JUCE 8.0.17 plug-in (CMake, VS 2022), VST2 from clean-room compatibility headers
(`third_party/vst2compat`, values from Xaymar/vst2sdk). It built first time for x64 and Win32. VstProbe hosted it
through BASS_VST at both sizes to compare it with the Ozone recordings:
- First comparison: the speaker widening cancelled left/right around 200 Hz (L>L −25 dB). Fixed by putting the mid
  through the widening crossover's all-pass.
- Shuffler got a VST slot in place of the Winamp row for it: Main Mixer DSP Effect, which runs last.

**2026-12-04, "the bass is distorting".** The user heard distortion on bass, in the right slot. On a bass stem
alone, and with CamelCrusher's filter passing only bass. Two fixes, measured on test tones and on the Blackbird
bass stem against the real Ozone:
1. The limiter followed each bass cycle: a 25 ms peak hold fixed the extra 5th/7th harmonics on tones.
2. Still distorting: Default lifts bass 11.4 dB, so on bass alone the limiter takes about 9 dB off, and an
   instant-attack limiter clamps mid-waveform. A 3.5 ms look-ahead with a smooth gain ramp fixed it (stem
   distortion −36 → −41.8 dB, Ozone −42.8 dB). The total delay is now 203 samples, about Ozone's 202.

The user had not yet reported back on the look-ahead build when the work moved here.

**2026-12-05.** Everything Ozone-related moved from Halloumi.Shuffler into this repo: the research doc, the
measuring tools, the fitting scripts, and the recordings (local, in `measurements/`).

The whole conversation is saved by Claude Code at
`C:\Users\jason\.claude\projects\e--Github-Halloumi-Shuffler\06b3396b-10be-424d-af59-e9561a6ee2a4.jsonl` (long; the
docs here are meant to make reading it unnecessary).

## Where it stands

Built and working in Shuffler 64-bit. Against the real Ozone on Default (details in [README.md](../README.md)):
frequency response within about 0.3 dB above 300 Hz and 1.5 dB below; sparkle and limiter within 0.1 dB at
5 kHz; loud bass within about 1 dB with the same or less distortion; bass stem distortion within 1 dB.

## Next steps, roughly in order

1. **Hear from the user** whether the bass still distorts with the look-ahead build. If it does, Ozone itself
   distorts solo bass about as much. Options then: the Less bass preset, or a gentler limiter, which would be
   the first deliberate step away from Ozone's sound. Ask before doing that.
2. **End-to-end check on whole tracks**: run a few full tracks through both (OzoneProbe via `run.py` with the
   track as the signal, VstProbe for SoundSystem) and compare with `analyse.py diff` and by ear.
3. **The band splits.** Ozone's splits colour the sound even with their effects off (dips at the cutoffs:
   −13 dB at 500 Hz when the bass cutoff is moved there; see `n_bc500`, `n_sc8000`, `n_wc1000`). SoundSystem's sum
   flat. The crossover design was never solved (`fits/split*.py`). With the default cutoffs the difference is
   small, but it is part of the "sound".
4. **Brick-wall low-pass at about 19.5 kHz** (−40 dB at 20 kHz) after everything, which Ozone has and
   SoundSystem doesn't.
5. **The bass compressor's distortion** is close but not exact (5th harmonic at 50 Hz: −48 vs Ozone −58 at some
   levels), and the fit compresses slightly too hard at large overshoots.
6. **Less bass** has not been compared with SoundSystem yet. The Ozone recordings are there (`lessbass`, `c_less`): record `hs_lessbass` with VstProbe program 1 and compare it like Default.
7. Smaller: parameter smoothing (switching presets mid-song steps the gains), the cfg header and the last 42
   bytes of each preset block (unknown, all zero).
