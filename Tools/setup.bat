@echo off
rem Builds the game and turns Art\ into Unreal assets. Safe to run again: only changes are redone.
setlocal
if "%UE%"=="" set "UE=%USERPROFILE%\Epic Games\UE_5.9"
set "PROJECT=%~dp0..\WineYard.uproject"
for %%I in ("%PROJECT%") do set "PROJECT=%%~fI"
call "%UE%\Engine\Build\BatchFiles\Build.bat" WineYardEditor Win64 Development -Project="%PROJECT%" -WaitMutex || exit /b 1
"%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%PROJECT%" -run=pythonscript -script="%~dp0Unreal\import_assets.py" -unattended -nosplash -stdout -AllowCommandletRendering %* || echo The import reported errors, see above.
for %%S in ("%~dp0Unreal\*_setup.py") do "%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%PROJECT%" -run=pythonscript -script="%%~fS" -unattended -nosplash -stdout -AllowCommandletRendering %*
