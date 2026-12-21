@echo off
rem Lo corre el Programador de tareas (sin pausa). Deja el resultado en logs\ultima_corrida_f9.txt
chcp 65001 >nul
cd /d "%~dp0"
if not exist logs mkdir logs
where py >nul 2>nul && (set "PY=py") || (set "PY=python")
set F9_HEADLESS=0
set F9_CHANNEL=chrome
set "F9_PERFIL=%USERPROFILE%\f9_perfil"
set PYTHONIOENCODING=utf-8
echo === %date% %time% inicio === > logs\ultima_corrida_f9.txt
%PY% fountain9\run_planes.py >> logs\ultima_corrida_f9.txt 2>&1
echo === %date% %time% fin, codigo %errorlevel% === >> logs\ultima_corrida_f9.txt
type logs\ultima_corrida_f9.txt >> logs\historial_f9.txt
