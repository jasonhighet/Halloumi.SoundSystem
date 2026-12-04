// Runs WAV files through a VST2 plug-in hosted by BASS_VST (as Halloumi Shuffler hosts it) and saves what
// comes out, for comparing with the real Ozone's recordings (tools/ozone-measure, docs/measuring.md).
// Build with build.bat (x64 or x86); C# 5 (the csc in .NET Framework).
//
//   VstProbe.exe <plugin.dll> <program> <gain dB> <in.wav> <out.wav> [<in.wav> <out.wav> ...]
//
// The plug-in runs in float. <gain dB> is applied before the 16-bit output is written, as the plug-in's own
// output gain would be (the Ozone recordings used -18 dB to keep loud tests from clipping).
// Every input goes through the same plug-in instance, one after the other.

using System;
using System.Globalization;
using System.IO;
using Un4seen.Bass;
using Un4seen.Bass.AddOn.Vst;

internal static class VstProbe
{
    private static int Main(string[] args)
    {
        if (args.Length < 5 || args.Length % 2 != 1)
        {
            Console.Error.WriteLine("usage: VstProbe <plugin.dll> <program> <gain dB> <in.wav> <out.wav> [...]");
            return 2;
        }

        var registration = Environment.GetEnvironmentVariable("BASSNET_REG");
        if (!string.IsNullOrEmpty(registration))
        {
            var parts = registration.Split('|');
            BassNet.Registration(parts[0], parts[1]);
        }

        if (!Bass.BASS_Init(0, 44100, BASSInit.BASS_DEVICE_DEFAULT, IntPtr.Zero))
            return Fail("BASS_Init");

        var program = int.Parse(args[1], CultureInfo.InvariantCulture);
        var gain = Math.Pow(10, double.Parse(args[2], CultureInfo.InvariantCulture) / 20);

        // A BASS_VST instance belongs to one channel, so each file gets its own (the signals start with silence)
        for (var i = 3; i < args.Length; i += 2)
        {
            var stream = Bass.BASS_StreamCreateFile(args[i], 0, 0, BASSFlag.BASS_STREAM_DECODE | BASSFlag.BASS_SAMPLE_FLOAT);
            if (stream == 0)
                return Fail("BASS_StreamCreateFile " + args[i]);

            var vst = BassVst.BASS_VST_ChannelSetDSP(stream, args[0], BASSVSTDsp.BASS_VST_DEFAULT, 1);
            if (vst == 0)
                return Fail("BASS_VST_ChannelSetDSP");
            BassVst.BASS_VST_SetProgram(vst, program);

            // VSTPROBE_PARAMS="17=0,19=0": parameter index = normalised value (0-1), set after the program
            var overrides = Environment.GetEnvironmentVariable("VSTPROBE_PARAMS");
            if (!string.IsNullOrEmpty(overrides))
                foreach (var pair in overrides.Split(','))
                {
                    var parts = pair.Split('=');
                    BassVst.BASS_VST_SetParam(vst, int.Parse(parts[0], CultureInfo.InvariantCulture),
                        float.Parse(parts[1], CultureInfo.InvariantCulture));
                }

            if (i == 3)
            {
                var info = new BASS_VST_INFO();
                BassVst.BASS_VST_GetInfo(vst, info);
                Console.WriteLine("plugin: " + info.effectName + ", " + info.chansIn + " in, " + info.chansOut
                                  + " out, " + BassVst.BASS_VST_GetParamCount(vst) + " parameters, "
                                  + BassVst.BASS_VST_GetProgramCount(vst) + " programs, delay " + info.initialDelay
                                  + ", program " + BassVst.BASS_VST_GetProgramName(vst, program));
            }

            Decode(stream, args[i + 1], gain);
            BassVst.BASS_VST_ChannelRemoveDSP(stream, vst);
            Bass.BASS_StreamFree(stream);
        }

        return 0;
    }

    private static void Decode(int stream, string output, double gain)
    {
        var info = Bass.BASS_ChannelGetInfo(stream);
        using (var file = new FileStream(output, FileMode.Create))
        using (var writer = new BinaryWriter(file))
        {
            WriteHeader(writer, info.chans, info.freq, 0);
            var buffer = new float[4096];
            var total = 0;
            while (true)
            {
                var read = Bass.BASS_ChannelGetData(stream, buffer, buffer.Length * 4);
                if (read <= 0) break;
                var count = read / 4;
                for (var j = 0; j < count; j++)
                {
                    var v = Math.Round(buffer[j] * gain * 32768);
                    writer.Write((short)Math.Max(-32768, Math.Min(32767, v)));
                }
                total += count * 2;
            }
            file.Seek(0, SeekOrigin.Begin);
            WriteHeader(writer, info.chans, info.freq, total);
            Console.WriteLine(output + ": " + total / (2 * info.chans) + " frames");
        }
    }

    private static int Fail(string what)
    {
        Console.Error.WriteLine(what + " failed: " + Bass.BASS_ErrorGetCode());
        return 1;
    }

    private static void WriteHeader(BinaryWriter writer, int channels, int rate, int dataBytes)
    {
        writer.Write(new[] { 'R', 'I', 'F', 'F' });
        writer.Write(36 + dataBytes);
        writer.Write(new[] { 'W', 'A', 'V', 'E', 'f', 'm', 't', ' ' });
        writer.Write(16);
        writer.Write((short)1);
        writer.Write((short)channels);
        writer.Write(rate);
        writer.Write(rate * channels * 2);
        writer.Write((short)(channels * 2));
        writer.Write((short)16);
        writer.Write(new[] { 'd', 'a', 't', 'a' });
        writer.Write(dataBytes);
    }
}
