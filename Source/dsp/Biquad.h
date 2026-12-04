#pragma once

#include <cmath>

namespace soundsystem
{
// A second-order filter in transposed direct form II, run in double precision, for two channels.
// Coefficients are the RBJ Audio EQ Cookbook ones (the measured EQ matches them exactly).
class Biquad
{
public:
    void reset() noexcept
    {
        for (int c = 0; c < 2; ++c)
            z1[c] = z2[c] = 0.0;
    }

    float process (float x, int channel) noexcept
    {
        const double in = x;
        const double out = b0 * in + z1[channel];
        z1[channel] = b1 * in - a1 * out + z2[channel];
        z2[channel] = b2 * in - a2 * out;
        return static_cast<float> (out);
    }

    void setPeaking (double sampleRate, double frequency, double q, double gainDb) noexcept
    {
        const double a = std::pow (10.0, gainDb / 40.0);
        const double w0 = omega (sampleRate, frequency);
        const double alpha = std::sin (w0) / (2.0 * q);
        const double cosW0 = std::cos (w0);
        set (1.0 + alpha * a, -2.0 * cosW0, 1.0 - alpha * a,
             1.0 + alpha / a, -2.0 * cosW0, 1.0 - alpha / a);
    }

    void setLowPass (double sampleRate, double frequency, double q = butterworthQ) noexcept
    {
        const double w0 = omega (sampleRate, frequency);
        const double alpha = std::sin (w0) / (2.0 * q);
        const double cosW0 = std::cos (w0);
        set ((1.0 - cosW0) / 2.0, 1.0 - cosW0, (1.0 - cosW0) / 2.0,
             1.0 + alpha, -2.0 * cosW0, 1.0 - alpha);
    }

    void setHighPass (double sampleRate, double frequency, double q = butterworthQ) noexcept
    {
        const double w0 = omega (sampleRate, frequency);
        const double alpha = std::sin (w0) / (2.0 * q);
        const double cosW0 = std::cos (w0);
        set ((1.0 + cosW0) / 2.0, -(1.0 + cosW0), (1.0 + cosW0) / 2.0,
             1.0 + alpha, -2.0 * cosW0, 1.0 - alpha);
    }

    // The all-pass with the same phase as a Linkwitz-Riley 4th-order low-pass plus high-pass at this frequency
    void setAllPass (double sampleRate, double frequency, double q = butterworthQ) noexcept
    {
        const double w0 = omega (sampleRate, frequency);
        const double alpha = std::sin (w0) / (2.0 * q);
        const double cosW0 = std::cos (w0);
        set (1.0 - alpha, -2.0 * cosW0, 1.0 + alpha,
             1.0 + alpha, -2.0 * cosW0, 1.0 - alpha);
    }

    // First order, bilinear
    void setFirstOrderHighPass (double sampleRate, double frequency) noexcept
    {
        const double k = std::tan (omega (sampleRate, frequency) / 2.0);
        const double norm = 1.0 / (1.0 + k);
        b0 = norm;
        b1 = -norm;
        b2 = 0.0;
        a1 = (k - 1.0) * norm;
        a2 = 0.0;
    }

    static constexpr double butterworthQ = 0.70710678118654752;

private:
    static double omega (double sampleRate, double frequency) noexcept
    {
        constexpr double pi = 3.14159265358979323846;
        const double f = std::fmin (std::fmax (frequency, 1.0), sampleRate * 0.49);
        return 2.0 * pi * f / sampleRate;
    }

    void set (double nb0, double nb1, double nb2, double na0, double na1, double na2) noexcept
    {
        b0 = nb0 / na0;
        b1 = nb1 / na0;
        b2 = nb2 / na0;
        a1 = na1 / na0;
        a2 = na2 / na0;
    }

    double b0 = 1.0, b1 = 0.0, b2 = 0.0, a1 = 0.0, a2 = 0.0;
    double z1[2] {}, z2[2] {};
};

// Linkwitz-Riley 4th-order crossover: two Butterworth sections each side. Low plus high is an all-pass.
class Crossover
{
public:
    void set (double sampleRate, double frequency) noexcept
    {
        for (auto& f : low)
            f.setLowPass (sampleRate, frequency);
        for (auto& f : high)
            f.setHighPass (sampleRate, frequency);
    }

    void reset() noexcept
    {
        for (auto& f : low)
            f.reset();
        for (auto& f : high)
            f.reset();
    }

    void split (float x, int channel, float& lowOut, float& highOut) noexcept
    {
        lowOut = low[1].process (low[0].process (x, channel), channel);
        highOut = high[1].process (high[0].process (x, channel), channel);
    }

private:
    Biquad low[2], high[2];
};
} // namespace soundsystem
