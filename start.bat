@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Steam Game Collector

set "PY=py -3"
%PY% --version >nul 2>&1 || set "PY=python"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 (
    echo Python 3.10 vagy ujabb szukseges: https://www.python.org/downloads/
    start "" https://www.python.org/downloads/
    goto vege
)

if not exist ".venv\Scripts\python.exe" (
    echo Elso inditas: kornyezet letrehozasa...
    %PY% -m venv .venv || goto hiba
)
".venv\Scripts\python.exe" -c "import requests, bs4, openpyxl, tkinter, PIL, brotli" >nul 2>&1
if errorlevel 1 (
    echo Csomagok telepitese...
    ".venv\Scripts\python.exe" -m pip install -r app\requirements.txt || goto hiba
)
".venv\Scripts\python.exe" app\apply_update.py --recover
start "" ".venv\Scripts\pythonw.exe" -X utf8 app\steam_game_collector.py
exit /b 0

:hiba
echo A telepites nem sikerult. Ellenorizd az internetkapcsolatot.
:vege
echo.
pause
