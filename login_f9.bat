@echo off
rem Abre Fountain9 con el perfil del bot para entrar a mano UNA vez (captcha).
rem El bot reusa esa sesion despues. Entra, espera a ver los menus y cerra Chrome.
chcp 65001 >nul
if not exist "%USERPROFILE%\f9_perfil" mkdir "%USERPROFILE%\f9_perfil"
echo Se abre Chrome con el perfil del bot. Entra a Fountain9 (con el captcha), espera a ver el menu y cerra esa ventana de Chrome.
start "" chrome --user-data-dir="%USERPROFILE%\f9_perfil" "https://rappi-ar.kronoscope.fountain9.com/"
pause
