@echo off
rem Builds the plug-in for 64-bit and 32-bit (Release) with Visual Studio 2022's C++ tools.
rem Output: build\x64\... and build\Win32\HalloumiSoundSystem_artefacts\Release\VST\Halloumi SoundSystem.dll
rem The first configure downloads JUCE and takes a few minutes.
setlocal
cd /d "%~dp0"

for %%A in (x64 Win32) do (
    if not exist build\%%A\CMakeCache.txt (
        cmake -S . -B build\%%A -G "Visual Studio 17 2022" -A %%A || exit /b 1
    )
    cmake --build build\%%A --config Release --parallel || exit /b 1
)

echo.
echo 64-bit VST2: build\x64\HalloumiSoundSystem_artefacts\Release\VST\Halloumi SoundSystem.dll
echo 32-bit VST2: build\Win32\HalloumiSoundSystem_artefacts\Release\VST\Halloumi SoundSystem.dll
