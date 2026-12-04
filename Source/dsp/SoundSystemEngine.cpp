#include "SoundSystemEngine.h"

#include <cmath>

namespace soundsystem
{
namespace
{
float dbToGain (float db) noexcept { return std::pow (10.0f, db / 20.0f); }

float gainToDb (float gain) noexcept { return 20.0f * std::log10 (std::fmax (gain, 1.0e-9f)); }

// One-pole smoothing coefficient for a time constant in milliseconds
float timeConstant (double rate, double milliseconds) noexcept
{
    return static_cast<float> (std::exp (-1.0 / (rate * milliseconds / 1000.0)));
}

// Measured from the plug-in: RMS detector attack and release, and the limiter's release time constant
constexpr double bassAttackMs = 7.8;
constexpr double bassReleaseMs = 7.5;
constexpr double limReleaseDivisor = 3.75;
constexpr double dcCutoffHz = 23.0;

// The limiter holds each peak this long before releasing. Without it, the gain falls between the peaks of a bass
// note and rises again, which distorts the bass (5th harmonic at 50 Hz: -39 dB, Ozone -58 dB). 25 ms covers half
// a cycle down to 20 Hz.
constexpr double limHoldMs = 25.0;

// The limiter looks this far ahead and lowers the gain smoothly before each peak arrives, instead of clamping
// down mid-waveform when it gets there (which distorted bass the limiter took 9 dB off: a bass stem through
// Default). Ozone delays the sound by 202 samples; this plus the oversampling comes to about the same.
constexpr double limLookAheadMs = 3.5;
} // namespace

void SoundSystemEngine::prepare (double newSampleRate, int maximumBlockSize)
{
    sampleRate = newSampleRate;

    oversampling = std::make_unique<juce::dsp::Oversampling<float>> (
        2, 1, juce::dsp::Oversampling<float>::filterHalfBandFIREquiripple, true, true);
    blockSize = juce::jmax (1, maximumBlockSize);
    oversampling->initProcessing (static_cast<size_t> (blockSize));
    oversampledRate = sampleRate * 2.0;

    room.prepare (sampleRate);

    lookAhead = juce::jmax (1, static_cast<int> (std::lround (sampleRate * limLookAheadMs / 1000.0)));
    for (auto& d : limDelay)
        d.assign (static_cast<size_t> (lookAhead), 0.0f);
    limGains.assign (static_cast<size_t> (lookAhead + 1), 1.0f);
    limMinima.assign (static_cast<size_t> (lookAhead + 1), 1.0f);

    settingsValid = false;
    reset();
}

void SoundSystemEngine::reset()
{
    if (oversampling != nullptr)
        oversampling->reset();
    dcBlock.reset();
    for (auto& f : eq)
        f.reset();
    bassSplit.reset();
    sparkleSplit.reset();
    lowPhaseMatch.reset();
    widenSplit.reset();
    midPhaseMatch.reset();
    room.reset();
    rmsEnvelope = 0.0f;
    limEnvelope = 0.0f;
    limHoldCount = 0;
    for (auto& d : limDelay)
        std::fill (d.begin(), d.end(), 0.0f);
    std::fill (limGains.begin(), limGains.end(), 1.0f);
    std::fill (limMinima.begin(), limMinima.end(), 1.0f);
    limMinimaSum = static_cast<double> (limMinima.size());
    limDelayIndex = limWindowIndex = 0;
}

int SoundSystemEngine::getLatencySamples() const noexcept
{
    if (oversampling == nullptr)
        return 0;
    return static_cast<int> (std::lround (oversampling->getLatencyInSamples())) + lookAhead;
}

void SoundSystemEngine::applySettings()
{
    if (settingsValid && pending == current)
        return;

    current = pending;
    settingsValid = true;

    inGain = dbToGain (field (Field::inGain));
    outGain = dbToGain (field (Field::outGain));

    dcBlock.setFirstOrderHighPass (sampleRate, dcCutoffHz);
    for (int i = 0; i < 4; ++i)
        eq[i].setPeaking (sampleRate,
                          current[static_cast<size_t> (Field::eqF1) + static_cast<size_t> (i)],
                          current[static_cast<size_t> (Field::eqQ1) + static_cast<size_t> (i)],
                          current[static_cast<size_t> (Field::eqG1) + static_cast<size_t> (i)]);

    const double bassCutoff = field (Field::bassCutoff);
    const double sparkleCutoff = std::fmax (field (Field::satCutoff), bassCutoff * 1.01);
    bassSplit.set (oversampledRate, bassCutoff);
    sparkleSplit.set (oversampledRate, sparkleCutoff);
    lowPhaseMatch.setAllPass (oversampledRate, sparkleCutoff);

    bassMakeupDb = field (Field::bassGain);
    bassThresholdDb = field (Field::bassThreshold);
    bassRatio = std::fmax (field (Field::bassRatio), 1.0f);
    rmsAttack = timeConstant (oversampledRate, bassAttackMs);
    rmsRelease = timeConstant (oversampledRate, bassReleaseMs);

    satDrive = dbToGain (field (Field::satAmount));
    satMix = juce::jlimit (0.0f, 1.0f, field (Field::satMix) / 100.0f);

    widenSplit.set (oversampledRate, field (Field::widenCutoff));
    midPhaseMatch.setAllPass (oversampledRate, field (Field::widenCutoff));
    widen = field (Field::widen);

    room.set (field (Field::roomSize), field (Field::roomDamping), field (Field::roomWet),
              field (Field::roomDry), field (Field::roomWidth));

    limMarginDb = field (Field::limMargin);
    limMakeup = dbToGain (limMarginDb - field (Field::limThreshold));
    limRatio = std::fmax (field (Field::limRatio), 1.0f);
    limRelease = timeConstant (sampleRate, std::fmax (field (Field::limRelease), 1.0f) / limReleaseDivisor);
    limHoldSamples = static_cast<int> (sampleRate * limHoldMs / 1000.0);
}

void SoundSystemEngine::process (juce::AudioBuffer<float>& buffer)
{
    if (buffer.getNumChannels() < 2 || oversampling == nullptr)
        return;

    applySettings();

    // Hosts can send more than the block size they announced: the oversampler only takes that many
    const int total = buffer.getNumSamples();
    for (int start = 0; start < total; start += blockSize)
    {
        const int count = juce::jmin (blockSize, total - start);
        juce::AudioBuffer<float> chunk (buffer.getArrayOfWritePointers(), 2, start, count);
        processChunk (chunk);
    }
}

void SoundSystemEngine::processChunk (juce::AudioBuffer<float>& buffer)
{
    const int numSamples = buffer.getNumSamples();

    // Input gain, DC block and EQ at the host rate
    for (int ch = 0; ch < 2; ++ch)
    {
        auto* data = buffer.getWritePointer (ch);
        for (int i = 0; i < numSamples; ++i)
        {
            float x = data[i] * inGain;
            x = dcBlock.process (x, ch);
            for (auto& f : eq)
                x = f.process (x, ch);
            data[i] = x;
        }
    }

    juce::dsp::AudioBlock<float> block (buffer.getArrayOfWritePointers(), 2, static_cast<size_t> (numSamples));
    auto upsampled = oversampling->processSamplesUp (block);
    processBands (upsampled);
    oversampling->processSamplesDown (block);

    processRoomAndLimiter (buffer);
}

void SoundSystemEngine::processBands (juce::dsp::AudioBlock<float>& block)
{
    auto* left = block.getChannelPointer (0);
    auto* right = block.getChannelPointer (1);
    const auto numSamples = block.getNumSamples();

    const float slope = 1.0f / bassRatio - 1.0f;
    const float halfKnee = kneeDb / 2.0f;

    for (size_t i = 0; i < numSamples; ++i)
    {
        float low[2], middle[2], high[2];
        const float in[2] { left[i], right[i] };

        for (int ch = 0; ch < 2; ++ch)
        {
            float rest;
            bassSplit.split (in[ch], ch, low[ch], rest);
            sparkleSplit.split (rest, ch, middle[ch], high[ch]);
            low[ch] = lowPhaseMatch.process (low[ch], ch);
        }

        // Bass compressor: one RMS level for both channels
        const float power = 0.5f * (low[0] * low[0] + low[1] * low[1]);
        const float coefficient = power > rmsEnvelope ? rmsAttack : rmsRelease;
        rmsEnvelope = coefficient * rmsEnvelope + (1.0f - coefficient) * power;

        const float levelDb = 10.0f * std::log10 (std::fmax (rmsEnvelope, 1.0e-12f));
        const float over = levelDb - bassThresholdDb;
        float reductionDb = 0.0f;
        if (over > halfKnee)
            reductionDb = slope * over;
        else if (over > -halfKnee)
            reductionDb = slope * (over + halfKnee) * (over + halfKnee) / (2.0f * kneeDb);
        const float bassGain = dbToGain (bassMakeupDb + reductionDb);

        float out[2];
        for (int ch = 0; ch < 2; ++ch)
        {
            const float h = high[ch];
            const float saturated = satDrive * h / (1.0f + satDrive * std::abs (h));
            const float sparkle = satMix * saturated + (1.0f - satMix) * h;
            out[ch] = low[ch] * bassGain + middle[ch] + sparkle;
        }

        // Widening: the side signal's highs turned up (or down, below 0)
        const float mid = midPhaseMatch.process (0.5f * (out[0] + out[1]), 0);
        const float side = 0.5f * (out[0] - out[1]);
        float sideLow, sideHigh;
        widenSplit.split (side, 0, sideLow, sideHigh);
        const float widened = sideLow + (1.0f + widen) * sideHigh;

        left[i] = mid + widened;
        right[i] = mid - widened;
    }
}

void SoundSystemEngine::processRoomAndLimiter (juce::AudioBuffer<float>& buffer)
{
    auto* left = buffer.getWritePointer (0);
    auto* right = buffer.getWritePointer (1);
    const int numSamples = buffer.getNumSamples();
    const float slope = 1.0f - 1.0f / limRatio;

    for (int i = 0; i < numSamples; ++i)
    {
        float l = left[i], r = right[i];
        room.process (l, r);

        l *= limMakeup;
        r *= limMakeup;

        const float peak = std::fmax (std::abs (l), std::abs (r));
        if (peak >= limEnvelope)
        {
            limEnvelope = peak;
            limHoldCount = limHoldSamples;
        }
        else if (limHoldCount > 0)
            --limHoldCount;
        else
            limEnvelope = std::fmax (peak, limEnvelope * limRelease);

        const float over = gainToDb (limEnvelope) - limMarginDb;
        const float gain = over > 0.0f ? dbToGain (-over * slope) : 1.0f;

        // Look-ahead: the lowest gain needed over the next lookAhead samples, averaged over the same length,
        // reaches each peak's gain by the time the (delayed) peak comes out, and gets there smoothly
        const size_t window = limGains.size();
        limGains[limWindowIndex] = gain;
        float lowest = 1.0f;
        for (float g : limGains)
            lowest = std::fmin (lowest, g);
        limMinimaSum += static_cast<double> (lowest) - limMinima[limWindowIndex];
        limMinima[limWindowIndex] = lowest;
        if (++limWindowIndex >= window)
            limWindowIndex = 0;
        const float smoothGain = static_cast<float> (limMinimaSum / static_cast<double> (window));

        const float delayedL = limDelay[0][limDelayIndex];
        const float delayedR = limDelay[1][limDelayIndex];
        limDelay[0][limDelayIndex] = l;
        limDelay[1][limDelayIndex] = r;
        if (++limDelayIndex >= limDelay[0].size())
            limDelayIndex = 0;

        left[i] = delayedL * smoothGain * outGain;
        right[i] = delayedR * smoothGain * outGain;
    }
}
} // namespace soundsystem
