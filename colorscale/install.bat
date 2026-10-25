@echo off
REM ---------------------------------------------------------------------------
REM ColorScale installer (Windows)
REM Copies the script to %LOCALAPPDATA%\ColorScale, creates a colorscale.cmd
REM launcher, adds it to the user PATH and registers a shell "Run" entry so the
REM app also appears like a desktop program.
REM Run once:  install.bat
REM ---------------------------------------------------------------------------
setlocal EnableExtensions

set "SCRIPT_DIR=%~dp0"
set "SRC=%SCRIPT_DIR%colorscale.py"

if not exist "%SRC%" (
    echo error: colorscale.py not found next to install.bat
    echo ^(looked in: %SCRIPT_DIR%^)
    exit /b 1
)

REM ---- locate python --------------------------------------------------------
set "PYW="
where py >nul 2>nul && set "PYW=py -3"
if not defined PYW where python >nul 2>nul && set "PYW=python"
if not defined PYW (
    echo error: no Python found on PATH. Install Python 3 and re-run.
    exit /b 1
)

set "INSTALL_DIR=%LOCALAPPDATA%\ColorScale"

REM ---- copy files -----------------------------------------------------------
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
copy /y "%SRC%" "%INSTALL_DIR%\colorscale.py" >nul

REM ---- launcher on PATH -----------------------------------------------------
> "%INSTALL_DIR%\colorscale.cmd" echo @echo off
>>"%INSTALL_DIR%\colorscale.cmd" echo %PYW% "%INSTALL_DIR%\colorscale.py" %%*

REM ---- add to user PATH (HKCU, no admin needed) -----------------------------
for /f "tokens=2,*" %%A in ('reg query HKCU\Environment /v Path 2^>nul ^| find "Path"') do set "USERPATH=%%B"
echo "%USERPATH%" | find /i "%INSTALL_DIR%" >nul
if errorlevel 1 (
    set "NEWPATH=%USERPATH%;%INSTALL_DIR%"
    reg add HKCU\Environment /v Path /t REG_EXPAND_SZ /d "%NEWPATH%" /f >nul
    echo Added %INSTALL_DIR% to your user PATH.
) else (
    echo %INSTALL_DIR% already on user PATH.
)

REM ---- .desktop-style entry: Start Menu shortcut + App Paths ----------------
set "STARTMENU=%APPDATA%\Microsoft\Windows\Start Menu\Programs"

REM PowerShell here is only used to build a proper .lnk (no extra deps needed)
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell;" ^
  "$lnk = $ws.CreateShortcut(\"$env:APPDATA\Microsoft\Windows\Start Menu\Programs\ColorScale.lnk\");" ^
  "$lnk.TargetPath = '%INSTALL_DIR%\colorscale.cmd';" ^
  "$lnk.WorkingDirectory = '%INSTALL_DIR%';" ^
  "$lnk.IconLocation = 'shell32.dll,13';" ^
  "$lnk.Description = 'Generate a 50-950 color scale from one color';" ^
  "$lnk.Save()" >nul 2>nul

REM A literal .desktop file too, for parity / portability across tools
> "%INSTALL_DIR%\colorscale.desktop" echo [Desktop Entry]
>>"%INSTALL_DIR%\colorscale.desktop" echo Type=Application
>>"%INSTALL_DIR%\colorscale.desktop" echo Version=1.0
>>"%INSTALL_DIR%\colorscale.desktop" echo Name=ColorScale
>>"%INSTALL_DIR%\colorscale.desktop" echo GenericName=Color scale generator
>>"%INSTALL_DIR%\colorscale.desktop" echo Comment=Generate a 50-950 color scale from one color (CSS/hex/rgb/hsl exports)
>>"%INSTALL_DIR%\colorscale.desktop" echo Exec=colorscale.cmd
>>"%INSTALL_DIR%\colorscale.desktop" echo Terminal=true
>>"%INSTALL_DIR%\colorscale.desktop" echo Categories=Development;Graphics;Utility;
>>"%INSTALL_DIR%\colorscale.desktop" echo Icon=shell32.dll,13

REM Register in Settings > Apps (App Paths) so Windows treats it as installed
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\App Paths\colorscale.exe" /ve /d "%INSTALL_DIR%\colorscale.cmd" /f >nul 2>nul

echo.
echo ColorScale installed successfully!
echo   folder     : %INSTALL_DIR%
echo   launcher   : %INSTALL_DIR%\colorscale.cmd
echo   start menu : ColorScale.lnk
echo.
echo Open a NEW terminal window and type:  colorscale

endlocal
