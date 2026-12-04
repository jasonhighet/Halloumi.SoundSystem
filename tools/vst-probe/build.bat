@echo off
rem Builds VstProbe.exe beside the BASS DLLs it needs. Usage: build.bat <out folder> [x86]
rem Takes Bass.Net and the BASS DLLs from Halloumi.Shuffler beside this repo.
setlocal
set OUT=%~1
if "%OUT%"=="" set OUT=%~dp0bin
set BASS=%~dp0..\..\..\Halloumi.Shuffler\Components\Bass.Net
if not exist "%OUT%" mkdir "%OUT%"
copy /y "%BASS%\Bass.Net.dll" "%OUT%" >nul
if /i "%~2"=="x86" (
    copy /y "%BASS%\bass.dll" "%OUT%" >nul
    copy /y "%BASS%\bass_vst.dll" "%OUT%" >nul
    copy /y "%~dp0VstProbe.cs" "%OUT%" >nul
    pushd "%OUT%" && "%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe" -nologo -platform:x86 -r:Bass.Net.dll -out:VstProbe.exe VstProbe.cs
) else (
    copy /y "%BASS%\x64\bass.dll" "%OUT%" >nul
    copy /y "%BASS%\x64\bass_vst.dll" "%OUT%" >nul
    copy /y "%~dp0VstProbe.cs" "%OUT%" >nul
    pushd "%OUT%" && "%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" -nologo -platform:x64 -r:Bass.Net.dll -out:VstProbe.exe VstProbe.cs
)
del VstProbe.cs
popd
