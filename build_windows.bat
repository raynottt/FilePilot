@echo off
setlocal

cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
    echo Python Launcher was not found. Install Python 3.10+ and try again.
    exit /b 1
)

echo [1/2] Installing build dependencies...
py -3 -m pip install --upgrade pip
if errorlevel 1 exit /b 1
py -3 -m pip install -r requirements-build.txt
if errorlevel 1 exit /b 1

echo [2/2] Building FilePilot.exe...
py -3 -m PyInstaller --noconfirm --clean --windowed --onefile --name FilePilot main.py
if errorlevel 1 exit /b 1

echo.
echo Build complete: dist\FilePilot.exe
exit /b 0
