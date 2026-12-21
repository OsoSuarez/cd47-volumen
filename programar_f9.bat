@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "RAIZ=%CD%"
echo Programando el bot de Fountain9: lunes a viernes 10:00 (en esta PC: %RAIZ%)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$r = $env:RAIZ; $a = New-ScheduledTaskAction -Execute (Join-Path $r 'correr_f9_auto.bat') -WorkingDirectory $r; $t = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At 10:00; $s = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 2); Register-ScheduledTask -TaskName 'Bot Fountain9 CD47' -Action $a -Trigger $t -Settings $s -Description 'Baja los planes de Fountain9 y actualiza el tablero cd47-volumen' -Force | Out-Null; Get-ScheduledTask -TaskName 'Bot Fountain9 CD47' | Select-Object TaskName,State | Format-Table; (Get-ScheduledTask -TaskName 'Bot Fountain9 CD47').Actions | Select-Object Execute | Format-List"
echo.
echo Listo. Se ve en el Programador de tareas como "Bot Fountain9 CD47". El resultado de cada corrida queda en logs\ultima_corrida_f9.txt
pause
