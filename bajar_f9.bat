@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && (set "PY=py") || (set "PY=python")
set F9_HEADLESS=0
set F9_CHANNEL=chrome
set "F9_PERFIL=%USERPROFILE%\f9_perfil"
set F9_SOLO_BAJAR=1
echo === Bot Fountain9: SOLO BAJAR los 2 ultimos planes (ya creados) ===
%PY% fountain9\run_planes.py
echo.
echo === Termino. Si hay lineas en rojo, mandale captura a Claude ===
pause
