// Runs WAV files through a Winamp DSP plug-in (iZotope Ozone Free) and saves what comes out.
// 32-bit only: Winamp DSPs are 32-bit. Build with build.bat; C# 5 (the csc in .NET Framework).
//
//   OzoneProbe.exe <dsp_plugin.dll> <in.wav> <out.wav> [<in.wav> <out.wav> ...]
//
// Every input goes through the same loaded plug-in, one after the other, each on its own decode stream.
// Inputs should be 16-bit PCM (Winamp DSPs work in 16-bit) and start with silence, so the previous file's
// reverb tail and compressor state have died away.

using System;
using System.IO;
using System.Threading;
using System.Windows.Forms;
using Un4seen.Bass;
using Un4seen.Bass.AddOn.WaDsp;

internal static class OzoneProbe
{
    [STAThread]
    private static int Main(string[] args)
    {
        if (args.Length < 3 || args.Length % 2 != 1)
        {
            Console.Error.WriteLine("usage: OzoneProbe <plugin.dll> <in.wav> <out.wav> [...]");
            return 2;
        }

        var registration = Environment.GetEnvironmentVariable("BASSNET_REG");
        if (!string.IsNullOrEmpty(registration))
        {
            var parts = registration.Split('|');
            BassNet.Registration(parts[0], parts[1]);
        }

        // device 0 = no sound: everything is decoded, nothing is played
        if (!Bass.BASS_Init(0, 44100, BASSInit.BASS_DEVICE_DEFAULT, IntPtr.Zero))
            return Fail("BASS_Init");

        var form = new Form { Text = "OzoneProbe", ShowInTaskbar = false };
        form.CreateControl();
        var handle = form.Handle;

        if (!BassWaDsp.BASS_WADSP_Init(handle))
            return Fail("BASS_WADSP_Init");

        var plugin = BassWaDsp.BASS_WADSP_Load(args[0], 10, 10, 300, 300, null);
        if (plugin == 0)
            return Fail("BASS_WADSP_Load");
        Console.WriteLine("plugin: " + BassWaDsp.BASS_WADSP_GetName(plugin));

        var started = false;
        for (var i = 1; i < args.Length; i += 2)
        {
            var input = args[i];
            var output = args[i + 1];

            var stream = Bass.BASS_StreamCreateFile(input, 0, 0, BASSFlag.BASS_STREAM_DECODE);
            if (stream == 0)
                return Fail("BASS_StreamCreateFile " + input);

            if (!started)
            {
                BassWaDsp.BASS_WADSP_Start(plugin, 0, stream);
                Pump(500);
                started = true;
            }

            BassWaDsp.BASS_WADSP_ChannelSetDSP(plugin, stream, 1);

            var info = Bass.BASS_ChannelGetInfo(stream);
            using (var file = new FileStream(output, FileMode.Create))
            using (var writer = new BinaryWriter(file))
            {
                WriteHeader(writer, info.chans, info.freq, 0);
                var buffer = new byte[16384];
                var total = 0;
                while (true)
                {
                    var read = Bass.BASS_ChannelGetData(stream, buffer, buffer.Length);
                    if (read <= 0) break;
                    writer.Write(buffer, 0, read);
                    total += read;
                    Application.DoEvents();
                }
                file.Seek(0, SeekOrigin.Begin);
                WriteHeader(writer, info.chans, info.freq, total);
                Console.WriteLine(output + ": " + total / (2 * info.chans) + " frames");
            }

            BassWaDsp.BASS_WADSP_ChannelRemoveDSP(plugin);
            Bass.BASS_StreamFree(stream);
        }

        // Ozone's threads keep running its code after it stops (see Channel.ClearWaPlugin), and stopping it or
        // exiting normally can hang for minutes: every file is written, so end the process outright
        Console.Out.Flush();
        TerminateProcess(GetCurrentProcess(), 0);
        return 0;
    }

    [System.Runtime.InteropServices.DllImport("kernel32.dll")]
    private static extern IntPtr GetCurrentProcess();

    [System.Runtime.InteropServices.DllImport("kernel32.dll")]
    private static extern bool TerminateProcess(IntPtr process, uint exitCode);

    private static void Pump(int milliseconds)
    {
        var until = DateTime.Now.AddMilliseconds(milliseconds);
        while (DateTime.Now < until)
        {
            Application.DoEvents();
            Thread.Sleep(10);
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
