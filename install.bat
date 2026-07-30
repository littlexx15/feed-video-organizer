@echo off
setlocal
cd /d "%~dp0"
title Feed Video Organizer - Setup

set "PY_CMD="
where py.exe >nul 2>nul
if not errorlevel 1 set "PY_CMD=py -3"
if not defined PY_CMD (
  where python.exe >nul 2>nul
  if not errorlevel 1 set "PY_CMD=python"
)

if not defined PY_CMD goto :no_python

echo [1/3] Creating the local Python environment...
if not exist ".venv\Scripts\python.exe" %PY_CMD% -m venv ".venv"
if errorlevel 1 goto :failed

echo [2/3] Updating the package installer...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :failed

echo [3/3] Installing required packages...
".venv\Scripts\python.exe" -m pip install -r "requirements.txt"
if errorlevel 1 goto :failed

echo.
echo Setup completed successfully.
echo You can now double-click run.bat to start the app.
echo.
pause
exit /b 0

:no_python
echo.
echo ERROR: Python was not found on this computer.
echo Please install Python 3.10 or newer from:
echo https://www.python.org/downloads/windows/
echo.
echo During installation, select "Add python.exe to PATH".
echo Then close this window and double-click install.bat again.
echo.
pause
exit /b 1

:failed
echo.
echo ERROR: Setup failed. The error message is shown above.
echo.
pause
exit /b 1
