@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && (set "PY=py") || (set "PY=python")
set F9_HEADLESS=0
set F9_CHANNEL=chrome
set "F9_PERFIL=%USERPROFILE%\f9_perfil"
echo === Bot Fountain9: crear y bajar planes (tarda ~20 min) ===
%PY% fountain9\run_planes.py
echo.
echo === Termino. Si dice SIN SESION o LOGIN FALLIDO, corre login_f9.bat y volve a probar ===
pause
