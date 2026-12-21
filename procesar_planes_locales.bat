@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && (set "PY=py") || (set "PY=python")
if not exist descargas mkdir descargas
echo === Usando los 2 planes que dejaste en la carpeta descargas (sin entrar a Fountain9) ===
set F9_SOLO_LOCAL=1
%PY% fountain9\run_planes.py
echo.
echo === Termino. Si hay un error, mandale captura a Claude ===
pause
