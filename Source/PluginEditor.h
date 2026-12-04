#pragma once

#include <juce_audio_processors/juce_audio_processors.h>

#include "PluginProcessor.h"

// Big preset buttons along the top, every setting underneath in sections.
// Made for the mouse: a click on a slider jumps it there, no fine dragging needed.
class SoundSystemEditor : public juce::AudioProcessorEditor
{
public:
    explicit SoundSystemEditor (SoundSystemProcessor&);
    ~SoundSystemEditor() override;

    void paint (juce::Graphics&) override;
    void resized() override;

private:
    struct Control
    {
        juce::Label label;
        juce::Slider slider;
        std::unique_ptr<juce::AudioProcessorValueTreeState::SliderAttachment> attachment;
    };

    struct Section
    {
        juce::String title;
        std::vector<soundsystem::Field> fields;
        int column;
    };

    void choosePreset (int index);
    void showCurrentPreset();

    SoundSystemProcessor& processor;
    juce::OwnedArray<juce::TextButton> presetButtons;
    std::array<Control, soundsystem::numFields> controls;
    std::vector<Section> sections;
    std::vector<std::pair<juce::String, juce::Rectangle<int>>> sectionHeadings;

    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR (SoundSystemEditor)
};
