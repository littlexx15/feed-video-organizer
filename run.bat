@echo off
setlocal
cd /d "%~dp0"
title Feed Video Organizer

if not exist ".venv\Scripts\python.exe" goto :not_installed

".venv\Scripts\python.exe" "main.py"
if errorlevel 1 goto :app_failed
exit /b 0

:not_installed
echo.
echo ERROR: The app has not been installed yet.
echo Please double-click install.bat first.
echo.
pause
exit /b 1

:app_failed
echo.
echo ERROR: The app could not start. The error message is shown above.
echo.
pause
exit /b 1
