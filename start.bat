@echo off
chcp 65001 >nul
title Stremio Picker
cd /d "%~dp0"
where py >nul 2>nul && (py -3 stremio_picker.py & goto end)
python --version >nul 2>nul && (python stremio_picker.py & goto end)
echo Brakuje Pythona. Zainstaluj go z https://www.python.org/downloads/ i uruchom ten plik ponownie.
pause
exit /b 1
:end
if errorlevel 1 pause
