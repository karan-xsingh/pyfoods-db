run.bat
@echo off
title SwiftBite Dashboard
color 0A
cls
echo.
echo  =====================================================
echo   888888 8  8  8 888 888888 888888 888 888888 888888
echo  !      8  8  8 8    8        8    8   8        8
echo  !8888  8  8  8 8888 8888     8    8   8888     8
echo       8 8  8  8 8    8        8    8   8        8
echo  888888  8888  8 888 888888   8    888 888888   8
echo  =====================================================
echo   Online Food Delivery System -- ADBMS Dashboard
echo  =====================================================
echo.
echo  [*] Checking Python...
python --version
if %errorlevel% neq 0 (
    echo  [X] Python not found! Install Python 3.x first.
    pause
    exit
)
echo  [OK] Python found!
echo.
echo  [*] Starting SwiftBite Dashboard...
echo  [*] Open your browser at: http://localhost:5000
echo  [*] Press Ctrl+C to stop the server
echo.
cd /d "%~dp0"
start "" "http://localhost:5000"
timeout /t 2 /nobreak >nul
python App.py
pause