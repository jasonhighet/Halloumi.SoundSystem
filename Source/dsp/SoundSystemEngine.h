#pragma once

#include <juce_audio_basics/juce_audio_basics.h>
#include <juce_dsp/juce_dsp.h>

#include "Biquad.h"
#include "Freeverb.h"
#include "Settings.h"

namespace soundsystem
{
// The whole Ozone Free chain, as measured (see README.md, "The sound chain"):
//   input gain -> DC high-pass -> 4-band EQ
//   -> at 2x: bass compressor on the low band, saturation ("sparkle") on the high band, widening on the side
//   -> room (Freeverb) -> limiter -> output gain
// Stereo only.
class SoundSystemEngine
{
public:
    void prepare (double sampleRate, int maximumBlockSize);
    void reset();

    // Takes effect at the start of the next process call
    void setSettings (const Settings& newSettings) noexcept { pending = newSettings; }

    void process (juce::AudioBuffer<float>& buffer);

    // Samples of delay the oversampling filters add
    int getLatencySamples() const noexcept;

private:
    void applySettings();
    void processChunk (juce::AudioBuffer<float>& buffer);
    void processBands (juce::dsp::AudioBlock<float>& block);
    void processRoomAndLimiter (juce::AudioBuffer<float>& buffer);

    float field (Field f) const noexcept { return current[static_cast<size_t> (f)]; }

    Settings pending {}, current {};
    bool settingsValid = false;

    double sampleRate = 44100.0;
    int blockSize = 512;
    double oversampledRate = 88200.0;

    std::unique_ptr<juce::dsp::Oversampling<float>> oversampling;

    float inGain = 1.0f, outGain = 1.0f;
    Biquad dcBlock;
    Biquad eq[4];

    // Three bands: low (bass compressor) | middle (untouched) | high (sparkle)
    Crossover bassSplit, sparkleSplit;
    Biquad lowPhaseMatch;    // gives the low band the sparkle split's phase, so the bands sum flat

    // Bass compressor: RMS detector, stereo-linked, soft knee
    float bassMakeupDb = 0.0f, bassThresholdDb = 0.0f, bassRatio = 1.0f;
    float rmsAttack = 0.0f, rmsRelease = 0.0f, rmsEnvelope = 0.0f;
    static constexpr float kneeDb = 10.0f;

    // Saturation: y = g x / (1 + g |x|), blended with the dry high band
    float satDrive = 1.0f, satMix = 1.0f;

    // Widening on the side signal: low + (1 + widen) * high
    Crossover widenSplit;
    Biquad midPhaseMatch;    // the mid gets the side split's phase, so left and right stay as they were
    float widen = 0.0f;

    Freeverb room;

    // Limiter: peak, with look-ahead; makeup = margin - threshold so the ceiling is the margin
    float limMakeup = 1.0f, limMarginDb = 0.0f, limRatio = 1.0f, limRelease = 0.0f, limEnvelope = 0.0f;
    int limHoldSamples = 0, limHoldCount = 0;
    int lookAhead = 1;
    std::vector<float> limDelay[2];             // the signal, delayed by lookAhead
    std::vector<float> limGains, limMinima;     // the last lookAhead + 1 gains, and their running minima
    double limMinimaSum = 0.0;
    size_t limDelayIndex = 0, limWindowIndex = 0;
};
} // namespace soundsystem
