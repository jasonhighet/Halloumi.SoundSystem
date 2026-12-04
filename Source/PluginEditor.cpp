#include "PluginEditor.h"

using namespace soundsystem;

namespace
{
constexpr int presetHeight = 64;
constexpr int rowHeight = 30;
constexpr int headingHeight = 32;
constexpr int margin = 12;
constexpr int numColumns = 3;

const juce::Colour background (0xff1d2126);
const juce::Colour heading (0xffe8b04a);
} // namespace

SoundSystemEditor::SoundSystemEditor (SoundSystemProcessor& p)
    : AudioProcessorEditor (p), processor (p)
{
    sections = {
        { "Gain", { Field::inGain, Field::outGain }, 0 },
        { "Bass", { Field::bassCutoff, Field::bassGain, Field::bassThreshold, Field::bassRatio }, 0 },
        { "Sparkle", { Field::satCutoff, Field::satAmount, Field::satMix }, 0 },
        { "Speaker widening", { Field::widen, Field::widenCutoff }, 0 },
        { "Equaliser", { Field::eqF1, Field::eqG1, Field::eqQ1, Field::eqF2, Field::eqG2, Field::eqQ2,
                         Field::eqF3, Field::eqG3, Field::eqQ3, Field::eqF4, Field::eqG4, Field::eqQ4 }, 1 },
        { "Room", { Field::roomSize, Field::roomDamping, Field::roomWet, Field::roomDry, Field::roomWidth }, 2 },
        { "Limiter", { Field::limThreshold, Field::limRatio, Field::limMargin, Field::limRelease }, 2 },
    };

    for (int i = 0; i < processor.getNumPrograms(); ++i)
    {
        auto* button = presetButtons.add (new juce::TextButton (processor.getProgramName (i)));
        button->setClickingTogglesState (false);
        button->setColour (juce::TextButton::buttonOnColourId, heading);
        button->setColour (juce::TextButton::textColourOnId, juce::Colours::black);
        button->onClick = [this, i] { choosePreset (i); };
        addAndMakeVisible (button);
    }

    for (size_t i = 0; i < fields.size(); ++i)
    {
        auto& c = controls[i];
        c.label.setText (fields[i].name, juce::dontSendNotification);
        c.label.setFont (juce::FontOptions (16.0f));
        addAndMakeVisible (c.label);

        c.slider.setSliderStyle (juce::Slider::LinearHorizontal);
        c.slider.setTextBoxStyle (juce::Slider::TextBoxRight, false, 90, rowHeight - 6);
        c.slider.setSliderSnapsToMousePosition (true);
        c.slider.setColour (juce::Slider::thumbColourId, heading);
        addAndMakeVisible (c.slider);
        c.attachment = std::make_unique<juce::AudioProcessorValueTreeState::SliderAttachment> (
            processor.parameters, fields[i].id, c.slider);
    }

    showCurrentPreset();
    setSize (1260, 620);
}

SoundSystemEditor::~SoundSystemEditor() = default;

void SoundSystemEditor::choosePreset (int index)
{
    processor.setCurrentProgram (index);
    showCurrentPreset();
}

void SoundSystemEditor::showCurrentPreset()
{
    for (int i = 0; i < presetButtons.size(); ++i)
        presetButtons[i]->setToggleState (i == processor.getCurrentProgram(), juce::dontSendNotification);
}

void SoundSystemEditor::paint (juce::Graphics& g)
{
    g.fillAll (background);
    g.setColour (heading);
    g.setFont (juce::FontOptions (19.0f, juce::Font::bold));
    for (const auto& [title, area] : sectionHeadings)
        g.drawText (title, area, juce::Justification::bottomLeft);
}

void SoundSystemEditor::resized()
{
    auto area = getLocalBounds().reduced (margin);

    auto presetRow = area.removeFromTop (presetHeight);
    const int buttonWidth = presetRow.getWidth() / juce::jmax (1, presetButtons.size());
    for (auto* button : presetButtons)
        button->setBounds (presetRow.removeFromLeft (buttonWidth).reduced (4));

    area.removeFromTop (margin);

    const int columnWidth = area.getWidth() / numColumns;
    std::array<juce::Rectangle<int>, numColumns> columns;
    for (int c = 0; c < numColumns; ++c)
        columns[static_cast<size_t> (c)] = area.withX (area.getX() + c * columnWidth).withWidth (columnWidth).reduced (8, 0);

    sectionHeadings.clear();
    for (const auto& section : sections)
    {
        auto& column = columns[static_cast<size_t> (section.column)];
        sectionHeadings.emplace_back (section.title, column.removeFromTop (headingHeight));
        for (auto f : section.fields)
        {
            auto row = column.removeFromTop (rowHeight);
            auto& c = controls[static_cast<size_t> (f)];
            c.label.setBounds (row.removeFromLeft (140));
            c.slider.setBounds (row);
        }
        column.removeFromTop (6);
    }
    repaint();
}
