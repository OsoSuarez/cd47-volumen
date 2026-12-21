@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && (set "PY=py") || (set "PY=python")
echo === Servidor del boton "Ejecutar bot" (puerto 9748). Dejalo abierto. ===
%PY% fountain9\servidor_bot.py
pause
