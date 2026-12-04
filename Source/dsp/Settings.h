#pragma once

#include <array>

// The 32 settings of the old iZotope Ozone Free Winamp DSP, in the order its iZOzone.cfg stores them.
// What each one does was measured on the real plug-in: see docs/ozone-research.md.
namespace soundsystem
{
enum class Field
{
    inGain, outGain,
    eqF1, eqF2, eqF3, eqF4,
    eqG1, eqG2, eqG3, eqG4,
    eqQ1, eqQ2, eqQ3, eqQ4,
    bassCutoff, bassGain, bassThreshold, bassRatio,
    limThreshold, limRatio, limMargin, limRelease,
    satCutoff, satAmount, satMix,
    roomSize, roomDamping, roomWet, roomDry, roomWidth,
    widen, widenCutoff,
    count
};

constexpr int numFields = static_cast<int> (Field::count);

using Settings = std::array<float, numFields>;

struct FieldInfo
{
    const char* id;      // parameter id: run.py's field names, except run.py calls lim_ratio lim_unknown
    const char* name;    // shown in hosts
    const char* unit;
    float min, max;
    bool logScale;       // frequencies
};

inline constexpr std::array<FieldInfo, numFields> fields {{
    { "in_gain",        "Input gain",         "dB", -24.0f, 24.0f, false },
    { "out_gain",       "Output gain",        "dB", -24.0f, 24.0f, false },
    { "eq_f1",          "EQ 1 frequency",     "Hz", 20.0f, 20000.0f, true },
    { "eq_f2",          "EQ 2 frequency",     "Hz", 20.0f, 20000.0f, true },
    { "eq_f3",          "EQ 3 frequency",     "Hz", 20.0f, 20000.0f, true },
    { "eq_f4",          "EQ 4 frequency",     "Hz", 20.0f, 20000.0f, true },
    { "eq_g1",          "EQ 1 gain",          "dB", -30.0f, 30.0f, false },
    { "eq_g2",          "EQ 2 gain",          "dB", -30.0f, 30.0f, false },
    { "eq_g3",          "EQ 3 gain",          "dB", -30.0f, 30.0f, false },
    { "eq_g4",          "EQ 4 gain",          "dB", -30.0f, 30.0f, false },
    { "eq_q1",          "EQ 1 Q",             "",   0.1f, 12.0f, true },
    { "eq_q2",          "EQ 2 Q",             "",   0.1f, 12.0f, true },
    { "eq_q3",          "EQ 3 Q",             "",   0.1f, 12.0f, true },
    { "eq_q4",          "EQ 4 Q",             "",   0.1f, 12.0f, true },
    { "bass_cutoff",    "Bass cutoff",        "Hz", 20.0f, 1000.0f, true },
    { "bass_gain",      "Bass gain",          "dB", 0.0f, 24.0f, false },
    { "bass_threshold", "Bass threshold",     "dB", -40.0f, 0.0f, false },
    { "bass_ratio",     "Bass ratio",         "",   1.0f, 20.0f, true },
    { "lim_threshold",  "Limiter threshold",  "dB", -20.0f, 0.0f, false },
    { "lim_ratio",      "Limiter ratio",      "",   1.0f, 100.0f, true },
    { "lim_margin",     "Limiter margin",     "dB", -12.0f, 0.0f, false },
    { "lim_release",    "Limiter release",    "ms", 10.0f, 2000.0f, true },
    { "sat_cutoff",     "Sparkle cutoff",     "Hz", 500.0f, 20000.0f, true },
    { "sat_amount",     "Sparkle amount",     "dB", 0.0f, 20.0f, false },
    { "sat_mix",        "Sparkle mix",        "%",  0.0f, 100.0f, false },
    { "room_size",      "Room size",          "",   0.0f, 1.0f, false },
    { "room_damping",   "Room damping",       "",   0.0f, 1.0f, false },
    { "room_wet",       "Room wet",           "",   0.0f, 1.0f, false },
    { "room_dry",       "Room dry",           "",   0.0f, 1.0f, false },
    { "room_width",     "Room width",         "",   0.0f, 3.0f, false },
    { "widen",          "Speaker widening",   "",   -1.0f, 1.0f, false },
    { "widen_cutoff",   "Widening cutoff",    "Hz", 20.0f, 5000.0f, true },
}};

struct Preset
{
    const char* name;
    Settings values;
};

// Decoded from the plug-in's iZOzone.cfg ("Ozone Free" presets; the three novelty FX presets left out).
// Default is the block the plug-in loads with; Less bass is the user's other everyday preset.
inline const std::array<Preset, 7> presets {{
    { "Default", { 0, 0, 20, 250, 1500, 20000, -30, 0, 0, -13.8f, 12, 0.3f, 0.3f, 0.8f,
                   125.8f, 11.4f, -15.9f, 4.5f, -1.8f, 20, -2.8f, 500, 2932, 7.1f, 100,
                   0.47f, 0.73f, 0.07f, 0.93f, 2.19f, 0.75f, 200 } },
    { "Less bass", { 0, 0, 20, 250, 1500, 20000, -30, 0, 0, -13.8f, 12, 0.3f, 0.3f, 0.8f,
                     125.8f, 8.5763f, -12.6627f, 3.8475f, -1.7797f, 20, -2.2881f, 500, 3415.2542f, 7.1186f, 100,
                     0.47f, 0.7407f, 0.07f, 0.93f, 2.19f, 0.75f, 200 } },
    { "Less sparkle", { 0, 0, 20, 250, 1500, 20000, -30, 0, 0, -13.8f, 12, 0.3f, 0.3f, 0.8f,
                        125.8f, 11.4f, -15.9f, 3.8475f, -1.7797f, 20, -2.2881f, 500, 3415.2542f, 2.7966f, 100,
                        0.47f, 0.7407f, 0.07f, 0.93f, 2.19f, 0.75f, 200 } },
    { "Subtle", { 0, 0, 60, 626.119f, 1713.8572f, 8080.6074f, 0, -0.0728f, -3.3495f, -0.9466f, 0.2f, 0.3f, 1.5232f, 0.3f,
                  238.1356f, 2.9831f, -5.7288f, 4.4576f, -1.5254f, 20, -2.161f, 500, 4381.356f, 3.9407f, 100,
                  0.45f, 0.8093f, 0.0534f, 0.6466f, 1.9576f, 0.5763f, 702.0028f } },
    { "Extra wide", { 0, 0, 20, 269, 2952, 20000, -30, -1.6f, -1.38f, -18.64f, 12, 0.3f, 0.42f, 0.8f,
                      152, 11.4f, -15.9f, 3.85f, -1.78f, 20, -2.29f, 500, 3415, 7.5f, 100,
                      0.57f, 0.62f, 0.08f, 0.62f, 3, 1, 28.03f } },
    { "Warm and airy", { 0, 0, 20, 349, 2463, 20000, -30, -1.82f, -1.6f, -0.29f, 12, 0.91f, 0.63f, 0.8f,
                         205, 8.39f, -15.9f, 3.24f, -1.78f, 20, -2.29f, 500, 9856, 8.01f, 100,
                         0.62f, 0.64f, 0.05f, 0.65f, 2.19f, 0.47f, 200 } },
    { "Headphones", { 0, 0, 21.25f, 88.77f, 502, 15393, -29.56f, 2.11f, -2.04f, 2.77f, 6.11f, 0.47f, 0.59f, 0.21f,
                      205, 10.25f, -14.59f, 3.85f, -1.78f, 20, -2.25f, 500, 5831, 8.26f, 100,
                      0.47f, 0.5f, 0.07f, 0.63f, 2.42f, -0.68f, 220 } },
}};
} // namespace soundsystem
