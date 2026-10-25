@echo off
REM Double-click launcher for ColorScale (the Windows ".desktop" equivalent).
REM Opens the interactive TUI in a fresh console window.

set "SCRIPT_DIR=%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    start "" cmd /k py -3 "%SCRIPT_DIR%..\colorscale.py"
    goto :eof
)
where python >nul 2>nul
if %errorlevel%==0 (
    start "" cmd /k python "%SCRIPT_DIR%..\colorscale.py"
    goto :eof
)
echo No Python interpreter found. Install Python 3 from https://python.org
pause
