#include "PluginProcessor.h"
#include "PluginEditor.h"

using namespace soundsystem;

SoundSystemProcessor::SoundSystemProcessor()
    : AudioProcessor (BusesProperties()
                          .withInput ("Input", juce::AudioChannelSet::stereo(), true)
                          .withOutput ("Output", juce::AudioChannelSet::stereo(), true)),
      parameters (*this, nullptr, "SoundSystem", createLayout())
{
    for (size_t i = 0; i < fields.size(); ++i)
        values[i] = parameters.getRawParameterValue (fields[i].id);
}

juce::AudioProcessorValueTreeState::ParameterLayout SoundSystemProcessor::createLayout()
{
    juce::AudioProcessorValueTreeState::ParameterLayout layout;
    const auto& defaults = presets[0].values;

    for (size_t i = 0; i < fields.size(); ++i)
    {
        const auto& f = fields[i];
        juce::NormalisableRange<float> range (f.min, f.max);
        if (f.logScale)
            range.setSkewForCentre (std::sqrt (f.min * f.max));

        const juce::String unit (f.unit);
        layout.add (std::make_unique<juce::AudioParameterFloat> (
            juce::ParameterID { f.id, 1 }, f.name, range, defaults[i],
            juce::AudioParameterFloatAttributes()
                .withLabel (unit)
                .withStringFromValueFunction ([unit] (float v, int)
                {
                    const int decimals = std::abs (v) >= 100.0f ? 0 : (std::abs (v) >= 10.0f ? 1 : 2);
                    return juce::String (v, decimals) + (unit.isEmpty() ? "" : " " + unit);
                })));
    }
    return layout;
}

void SoundSystemProcessor::prepareToPlay (double sampleRate, int samplesPerBlock)
{
    engine.prepare (sampleRate, samplesPerBlock);
    setLatencySamples (engine.getLatencySamples());
}

void SoundSystemProcessor::reset()
{
    engine.reset();
}

bool SoundSystemProcessor::isBusesLayoutSupported (const BusesLayout& layouts) const
{
    return layouts.getMainInputChannelSet() == juce::AudioChannelSet::stereo()
        && layouts.getMainOutputChannelSet() == juce::AudioChannelSet::stereo();
}

void SoundSystemProcessor::processBlock (juce::AudioBuffer<float>& buffer, juce::MidiBuffer&)
{
    juce::ScopedNoDenormals noDenormals;

    Settings settings;
    for (size_t i = 0; i < settings.size(); ++i)
        settings[i] = values[i]->load();
    engine.setSettings (settings);

    engine.process (buffer);
}

int SoundSystemProcessor::getNumPrograms()
{
    return static_cast<int> (presets.size());
}

void SoundSystemProcessor::setCurrentProgram (int index)
{
    if (index < 0 || index >= getNumPrograms())
        return;

    currentProgram = index;
    const auto& preset = presets[static_cast<size_t> (index)].values;
    for (size_t i = 0; i < fields.size(); ++i)
        if (auto* p = parameters.getParameter (fields[i].id))
            p->setValueNotifyingHost (p->convertTo0to1 (preset[i]));
}

const juce::String SoundSystemProcessor::getProgramName (int index)
{
    if (index < 0 || index >= getNumPrograms())
        return {};
    return presets[static_cast<size_t> (index)].name;
}

void SoundSystemProcessor::getStateInformation (juce::MemoryBlock& destData)
{
    auto state = parameters.copyState();
    state.setProperty ("program", currentProgram, nullptr);
    if (auto xml = state.createXml())
        copyXmlToBinary (*xml, destData);
}

void SoundSystemProcessor::setStateInformation (const void* data, int sizeInBytes)
{
    if (auto xml = getXmlFromBinary (data, sizeInBytes))
        if (xml->hasTagName (parameters.state.getType()))
        {
            auto state = juce::ValueTree::fromXml (*xml);
            currentProgram = state.getProperty ("program", 0);
            parameters.replaceState (state);
        }
}

juce::AudioProcessorEditor* SoundSystemProcessor::createEditor()
{
    return new SoundSystemEditor (*this);
}

juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter()
{
    return new SoundSystemProcessor();
}
