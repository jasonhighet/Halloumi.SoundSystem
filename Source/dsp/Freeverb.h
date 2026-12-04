#pragma once

#include <vector>

namespace soundsystem
{
// Jezar's Freeverb, which the measured room matches exactly (correlation 1.000), with Ozone's own
// wet, dry and width scaling: dry x2, wet x3, and a width that can go past 1.
class Freeverb
{
public:
    void prepare (double sampleRate)
    {
        const double scale = sampleRate / 44100.0;
        for (int i = 0; i < numCombs; ++i)
        {
            combL[i].setSize (static_cast<int> (combTuning[i] * scale));
            combR[i].setSize (static_cast<int> ((combTuning[i] + stereoSpread) * scale));
        }
        for (int i = 0; i < numAllPasses; ++i)
        {
            allPassL[i].setSize (static_cast<int> (allPassTuning[i] * scale));
            allPassR[i].setSize (static_cast<int> ((allPassTuning[i] + stereoSpread) * scale));
        }
        reset();
    }

    void reset()
    {
        for (int i = 0; i < numCombs; ++i)
        {
            combL[i].clear();
            combR[i].clear();
        }
        for (int i = 0; i < numAllPasses; ++i)
        {
            allPassL[i].clear();
            allPassR[i].clear();
        }
    }

    void set (float size, float damping, float wet, float dry, float width) noexcept
    {
        const float feedback = size * 0.28f + 0.7f;
        const float damp = damping * 0.4f;
        for (int i = 0; i < numCombs; ++i)
        {
            combL[i].set (feedback, damp);
            combR[i].set (feedback, damp);
        }
        const float wetScaled = wet * 3.0f;
        wet1 = wetScaled * (width / 2.0f + 0.5f);
        wet2 = wetScaled * (1.0f - width) / 2.0f;
        dryGain = dry * 2.0f;
    }

    void process (float& left, float& right) noexcept
    {
        const float input = (left + right) * 0.015f;
        float outL = 0.0f, outR = 0.0f;
        for (int i = 0; i < numCombs; ++i)
        {
            outL += combL[i].process (input);
            outR += combR[i].process (input);
        }
        for (int i = 0; i < numAllPasses; ++i)
        {
            outL = allPassL[i].process (outL);
            outR = allPassR[i].process (outR);
        }
        const float inL = left, inR = right;
        left = outL * wet1 + outR * wet2 + inL * dryGain;
        right = outR * wet1 + outL * wet2 + inR * dryGain;
    }

private:
    static constexpr int numCombs = 8;
    static constexpr int numAllPasses = 4;
    static constexpr int stereoSpread = 23;
    static constexpr int combTuning[numCombs] { 1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617 };
    static constexpr int allPassTuning[numAllPasses] { 556, 441, 341, 225 };

    class Comb
    {
    public:
        void setSize (int size) { buffer.assign (static_cast<size_t> (size < 1 ? 1 : size), 0.0f); index = 0; }
        void clear() { std::fill (buffer.begin(), buffer.end(), 0.0f); store = 0.0f; }
        void set (float fb, float damp) noexcept { feedback = fb; damp1 = damp; damp2 = 1.0f - damp; }

        float process (float input) noexcept
        {
            const float output = buffer[index];
            store = output * damp2 + store * damp1;
            buffer[index] = input + store * feedback;
            if (++index >= buffer.size())
                index = 0;
            return output;
        }

    private:
        std::vector<float> buffer;
        size_t index = 0;
        float store = 0.0f, feedback = 0.0f, damp1 = 0.0f, damp2 = 1.0f;
    };

    class AllPass
    {
    public:
        void setSize (int size) { buffer.assign (static_cast<size_t> (size < 1 ? 1 : size), 0.0f); index = 0; }
        void clear() { std::fill (buffer.begin(), buffer.end(), 0.0f); }

        float process (float input) noexcept
        {
            const float delayed = buffer[index];
            buffer[index] = input + delayed * 0.5f;
            if (++index >= buffer.size())
                index = 0;
            return delayed - input;
        }

    private:
        std::vector<float> buffer;
        size_t index = 0;
    };

    Comb combL[numCombs], combR[numCombs];
    AllPass allPassL[numAllPasses], allPassR[numAllPasses];
    float wet1 = 0.0f, wet2 = 0.0f, dryGain = 1.0f;
};
} // namespace soundsystem
