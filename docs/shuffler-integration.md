# SoundSystem in Halloumi Shuffler

Halloumi Shuffler is the user's DJ application (`E:\Github\Halloumi.Shuffler`, C# .NET 4.8, BASS audio engine,
built 32-bit and 64-bit). SoundSystem exists so its 64-bit build gets the sound of the iZotope Ozone Free Winamp
DSP, which only loads in 32-bit.

## Where it plugs in

- The 64-bit Shuffler hosts VST2 plug-ins through **BASS_VST 2.4.1** (VST2 only; there is no VST3 host). It loads
  the plug-in onto a BASS channel with `BASS_VST_ChannelSetDSP`, the same call `tools/vst-probe/VstProbe.cs` makes,
  so the probe tests the plug-in as Shuffler runs it.
- The slot is **Main Mixer DSP Effect** on the Effects window (Shuffler code: `VstPluginSlot.MainDsp`, Main
  index 2). It runs **last** of the main output's plug-ins (BASS DSP priority 0; Main Mixer VST Effect #1 and #2 are
  priorities 1 and 2 and run first). That is where the Winamp DSP ran in the 32-bit build.
- The user's main output chain (64-bit, 2026-12-04): Main Mixer VST Effect #1 = CamelCrusher, #2 = iZotope Vinyl,
  DSP slot = SoundSystem. Both of the others run before SoundSystem.
- The main output is Shuffler's `SpeakerOutput`: every track, the sampler, the FX returns and the dub sends are
  already mixed when SoundSystem sees them. The sample rate is 44.1 kHz. With an ASIO driver set, the ASIO thread
  calls the plug-in.
- The plug-in DLL goes in the user's 64-bit VST folder (`C:\Program Files\VstPlugins`, the `VstPluginsFolder`
  setting). Shuffler holds the DLL open while running, so close it before copying a new build over.

## How Shuffler saves its settings

`PluginHelper.GetVstPluginParameters` / `SetVstPluginParameters` (Shuffler, `Halloumi.BassEngine/Plugins/PluginHelper.cs`):

- Saved as a comma-separated list of every parameter's **normalised value (0–1), by index**, in
  `%APPDATA%\Halloumi Shuffler\Halloumi.Shuffler.Settings.x64.xml` as `MainMixerDspVstPlugin` (the DLL path) and
  `MainMixerDspVstPluginParameters`.
- The program (preset) number is **not** saved, only the values. Choosing a preset sets all 32 parameters, so
  the values are what carry it.
- So **never reorder parameters, and never change a parameter's range or skew** (`Source/dsp/Settings.h`,
  `PluginProcessor::createLayout`): a saved 0.37 would then mean a different value. Add new parameters at the end.
- Shuffler's plug-in window opens the plug-in's own editor (BASS_VST editor), so the JUCE editor is what the user
  sees there.

## Other places Shuffler can use it

Any VST slot can host it (tracks, sampler, FX send), but it is designed for the whole mix on the main output.

## Testing it in Shuffler

1. Build (`build.bat`), close Shuffler, copy `build\x64\HalloumiSoundSystem_artefacts\Release\VST\Halloumi SoundSystem.dll`
   into the VST folder.
2. Start the 64-bit Shuffler (`%LOCALAPPDATA%\Halloumi\Shuffler64`), Effects window, Main Mixer DSP Effect row.
3. Good tests the user has used: a bass stem on its own (dub mode: the Bass dub channel only), and CamelCrusher's
   filter set to pass only bass. Bass-only audio shows limiter and compressor distortion most.

Stems are in `C:\Users\jason\OneDrive\Music\Stems\<Artist>\<Title> [Bass].flac` (and Vocals, Drums, Other,
Instrumental). The one used for testing: `Roslyn Sweat & The Paragons\Blackbird [Bass].flac`. Decode a part of it
for the probe with ffmpeg, Windows paths (the `&` in the folder needs quoting):

```
ffmpeg -ss 60 -t 40 -i "C:\Users\jason\OneDrive\Music\Stems\Roslyn Sweat & The Paragons\Blackbird [Bass].flac" -ac 2 -ar 44100 -c:a pcm_s16le in.wav
```

`measurements\bass\in.wav` is that clip already.
