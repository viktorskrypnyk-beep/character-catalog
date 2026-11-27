@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
    py -3 catalog_gui.py %*
    if errorlevel 1 pause
    exit /b
)
where python >nul 2>nul
if errorlevel 1 (
    echo Python 3.10 or newer with Tkinter is required.
    pause
    exit /b 1
)
python catalog_gui.py %*
if errorlevel 1 pause
