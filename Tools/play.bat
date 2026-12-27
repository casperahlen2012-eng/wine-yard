@echo off
rem Starts the game without packaging it.
if "%UE%"=="" set "UE=%USERPROFILE%\Epic Games\UE_5.9"
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0..\WineYard.uproject" -game -log %*
