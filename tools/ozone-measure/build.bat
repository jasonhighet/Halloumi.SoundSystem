@echo off
rem Builds OzoneProbe.exe (32-bit: Winamp DSPs are 32-bit) into a work folder with the BASS DLLs it needs.
rem   build.bat <work folder>
rem Then copy the real plug-in in: <work>\Plugins\dsp_iZOzoneFree.dll and its Plugins\OzoneFree folder
rem (from C:\Program Files (x86)\Winamp\Plugins). Work on copies: run.py rewrites OzoneFree\iZOzone.cfg.
rem measurements\work in this repo is a ready-made work folder.
setlocal
set OUT=%~1
if "%OUT%"=="" set OUT=%~dp0..\..\measurements\work
set BASS=%~dp0..\..\..\Halloumi.Shuffler\Components\Bass.Net
if not exist "%OUT%" mkdir "%OUT%"
copy /y "%BASS%\Bass.Net.dll" "%OUT%" >nul
copy /y "%BASS%\bass.dll" "%OUT%" >nul
copy /y "%BASS%\bass_wadsp.dll" "%OUT%" >nul
copy /y "%~dp0OzoneProbe.cs" "%OUT%" >nul
pushd "%OUT%" && "%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe" -nologo -platform:x86 -r:Bass.Net.dll -r:System.Windows.Forms.dll -out:OzoneProbe.exe OzoneProbe.cs
del OzoneProbe.cs
popd
